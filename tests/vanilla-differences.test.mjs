import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {scan,inventory,checkout} from '../tools/vanilla-overrides.mjs'

const read = path => JSON.parse(readFileSync(new URL('../'+path,import.meta.url),'utf8'))
const data = name => read('data/'+name+'.json')
const db = data('vanilla-differences')
const leads = read('research/vanilla-candidates.json')
const guide = data('beginner-guides').entries.find(x=>x.id==='coming-from-vanilla-dayz')
const ids = new Set(db.entries.map(x=>x.id))

test('scanner handles nested bodies, comments, strings and conditional delegation',()=>{
  const rows = scan('fixture.c', `// RegisterRecipe(new Ghost);
    modded class A {
      override void Run() { if (ok) { super.Run(); } AddAction(Help); }
      override bool CanDo() { /* super.CanDo(); */ return true; }
      override void Init() { super.Init(); RegisterRecipe(new Hook); RemoveAction(Old); }
      string fake = "class Fake { }";
    }`)
  assert.deepEqual(rows.filter(x=>x[1]==='override').map(x=>x[3]),['possibly conditional','none seen','seen'])
  assert.deepEqual(rows.filter(x=>x[1]==='registration').map(x=>x[4]),['Help','Hook','Old'])
  assert.equal(rows.length,7)
})
test('baseline joins, config nesting and changed constants',()=>{
  const [file] = inventory({'b.c':'modded class A { const int RATE = 4; }'},
    {'a.c':'class A { const int RATE = 3; }'})
  assert.equal(file.candidates[1][1],'constant change')
  assert.equal(file.candidates[0].at(-1).baseline[0],'a.c')
  assert.deepEqual(scan('config.cpp','class CfgVehicles { class Base; class Bag: Base {}; };')[1],
    [1,'config','CfgVehicles.Bag','Base'])
})
test('unique IDs, paired references, locked revisions and existing wiki links',()=>{
  assert.equal(ids.size,db.entries.length)
  assert.equal(db.sources.terje.commit,read('research/source-lock.json').commit)
  assert.equal(leads.commit,db.sources.terje.commit)
  assert.equal(db.sources.vanilla.commit,'806f1085c4f350b96ea2adfb314d16738f634659')
  const skills = data('skills.raw').skills
  const conditions = [...data('medical-conditions').entries,...data('medical-injuries').entries]
  const catalog = data('item-catalog.raw').entries
  const training = data('skill-training')
  for (const e of db.entries) {
    assert.match(e.id,/^[a-z][a-z0-9-]+$/)
    assert.equal(e.status==='unresolved',e.classification==='unresolved')
    assert.ok(e.impact && e.superCall && e.vanilla && e.terje)
    const refs = e.evidence.map(id=>db.evidence[id])
    for (const side of ['vanilla','terje']) assert.ok(refs.some(r=>r.source===side),e.id)
    for (const r of refs) {
      assert.ok(r.lines[0]>0 && r.lines[1]>=r.lines[0] && !r.path.includes('..'))
      if (r.source==='terje') assert.ok(leads.files.some(f=>f.path===r.path),r.path)
    }
    for (const key of e.skills) {
      const [id,perk] = key.split('.')
      const skill = skills.find(s=>s.id===id)
      assert.ok(skill && (!perk || skill.perks.some(p=>p.id===perk)),key)
    }
    for (const id of e.conditions) assert.ok(conditions.some(x=>x.id===id),id)
    assert.deepEqual(e.catalog,e.items.filter(id=>catalog.some(x=>x.id===id)))
    if (e.skills[0] in training.recipes)
      assert.ok(training.recipes[e.skills[0]].includes(e.symbol.split('.')[0]))
  }
  assert.equal(guide.title,'Coming from Vanilla DayZ')
  for (const s of guide.sections) {
    assert.ok(s.text && s.sources.length)
    for (const id of s.differences) assert.equal(db.entries.find(x=>x.id===id)?.status,'verified-source')
    for (const [path,line] of s.sources)
      assert.ok(Object.values(db.evidence).some(r=>r.path===path && r.lines[0]===line))
  }
})
test('hook gate, arrow uncertainty and sibling drill boundaries',()=>{
  const entry = id=>db.entries.find(x=>x.id===id)
  assert.equal(entry('craft-wooden-hook').classification,'restricted')
  assert.deepEqual(entry('craft-wooden-hook').skills,['fish.craftsman'])
  assert.equal(data('skill-training').settings['Skills.AllowCraftingWithoutPerks'],false)
  assert.equal(entry('craft-arrow').status,'unresolved')
  assert.equal(entry('crafthanddrillkitbirch').classification,'unchanged')
  assert.equal(entry('crafthanddrillkitpalm').classification,'unchanged')
})

if (process.env.TERJE_ROOT && process.env.DAYZ_ROOT) {
  const files = {terje:checkout(process.env.TERJE_ROOT,db.sources.terje.commit),
    vanilla:checkout(process.env.DAYZ_ROOT,db.sources.vanilla.commit)}
  test('pinned paths, line bounds and candidate replay',()=>{
    for (const r of Object.values(db.evidence)) {
      const lines = files[r.source][r.path].split('\n')
      assert.ok(lines.length>=r.lines[1] && lines.slice(r.lines[0]-1,r.lines[1]).join('').trim(),r.path)
    }
    for (const f of leads.files) assert.deepEqual(scan(f.path,files.terje[f.path]),f.candidates,f.path)
    const manager = files.vanilla['scripts/4_world/classes/recipes/recipes/pluginrecipesmanagerbase.c']
    const names = scan('manager.c',manager).filter(x=>x[3]==='RegisterRecipe').map(x=>x[4])
    assert.ok(names.includes('CraftWoodenHook') && !names.includes('CraftArrow'))
  })
}
