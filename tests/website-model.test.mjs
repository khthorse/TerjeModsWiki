import {test} from "node:test";
import assert from "node:assert/strict";
import {surgery,itemEffects,searchRecords} from "../website/model.mjs";
test("surgery closes remaining probability gap",()=>{const t={procedures:{bullet:{base_success:.1,base_seconds:120}}};assert.equal(surgery(t,"bullet",6,6,2).p,1);assert.equal(surgery(t,"bullet",6,6,2).seconds,30);assert.ok(Math.abs(surgery(t,"bullet",0,0,2).atLeastOne-.19)<1e-10);assert.equal(surgery(t,"bullet",0,0,0).expected,0);assert.throws(()=>surgery(t,"bullet",7,0,1));});
test("effect extraction ignores caps and retains distinct channels",()=>{assert.deepEqual(itemEffects({medAntibioticMaxTimeSec:1800,medAntibioticLevel:3,medAntibioticTimeSec:60,medAntisepsisTimeSec:30}).map(x=>x.name),["Antibiotic","Antisepsis"]);});
test("search accepts multiple words and case",()=>assert.equal(searchRecords([{searchText:"Amoxiclav injector antibiotic"},{searchText:"Amoxiclav tablet"}],"AMOX injector").length,1));
