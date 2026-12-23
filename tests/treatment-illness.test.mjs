import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {infectionTick} from "../website/model.mjs";
import {previewTimer,simulateTreatment} from "../website/treatment.mjs";

const read=name=>JSON.parse(readFileSync(new URL("../data/"+name+".json",import.meta.url)));
const {entries,pharmacology:rules}=read("item-catalog.raw");
const conditions=read("medical-conditions").entries;
const model=id=>conditions.find(c=>c.id===id).recovery_calculator;
const dose=id=>({at:0,item:entries.find(i=>i.id===id),amount:1});
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-9,a+" != "+b);
const initial={amount:1,seconds:0,strength:0,pharmac:0,perks:[],modules:["TerjeMedicine"]};

test("warm influenza and rabies grow before antibiotic eligibility is checked",()=>{
  const flu=model("influenza"),rabies=model("rabies");
  near(infectionTick(flu,1.24),1.239);
  near(infectionTick(flu,1.25),1.251);
  near(infectionTick(flu,1.9995,{strength:1}),2.0005);
  near(infectionTick(rabies,.1),.1);
  near(infectionTick(rabies,.11),.1101);
  near(infectionTick(rabies,1.99995,{strength:1}),2.00005);
  near(infectionTick(rabies,1,{immunity:1}),1.00002);
  assert.throws(()=>infectionTick(flu,1,{immunity:null}));
});

test("a rejected weaker antibiotic still adds load",()=>{
  const para=dose("TerjePillsParacetamol"),events=[para,dose("TerjePillsIbuprofen"),para];
  const timer=events.reduce((state,{item})=>previewTimer(rules,item,"antibiotic",{...initial,...state}),initial);
  assert.deepEqual([timer.strength,timer.seconds],[2,420]);
  near(infectionTick(model("influenza"),2,timer),1.996);
  near(simulateTreatment(rules,{duration:1,events}).final.load,1.2485);
  assert.deepEqual(previewTimer(rules,para.item,"antibiotic",{...initial,perks:["expantib"],pharmac:.25}),
    {strength:2,seconds:150});
});

test("zombie virus grows at a minimum of 35% while infected, even during antidote",()=>{
  const virus=model("z_virus"),event=dose("TerjeInjectorZivirol");
  const timer=previewTimer(rules,event.item,"zombie_antidote",initial);
  assert.equal(timer.seconds,1200);
  const second=(start,options)=>infectionTick(virus,infectionTick(virus,start,options),options);
  near(second(0,{}),0);
  near(second(2,{immunity:1}),2.00035);
  near(second(2,{antidote:true}),1.991);
  near(second(2,{antidote:true,immunity:1}),1.99035);
  near(second(10,{}),10);
  const {applications:[a],final}=simulateTreatment(rules,{duration:1,events:[event],patient:{shock:100}});
  assert.deepEqual([a.health,a.blood,a.shock],[-20,-10,-100]);
  assert.deepEqual(a.omitted,["zombie_antidote"]);
  near(final.load,2.4985);
  // Shock is an effective input. Requested direct damage does not feed back.
  assert.equal(final.shockZeroChance,.0125);
  assert.equal(simulateTreatment(rules,{duration:1,events:[event],patient:{shock:0}}).final.shockZeroChance,0);
  assert.throws(()=>simulateTreatment(rules,{duration:1,events:[{...event,amount:2}]}));
});

test("hidden untreated poison clears twice as fast after the badge disappears",()=>{
  const run=poison=>simulateTreatment(rules,{duration:168,poison}).history;
  near(run(.999)[2].poison,.993);
  assert.equal(run(1).find(state=>state.poison===0).at,168);
  near(run(2)[4].poison,1.994);
});

test("antisepsis covers its last half second only, ongoing exposure can outweigh it",()=>{
  // Hold the value steady until the final half second of the 900 s timer.
  for(const [sepsis,expected] of [[0,.996],[.01,1.006]]){
    const events=[dose("TerjeAmpouleImipenem"),{at:0,exposure:{sepsis:.009}},{at:899.5,exposure:{sepsis}}];
    const {history,final}=simulateTreatment(rules,{duration:900.5,sepsis:1,events});
    near(history.at(-3).sepsis,1);
    assert.equal(history.at(-3).antisepsis.seconds,.5);
    assert.equal(history.at(-2).antisepsis.seconds,0);
    near(history.at(-2).sepsis,.9955+sepsis*.5);
    near(final.sepsis,expected);
  }
  near(simulateTreatment(rules,{duration:1,sepsis:1,patient:{immunity:1}}).final.sepsis,1.0002);
});
