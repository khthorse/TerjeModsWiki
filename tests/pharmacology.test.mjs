import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {itemEffects,previewTimer,sharedEffectItems} from "../website/model.mjs";
const {entries,pharmacology:rules}=JSON.parse(readFileSync(new URL("../data/item-catalog.raw.json",import.meta.url)));
const get=id=>entries.find(i=>i.id===id);
const state={amount:1,seconds:100,strength:2,pharmac:0,perks:[],modules:["TerjeMedicine"]};
const run=(item,id,opts)=>previewTimer(rules,get(item),id,{...state,...opts});

test("catalogue references and display channels agree",()=>{
  assert.equal(new Set(entries.map(i=>i.id)).size,entries.length);
  for(const i of entries){
    assert.equal(i.inheritance[0],i.parent,i.id);
    const {channels,route}=i.pharmacology;
    if(route)assert.ok(rules.routes[route]);
    assert.deepEqual(channels,itemEffects(i.raw_config).map(e=>e.id),i.id);
    for(const id of channels)assert.ok(i.raw_config[rules.channels[id].time]>0);
  }
});
test("weaker dose, equal dose with perk, partial amount and cap",()=>{
  const dose=opts=>run("TerjePillsParacetamol","antibiotic",opts);
  assert.deepEqual(dose(),{seconds:100,strength:2});
  assert.equal(dose({amount:0.5,perks:["expantib"],pharmac:0.25}).seconds,175);
  assert.equal(dose({strength:1,seconds:1799}).seconds,1800);
  assert.equal(dose({amount:undefined}),null);
  assert.equal(dose({strength:undefined}),null);
});
test("vaccination replaces, module and fixed amount checks fail closed",()=>{
  const v=get("TerjeAmpouleVaxicam");
  assert.equal(run(v.id,"influenza_vaccine").seconds,v.raw_config.medInfluenzaVacineTimeSec);
  assert.equal(run(v.id,"influenza_vaccine",{amount:2}),null);
  assert.equal(run("TerjeAntiradInjector","anti_radiation"),null);
  assert.equal(run("TerjeAntiradInjector","anti_radiation",{modules:["TerjeRadiation"]}).seconds,700);
});
test("stored hemostasis differs from raw and alternatives share a channel",()=>{
  const i=get("TerjeBandageHemostatic");
  assert.equal(i.raw_config.medBloodHemostaticValue,5);
  assert.equal(itemEffects(i.raw_config)[0].level,1);
  assert.equal(run(i.id,"hemostasis",{strength:1}).strength,1);
  assert.ok(sharedEffectItems(i,entries).some(x=>x.id==="TerjePillsVikasol"));
  assert.equal(run("TerjePillsMagnesiumSulfate","blood_regeneration"),null);
  assert.equal(run("TerjeDrinkGang","sleep_accumulation"),null);
});
