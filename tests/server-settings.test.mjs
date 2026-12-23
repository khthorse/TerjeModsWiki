import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {serverSettings} from "../website/server-settings.mjs";

const load = path => readFileSync(new URL(path,import.meta.url),"utf8");
const docs = ["server","medicine"].map(n => JSON.parse(load("../data/"+n+"-settings.raw.json")));
const api = serverSettings(...docs);
const fixture = api.parse("Core.cfg",load("fixtures/settings/Core.cfg"));
const flag = "Core.ColorizedHudBadges", grid = "Core.SatBinaryTreeGridSize";
const base = {version:1,revision:api.revision,id:"sample",name:"Demo",date:"2026-01-03",
  modules:["TerjeCore"],verified:true,provenance:"Synthetic test",overrides:{},...fixture};

test("reviewed setting dependencies and consumer references join the locked catalog",()=>{
  const {symbols} = JSON.parse(load("../research/settings-annotations.json"));
  assert.equal(api.revision,JSON.parse(load("../research/source-lock.json")).commit);
  const rows = docs.flatMap(doc=>doc.entries);
  const byId = new Map(rows.map(row=>[row.id,row]));
  assert.equal(byId.size,627);
  const referenced = new Set(rows.filter(row=>row.references.length).map(row=>row.symbol));
  for(const [symbol,note] of Object.entries(symbols)) {
    assert.ok(referenced.has(symbol),symbol);
    for(const id of note.dependencies ?? []) assert.ok(byId.has(id),id);
  }
  assert.equal(symbols[byId.get("Medicine.SepsisIncPerSec").symbol].unit,"sepsis units/s");
  assert.deepEqual(byId.get("Medicine.BiohazardSymptomChance").references,[]);
  assert.equal(byId.get("Skills.EnableSkill_med").provider,"TerjeMedicine");
});

test("each registered default imports from its own category",()=>{
  for(const {entries} of docs) {
    for(const {id,file,default:value} of entries) {
      const parsed = api.parse(file,`${id} = ${JSON.stringify(value)}; // generated`);
      assert.deepEqual(parsed,{imported:{[id]:{file,line:1,value}},issues:[]},id);
    }
  }
});

test("loader delimiters, unknown keys, duplicates, invalid values and provenance",()=>{
  assert.deepEqual(fixture.imported[flag],{file:"Core.cfg",line:3,value:false});
  assert.equal(fixture.imported[grid].value,-2147483648);
  assert.equal(fixture.imported["Core.StatsSynchInterval"].value,.25);
  assert.deepEqual(fixture.issues.map(x=>x.code),
    ["duplicate","unknown","unknown","invalid","unsupported","unsupported","invalid"]);
  assert.equal(fixture.imported["Core.DatabaseAutosaveInterval"],undefined);
  const interval = "Core.DatabaseAutosaveInterval";
  const parsed = api.parse("Core.cfg",interval+"=12.5; x\n"+interval+"=7;   ");
  assert.deepEqual(parsed.imported[interval],{file:"Core.cfg",line:1,value:12.5});
  assert.equal(api.select({...base,...parsed}).read(interval).verified,false);
  for(const token of ["1",""]) {
    const result = api.parse("Core.cfg",flag+"=true; x\n"+flag+"="+token+"; x");
    assert.deepEqual(result.issues.map(x=>x.code),["duplicate","invalid"]);
    assert.equal(result.imported[flag],undefined);
  }
  assert.throws(()=>api.parse("server.cfg",""));
  assert.throws(()=>api.parse("Core.cfg","-----BEGIN PRIVATE KEY-----"));
  assert.doesNotMatch(JSON.stringify(api.parse("Core.cfg","secret=secret; // secret")),/secret/);
});

test("conservative numeric and position validation",()=>{
  for(const n of ["NaN","Infinity","1e999","1e-999","1e-50","1,2"]) {
    assert.equal(api.parse("Core.cfg","Core.StatsSynchInterval="+n+"; x").issues[0].code,"invalid");
  }
  const pos = "StartScreen.TeleportSafePos";
  const parse = raw => api.parse("StartScreen.cfg",pos+"="+raw+"; // comment");
  assert.equal(parse('"0 1000 1"').imported[pos].value,"0 1000 1");
  for(const bad of ['"secret"', "0 1 2",'"76561198000000000 1 2"']) {
    assert.equal(parse(bad).issues[0].code,"invalid");
    assert.doesNotMatch(JSON.stringify(parse(bad)),/secret|7656119/);
  }
});

test("invalid integers clear prior imports and later valid lines retain diagnostics",()=>{
  const first = grid+"=2147483647; x";
  assert.equal(api.parse("Core.cfg",first).imported[grid].value,2147483647);
  for(const n of ["2147483648","-2147483649","1.5","2x","0x42","1e3",""]) {
    const text = first+"\n"+grid+"="+n+"; x";
    const bad = api.parse("Core.cfg",text);
    assert.deepEqual(bad.issues.map(x=>x.code),["duplicate","invalid"]);
    assert.ok(api.select({...base,...bad}).read(grid).assumed);
    const recovered = api.parse("Core.cfg",text+"\n"+grid+"=2; x");
    const result = api.select(JSON.stringify({...base,...recovered})).read(grid);
    assert.equal(result.value,2);
    assert.equal(result.source.line,3);
    assert.equal(result.verified,false);
  }
});

test("cross-file conflicts prevent verification even when keeping the declared file",()=>{
  const core = api.parse("Core.cfg",grid+"=5; x");
  const other = api.parse("Medicine.cfg",grid+"=7; x");
  const conflict = {file:"Medicine.cfg",line:1,code:"crossFile",id:grid};
  assert.deepEqual(other.issues,[conflict]);
  for(const {imported} of [core,other]) {
    const p = api.profile(JSON.stringify({...base,imported,issues:other.issues}));
    assert.deepEqual(p.issues,[conflict]);
    const result = api.select(p).read(grid);
    assert.deepEqual(result.source,imported[grid]);
    assert.equal(result.verified,false);
  }
});

test("roundtrip keeps context, explicit zero, redacted diagnostics and default assumptions",()=>{
  const id = "Core.EnergyDrainFromVomit", missing = "Core.ProfileSynchInterval";
  const parsed = api.parse("Core.cfg",[
    "__proto__ = 9; x", " Core.PersistBloodType = TrUe; x", id+"=0; x"
  ].join("\r\n"));
  const context = {map:"Example",season:"winter",mods:["Example mod"],compatibility:"Synthetic"};
  const p = api.profile(JSON.stringify({...base,...context,...parsed}));
  assert.deepEqual(p,{...base,...context,...parsed});
  assert.deepEqual(p.issues,[{code:"unknown",file:"Core.cfg",line:1}]);
  assert.equal(Object.hasOwn(p.imported,"__proto__"),false);
  const selected = api.select(p);
  assert.equal(selected.read("Core.PersistBloodType").value,true);
  const zero = selected.read(id);
  assert.deepEqual(zero.source,{file:"Core.cfg",line:3,value:0});
  assert.equal(zero.value,0);
  assert.ok(zero.verified && !zero.assumed);
  const fallback = selected.read(missing);
  assert.equal(fallback.value,api.select().read(missing).value);
  assert.ok(fallback.assumed && !fallback.verified && selected.unresolved.includes(missing));
  assert.equal(fallback.source,null);
  p.imported[id].value = "0";
  assert.throws(()=>api.select(JSON.stringify(p)));
});

test("profile roundtrip and verification do not promote missing values or local edits",()=>{
  const p = api.profile(JSON.stringify({...base,password:"discard"}));
  assert.deepEqual(p,base);
  assert.equal(p.map,undefined);
  assert.equal(p.season,undefined);
  assert.throws(()=>api.profile({...base,revision:"wrong"}));
  assert.throws(()=>api.profile({...base,overrides:{[grid]:false}}));
  const server = api.select(p);
  assert.equal(server.read(flag).verified,true);
  assert.equal(server.read(flag).changed,true);
  assert.equal(server.read(flag).source.line,3);
  assert.ok(server.unresolved.includes("Core.PersistBloodType"));
  assert.equal(server.read("Core.PersistBloodType").verified,false);
  assert.equal(api.select().read(flag).assumed,false);
  const local = api.select({...p,overrides:{[flag]:true}}).read(flag);
  assert.ok(local.override && !local.verified && !local.changed);
});

test("module, provider, boolean and numeric dependencies",()=>{
  const rate = "Medicine.HematomasHealCommonModifier";
  assert.equal(api.select(base).mechanic(rate).value,null);
  const selected = api.select({...base,modules:null,overrides:{"Medicine.HematomasEnabled":false}});
  assert.ok(selected.mechanic(rate).disabled);
  assert.ok(selected.mechanic(flag,[[grid,n=>n>0]]).disabled);
  assert.ok(api.select({...base,modules:["TerjeCore","TerjeSkills"]}).read("Skills.EnableSkill_med").disabled);
  assert.equal(api.select().mechanic(rate).value,.003);
});
