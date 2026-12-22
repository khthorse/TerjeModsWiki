// Enforce Script declaration inventory. Never execute upstream expressions.
const unique = values => [...new Set(values)]
const lineAt = (s, i) => s.slice(0, i).split('\n').length
const clean = s => s.replace(/"(?:\\.|[^"\\])*"|\/\/[^\n]*|\/\*[\s\S]*?\*\//g,
  x => x.startsWith('"') ? x : x.replace(/[^\n]/g, ' '))
function block(s, start) {
  let depth = 0
  for (const m of s.slice(start).matchAll(/"(?:\\.|[^"\\])*"|[{}]/g)) {
    if (m[0] === '{') depth++
    if (m[0] === '}' && --depth === 0) return s.slice(start, start + m.index + 1)
  }
  throw Error('Unclosed class or method at line ' + lineAt(s, start))
}

// Lightweight change indicator including CanDo and Do. Not an identity.
function fingerprint(body) {
  let value=2166136261
  for (let i=0;i<body.length;i++) value=Math.imul(value ^ body.charCodeAt(i),16777619)
  return (value>>>0).toString(16)
}

function declarations(layer, issues) {
  const {body, path, line} = layer
  const methods = {}
  for (const m of body.matchAll(/\b(?:bool|void|float|string|int)\s+(\w+)\s*\([^;{}]*\)\s*\{/g))
    methods[m[1]] = line + lineAt(body, m.index) - 1
  const init = body.match(/\bvoid\s+Init\s*\([^)]*\)\s*\{/)
  const code = init ? block(body, init.index) : ''
  const inputs = [[], []], outputs = [], fields = {}, animations = []
  for (const m of code.matchAll(/\b(InsertIngredient(?:Ex)?|AddResult)\s*\(([^;]*)\)\s*;|\b(m_\w+)(?:\s*\[\s*([^\]]+)\s*\])?\s*=\s*([^;]+);/g)) {
    const [,call,args,key,slot,raw] = m
    const loc = methods.Init + lineAt(code,m.index) - 1
    if (call) {
      const parsed = call === "InsertIngredientEx" ? args.replace(/^(\s*[01]\s*,\s*"[^"]+"\s*),\s*"[^"]*"/, "$1") : args
      const item = parsed.trim().match(/^(?:([01])\s*,\s*)?"([^"]+)"(?:\s*,\s*(DayZPlayerConstants\.\w+)(?:\s*,\s*(true|false))?)?$/)
      if (item && (call === 'AddResult') === (item[1] === undefined)) {
        if (item[3]) animations.push([Number(item[1]),item[2],item[3],item[4] ?? null])
        ;(item[1] === undefined ? outputs : inputs[item[1]]).push(item[2])
        continue
      }
    } else {
      const value = raw.trim()
      if (/^DayZPlayerConstants\.\w+$/.test(value) && !slot) {
        fields[key.slice(2)] = value
        continue
      }
      if (/^(?:true|false|-?\d+(?:\.\d+)?|"[^"]*")$/.test(value) && (!slot || /^\d+$/.test(slot.trim()))) {
        const name = key.slice(2)
        if (slot) (fields[name] ??= [])[Number(slot)] = JSON.parse(value)
        else fields[name] = JSON.parse(value)
        continue
      }
    }
    issues.push([path,loc,'unsupported',m[0].trim()])
  }
  if (/\b(?:if|for|foreach|while)\s*\(/.test(code)) issues.push([path,methods.Init,'conditional Init'])
  const spawns = [...body.matchAll(/\bSpawnEntityOnGround\w*\(\s*"([^"]+)"/g)].map(m=>m[1])
  const settings = unique([...body.matchAll(/TerjeSettingsCollection\.(\w+)/g)].map(m=>m[1]))
  const perks = unique([...body.matchAll(/(?:CanDoCraftPerkRequired|GetPerkValue|IsPerkRegistered|GetSkillModifierValue)\([^;\n]*?"(\w+)"\s*,\s*"(\w+)"/g)].map(m=>m[1]+':'+m[2]))
  return {path,line,signature:fingerprint(body),methods,animations,inputs,outputs,fields,spawns,settings,perks}
}

function extract(files, catalog, revisions, review = {}) {
  const classes = new Map(), registrations = {}, issues = [], labels = {}, candidates = new Set()
  for (const key of Object.keys(files).sort()) {
    const vanilla = key.startsWith('dayz/')
    const path = key.slice(key.indexOf('/')+1)
    const source = files[key].replaceAll('\r','')
    if (path.endsWith('stringtable.csv')) {
      for (const row of source.split('\n')) {
        const m = row.match(/^"([^"]+)","(?:[^"]|"")*","((?:[^"]|"")*)"/)
        if (m) labels['#'+m[1].toUpperCase()] = m[2].replaceAll('""','"').trim()
      }
      continue
    }
    if (!path.endsWith('.c')) continue
    const s = clean(source)
    for (const m of s.matchAll(/\b(UnregisterRecipe|RegisterRecipe)\s*\(([^;]+?)\)\s*;/gi)) {
      if (/void\s*$/.test(s.slice(Math.max(0,m.index-20),m.index))) continue
      const line = lineAt(s,m.index)
      const id = m[2].trim().match(/^(?:new\s+(\w+)(?:\(\))?|"(\w+)")$/)
      if (!id) {
        issues.push([path,line,'dynamic registration',m[2]])
        continue
      }
      const name = id[1] || id[2]
      ;(registrations[name] ??= []).push({path,line,op:/^un/i.test(m[1])?'remove':'add',vanilla})
      candidates.add(name)
    }
    for (const m of s.matchAll(/\b(modded\s+)?class\s+(\w+)\s*(?:(?:extends|:)\s*(\w+)\s*)?\{/g)) {
      const [,mod,id,parent] = m
      if (id === 'RecipeBase') continue
      const relevant = /\/(?:Recipes|Crafting)\//i.test(path)
      if (!classes.has(id)) classes.set(id, [])
      // Parse bodies lazily. Unrelated game classes may contain preprocessor branches.
      const layer={id,parent,mod:!!mod,vanilla,path,line:lineAt(s,m.index)}
      Object.defineProperty(layer,'body',{get:()=>block(s,m.index)})
      classes.get(id).push(layer)
      if (!vanilla && (parent === 'RecipeBase' || (relevant && mod && !id.startsWith('Plugin')) ||
          (/InsertIngredient|AddResult|CanDo\s*\(\s*ItemBase\s+ingredients/.test(s) &&
          /\b(?:InsertIngredient(?:Ex)?|AddResult)\s*\(|\bCanDo\s*\(\s*ItemBase\s+ingredients/.test(layer.body)))) candidates.add(id)
    }
  }
  function modConflict(chain) {
    const ids=chain.filter(l=>l.mod).map(l=>l.id)
    return unique(ids).length!==ids.length
  }
  function ancestry(id, seen=[]) {
    if (seen.includes(id)) throw Error('Inheritance cycle '+id)
    const layers = classes.get(id) || []
    const bases = layers.filter(l=>!l.mod)
    if (bases.length>1) throw Error('Duplicate definition '+id)
    const parent = bases[0]?.parent
    if (!parent && !review[id]?.action) issues.push([id,'unresolved base'])
    return [...(parent && parent!=='RecipeBase' && !review[id]?.action ? ancestry(parent,[...seen,id]) : []),
            ...bases,...layers.filter(l=>l.mod)]
  }
  // Find indirect descendants even if no manager registers them.
  let changed = true
  while (changed) {
    changed = false
    for (const [id,layers] of classes)
      if (!candidates.has(id) && layers.some(l=>!l.vanilla && candidates.has(l.parent))) {
        candidates.add(id)
        changed = true
      }
  }
  for (const [id,r] of Object.entries(review)) if (r.action && classes.has(id)) candidates.add(id)
  const recipes = {}, refs = new Set()
  for (const id of [...candidates].sort()) {
    const chain = ancestry(id)
    const events = registrations[id] || []
    const adds = events.filter(e=>e.op==='add')
    const removed = events.some(e=>e.op==='remove')
    if (modConflict(chain)) issues.push([id,'multiple override layers for same class'])
    if (adds.length>1 || events.filter(e=>!e.vanilla).length>1) issues.push([id,'review registration order'])
    const mod = chain.filter(l=>!l.vanilla)
    const action = review[id]?.action
    const state = action?'action':id==='TerjeCustomRecipe'?'xml':
      removed?'removed':adds.length?'registered':'no-registration'
    const behavior = removed?'removed':!mod.length?'vanilla':
      mod.some(l=>!l.mod && l.id===id)?'added':'modified'
    const layers = chain.map(l=>declarations(l,issues))
    const inputs = [[],[]], outputs = [], fields = {}, spawns = []
    for (let i=0;i<layers.length;i++) {
      const layer = layers[i]
      if (layer.methods.Init && !/super\s*\.\s*Init\s*\(/.test(chain[i].body)) {
        inputs.forEach(a=>a.length=0)
        outputs.length=0
        for (const k of Object.keys(fields)) delete fields[k]
      }
      layer.inputs.forEach((a,j)=>inputs[j].push(...a))
      outputs.push(...layer.outputs)
      for (const [key,value] of Object.entries(layer.fields)) {
        if (Array.isArray(value)) Object.assign(fields[key] ??= [],value)
        else fields[key] = value
      }
      spawns.push(...layer.spawns)
    }
    const r = review[id] || {}
    const tools = r.tools ?? inputs.flatMap((a,i)=>fields.IngredientAddHealth?.[i]<0 && !fields.IngredientDestroy?.[i] ? a : [])
    const modules = unique(mod.map(l=>l.path.split('/')[0]))
    const active = layers.filter((l,i)=>!r.skipLayers?.includes(chain[i].id))
    const perks = r.activeRefs ?? unique([...active.flatMap(l=>l.perks),...(r.perks||[])])
    const category = r.category || (perks.length?perks[0].split(':')[0]:id.match(/^(?:DeCraft|Craft|Repair|Prepare|Split|SawOff)/i)?.[0].toLowerCase() || 'other')
    recipes[id] = {state,behavior,category,modules,events,parents:unique(chain.map(l=>l.id).filter(x=>x!==id)),
      sources:layers.map(({path,line,signature,methods})=>({path,line,signature,methods})),
      name:labels[fields.Name?.toUpperCase()] || null,fields,inputs,outputs,spawns,tools,perks,
      animations:layers.flatMap(l=>l.animations),settings:unique([...active.flatMap(l=>l.settings),...(r.settings||[])])}
    for (const item of [...inputs.flat(),...outputs,...spawns,...tools,...(r.inputs||[]),...Object.values(r.selectors||{}).flat(),...(r.outputs||[])]) refs.add(item)
  }
  const known = new Set(catalog.map(x=>x.id))
  return {schema:1,revisions,recipes,issues:unique(issues.map(x=>JSON.stringify(x))).map(x=>JSON.parse(x)),missing:[...refs].filter(x=>!known.has(x)).sort()}
}

function lookup(db, review, catalog, filter={}) {
  const parents = new Map(catalog.map(x=>[x.id,x.parent]))
  const family = new Set()
  for (let x=filter.item;x && !family.has(x);x=parents.get(x)) family.add(x)
  return Object.keys(db.recipes).filter(id=>{
    const a=db.recipes[id], r=review[id]||{}
    const inputs=[...a.inputs.flatMap((items,i)=>r.selectors?.[i] || items),...(r.inputs||[])]
    const outputs=[...a.outputs,...a.spawns,...(r.outputs||[])]
    const consumed=a.inputs.flatMap((items,i)=>a.fields.IngredientDestroy?.[i] || a.fields.IngredientAddQuantity?.[i]<0 || r.consumes?.includes(i) ? r.selectors?.[i] || items : [])
    if (r.action) consumed.push(...inputs)
    const matches = {input:inputs,output:outputs,tool:a.tools,consume:consumed,mutate:r.selectors?.[r.mutates] || a.inputs[r.mutates] || []}[filter.role] || [...inputs,...outputs,...a.tools]
    return (!filter.item || matches.some(x=>family.has(x) && !(filter.role==='output' && x!==filter.item))) &&
      (!filter.name || [id,a.name,a.fields.Name,r.label].some(x=>x?.toLowerCase().includes(filter.name.toLowerCase()))) &&
      (!filter.module || a.modules.includes(filter.module)) &&
      (!filter.perk || a.perks.includes(filter.perk)) &&
      (!filter.skill || a.skills?.includes(filter.skill) || a.perks.some(x=>x.startsWith(filter.skill+':'))) &&
      ['state','behavior','category'].every(k=>!filter[k] || a[k]===filter[k])
  })
}

function compare(before,after) {
  const a=before.recipes,b=after.recipes
  return {added:Object.keys(b).filter(k=>!a[k]), removed:Object.keys(a).filter(k=>!b[k]),
    changed:Object.keys(b).filter(k=>a[k] && JSON.stringify(a[k])!==JSON.stringify(b[k]))}
}

function serialize(db) {
  const {recipes,...meta}=db
  const rows=Object.entries(recipes).map(([id,row])=>'    '+JSON.stringify(id)+': '+JSON.stringify(row))
  return JSON.stringify(meta,null,2).slice(0,-2)+',\n  "recipes": {\n'+rows.join(',\n')+'\n  }\n}\n'
}

/** Overlay a private server profile without mutating the public snapshot. */
function withProfile(db, rows, enabled=false) {
  const recipes={...db.recipes}
  if (enabled) for (const [id,row] of Object.entries(rows)) {
    if (Object.hasOwn(recipes,id)) throw Error('Profile id collision '+id)
    const perks=[], skills=[]
    // Index mentions only. Nested Any/Fail/One are not a flat list of gates.
    for (const match of (row.conditions||'').matchAll(/<Skill(?:Level|Perk)\b[^>]*>/g)) {
      const skill=match[0].match(/\bskillId="([^"]+)"/)?.[1]
      const perk=match[0].match(/\bperkId="([^"]+)"/)?.[1]
      if (skill) skills.push(skill)
      if (skill && perk) perks.push(skill+':'+perk)
    }
    recipes[id]={...db.recipes.TerjeCustomRecipe,profile:row,
      name:row.name,state:row.enabled?'server-enabled':'server-disabled',
      inputs:row.slots.map(s=>s.items),outputs:row.results.map(r=>r.item),
      fields:{IsInstaRecipe:row.instant,AnimationLength:row.animationLength,
        IngredientDestroy:row.slots.map(s=>s.fields?.singleUse),
        IngredientAddQuantity:row.slots.map(s=>s.fields?.addQuantity)},
      tools:row.slots.flatMap(s=>s.fields?.addHealth<0 && !s.fields.singleUse?s.items:[]),
      perks:unique(perks),skills:unique(skills)}
  }
  return {...db,recipes}
}

export {extract,lookup,compare,serialize,withProfile}
