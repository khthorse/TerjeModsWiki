import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync,existsSync} from "node:fs";
import {skillLevel,skillPlan,perkState} from "../website/skills.mjs";

const read=path=>JSON.parse(readFileSync(path+".json","utf8"));
const data=read("data/skills.raw"), training=read("data/skill-training");
const spawn=read("research/spawn"), guides=read("data/beginner-guides");
const skill=id=>data.skills.find(s=>s.id===id);
const perk=(id,key)=>skill(id).perks.find(p=>p.id===key);
const examples=guides.entries.find(g=>g.id===spawn.examples).examples;

test("spawn evidence joins pinned events and registered recipe gates",()=>{
 const crafting=read("data/crafting");
 assert.equal(spawn.vanilla,crafting.revisions.dayz);
 assert.equal(guides.source.dayz,spawn.vanilla);
 for(const source of [spawn,data,training,guides.source,read("data/character-lifecycle")])
  assert.equal(source.commit,read("research/source-lock").commit);
 const events=new Map(training.events.map(e=>[e.skill+"."+e.id,e]));
 for(const [key,action] of Object.entries(spawn.actions)){
  assert.ok(events.get(key)?.awardLines.length,key);
  assert.ok(existsSync("research/"+action.evidence));
  for(const [recipe,gate] of Object.entries(action.examples||{})){
   assert.equal(crafting.recipes[recipe].state,"registered");
   assert.ok(training.recipes[gate].includes(recipe));
   assert.equal(perk(...gate.split(".")).requiredSkillLevels[0],1);
  }
 }
 const fire=spawn.actions["surv.ignite"],fish=spawn.actions["fish.catch"];
 assert.equal(fire.sources.Roadflare.attempts,null);
 assert.equal(events.get(fire.failure).baseXP,10);
 assert.equal(events.get("surv.ignite").baseXP*2,data.levels[0]);
 assert.equal(events.get("fish.catch").baseXP*fish.rodFactors.improvised,25);
 assert.equal(fish.finalChance,null);
 assert.equal(fire.finalChance,null);
 assert.equal(spawn.actions["stlth.sneak"].capsMetres.walk*6,spawn.actions["stlth.sneak"].strictlyOverMetres);
});

test("starting levels and local purchases respect independent budgets and scenarios",()=>{
 const candidates=Object.values(spawn.priorities).flat();
 for(const key of candidates)assert.ok(perk(...key.split(".")).enabled,key);
 assert.deepEqual(examples.map(e=>e.budget),[0,3,3,5,5,10]);
 const gaps=examples.map(e=>{
  assert.equal(Object.values(e.levels).reduce((a,b)=>a+b,0),e.budget);
  assert.ok(spawn.fishingAccess.includes(e.fishing));
  if(!e.fishing||e.fishing==="unavailable")assert.ok(!e.levels.fish);
  if(e.season==="winter")assert.ok(e.purchases.surv.includes("coldres"));
  for(const [id,choices] of Object.entries(e.purchases)){
   const plan=skillPlan(data,skill(id),e.levels[id],Object.fromEntries(choices.map(p=>[p,1])));
   assert.equal(plan.spent,choices.length);
   assert.ok(plan.remaining>=0);
   for(const p of choices){
    assert.ok(candidates.includes(id+"."+p));
    assert.equal(plan.states[p].active,1);
   }
  }
  const [id,p,tier]=e.target.split(".");
  const goal=perk(id,p),level=goal.requiredSkillLevels[tier-1];
  assert.equal(e.purchases[id]?.includes(p)?1:0,tier-1);
  return data.levels[level-1]-(data.levels[e.levels[id]-1]??0);
 });
 assert.deepEqual(gaps,[100,300,400,2250,400,1450]);
});

test("death can suspend a paid tier without refunding it",()=>{
 const instinct=perk("surv","survinst");
 for(const [xp,active] of [[2750,1],[2650,0],[2750,1]]){
  const state=perkState(instinct,skillLevel(data,xp),1);
  assert.equal(state.active,active);
  assert.equal(state.spent,2);
 }
});
