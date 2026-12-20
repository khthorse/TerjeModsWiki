// W10 reference evaluator for eligible local operations. No executable data.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';
const read = path => JSON.parse(readFileSync(new URL('../'+path, import.meta.url)));
const model = read('data/skill-formulas.json');
const raw = read('data/'+model.catalog);
const sources = read('data/'+model.sourceIndex);
const cases = read('tests/skill-formula-cases.json');
const catalog = new Map();
for (const skill of raw.skills) {
  for (const entry of [...skill.modifiers,...skill.perks])
    catalog.set(skill.id+':'+entry.id,entry);
}
const defaults = Object.fromEntries(sources.settings.map(([,key,value])=>[key,value]));
for (const [key,[value]] of Object.entries(model.settingDefaults)) defaults[key]=value;

function resolve(ref, observed) {
  const entry = catalog.get(ref);
  if (!entry || observed == null) return 'unknown';
  if (observed === 'unavailable') return {r:false,a:false,v:0,t:0};
  const limit = entry.stagesCount ?? raw.levels.length;
  if (!Number.isInteger(observed) || observed<0 || observed>limit) return 'invalid';
  const value = entry.values ? (observed ? entry.values[observed-1] : 0) : entry.value*observed;
  return {r:true,a:observed>0,t:observed,v:value};
}

const ops = new Map(Object.entries({
  '+':(...xs)=>xs.reduce((x,y)=>x+y), '*':(...xs)=>xs.reduce((x,y)=>x*y),
  '-':(x,y)=>x-y, '/':(x,y)=>x/y, min:Math.min, max:Math.max,
  clip:(x,l,h)=>Math.min(h,Math.max(l,x)), abs:Math.abs,
  round:Math.round, ceil:Math.ceil, trunc:Math.trunc,
  '<':(x,y)=>x<y, '>':(x,y)=>x>y, '<=':(x,y)=>x<=y, '>=':(x,y)=>x>=y,
  and:(...xs)=>xs.every(Boolean), or:(...xs)=>xs.some(Boolean), not:x=>!x
}));
function calculate(name, observations, context, settings={}) {
  const rule = model.formulas[name];
  const env = new Map();
  for (const [i,ref] of rule.refs.entries()) {
    const state = resolve(ref,observations[i]);
    if (typeof state==='string') return state;
    if (rule.requires==='active' && !state.a || rule.requires==='registered' && !state.r)
      return 'skip';
    for (const [key,value] of Object.entries(state)) env.set(key+i,value);
  }
  for (const key of rule.inputs) env.set(key,context[key]);
  for (const key of rule.settings) env.set(key,Object.hasOwn(settings,key)?settings[key]:defaults[key]);
  for (const x of env.values()) {
    if (x==null) return 'unknown';
    if (typeof x!=='boolean' && !Number.isFinite(x)) return 'invalid';
  }
  function visit(node) {
    if (typeof node==='number') return node;
    if (typeof node==='string') {
      assert(env.has(node),node);
      return env.get(node);
    }
    const [op,...args]=node;
    if (op==='if') return visit(args[visit(args[0])?1:2]);
    assert(ops.has(op),op);
    return ops.get(op)(...args.map(visit));
  }
  return visit(rule.expr);
}

test('source lock, catalog coverage, evidence and active boundaries',()=>{
  for (const data of [model,raw,sources,read('data/skill-mechanics.json')])
    assert.equal(data.commit,read('research/source-lock.json').commit);
  const covered = new Set();
  for (const rule of Object.values(model.formulas)) {
    for (const ref of rule.refs) {
      covered.add(ref);
      for (const [file,line] of sources.routes[ref])
        assert(rule.sources.some(([i,n])=>i===file && n===line),ref);
    }
    for (const [i,n,symbol] of rule.sources) {
      assert(sources.files[i] || model.extraFiles[i]);
      assert(Number.isInteger(n) && n>0 && symbol.includes('.'));
    }
    for (const key of rule.settings) assert(Object.hasOwn(defaults,key),key);
  }
  assert.deepEqual(covered,new Set(catalog.keys()));
  for (const [ref,entry] of catalog) {
    assert.equal(resolve(ref,null),'unknown');
    assert.equal(resolve(ref,'unavailable').r,false);
    assert.equal(resolve(ref,0).a,false);
    const last=entry.stagesCount ?? raw.levels.length;
    assert.equal(resolve(ref,last+1),'invalid');
    for (let t=1;t<=last;t++) {
      const state=resolve(ref,t);
      assert(state.a && Number.isFinite(state.v));
      assert.equal(state.v,entry.values ? entry.values[t-1] : entry.value*t);
    }
  }
});

test('all expressions accept lower and upper catalog boundaries',()=>{
  for (const [name,rule] of Object.entries(model.formulas)) {
    const flags = ['blocking','canEvade','eligibleTarget','present','greenhouse','baseCanCatch',
      'priorIndicator','duplicate','hasOverride','night','receivedDamage','sameNamePerk','sickOrInjured'];
    if (rule.unit==='boolean') flags.push('base');
    const context=Object.fromEntries(rule.inputs.map(k=>[k,flags.includes(k)?true:1]));
    for (const upper of [false,true]) {
      const state=rule.refs.map(ref=>upper ? (catalog.get(ref).stagesCount ?? raw.levels.length) : 0);
      const value=calculate(name,state,context);
      assert(value==='skip' || (rule.unit==='boolean' ? typeof value==='boolean' : Number.isFinite(value)),name);
    }
  }
});

test('independent calculation vectors',()=>{
  for (const [name,state,context,expected,settings] of cases) {
    const actual=calculate(name,state,context,settings);
    if (typeof expected==='number') {
      assert(Number.isFinite(actual) && Math.abs(expected-actual)<1e-9,
        name+' expected '+expected+' got '+actual);
    } else assert.equal(actual,expected,name);
  }
});

// For fixed external inputs enumerate only current states, excluding impossible
// active tiers at the supplied level. Keep unregistered scenarios separate.
function range(name,levels,context,settings={}) {
  const values=[];
  const refs=model.formulas[name].refs;
  function step(state) {
    if (state.length===refs.length) {
      const result=calculate(name,state,context,settings);
      if (result!=='skip') {
        assert(Number.isFinite(result),name);
        values.push(result);
      }
      return;
    }
    const ref=refs[state.length], entry=catalog.get(ref);
    const level=levels[ref.split(':')[0]];
    assert(Number.isInteger(level) && level>=0 && level<=raw.levels.length);
    if (!entry.values) return step([...state,level]);
    step([...state,0]);
    entry.requiredSkillLevels.forEach((min,i)=>{
      if (level>=min) step([...state,i+1]);
    });
  }
  step([]);
  return values.length ? [Math.min(...values),Math.max(...values)] : null;
}

test('conditional bounds at fixed current levels',()=>{
  assert.deepEqual(range('capacity',{athlc:50},{}),[2,5]);
  assert.deepEqual(range('weight',{strng:50},{grams:30000,armorGrams:12000}),[0,15000]);
  assert.deepEqual(range('ingest',{mtblsm:50},{amount:10,energy:1,water:1}),[10,40]);
});
