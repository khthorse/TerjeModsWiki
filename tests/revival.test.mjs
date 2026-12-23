import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {knockoutAction} from "../website/treatment.mjs";

const conditions=JSON.parse(readFileSync(new URL("../data/medical-conditions.json",import.meta.url)));
const coma=conditions.entries.find(entry=>entry.id==="coma");
const settings=Object.fromEntries(coma.settings_defaults.map(({id,value})=>[id,value]));
const run=(action,health,blood,epinephrineDepletionActive,overrides={})=>
  knockoutAction({action,health,blood,epinephrineDepletionActive},coma.thresholds,{...settings,...overrides});

test("CPR checks both critical thresholds after independent increments",()=>{
  assert.deepEqual(run("CPR",14,2989),{health:15,blood:2999,critical:true,shockRequest:0});
  assert.deepEqual(run("CPR",14,2990),{health:15,blood:3000,critical:false,shockRequest:0});
  assert.equal(run("CPR",13,3500).critical,true);
  assert.equal(run("CPR",30,3499).blood,3509);
  assert.deepEqual(run("CPR",30,3500),{health:30,blood:3500,critical:false,shockRequest:0});
});

test("knockout adrenaline activation and defibrillation raise only deficient stats",()=>{
  for(const action of ["Adrnl","Defib"]){
    assert.deepEqual(run(action,14,2989,false),{health:30,blood:3500,critical:false,shockRequest:100});
    assert.equal(run(action,40,2989,false).health,40);
    assert.equal(run(action,14,4000,false).blood,4000);
  }
});

test("blocked knockout branches make no Terje revival prediction",()=>{
  for(const action of ["CPR","Adrnl","Defib"])
    assert.equal(run(action,14,2989,false,{["Medicine.KnockoutReviveBy"+action]:false}),null);
  assert.equal(run("Adrnl",14,2989,false,{"Medicine.AdrenalinEnabled":false}),null);
  assert.equal(run("Adrnl",14,2989,true),null);
  assert.throws(()=>run("Adrnl",14,2989));
});
