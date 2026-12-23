import {test} from "node:test"
import assert from "node:assert/strict"
import fs from "node:fs"
import {catalogue} from "../website/crafting-pages.mjs"
import {capacity,dig,prep,progression} from "../website/fishing-reference.mjs"

const read=name=>JSON.parse(fs.readFileSync(name+".json"))
const db=read("data/crafting"), skills=read("data/skills.raw"), tools=read("data/survival-tools")
const rows=catalogue(db,read("research/crafting-reviewed"),read("data/item-catalog.raw").entries,skills)
const fish=skills.skills.find(s=>s.id==="fish")
test("guide routes, registration and reverse search",()=>{
  assert.equal(rows.length,149)
  assert.ok(!rows.some(r=>r.id==="CraftArrow"))
  for(const entry of read("data/beginner-guides").entries)
    for(const section of entry.sections)
      for(const id of section.recipes||[])assert.ok(rows.some(r=>r.id===id),id)
  const hook=rows.find(x=>x.id==="CraftWoodenHook")
  for(const term of ["woodenhook","woodenstick","huntingknife","craftsman","fishing"])assert.ok(hook.search.includes(term))
  assert.equal(hook.note.gate,"fish:craftsman")
  assert.deepEqual(hook.outputs,["WoodenHook","WoodenHook"])
  assert.equal(hook.r.fields.IngredientAddHealth[1],-3)
  assert.equal(rows.find(x=>x.id==="CraftBoneKnife").note.gate,"surv:bushcraft")
})
test("two rope uses require two ropes, only courier disassembly recovers rope",()=>{
  const r=db.recipes
  assert.deepEqual(r.CraftRagRope.fields.IngredientAddQuantity,[-6,-6])
  assert.equal(r.CraftGutsRope.fields.MinQuantityIngredient[0],250)
  assert.equal(r.CraftImprovisedBag.fields.IngredientAddQuantity[0],-3)
  const debit=[r.CraftCourierBag,r.CraftFishingRod].filter(x=>x.fields.IngredientDestroy[x.inputs.findIndex(a=>a.includes("Rope"))])
  assert.equal(debit.length,2)
  assert.ok(r.DeCraftCourierBag.outputs.includes("Rope"))
  assert.ok(!r.DeCraftImprovisedBag.outputs.includes("Rope"))
})
test("separate base wear, registered surcharge, XP truncation and possible last use",()=>{
  assert.deepEqual(tools.revisions,db.revisions)
  const {items:t}=tools
  assert.deepEqual(prep(db.recipes.PrepareCarp,t.Carp,t.StoneKnife),{hp:34,xp:12})
  assert.deepEqual(prep(db.recipes.PrepareCarp,t.Carp,t.HuntingKnife,-.1),{hp:31,xp:50})
  assert.equal(prep(db.recipes.PrepareMackerel,t.Mackerel,t.FangeKnife,-1).hp,4)
  assert.deepEqual(prep(db.recipes.PrepareCatfish,t.Catfish,t.CombatKnife),{hp:54,xp:null})
  assert.deepEqual(capacity(t.BoneKnife.hitpoints*.35,34),[0,1])
  assert.deepEqual(capacity(0,34),[0,0])
  assert.deepEqual(capacity(68,34),[2,2])
  const hp=t.HuntingKnife.hitpoints-3-tools.plants.TreeSoft_t_quercusRobur_2fb.toolDamage-3*dig("HuntingKnife",true).hp-12
  assert.equal(hp,99)
  assert.deepEqual(capacity(hp,31),[3,4])
  assert.equal(t.KitchenKnife.knifeTag,true)
  assert.equal(t.Shovel.knifeTag,false)
  assert.deepEqual(dig("Shovel",false,.25),{worms:4,seconds:10,hp:4})
  assert.deepEqual(dig("KitchenKnife",true,.25,0,.5),{worms:1,seconds:18,hp:6})
})
test("spend only newly credited points, no locked crafting bootstrap",()=>{
  assert.deepEqual(progression(fish,"unavailable"),[])
  const start=progression(fish,"improvise")
  assert.equal(start[0].label,"Craftsman 1")
  assert.equal(start[4].label,"Craftsman 2")
  assert.equal(progression(fish,"equipped")[4].label,"Sushi Master 2")
  assert.equal(progression(fish,"processing")[4].balance,1)
  assert.throws(()=>progression({...fish,perkPointsPerLevel:0},"improvise"))
})
test("all referenced assets accounted once, batches bounded",()=>{
  const a=read("data/crafting-assets")
  const ids=[...a.approved,...a.unresolved,...a.batches.flat(2)]
  assert.equal(ids.length,new Set(ids).size)
  assert.ok(a.batches.every(b=>b.length<=12))
  for(const r of rows)for(const id of [...r.inputs,...r.outputs,...r.r.tools])assert.ok(ids.includes(id),id)
})

test("crafting appearances link public classes to the shared catalogue",()=>{
  const {batches,variants}=read("data/crafting-assets")
  const stock=new Map(read("data/item-catalog.raw").entries.map(i=>[i.id,i]))
  for(const selector of batches.flat(2)){
    if(selector==="ItemBook")continue
    for(const id of variants[selector]||[selector]){
      const item=stock.get(id)
      assert.equal(item?.scope,2,id)
      assert.ok(item.recipe_selectors.includes(selector),selector)
    }
  }
  assert.ok(!stock.has("Raincoat_ColorBase"))
  for(const [id,tag] of Object.entries({HuntingKnife:"Cutting tools",LongWoodenStick:"Materials",
    Rope:"First hour",CourierBag:"Storage",WoodenHook:"Fishing",Carp:"Cooking"})){
    assert.ok(stock.get(id).asset_categories.includes(tag),id)
  }
})
