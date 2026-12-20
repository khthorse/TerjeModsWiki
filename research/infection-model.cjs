// W01 reference calculations. Inputs are resolved values, dt is elapsed seconds.
// Run node research/infection-model.cjs to check the default vectors.
const data = require('./infection-defaults.json')
const D = data.defaults
const clamp = (x, lo=0, hi=1) => Math.min(hi, Math.max(lo, x))
const resistance = r => 1-clamp(r)
const factor = (cleanstr,r) => clamp(1+cleanstr)*resistance(r)

// hand: sterile (including disinfected gloves), gloves (dirty), bloody or bare.
// item is the resolved GetInfectionChance, not a damage percentage.
function procedure(kind, hand, item, cleanstr=0, r=0, d=D) {
  if (!['Bandaging','Surgery'].includes(kind)) throw Error('Unknown procedure')
  const h = {sterile:0, gloves:d[kind+'SepsisChanceDG'],
    bloody:kind==='Surgery'?1:d.BandagingSepsisChanceDH,
    bare:kind==='Surgery'?d.SurgerySepsisChanceDH:0}
  if (!Object.hasOwn(h,hand)) throw Error('Unknown hand state')
  const f = d.SepsisEnabled ? factor(cleanstr,r) : 0
  const p = clamp(h[hand]*f), q = clamp(item*d[kind+'SepsisModifier']*f)
  return {hand:p, equipment:q, any:1-(1-p)*(1-q), both:p*q,
    one:p*(1-q)+q*(1-p), perHit:kind==='Surgery'?0.25:0.1}
}
function syringe(dirty,cleanstr=0,r=0,d=D) {
  return dirty && d.SepsisEnabled ? clamp(d.DirtySyringeSepsisChance*factor(cleanstr,r)) : 0
}
// Caller checks hit gates. Custom sources supply their own base and increment.
function injury(base,r=0,d=D) {
  return d.SepsisEnabled ? clamp(base*resistance(r)) : 0
}
function wound(type,count,elapsed,dt,r=0,d=D) {
  if (!['Bandage','Suture','SutureBandaged'].includes(type)) throw Error('Unknown wound')
  const key = 'Dirty'+type+'Infection'
  if (!d.SepsisEnabled || (type!=='Bandage' && !d.SuturesEnabled) ||
      count<=0 || elapsed<=d[key+'Timeout']) return 0
  return clamp(d[key+'Chance']*count*dt*resistance(r))
}
// OnServerFixedTick, before downstream health processing. No interleaved hits.
function tick(value,timer,immunity,dt,allowDamage=true,d=D) {
  const active = d.SepsisEnabled && allowDamage && value>0
  const raw = !d.SepsisEnabled ? 0 : !active ? value :
    value+dt*(d.SepsisIncPerSec*clamp(1-immunity,0.2,1)-(timer>0?d.SepsisDecPerSec:0))
  const stored = clamp(raw,0,5)
  return {value:stored, level:Math.min(3,Math.floor(stored)), timer:Math.max(0,timer-dt),
    damage:active?Math.max(0,raw-3)*d.SepsisCriticalDmgMultiplier*dt:0}
}
module.exports = {procedure,syringe,injury,wound,tick}
if (require.main===module) {
  let checks=0
  function check(actual,expected) {
    if (!(Math.abs(actual-expected)<1e-10)) throw Error(actual+' != '+expected)
    checks++
  }
  const s=procedure('Surgery','gloves',data.dirtyChance.SewingKit)
  check(s.any,0.96)
  check(s.both,0.64)
  check(s.one,0.32)
  check(procedure('Surgery','bloody',0,-0.5,0.5).any,0.25)
  check(procedure('Bandaging','bare',0).any,0)
  check(procedure('Bandaging','bloody',0.2,0,1).any,0)
  check(syringe(true,-0.5,0.5),0.05)
  check(syringe(false),0)
  check(injury(D.BearTrapSepsisChance,0.75),0.05)
  check(wound('Bandage',2,180,1),0)
  check(wound('Bandage',2,181,1),0.01)
  check(wound('Suture',1,61,1,0,{...D,SuturesEnabled:false}),0)
  check(wound('SutureBandaged',2,301,2,0.5),0.01)
  check(tick(0,0,0,1).value,0)
  check(tick(1,0,1,1).value,1.0002)
  check(tick(1,0.1,0,0.5).value,0.9955)
  check(tick(4,1,0,1,false).timer,0)
  check(tick(4,1,0,1,false).damage,0)
  check(tick(4,0,0,1,true,{...D,SepsisEnabled:false}).value,0)
  check(tick(5,0,0,1).damage,2.001)
  check(tick(5,0,0,1).value,5)
  console.log(checks+' checks passed')
}
