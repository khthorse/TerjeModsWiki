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

test("loader delimiters, unknown keys, duplicates, invalid values and provenance",()=>{
  assert.deepEqual(fixture.imported[flag],{file:"Core.cfg",line:3,value:false});
  assert.equal(fixture.imported[grid].value,-2147483648);
  assert.equal(fixture.imported["Core.StatsSynchInterval"].value,.25);
  assert.deepEqual(fixture.issues.map(x=>x.code),
    ["duplicate","unknown","unknown","invalid","unsupported","unsupported","invalid"]);
  assert.equal(fixture.imported["Core.DatabaseAutosaveInterval"],undefined);
  assert.throws(()=>api.parse("server.cfg",""));
  assert.throws(()=>api.parse("Core.cfg","-----BEGIN PRIVATE KEY-----"));
  assert.doesNotMatch(JSON.stringify(api.parse("Core.cfg","secret=secret; // secret")),/secret/);
});

test("conservative numeric and position validation",()=>{
  for(const n of ["2147483648","-2147483649","1.5","2x"]) {
    assert.equal(api.parse("Core.cfg",grid+"="+n+"; x").issues[0].code,"invalid");
  }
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

test("profile roundtrip and verification do not promote missing values or local edits",()=>{
  const p = api.profile(JSON.stringify({...base,password:"discard"}));
  assert.deepEqual(p,base);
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
