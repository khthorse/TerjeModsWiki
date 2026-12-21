import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {extract,changes} from "../scripts/settings-index.mjs";
import {settingsCatalog,parseSettings,serverProfile,effectiveSetting} from "../website/server-settings.mjs";

const read = path => readFileSync(new URL("../"+path,import.meta.url),"utf8");
const data = name => JSON.parse(read("data/"+name+".json"));
const index = data("server-settings.raw"), medicine = data("medicine-settings.raw");
const review = data("server-settings.review"), catalog = settingsCatalog(index,medicine,review);
const parse = (text,file="Core.cfg") => parseSettings(text,file,catalog);
const fixture = name => parse(read("tests/fixtures/settings/"+name),name);
const profile = (...parts) => serverProfile(catalog,{name:"Example"},parts);
const resolve = (id,...args) => effectiveSetting(catalog,id,...args);

test("locked sources, dynamic expansion, annotations and medicine join",()=>{
  assert.equal(index.commit,JSON.parse(read("research/source-lock.json")).commit);
  assert.equal(catalog.settings.size,627);
  for (const row of medicine.entries)
    assert.equal(index.registry[row.id].digest,createHash("sha256").update(JSON.stringify(row)).digest("hex"));
  for (const symbol in review.symbols) assert.ok(index.consumers[symbol]?.length);
  for (const row of catalog.settings.values()) {
    for (const key of row.dependencies??[]) assert.ok(catalog.settings.has(key));
    const raw = JSON.stringify(row.default);
    const part = parse(row.id+" = "+raw+"; // generated",row.file);
    assert.equal(part.overrides[row.id]?.value,row.default,row.id);
  }
  assert.equal(catalog.settings.get("Skills.EnableSkill_med").requires,"TerjeMedicine/medicine.hpp");
  assert.equal(catalog.settings.get("Medicine.BiohazardSymptomChance").usage,"untraced");
  assert.equal(catalog.settings.get("Medicine.SepsisIncPerSec").unit,"sepsis units/s");
});

test("trim, case, exact delimiter guard, unknown keys, bool conversion and provenance",()=>{
  const part = fixture("Core.cfg");
  assert.equal(part.overrides["Core.DatabaseAutosaveInterval"].value,12.5);
  assert.equal(part.overrides["Core.DatabaseAutosaveInterval"].line,2);
  assert.equal(part.overrides["Core.ColorizedHudBadges"].value,false);
  assert.equal(part.overrides["Core.PersistBloodType"].value,false);
  assert.equal(part.overrides["Core.SatBinaryTreeGridSize"].value,-2147483648);
  assert.deepEqual(part.unknown.map(x=>x.id),["core.ColorizedHudBadges","__proto__"]);
  assert.equal(part.errors.length,5);
  assert.equal(part.warnings.length,3);
  assert.equal(parse("Core.PersistBloodType = TrUe; x\r\n").overrides["Core.PersistBloodType"].value,true);
  assert.equal(fixture("StartScreen.cfg").overrides["StartScreen.TeleportSafePos"].value,"1 2 3");
});

test("ambiguous numbers, file conflicts and later valid lines",()=>{
  const id="Core.SatBinaryTreeGridSize";
  assert.equal(resolve(id,profile(parse(id+"=5; x","notes.cfg"))).status,"invalid");
  const one=parse(id+"=2147483647; x");
  for (const raw of ["2147483648","-2147483649","1.5","0x42","1e3",""]) {
    const bad=id+"="+raw+"; x";
    assert.equal(resolve(id,profile(parse(bad)),{assume:true}).status,"invalid");
    assert.equal(resolve(id,profile(parse(bad+"\n"+id+"=2; x"))).value,2);
  }
  assert.equal(resolve(id,profile(one,parse(id+"=5; x","Medicine.cfg"))).status,"invalid");
});

test("calculator provenance survives JSON round trip and cannot silently fill gaps",()=>{
  const id="Core.EnergyDrainFromVomit", other="Core.ProfileSynchInterval";
  const p=JSON.parse(JSON.stringify(profile(fixture("Core.cfg"))));
  assert.equal(resolve(id).status,"upstream-default");
  assert.equal(resolve(id,p).status,"server-override");
  assert.equal(resolve(id,p).value,0);
  assert.equal(resolve(other,p).status,"missing");
  assert.equal(resolve(other,p,{assume:true}).status,"assumption");
  assert.equal(resolve("Skills.EnableSkill_med",{...p,modules:["TerjeSkills"]},{assume:true}).status,"missing");
  assert.equal(resolve(id,{...p,revision:"different"}).status,"invalid");
  p.overrides[id].value="0";
  assert.equal(resolve(id,p).status,"invalid");
});

test("registration scanner fails closed, detects changes and keeps runtime references",()=>{
  const source='X = RegisterSettingFloat("Core.X", "Core", "a,b", 0.5, true);';
  const run = code => extract({"TerjeCore/test.c":code},"x",{source:{commit:"x"},entries:[]},{commit:"x",skills:[]});
  const a=run(source+"\nvoid Tick()\n{\n GetTerjeSettingFloat(TerjeSettingsCollection.X);\n}");
  assert.deepEqual(a.consumers.X,[["TerjeCore/test.c",4,"Tick"]]);
  assert.deepEqual(changes(a.registry,run(source.replace("0.5","2")).registry),["changed Core.X"]);
  assert.deepEqual(changes(a.registry,run("// "+source).registry),["removed Core.X"]);
  assert.deepEqual(changes({},a.registry),["added Core.X"]);
  assert.throws(()=>run(source.replace("0.5","Compute()")));
  assert.throws(()=>run(source+"\n"+source));
  assert.throws(()=>extract({},"different",medicine,{}));
});

test("checkout CLI validates HEAD, reads committed objects and checks without writing",async t=>{
  const {mkdtempSync,mkdirSync,copyFileSync,writeFileSync,rmSync} = await import("node:fs");
  const {tmpdir} = await import("node:os");
  const {join} = await import("node:path");
  const {execFileSync} = await import("node:child_process");
  const cwd=mkdtempSync(join(tmpdir(),"terje-settings-"));
  t.after(()=>rmSync(cwd,{recursive:true,force:true}));
  const run=(name,...args)=>execFileSync(name,args,{cwd,stdio:"pipe",encoding:"utf8"});
  const git=(...args)=>run("git",...args);
  const cli=(...args)=>run(process.execPath,"scripts/extract-settings.mjs",cwd,...args);
  const write=(path,value)=>writeFileSync(join(cwd,path),value);
  for (const dir of ["TerjeCore","scripts","data","research"]) mkdirSync(join(cwd,dir));
  for (const name of ["extract-settings.mjs","settings-index.mjs"])
    copyFileSync(new URL("../scripts/"+name,import.meta.url),join(cwd,"scripts",name));
  git("init","-q");
  write("TerjeCore/test.c",'X = RegisterSettingInt("Core.X", "Core", "Example", 1, true);');
  git("add","TerjeCore/test.c");
  git("-c","user.name=Test","-c","user.email=test@example.invalid","-c","commit.gpgsign=false","commit","-qm","fixture");
  const commit=git("rev-parse","HEAD").trim();
  write("research/source-lock.json",JSON.stringify({commit}));
  write("data/medicine-settings.raw.json",JSON.stringify({source:{commit},entries:[]}));
  write("data/skills.raw.json",JSON.stringify({commit,skills:[]}));
  write("TerjeCore/test.c","local edits ignored");
  assert.match(cli(),/added Core.X/);
  cli("--check");
  write("data/server-settings.raw.json","{}");
  assert.throws(()=>cli("--check"),/Stale server settings/);
  assert.equal(readFileSync(join(cwd,"data/server-settings.raw.json"),"utf8"),"{}");
  write("research/source-lock.json",'{"commit":"wrong"}');
  assert.throws(()=>cli(),/HEAD differs/);
});
