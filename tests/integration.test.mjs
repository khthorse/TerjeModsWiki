import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {serverSettings} from "../website/server-settings.mjs";
import {simulateTreatment,treatmentSettings} from "../website/treatment.mjs";

const data = name => JSON.parse(readFileSync(new URL("../data/"+name+".json",import.meta.url)));
test("comparisons join by runtime class at matching revisions",()=>{
  const {recipes,revisions}=data("crafting");
  const {entries,sources}=data("vanilla-differences");
  assert.equal(revisions.dayz,sources.vanilla.commit);
  assert.equal(revisions.terje,sources.terje.commit);
  const ids=new Set(entries.flatMap(row=>row.recipes));
  // Commented vanilla registrations without extracted recipes.
  assert.deepEqual([...ids].filter(id=>!recipes[id]).sort(),["CraftBait","CraftBoneBait"]);
  for(const id of ["CraftArrow","CraftArrowBone"]) assert.equal(recipes[id].state,"no-registration");
  for(const id of ["CraftWoodenHook","CraftBoneHook"]){
    assert.ok(ids.has(id));
    assert.equal(recipes[id].state,"registered");
    assert.deepEqual(recipes[id].perks,["fish:craftsman"]);
  }
});

test("effective settings drive treatment and retain per-key uncertainty",()=>{
  const api=serverSettings(data("server-settings.raw"),data("medicine-settings.raw"));
  const rules=data("item-catalog.raw").pharmacology;
  const profile={version:1,revision:api.revision,id:"example",name:"Example",date:"2026-01-03",
    modules:["TerjeCore","TerjeMedicine"],verified:true,provenance:"Synthetic test",overrides:{},
    ...api.parse("Medicine.cfg","Medicine.OverdoseDecPerSec = 0.5; // test")};
  const {settings,evidence,verified}=treatmentSettings(api.select(profile));
  assert.equal(verified,false);
  assert.equal(evidence["Medicine.OverdoseDecPerSec"].verified,true);
  assert.equal(evidence["Medicine.PosionEnabled"].assumed,true);
  const options={duration:1,load:2,poison:1,sepsis:1};
  assert.equal(simulateTreatment(rules,{...options,settings}).final.load,1.5);
  assert.deepEqual(simulateTreatment(rules,{...options,settings:treatmentSettings(api.select()).settings}),
    simulateTreatment(rules,options));
  assert.equal(treatmentSettings(api.select({...profile,modules:["TerjeCore"]})).settings,null);
});

test("drink calculations use the five sourced catalogue values",()=>{
  const {revision,examples}=data("../research/config-examples");
  assert.equal(revision,data("../research/source-lock").commit);
  const {entries}=data("item-catalog.raw");
  const drinks=examples.filter(row=>row.chain.includes("CfgVehicles/TerjeEnergyDrink"));
  assert.equal(drinks.length,5);
  for(const row of drinks){
    const item=entries.find(entry=>entry.id===row.id);
    for(const key of ["medSleepingIncrementTimeSec","medSleepingIncrementValue"]){
      const property=row.properties[key];
      assert.match(property.source,/Drinks\/config\.cpp:\d+$/);
      assert.equal(item.raw_config[key],property.value);
    }
  }
});

test("supplementary consumer notes match registered symbols",()=>{
  const {commit,symbols}=data("../research/settings-annotations");
  assert.equal(commit,data("../research/source-lock").commit);
  const registered=new Set(["medicine","server"].flatMap(name=>
    data(name+"-settings.raw").entries.map(row=>row.symbol)));
  for(const symbol of Object.keys(symbols)) assert.ok(registered.has(symbol),symbol);
});
