import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {surgeryPerk} from "../website/surgery-skills.mjs";
import {rankValues,speedValues} from "../website/model.mjs";

const read = name=>JSON.parse(readFileSync(new URL("../data/"+name+".json",import.meta.url)));
const data = read("skills.raw");
const interactions = read("medical-skill-interactions");
const resolve = (key,level,purchased)=>surgeryPerk(data,interactions,key,level,purchased);

test("all surgery bonuses match the registered tier values and level gates",()=>{
  for (const id of ["surgbw","surgsw","surgint","surgeon"]) {
    const key = "med:"+id;
    const {perk,role} = resolve(key,0,0);
    assert.equal(role,"operator");
    const values = id==="surgeon" ? speedValues.slice(1).map(v=>-v) : rankValues.slice(1);
    assert.equal(values.length,perk.stagesCount);
    assert.deepEqual(values,perk.values);
    for (const [i,level] of perk.requiredSkillLevels.entries()) {
      assert.equal(resolve(key,level-1,i+1).active,i);
      assert.equal(resolve(key,level,i+1).value,values[i]);
    }
    assert.throws(()=>resolve(key,50,perk.stagesCount+1));
  }
});

test("Medicine level never supplies an unknown, missing or disabled purchase",()=>{
  const key = "med:surgbw";
  assert.equal(resolve(key,50,undefined).status,"unknown");
  assert.equal(resolve(key,50,0).active,0);
  assert.equal(resolve(key,NaN,4).status,"unknown");
  assert.equal(resolve(key,51,4).status,"unknown");
  assert.equal(resolve(key,10,4).active,3);
  const changed = structuredClone(data);
  changed.skills.find(s=>s.id==="med").perks.find(p=>p.id==="surgbw").enabled=0;
  assert.equal(surgeryPerk(changed,interactions,key,50,4).status,"unavailable");
});

test("contamination references keep their own actors and unrelated perks are excluded",()=>{
  assert.equal(resolve("med:cleanstr").role,"operator");
  assert.equal(resolve("immunity:sepsisres").role,"patient");
  assert.throws(()=>resolve("med:pharmac",50,1),/Unverified/);
});
