import {activePerkInput,profilePerk} from "./skills.mjs";

const nonnegative = x => Number.isFinite(x) && x >= 0;
const clamp = (x,max) => Math.max(0,Math.min(x,max));
const hud = x => Math.min(3,Math.trunc(x));

export function medicalActors(data,patient,operator){
  function actor(profile,skill,ids){
    const entry = Array.isArray(profile?.modules) ? profile.skills?.[skill] : null;
    const known = profile?.revision === data.commit && Number.isInteger(entry?.level);
    const perks = {};
    for(const id of ids.split(" ")){
      perks[id] = profile?.revision === data.commit && entry?.activeTiers
        ? activePerkInput(data,skill,id,entry.activeTiers[id],profile.modules)
        : known && entry.purchases
        ? profilePerk(data,profile,skill,id) : {status:"unknown",value:null};
    }
    return {level:known ? entry.level : null,perks};
  }
  return {
    medicine:actor(patient,"med","pharmac expantib anestlog"),
    immunity:actor(patient,"immunity","intoxicres poisonres coldres ftwarm fsleep irnmind hematomrec whealing thkblood radregen bloodreg biohzres sepsisres rabres zmbvirres"),
    surgery:actor(operator,"med","brnlife surgeon surgsw surgbw surgint")
  };
}

function validAmount(rules,item,amount){
  const route = rules.routes[item.pharmacology?.route];
  return route && nonnegative(amount) && amount > 0 && (route.amount == null || amount === route.amount);
}

export function previewTimer(rules,item,id,{amount,seconds,strength,pharmac,perks,modules}){
  const spec = rules.channels[id], raw = item.raw_config;
  if(!spec?.timer_preview || !modules?.includes(spec.module) || !validAmount(rules,item,amount)
    || !item.pharmacology.channels.includes(id) || !nonnegative(seconds) || !nonnegative(pharmac)
    || !(raw[spec.time]>0)) return null;
  const duration = raw[spec.time]*amount*(1+pharmac);
  if(spec.mode==="replace") return {seconds:duration};
  const cap = Math.trunc(raw[spec.cap_key]);
  const result = {seconds:Math.min(cap>0 ? cap : rules.default_cap_seconds,seconds+duration)};
  if(spec.mode==="compare_then_add"){
    let incoming = raw[spec.strength];
    if(!nonnegative(strength) || !(incoming>0)) return null;
    if(spec.level_perk && incoming<3){
      if(!Array.isArray(perks)) return null;
      if(perks.includes(spec.level_perk)) incoming++;
    }
    if(incoming<strength) return {seconds,strength};
    result.strength = id==="hemostasis" ? Math.min(1,incoming) : incoming;
  }
  return result;
}

export function overdoseTick(load,dt,settings,{intoxicres=0,shock=null,allowDamage=true}={}){
  if(![load,dt,intoxicres].every(nonnegative) || !dt) throw Error("Invalid overdose inputs");
  const s = settings;
  if(![s.max,s.decay_per_second,s.damage_above,s.unconscious_above,s.shock_above,
    s.damage_multiplier,s.chance_per_second].every(nonnegative) || typeof s.enabled!=="boolean"
    || (shock!=null && !nonnegative(shock))) throw Error("Invalid overdose settings");
  const value = s.enabled ? clamp(Math.min(load,s.max)-dt*s.decay_per_second*(1+intoxicres),s.max) : 0;
  const roll = allowDamage && value>s.unconscious_above;
  return {value,hud:hud(value),
    healthLoss:allowDamage ? Math.max(0,value-s.damage_above)*s.damage_multiplier*dt : 0,
    shockZeroChance:!roll ? 0 : shock==null ? null : shock>s.shock_above ? Math.min(1,s.chance_per_second*dt) : 0};
}

// Inputs are effective values. Exposure is a post-transfer addition per second.
// Events at a boundary follow the preceding tick and precede the next one.
export function simulateTreatment(rules,{duration,interval=rules.overdose.tick_seconds,
  poison=0,sepsis=0,load=0,events=[],settings={},patient={},allowDamage=true}){
  const od = {...rules.overdose,...settings.overdose};
  const {poisonTick=1,poisonEnabled=true,sepsisEnabled=true,poisonDecay=.003,
    antidoteMultiplier=1,sepsisGrowth=.001,sepsisDecay=.01}=settings;
  const {pharmac=0,poisonres=0,immunity=0,intoxicres=0}=patient;
  const steps = Math.round(duration/interval), stride = Math.round(poisonTick/interval);
  const aligned = t => Math.abs(t/interval-Math.round(t/interval))<1e-8;
  if(![duration,interval,poisonTick,poison,sepsis,load,pharmac,poisonres,immunity,intoxicres,
    poisonDecay,antidoteMultiplier,sepsisGrowth,sepsisDecay,od.decay_per_second,od.damage_multiplier,
    od.chance_per_second].every(nonnegative) || [poisonEnabled,sepsisEnabled,allowDamage].some(flag=>typeof flag!=="boolean")
    || immunity>1 || !interval || !stride || steps>100000
    || !aligned(duration) || !aligned(poisonTick)) throw Error("Invalid simulation inputs or clock");
  overdoseTick(load,interval,od,{...patient,allowDamage}); // Validate even for zero-duration runs.
  const schedule = new Map();
  for(const event of events){
    const {at,item,amount}=event;
    if(!nonnegative(at)||at>duration||!aligned(at)|| (item && !validAmount(rules,item,amount)))
      throw Error("Invalid event time or amount");
    const step = Math.round(at/interval);
    if(!schedule.has(step)) schedule.set(step,[]);
    schedule.get(step).push(event);
  }
  const timers = {antipoison:{strength:0,seconds:0},antisepsis:{seconds:0}};
  const history = [], applications = [];
  let poisonSource=0,sepsisSource=0,healthLoss=0;
  poison=poisonEnabled?clamp(poison,5):0;
  sepsis=sepsisEnabled?clamp(sepsis,5):0;
  load=od.enabled?clamp(load,od.max):0;
  for(let step=0;step<=steps;step++){
    const at=step*interval;
    let shockZeroChance=0;
    if(step){
      const result=overdoseTick(load,interval,od,{...patient,allowDamage});
      load=result.value;
      healthLoss+=result.healthLoss;
      shockZeroChance=result.shockZeroChance;
      const active=timers.antisepsis.seconds>0;
      timers.antisepsis.seconds=Math.max(0,timers.antisepsis.seconds-interval);
      if(sepsisEnabled && allowDamage){
        sepsis+=sepsisSource*interval;
        if(sepsis>0) sepsis=clamp(sepsis+interval*(sepsisGrowth*Math.max(.2,1-immunity)-(active?sepsisDecay:0)),5);
      }
      if(step%stride===0){
        // GetAntipoison returns the old level even on the tick that clears it.
        const {strength,seconds}=timers.antipoison;
        timers.antipoison={strength:seconds>0?strength:0,seconds:Math.max(0,seconds-poisonTick)};
        if(poisonEnabled && allowDamage){
          poison+=poisonSource*poisonTick;
          const bonus=Math.max(0,strength-Math.trunc(poison)+1);
          poison=clamp(poison-poisonTick*poisonDecay*(1+poisonres)*(1+bonus*antidoteMultiplier),5);
        }
      }
    }
    for(const {item,amount,exposure} of schedule.get(step)??[]){
      if(exposure){
        poisonSource=exposure.poison??poisonSource;
        sepsisSource=exposure.sepsis??sepsisSource;
        if(![poisonSource,sepsisSource].every(nonnegative)||step%stride && exposure.poison!=null)
          throw Error("Invalid exposure or poison boundary");
      }
      if(!item) continue;
      const raw=item.raw_config;
      for(const id of Object.keys(timers)){
        if(!item.pharmacology.channels.includes(id)) continue;
        const next=previewTimer(rules,item,id,{...timers[id],amount,pharmac,modules:["TerjeMedicine"]});
        if(!next) throw Error("Unsupported timer");
        timers[id]=next;
      }
      const before=load;
      load=od.enabled?clamp(load+(raw.overdosedIncrement??0)*amount,od.max):0;
      if(poisonEnabled) poison=clamp(poison+(raw.medFoodPoisonIncrement??0)*amount,5);
      if(sepsisEnabled) sepsis=clamp(sepsis+(raw.medSepsisInfectionIncrement??0)*amount,5);
      applications.push({at,id:item.id,amount,loadDelta:load-before,load,
        health:(raw.terjeAddHealth??0)*amount,blood:(raw.terjeAddBlood??0)*amount,shock:(raw.terjeAddShock??0)*amount,
        omitted:item.pharmacology.channels.filter(id=>!Object.hasOwn(timers,id))});
    }
    history.push({at,poison,sepsis,load,poisonHud:hud(poison),sepsisHud:hud(sepsis),overdoseHud:hud(load),
      healthLoss,shockZeroChance,antipoison:timers.antipoison,antisepsis:{...timers.antisepsis}});
  }
  return {applications,history,final:history.at(-1)};
}

// Radiation exposure is the effective amount deposited before this update.
export function radiationTick({buffer,sickness,strength=0,exposure=0,dt=1,resistance=0,radregen=0},
  {bufferDecay=.1,bufferMedicine=1,light=100,heavy=500,critical=1500,
   lightGain=.005,heavyGain=.015,criticalGain=.05,decay=.001,medicine=.003}={}){
  if(![buffer,sickness,strength,exposure,dt,resistance,radregen,bufferDecay,bufferMedicine,
    light,heavy,critical,lightGain,heavyGain,criticalGain,decay,medicine].every(nonnegative)
    || !dt || !Number.isInteger(strength) || strength>3 || light>heavy || heavy>critical)
    throw Error("Invalid radiation inputs");
  buffer=clamp(buffer+exposure,5000);
  sickness=clamp(sickness,5);
  buffer=Math.max(0,buffer-dt*(strength?bufferMedicine*strength:bufferDecay));
  if(buffer>critical) sickness+=criticalGain*dt;
  else if(buffer>heavy){
    if(sickness<2.5) sickness+=heavyGain*dt;
  }else if(buffer>light && sickness<1.5) sickness+=lightGain*dt;
  const rate=strength?medicine*(strength-Math.trunc(sickness)+1):decay;
  sickness=clamp(sickness-rate*(1+resistance)*(1+radregen)*dt,5);
  return {buffer,sickness,hud:hud(sickness)};
}

// One eligible action during active knockout. Adrnl assumes a positive timer.
// Report only Terje's direct requests, before any vanilla completion or next coma tick.
export function knockoutAction({health,blood,action,epinephrineDepletionActive},thresholds,settings){
  if(![health,blood].every(nonnegative) || !["CPR","Adrnl","Defib"].includes(action)
    || (action==="Adrnl" && typeof epinephrineDepletionActive!=="boolean"))
    throw Error("Invalid knockout inputs");
  const {critical_health_below:criticalHealth,critical_blood_below:criticalBlood,
    revival_health_target:lowHealth,revival_blood_target:lowBlood}=thresholds;
  if(![criticalHealth,criticalBlood,lowHealth,lowBlood].every(nonnegative))
    throw Error("Invalid knockout thresholds");
  const enabled=key=>settings["Medicine."+key]===true;
  if(!enabled("KnockoutReviveBy"+action)
    || (action==="Adrnl" && (!enabled("AdrenalinEnabled") || epinephrineDepletionActive))) return null;

  let shockRequest=0;
  if(action==="CPR"){
    if(health<lowHealth) health++;
    if(blood<lowBlood) blood+=10;
  }else{
    health=Math.max(health,lowHealth);
    blood=Math.max(blood,lowBlood);
    shockRequest=100;
  }
  return {health,blood,shockRequest,critical:health<criticalHealth || blood<criticalBlood};
}

// Rates are blood units per second. Supply eligible natural and IV rates separately.
export function bloodBalance({natural,iv=0,medicine=0,medicineMultiplier=1,wounds,
  hemostasis=0,thickBlood=0,otherLoss=0}){
  if(![natural,iv,medicine,medicineMultiplier,wounds,hemostasis,otherLoss].every(nonnegative)
    || !Number.isFinite(thickBlood)) throw Error("Invalid blood rates");
  const loss=wounds*Math.max(.1,Math.min(1,1+thickBlood))/(1+Math.min(1,hemostasis))+otherLoss;
  const gain=natural+iv+medicine*medicineMultiplier;
  return {gain,loss,net:gain-loss};
}

const healingDefaults={
  bandage:{dirtyAfter:300,healAfter:3400,dirtyRate:.25},
  suture:{dirtyAfter:300,healAfter:1800,dirtyRate:.25},
  coveredSuture:{dirtyAfter:600,healAfter:900,dirtyRate:.5}
};

// One group of already dressed wounds. Clocks are shared within the group.
export function woundTick({kind,clean,dirty,age=0,progress=0},dt=1,healingBonus=0,settings={}){
  const {dirtyAfter,healAfter,dirtyRate}={...healingDefaults[kind],...settings};
  if(!Object.hasOwn(healingDefaults,kind)||![clean,dirty].every(Number.isInteger)
    || ![clean,dirty,age,progress,dt,healingBonus,dirtyAfter,healAfter,dirtyRate].every(nonnegative)
    || !dt) throw Error("Invalid wound inputs");
  if(clean && dirtyAfter>0){
    age+=dt;
    if(age>dirtyAfter){
      clean--;
      dirty++;
      age=0;
    }
  }
  if(clean || dirty){
    progress+=dt*(1+healingBonus)*(clean?1:dirtyRate);
    if(progress>healAfter){
      if(clean) clean--;
      else dirty--;
    }
  }else progress=0;
  return {kind,clean,dirty,age,progress};
}

// Caller resolves temperature, full-reserve and injury gates before passing rest.
export function sleepTick({reserve,boost={seconds:0,rate:0},rest="awake",fastSleep=0,dt=1},
  {loss=1,ordinary=10,comfortable=25,unconscious=2.5,max=14000}={}){
  const rates={awake:0,ordinary,comfortable,unconscious};
  if(!Object.hasOwn(rates,rest)||![reserve,boost.seconds,boost.rate,fastSleep,dt,loss,max,
    ordinary,comfortable,unconscious].every(nonnegative)||!dt) throw Error("Invalid sleep inputs");
  const seconds=Math.max(0,boost.seconds-dt);
  const rate=seconds>0?boost.rate:0;
  const blocked=rate>0 && (rest==="ordinary"||rest==="comfortable");
  const gain=blocked?0:rates[rest]*(1+fastSleep);
  return {reserve:clamp(reserve+dt*(rate+gain-loss),max),boost:{seconds,rate},blocked};
}

// Resolve only inputs consumed by simulateTreatment. Keep evidence beside the result.
export function treatmentSettings(selection) {
  const evidence = {};
  function value(name) {
    const key = "Medicine." + name;
    const row = evidence[key] = selection.read(key);
    return row.value;
  }
  const settings = {
    poisonEnabled:value("PosionEnabled"), // spelling in the registry
    poisonDecay:value("PoisonDecPerSec"),
    antidoteMultiplier:value("PoisonAntidoteHealMultiplier"),
    sepsisEnabled:value("SepsisEnabled"),
    sepsisGrowth:value("SepsisIncPerSec"),
    sepsisDecay:value("SepsisDecPerSec"),
    overdose:{
      enabled:value("OverdoseEnabled"),
      decay_per_second:value("OverdoseDecPerSec"),
      chance_per_second:value("OverdoseUnconsciousChance"),
      damage_multiplier:value("OverdoseCriticalDmgMultiplier")
    }
  };
  const rows = Object.values(evidence);
  return {settings:rows.some(row=>row.disabled) ? null : settings, evidence,
    verified:rows.every(row=>row.verified)};
}
