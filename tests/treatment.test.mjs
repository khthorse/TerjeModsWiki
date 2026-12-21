import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {treatmentEngine,woundTick,bloodBalance,revival} from "../website/treatment.mjs";
import {overdoseClearance} from "../website/model.mjs";
const read=n=>JSON.parse(readFileSync(new URL("../data/"+n+".json",import.meta.url)));
const settings=read("medicine-settings.raw"),catalog=read("item-catalog.raw");
const conditions=read("medical-conditions"),injuries=read("medical-injuries");
const cfg=Object.fromEntries(settings.entries.map(e=>[e.id,e.default]));
const simulate=treatmentEngine({settings,catalog,conditions,injuries});
const run=(id,start,opts={})=>simulate({id,start,seconds:1,...opts});
const dose=(itemId,at=0,amount=1)=>({itemId,at,amount});
const para=dose("TerjePillsParacetamol");
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-8,a+" != "+b);

test("disease badges truncate and saturate, reserve levels use lower-inclusive limits",()=>{
 for(const id of ["influenza","food_poisoning","biohazard","sepsis","rabies","z_virus","radiation","overdose","pain"]){
  for(const v of [0,1.5,2.5,3.5,5])assert.equal(run(id,v).hud,Math.min(3,Math.trunc(v)),id);
  assert.throws(()=>run(id,id==="z_virus"?11:6));
 }
 for(const id of ["mind","sleep"]){
  for(const l of conditions.entries.find(c=>c.id===id).notifier_levels){
   const overrides={"Medicine.SleepingDecPerSecCommon":0,"Medicine.MindRestoreCommonPerSec":0};
   assert.equal(run(id,l.min,{overrides}).hud,l.level);
   if(l.min)assert.equal(run(id,l.min-.01,{overrides}).hud,l.level+1);
  }
 }
 for(let i=1;i<=16;i++)assert.equal(run("hematoma",i).hud,i);
 assert.equal(run("concussion",1.005,{seconds:3}).hud,0);
 assert.equal(run("concussion",1.007,{seconds:3}).hud,1);
});
test("natural recovery and hidden poison double decrement",()=>{
 near(run("food_poisoning",1).value,.997);
 near(run("food_poisoning",.999).value,.993);
 assert.equal(run("food_poisoning",1,{seconds:200}).fullAt,168);
 assert.equal(run("influenza",1.25).value,1.251);
 near(run("influenza",1.24).value,1.239);
 assert.equal(run("rabies",.1).value,.1);
 assert.equal(run("sepsis",5).value,5);
 near(run("z_virus",2,{patient:{immunity:1}}).value,2.00035);
});
test("higher antibiotic retains time, weaker application still adds overdose",()=>{
 const r=run("influenza",2,{doses:[para,dose("TerjePillsIbuprofen"),para]});
 assert.deepEqual(r.active,{strength:2,seconds:419});
 near(r.value,1.996);near(r.natural.value,2.001);near(r.overdose.value,1.2485);
 const boosted=run("influenza",2,{doses:[para],patient:{"med:expantib":1,"med:pharmac":.25}});
 assert.deepEqual(boosted.active,{strength:2,seconds:149});
});
test("timer clears on next level tick, sleep boost expires before gain",()=>{
 const doses=[dose(para.itemId,0,1/120)];
 near(run("influenza",1.5,{doses,seconds:3}).value,1.493);
 const drink=[dose("TerjeDrinkMadBull",0,2)];
 near(run("sleep",500,{doses:drink,seconds:2}).value,506);
 near(run("sleep",500,{rest:"normal",patient:{"immunity:fsleep":.5},doses:drink,seconds:2}).value,521);
 near(run("mind",20,{patient:{"immunity:irnmind":.5},exposure:.01}).value,20.0025);
});
test("overdose strict post-decay checks, clearance and simultaneous penalties",()=>{
 const z=run("z_virus",2,{doses:[dose("TerjeInjectorZivirol")],shock:100});
 assert.deepEqual([z.direct.Health,z.direct.Blood,z.direct.Shock],[-20,-10,-100]);
 near(z.value,1.991);near(z.overdose.value,2.4985);assert.equal(z.overdose.possibleRolls,0);
 const r=run("overdose",4.9,{doses:[para],shock:51});
 assert.equal(r.overdose.peak,5);assert.equal(r.overdose.possibleRolls,2);
 near(r.overdose.damage,1.25*(1.99925+1.9985));
 assert.equal(run("overdose",3.00075,{shock:50}).overdose.damage,0);
 assert.equal(run("overdose",2.00075).overdose.possibleRolls,0);
 near(run("overdose",1,{patient:{"immunity:intoxicres":.5}}).value,.99775);
 for(const start of [0,.001,1,2,3,5]){
  const r=run("overdose",start,{seconds:3400});
  assert.deepEqual([r.firstHidden,r.fullAt],Object.values(overdoseClearance(start)));
 }
 assert.equal(overdoseClearance(2,0).clearedAt,null);
});
test("radiation uses reduced buffer before strict comparison, then applies disease clearance",()=>{
 near(run("radiation",0,{buffer:100.1}).value,0);
 near(run("radiation",0,{buffer:500.2}).value,.014);
 near(run("radiation",0,{buffer:1500.2}).value,.049);
 const r=run("radiation",5,{buffer:5000,doses:[dose("TerjeAntiradInjector")]});
 assert.equal(r.buffer,4997);assert.equal(r.value,5);
 near(run("radiation",2,{patient:{"immunity:resdiseasesmod":.2,"immunity:radregen":.5}}).value,1.9982);
 assert.equal(run("radiation",0,{exposure:10}).fullAt,null);
});
test("unknown, inactive, disabled and overridden are distinct",()=>{
 assert.equal(run("sepsis",1,{patient:{immunity:null}}).status,"unknown");
 assert.equal(run("sepsis",1,{patient:{immunity:0}}).status,"incomplete");
 assert.equal(run("radiation",1,{modules:["TerjeMedicine"]}).status,"disabled");
 assert.equal(run("food_poisoning",1,{overrides:{"Medicine.PosionEnabled":false}}).status,"disabled");
 assert.equal(run("overdose",1,{overrides:{"Medicine.OverdoseDecPerSec":1}}).fullAt,1);
 assert.throws(()=>run("pain",1,{doses:[dose("TerjeInjectorZivirol",0,2)]}));
});
test("wounds convert before dirty loss, progress is shared, blood keeps draining",()=>{
 const state={family:"Bandaged",clean:1,dirty:0,age:300,progress:300};
 const r=woundTick(state,cfg,{hemostatic:1});
 near(r.bloodLoss,.225);assert.equal(r.progress,300.25);
 near(bloodBalance({vanilla:.3,woundLoss:r.bloodLoss,otherLoss:.1,medicine:.2},cfg),-.095);
 for(const family of ["Bandaged","Suture","SutureBandaged"]){
  const a=woundTick({family,clean:2,dirty:0,progress:cfg["Medicine."+family+"WoundsHealTime"]-1},cfg);
  assert.equal(a.clean,2);
  assert.equal(woundTick(woundTick(a,cfg),cfg).clean,0);
 }
});
test("pain relief leaves underlying injury and revival checks both stats",()=>{
 const r=run("pain",0,{injury:2,doses:[para],patient:{"med:anestlog":1}});
 assert.ok(r.suppressed&&r.value>2&&r.hud===2);
 const state={health:14,blood:2989,knockout:true,action:"CPR"};
 assert.equal(revival(state,cfg).critical,true);
 assert.equal(revival({...state,blood:2990},cfg).critical,false);
 for(const action of ["Adrnl","Defib"])assert.deepEqual(revival({...state,action},cfg),
  {health:30,blood:3500,shockRequest:100,critical:false,forceZeroShock:false});
});

test("weak antipoison starts helping after natural tier change",()=>{
 const doses=[dose("TerjePillsCharcoalTablets")];
 const r=run("food_poisoning",2,{doses,seconds:2});
 near(r.value,1.991);near(r.natural.value,1.994);
});
test("expired duration-only medicine stops, exposure can outpace recovery",()=>{
 const initialEffect={strength:1,seconds:.5};
 near(run("sepsis",1,{initialEffect}).value,.996);
 near(run("sepsis",1,{initialEffect,exposure:.01}).value,1.006);
 assert.equal(run("overdose",5,{modules:[]}).status,"disabled");
 near(run("hematoma",2,{patient:{"immunity:hematomrec":.5}}).value,1.9955);
});
test("antirad can stall or worsen a hidden disease tier",()=>{
 const initialEffect={strength:1,seconds:5};
 near(run("radiation",2,{initialEffect}).value,2);
 near(run("radiation",3,{initialEffect}).value,3.003);
 near(run("radiation",1,{initialEffect}).value,.997);
});
