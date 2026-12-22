import {test} from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import {extract,lookup,compare,serialize,withProfile} from '../tools/crafting.mjs'

const read=p=>JSON.parse(fs.readFileSync(new URL('../'+p,import.meta.url),'utf8'))
const db=read('data/crafting.json'), review=read('research/crafting-reviewed.json')
const catalog=read('data/item-catalog.raw.json').entries
const find=filter=>lookup(db,review,catalog,filter)
const recipes=db.recipes

test('registration and modded classes are independent',()=>{
  assert.equal(recipes.CraftArrow.state,'no-registration')
  assert.equal(recipes.TerjeSyringeFill.state,'registered')
  assert.equal(recipes.TerjeCustomRecipe.state,'xml')
  assert.equal(recipes.CraftHandDrillKitBirch.behavior,'vanilla')
  assert.equal(recipes.ActionCraftBoneKnife.state,'action')
  assert.equal(recipes.CraftBoneKnife.behavior,'modified')
})
test('two wooden hooks, one bone hook, shared helper',()=>{
  assert.deepEqual(recipes.CraftWoodenHook.outputs,['WoodenHook','WoodenHook'])
  assert.deepEqual(recipes.CraftBoneHook.outputs,['BoneHook'])
  for (const id of ['CraftWoodenHook','CraftBoneHook']) {
    assert.equal(recipes[id].fields.IngredientAddHealth[1],-3)
    assert.ok(find({skill:'fish',perk:'fish:craftsman',name:'hook',state:'registered'}).includes(id))
  }
})
test('lookup respects alternatives, inheritance, consumption and config selectors',()=>{
  assert.ok(find({role:'tool',item:'SmallStone'}).includes('CraftBoneKnife'))
  assert.ok(find({role:'consume',item:'TerjeAmpouleAlcohol'}).includes('TerjeSyringeFill'))
  assert.ok(find({role:'input',item:'TerjeInjectorZivirol'}).includes('TerjeCraftSyringeFromInjector'))
  assert.ok(!find({role:'input',item:'TerjeSurgicalKit'}).includes('TerjeCraftSyringeFromInjector'))
  assert.ok(find({role:'output',item:'TerjeImprovisedSyringeFull'}).includes('TerjeSyringeFill'))
  assert.ok(find({role:'mutate',item:'Pot'}).includes('TerjeCraftSoapWater'))
  assert.ok(db.missing.includes('TerjeSoap'))
  assert.ok(recipes.PrepareCarp.parents.includes('PrepareFish'))
  assert.ok(!recipes.PrepareCarp.perks.includes('hunt:mknife'))
})
test('review links, source lock and declared inputs',()=>{
  assert.equal(db.revisions.terje,read('research/source-lock.json').commit)
  const formulas=read('data/skill-formulas.json').formulas
  for (const [id,r] of Object.entries(review)) {
    assert.ok(recipes[id],id)
    for (const key of r.formulas||[]) assert.ok(formulas[key],key)
  }
  for (const [id,r] of Object.entries(recipes)) {
    if (r.state==='registered') assert.ok(r.inputs.every(a=>a.length),id)
    assert.ok(r.sources.length,id)
  }
})
const fixture={
  'mod/A/Recipes/Parent.c':'class Parent : RecipeBase { void Init(){ InsertIngredient(0,"A"); InsertIngredientEx(1,"B","sound"); m_Name="Name"; AddResult("C"); } }',
  'mod/A/Recipes/Child.c':'class Child extends Parent {} // RegisterRecipe(new Ghost);',
  'mod/A/Manager.c':'/* RegisterRecipe(new Fake); */ RegisterRecipe(new Child); UnregisterRecipe("Old");'
}
const sample=files=>extract(files,[],{terje:'test'})
test('deterministic inheritance, registration, removal and diff',()=>{
  const a=sample(fixture)
  assert.equal(serialize(a),serialize(sample(Object.fromEntries(Object.entries(fixture).reverse()))))
  assert.deepEqual(a.recipes.Child.inputs,[['A'],['B']])
  assert.equal(a.recipes.Old.state,'removed')
  assert.ok(!a.recipes.Ghost && !a.recipes.Fake)
  const b=sample({...fixture,'mod/A/Manager.c':'RegisterRecipe(new Other);'})
  assert.deepEqual(compare(a,b),{added:['Other'],removed:['Old'],changed:['Child']})
})
test('unknown bases, unsupported values and definition conflicts surface',()=>{
  const a=sample({...fixture,'mod/B.c':'class NewOne : Unknown { void Init(){ m_Name=Dynamic(); } } RegisterRecipe(new NewOne);'})
  assert.ok(a.issues.some(x=>x.includes('unresolved base')))
  assert.ok(a.issues.some(x=>x.includes('unsupported')))
  assert.throws(()=>sample({...fixture,'mod/Z.c':'class Child : RecipeBase {}'}),/Duplicate/)
  assert.throws(()=>sample({'mod/A.c':'class A : B {} class B : A {} RegisterRecipe(new A);'}),/cycle/)
})

test('server overlays are opt-in, private and searchable',()=>{
  const rows={example:{name:'Hammer example',enabled:true,instant:false,animationLength:1,
    slots:[{items:['Stone'],fields:{singleUse:true}},{items:['WoodenStick']}],results:[{item:'Hammer'}],
    conditions:'<SkillPerk skillId="surv" perkId="bushcraft" requiredLevel="1" />'}}
  assert.ok(!withProfile(db,rows).recipes.example)
  const local=withProfile(db,rows,true)
  assert.deepEqual(lookup(local,review,catalog,{state:'server-enabled',perk:'surv:bushcraft',item:'Hammer',role:'output'}),['example'])
  assert.ok(!db.recipes.example)
})
