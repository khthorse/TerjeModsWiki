import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {simulateTreatment,medicalActors,overdoseTick,radiationTick,bloodBalance,woundTick,sleepTick} from "../website/treatment.mjs";

const read=name=>JSON.parse(readFileSync(new URL("../data/"+name+".json",import.meta.url)));
const {entries,pharmacology:rules}=read("item-catalog.raw");
const run=options=>simulateTreatment(rules,options);
const dose=(id,at=0,amount=1)=>({item:entries.find(item=>item.id===id),at,amount});
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-9,a+" != "+b);

test("HUD truncates, saturates and hides residual load",()=>{
  for(const start of [0,.99,1,1.99,2,2.99,3,4,5,6]){
    const state=run({duration:0,poison:start,sepsis:start,load:start}).final;
    for(const key of ["poisonHud","sepsisHud","overdoseHud"]) assert.equal(state[key],Math.min(3,Math.floor(start)));
    for(const key of ["poison","sepsis","load"]) assert.equal(state[key],Math.min(start,5));
  }
  const {history,final}=run({poison:1,duration:170});
  near(history[2].poison,.997);
  near(history[4].poison,.991);
  assert.equal(final.poison,0);
});

test("natural decay unlocks weak treatment and timer cleanup uses old strength",()=>{
  const {history}=run({duration:3,poison:2,events:[dose("CharcoalTablets",0,1/300)]});
  near(history[2].poison,1.997);
  assert.equal(history[2].antipoison.seconds,0);
  near(history[4].poison,1.991);
  near(history[6].poison,1.988);
  assert.equal(history[4].antipoison.strength,0);
});

test("concurrent timers, weaker rejection, load still applied and decays",()=>{
  const {final,applications}=run({duration:1,poison:4,sepsis:2,load:1,events:[
    dose("TerjeAmpouleHeptral"),dose("TerjeAmpouleImipenem"),dose("CharcoalTablets",1,.5)]});
  near(final.poison,3.997);
  near(final.sepsis,1.991);
  assert.equal(final.antipoison.strength,3);
  assert.ok(final.antisepsis.seconds>0);
  near(applications[2].loadDelta,.005);
  near(final.load,applications[1].load-.0015+.005);
});

test("source removal, custom clocks and disabled mechanics",()=>{
  const events=[{at:0,exposure:{poison:.01}},{at:1,exposure:{poison:0}}];
  const {history,final}=run({duration:2,interval:.25,poison:1,events,settings:{poisonDecay:.005}});
  near(history[4].poison,1.005);
  near(final.poison,1);
  const off=run({duration:1,poison:2,sepsis:2,load:4,settings:{poisonEnabled:false,sepsisEnabled:false,overdose:{enabled:false}}});
  assert.deepEqual([off.final.poison,off.final.sepsis,off.final.load],[0,0,0]);
  assert.throws(()=>run({duration:1,events:[dose("CharcoalTablets",.1)]}));
  assert.throws(()=>run({duration:1,patient:{intoxicres:null}}));
  assert.equal(run({duration:10,sepsis:5}).final.sepsis,5);
});

test("overdose rolls and damage use strict post-decay thresholds",()=>{
  const s={...rules.overdose,decay_per_second:.5};
  assert.equal(overdoseTick(3,1,s,{shock:51,intoxicres:1}).shockZeroChance,0);
  assert.equal(overdoseTick(3,1,s,{shock:50}).shockZeroChance,0);
  assert.equal(overdoseTick(3,1,s,{shock:51}).shockZeroChance,.025);
  assert.equal(overdoseTick(3.5,1,s).healthLoss,0);
  assert.equal(overdoseTick(4,1,s).healthLoss,1.25);
  assert.equal(overdoseTick(4,1,s,{allowDamage:false}).healthLoss,0);
  assert.equal(overdoseTick(4,1,s).shockZeroChance,null);
});

test("observed patient tiers and operator purchases remain distinct",()=>{
  const data=read("skills.raw"),base={revision:data.commit,modules:["TerjeMedicine","TerjeSkills"]};
  const patient={...base,skills:{med:{level:null,activeTiers:{pharmac:3,anestlog:0}}}};
  const operator={...base,skills:{med:{level:30,purchases:{surgeon:1}}}};
  const actors=medicalActors(data,patient,operator);
  assert.equal(actors.medicine.level,null);
  assert.equal(actors.medicine.perks.pharmac.value,.25);
  assert.equal(actors.medicine.perks.anestlog.status,"inactive");
  assert.equal(actors.medicine.perks.expantib.status,"unknown");
  assert.equal(actors.surgery.perks.surgeon.status,"active");
  assert.equal(medicalActors(data,operator,patient).surgery.perks.surgeon.status,"unknown");
});

test("radiation buffer decays before thresholds, strength deficit can stall or worsen sickness",()=>{
  near(radiationTick({buffer:101,sickness:1,strength:1}).sickness,.997);
  near(radiationTick({buffer:501,sickness:1}).sickness,1.014);
  near(radiationTick({buffer:0,sickness:3,strength:2}).sickness,3);
  near(radiationTick({buffer:0,sickness:3,strength:1}).sickness,3.003);
  assert.equal(radiationTick({buffer:5000,sickness:5,exposure:10}).buffer,4999.9);
});

test("hemostasis caps at one and only reduces wound loss",()=>{
  assert.deepEqual(bloodBalance({natural:1,medicine:2,wounds:6,hemostasis:5,otherLoss:1}),{gain:3,loss:4,net:-1});
});

test("dressing changes precede healing and do not reset shared healing progress",()=>{
  const first=woundTick({kind:"bandage",clean:1,dirty:0,age:299,progress:10});
  assert.equal(first.clean,1);
  const next=woundTick(first);
  assert.equal(next.dirty,1);
  assert.equal(next.progress,11.25);
  for(const [kind,threshold] of [["suture",1800],["coveredSuture",900]]){
    const state=woundTick({kind,clean:2,dirty:0,progress:threshold-1});
    assert.equal(state.clean,2);
    assert.equal(woundTick(woundTick(state)).clean,0);
  }
});

test("sleep boost expires before gain and Fast Sleep applies only to rest",()=>{
  const state=sleepTick({reserve:50,boost:{rate:4,seconds:2},rest:"ordinary",fastSleep:.5});
  assert.equal(state.reserve,53);
  assert.equal(state.blocked,true);
  assert.equal(sleepTick({...state,rest:"ordinary",fastSleep:.5}).reserve,67);
  assert.equal(sleepTick({reserve:50,rest:"unconscious"}).reserve,51.5);
  assert.equal(sleepTick({reserve:13990,rest:"comfortable"}).reserve,14000);
});
