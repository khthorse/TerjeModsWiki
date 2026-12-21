export const effects = [
["antibiotic","Antibiotic","medAntibioticLevel","medAntibioticTimeSec","Strength","Supports recovery from the mod's cold / influenza / pneumonia condition.","The medicine level must meet or exceed the current disease level. When it qualifies, the recovery rate scales with the difference between medicine level and disease level. Warmth, immunity and perks can also affect the net result."],
["painkiller","Pain relief","medPainkillerLevel","medPainkillerTimeSec","Strength","Suppresses pain symptoms and pain-related shock effects.","The active painkiller level must meet or exceed the current pain level. Pain relief does not repair the injury, remove a wound or replace surgery."],
["antipoison","Antipoison","medAntipoisonLevel","medAntipoisonTimeSec","Strength","Speeds recovery from the shared poison condition.","The poison value can include food poisoning, salmonella, cholera and heavy-metal agents. The antipoison level must meet or exceed the current poison level; natural recovery continues as well."],
["anti_biohazard","Anti-biohazard","medAntibiohazardLevel","medAntibiohazardTimeSec","Strength","Speeds clearance of chemical contamination / biohazard.","Any positive level increases clearance. Matching the internal level doubles the scheduled symptom intervals. Symptoms and damage can still occur."],
["antisepsis","Antisepsis",null,"medAntisepsisTimeSec","Duration","Reduces the sepsis value while active.","Antisepsis is a separate treatment channel from ordinary antibiotics. Sepsis can continue to grow, and dirty wounds, sutures or syringes can keep adding infection; source control and cleanliness still matter."],
["rabies_treatment","Rabies treatment","medRabiesAntibioticLevel","medRabiesAntibioticTimeSec","Strength","Provides treatment specifically for rabies.","The rabies-treatment level must meet or exceed the current rabies level. Ordinary antibiotic strength does not count as rabies treatment."],
["concussion_recovery","Concussion recovery",null,"medConcussionHealTimeSec","Duration","Activates a temporary window of faster concussion recovery.","The recovery multiplier is controlled by a server setting. This effect reduces the concussion value over time; it does not undo the original impact or other injuries."],
["hematoma_recovery","Hematoma recovery",null,"medHematomaHealTimeSec","Duration","Activates a temporary window of faster hematoma recovery.","The recovery multiplier is controlled by a server setting. Hematomas still heal as a separate condition and can cause health damage when their value is high."],
["hemostasis","Hemostasis","medBloodHemostaticValue","medBloodHemostaticTimeSec","Strength","Reduces blood loss from Terje wound bleeding while active.","The game caps stored strength at 1. Configured values of 1, 3 and 5 all halve the wound bleeding rate while active. It does not remove the wound or prevent the wound's separate direct health loss."],
["blood_regeneration","Blood regeneration","medBloodRegenValue","medBloodRegenTimeSec","Strength","Adds blood over time while the effect is active.","The added blood per second is strength multiplied by the server's medicine blood-regeneration modifier. It is additional to the normal regeneration system."],
["adrenaline","Adrenaline",null,"medAdrenalinTimeSec","Duration","Activates the adrenaline effect and immediately restores stamina.","While active it maintains the adrenaline modifier. It can revive a player from knockout if the server's adrenaline-revival setting is enabled."],
["antidepressant","Antidepressant","medAntidepresantLevel","medAntidepresantTimeSec","Strength","Accelerates recovery of the character's mental state.","While active, the configured medicine recovery rate is multiplied by level + 1. Ongoing sources of mental degradation can still reduce the mind value."],
["health_regeneration","Health regeneration",null,"medHealthgainTimeSec","Duration","Starts a temporary period of additional health regeneration.","The rate is controlled by a server setting and scales with missing health; the effect is weaker as health approaches full."],
["zombie_antidote","Zombie-virus antidote",null,"medZAntidotTimeSec","Duration","Reduces the zombie-virus value while the antidote timer is active.","The active antidote subtracts the configured recovery amount over time. It is not the same as the vaccine and does not prevent new exposure."],
["influenza_vaccine","Influenza vaccine",null,"medInfluenzaVacineTimeSec","Protection time","Temporarily reduces influenza progression.","While active, the vaccine halves progression. The runtime can clear a low influenza value while protection remains active; it is preventive support, not a substitute for matching treatment at higher stages."],
["rabies_vaccine","Rabies vaccine",null,"medRabiesVacineTimeSec","Protection time","Temporarily reduces rabies progression.","While active, the vaccine halves progression and can clear a low rabies value. It is distinct from rabies-treatment medicine, which actively reduces the disease value."],
["zombie_vaccine","Zombie-virus vaccine",null,"medZVirusVacineTimeSec","Protection time","Temporarily reduces zombie-virus progression.","While active, the vaccine halves progression and can clear a very low infection value. It is preventive support, not the same as the active zombie-virus antidote."],
["anti_radiation","Anti-radiation","medAntiradLevel","medAntiradTimeSec","Strength","Treats radiation sickness and accelerates clearance of radiation accumulated in the body.","Antirad clears the buffer faster. If the internal disease level exceeds strength by one, disease clearance stalls. A larger gap worsens sickness. Exact rates depend on radiation level and server settings; it does not remove radioactive sources in the environment."],
["internal_immunity","Internal immunity gain","medImmunityGainValue","medImmunityGainTimeSec","Value","Temporarily increases the character's internal immunity.","The gain rate is proportional to the configured value and a server setting. This is separate from the named disease-resistance perks."],
["sleep_reduction","Fatigue increase","medSleepDamageValue","medSleepDamageTimeSec","Value","Drains the sleep meter while active. Low values increase fatigue.","This changes the sleep meter over time. It is not the same as restoring stamina or sleeping to recover."],
["sleep_accumulation","Fatigue relief","medSleepingIncrementValue","medSleepingIncrementTimeSec","Value","Raises the sleep meter while active.","Adds sleep reserve points per second while active; duration is configured seconds per ml for energy drinks. Baseline awake depletion continues. Equal strength extends the timer; stronger replaces it; weaker has no effect on the active boost."]
];

export function itemEffects(raw={}){
  return effects
    .filter(([,name,level,time])=>(level&&raw[level]>0)||(time&&raw[time]>0))
    .map(([id,name,level,time,levelLabel,description,mechanics])=>({
      id,name,level:id==="hemostasis" && raw[level]>0 ? Math.min(1,raw[level]) : level?raw[level]??null:null,levelLabel,
      seconds:time?raw[time]??null:null,description,mechanics
    }));
}
function compactDuration(seconds){
  if(seconds==null)return null;
  if(seconds>=60&&seconds%60===0)return (seconds/60)+" min";
  return seconds+" s";
}
export function itemEffectSummary(raw={}){
  return itemEffects(raw).map(e=>[
    e.name,
    e.level==null?null:e.id==="sleep_accumulation"?e.level+" points/s":e.levelLabel+" "+e.level,
    e.seconds==null?null:e.id==="sleep_accumulation"?e.seconds+" s/ml":compactDuration(e.seconds)
  ].filter(Boolean).join(" · ")).join(" · ");
}
export function itemUseGuide(item){
  if(item.category==="Drinks"&&item.raw_config?.medSleepingIncrementValue>0)return {title:"Energy drink",text:"Drink from the can. The configured effect time is seconds per ml consumed, not the duration of a whole can. While active, the drink restores sleep reserve and blocks normal sleep. Equal strength extends the timer; a stronger drink replaces it; weaker drinks do not add fatigue relief."};
  if(item.category==="Drinks")return {title:"Drink",text:"Liquid containers use the contents instead of the item class for Terje effects."};
  if(item.pharmacology?.route==="dressing")return {title:"Bandaging",text:"Apply as a dressing. The bandage action passes amount 1 to the effect handler. Wound closure and timed hemostasis are separate."};
  if(item.category==="Pills"||item.id==="VitaminBottle")return {title:"Oral tablets",text:"Successful consumption passes the actual amount to the effect handler. The stack quantity is shown in Item properties when it can be resolved; some vanilla tablet classes inherit their quantity from DayZ base-game definitions."};
  if(item.category==="Ampouls")return {title:"Ampoule and syringe",text:"Fill an empty syringe from the ampoule. Each fill consumes one ampoule unit; injecting the loaded syringe applies the selected medicine at amount 1. An unclean syringe can add sepsis, so keep the syringe sterile before injection."};
  if(item.category==="Injectors")return {title:"Disposable injector",text:"Inject directly into yourself or another player. The injector applies its configured effects at amount 1 and does not require a separate syringe."};
  if(item.category==="Salves")return {title:"Topical salve",text:"Apply to yourself or another player. Use a non-ruined salve while standing or crouching. Finishing the five-second action applies amount 1 and consumes one quantity unit."};
  if(item.category==="FixVanilla")return {title:"Vanilla item modification",text:"This is a DayZ base-game item with TerjeMedicine-specific behavior. Its handling follows the original item type."};
  return null;
}
export function itemRisks(raw={}){
  const rows=[];
  if(Number.isFinite(raw.overdosedIncrement)&&raw.overdosedIncrement!==0){
    rows.push({id:"overdose",name:"Overdose load",value:raw.overdosedIncrement,display:(raw.overdosedIncrement>0?"+":"")+raw.overdosedIncrement,description:"Adds this amount to the accumulated overdose value per applied amount. This is a raw game value, not a percentage or a safe-dose rating."});
  }
  const increments=[
    ["food_poison","Food-poisoning load","medFoodPoisonIncrement","Adds to the shared poison value. This is a harmful effect, not an antipoison treatment."],
    ["biohazard","Chemical contamination","biohazardIncrement","Adds to the chemical-contamination / biohazard value."],
    ["hematomas","Hematoma load","medHematomasIncrement","Adds to the character's hematoma value."],
    ["influenza","Influenza infection","medInfluenzaInfectionIncrement","Adds to the influenza value."],
    ["zombie_virus","Zombie-virus infection","medZombieVirusIncrement","Adds to the zombie-virus value."],
    ["sepsis","Sepsis infection","medSepsisInfectionIncrement","Adds to the sepsis value."],
    ["rabies","Rabies infection","medRabiesVirusIncrement","Adds to the rabies value."],
    ["radiation","Radiation load","medRadiationIncrement","Changes the radiation-sickness value."]
  ];
  for(const [id,name,key,description] of increments){
    const value=raw[key];
    if(Number.isFinite(value)&&value!==0)rows.push({id,name,value,display:(value>0?"+":"")+value,description});
  }
  if(raw.medContussionLight>0)rows.push({id:"light_concussion",name:"Light concussion",value:raw.medContussionLight,display:"Applied",description:"Sets the character's concussion state to the light level."});
  if(raw.medContussionHeavy>0)rows.push({id:"heavy_concussion",name:"Heavy concussion",value:raw.medContussionHeavy,display:"Applied",description:"Sets the character's concussion state to the heavy level."});
  if(raw.medPainSet>0)rows.push({id:"pain",name:"Pain",value:raw.medPainSet,display:"Value "+raw.medPainSet,description:"Sets the character's pain value to the configured amount."});
  if(raw.medPsiDamageValue>0)rows.push({id:"mind_degradation",name:"Mental degradation",value:raw.medPsiDamageValue,display:"+"+raw.medPsiDamageValue,description:"Adds mental degradation over the configured duration."});
  return rows;
}
export function itemDirectEffects(raw={}){
  const fields=[
    ["Health","terjeAddHealth","health points"],
    ["Blood","terjeAddBlood","blood points"],
    ["Shock","terjeAddShock","shock points"],
    ["Energy","terjeAddEnergy","cal"],
    ["Water","terjeAddWater","ml"]
  ];
  return fields.filter(([,key])=>Number.isFinite(raw[key])&&raw[key]!==0).map(([name,key,unit])=>{
    const value=raw[key],direction=value>0?"Restores":"Reduces";
    return {name,value,display:(value>0?"+":"")+value+" "+unit,description:direction+" "+name.toLowerCase()+" by "+Math.abs(value)+" "+unit+" per applied unit before game limits."};
  });
}
export function itemRiskSummary(raw={}){
  const rows=itemRisks(raw).filter(x=>x.id!=="overdose");
  return rows.map(x=>x.name).join(" · ");
}
export function overdoseMechanics(){
  return "Overdose accumulates from consumed amount, even when a medicine's positive effect is rejected because its level is lower than an already active effect. Under upstream default settings it decays by 0.0015 units per second, modified by Intoxication Resistance. Above 2, unconsciousness can occur when shock is above 50; above 3, health damage begins. The stored load caps at 5. Threshold checks follow decay. Servers can disable overdose or change decay, roll chance and damage. Do not interpret the increment as a percentage or as a universal safe-dose limit.";
}
export function effectStackingMechanics(){
  return "For levelled effects such as antibiotics, pain relief, antipoison, anti-biohazard, rabies treatment and antidepressants, an incoming effect must be at least as strong as the active effect. A qualifying dose adds time to the existing timer, up to the class-specific maximum (commonly 1,800 seconds in the audited configs), and sets the active strength to the incoming level. Different effect categories can run together. Vaccine timers are set directly rather than added to the existing timer. The pharmacology skill modifier can extend durations; the antibiotic and painkiller specialization perks can raise their corresponding incoming level by one, up to level 3.";
}
export function searchRecords(records,query){const words=query.trim().toLowerCase().split(/\s+/).filter(Boolean);return records.filter(r=>words.every(w=>r.searchText.toLowerCase().includes(w)));}
export const rankValues=[0,.1,.2,.3,.5,.75,1];
export const speedValues=[0,.05,.1,.2,.3,.5,.75];
// TerjeMedicine ItemBase.GetTerjeSurgery* and ActionSurgery*BaseCB.
// Perk tiers are supplied by the caller. Server factors apply after perks.
export function surgery(tool,procedure,rank,speed,attempts,{efficiency=1,time=1}={}){
 const fallback={internal:60,bullet:30,stab:20};
 if(!Object.hasOwn(fallback,procedure)||!Object.hasOwn(tool.procedures,procedure))throw Error("Unknown procedure");
 if(![rank,speed].every(x=>Number.isInteger(x)&&x>=0&&x<=6)||
    !Number.isSafeInteger(attempts)||attempts<0||![efficiency,time].every(Number.isFinite))
   throw Error("Invalid calculator inputs");
 const {base_success:raw,base_seconds:duration}=tool.procedures[procedure];
 const base=raw>0?raw:.01;
 const seconds=duration>=1?duration:fallback[procedure];
 const clamp=x=>Math.min(1,Math.max(0,x));
 // Upstream compares a random draw with an unbounded threshold.
 const p=clamp((base+clamp(1-base)*rankValues[rank])*efficiency);
 return {p,seconds:Math.max(1,seconds*clamp(1-speedValues[speed])*time),
   atLeastOne:1-(1-p)**attempts,expected:attempts*p};
}

// Only explicitly researched equivalent classes share a player-facing group.
export function groupCatalog(items){
  const groups=new Map();
  for(const item of items){const id=item.presentation?.group_id||item.id;if(!groups.has(id))groups.set(id,[]);groups.get(id).push(item);}
  return [...groups].map(([id,variants])=>({item:variants.find(v=>v.id===id)||variants[0],variants}));
}

// Exclude technical bases from the visual gallery but retain them in raw class data.
export function visualVariants(variants){return variants.filter(v=>v.presentation?.kind!=="technical_base");}

// Group visible item variants that share the same physical inventory properties.
// Keep technical base classes out of the player-facing table.
export function itemPropertyRows(variants){
  const rows=new Map();
  for(const item of visualVariants(variants)){
    const properties={
      size:Array.isArray(item.size)?item.size:null,
      cargo:Array.isArray(item.cargo)?item.cargo:null,
      weight_g:Number.isFinite(item.weight_g)?item.weight_g:null,
      quantity_initial:Number.isFinite(item.quantity?.initial)?item.quantity.initial:null,
      quantity_max:Number.isFinite(item.quantity?.max)?item.quantity.max:null
    };
    const key=JSON.stringify(properties);
    if(!rows.has(key))rows.set(key,{...properties,variants:[]});
    rows.get(key).variants.push(item);
  }
  return [...rows.values()];
}


// Sepsis grows even during treatment. This is uninterrupted effect coverage,
// not a recommendation to take several doses simultaneously.
export function sepsisCoverage(level,seconds,immunity=0){
  if(![1,2,3].includes(level)||!Number.isFinite(seconds)||seconds<=0||!Number.isFinite(immunity)||immunity<0||immunity>1)throw Error("Invalid sepsis inputs");
  const low=level,high=level===3?5:level+1;
  const rate=.01-.001*Math.max(.2,1-immunity);
  const minSeconds=Math.ceil(2*low/rate)/2,maxSeconds=Math.ceil(2*high/rate)/2;
  return {minSeconds,maxSeconds,minApplications:Math.ceil(minSeconds/seconds),maxApplications:Math.ceil(maxSeconds/seconds),rate};
}

const hudRomanNumerals=["","I","II","III","IV","V","VI","VII","VIII","IX","X"];
// TerjeCore DisplayBadge: counters and Roman numerals, no text on DEFAULT.
export function hudBadgeText(type,value){
  if(type==="COUNTER")return String(Math.max(0,Math.min(999,Math.trunc(value))));
  if(type==="LEVELED")return hudRomanNumerals[value]||"";
  return "";
}
// Current medical level getters clamp to III. Counter ranges use representative
// displayed values rather than enumerating every possible wound count.
export function hudDisplayRows(icon){
  if(icon.type==="LEVELED")return [1,2,3].map(value=>({value,label:hudBadgeText(icon.type,value)}));
  if(icon.type==="COUNTER"&&icon.hud_color?.rule==="threshold"){
    const max=icon.hud_color.warning_max;
    return [{value:1,label:"1–"+max},{value:max+1,label:(max+1)+"+"}];
  }
  if(icon.type==="COUNTER")return [{value:1,label:"Any count"}];
  return [{value:1,label:"Active"}];
}

// Use the same strength/timer pair as the item page. A Value is never seconds.
export function treatmentEffect(raw,property){
  const mapping=effects.find(([, ,strength,time])=>property && (property===strength||property===time));
  if(!mapping)return null;
  const effect=itemEffects(raw).find(e=>e.id===mapping[0]);
  if(!effect||!Number.isFinite(effect.seconds)||effect.seconds<=0)return null;
  if(mapping[2]&&(!Number.isFinite(effect.level)||effect.level<=0))return null;
  return effect;
}

// Mind notifier levels describe the remaining reserve, not a required
// medicine strength. Estimate restoration during one configured effect,
// without other gains/losses or active perk bonuses.
export function mindRecovery(range,strength,seconds,defaults){
 const {min,max,max_inclusive}=range;
 const base=defaults.medicated_per_second;
 if(![min,max,base,seconds].every(Number.isFinite)||min<0||max>100||min>max||base<0||seconds<=0||!Number.isInteger(strength)||strength<1||strength>3)throw Error("Invalid mind recovery inputs");
 const rate=base*(strength+1),gain=rate*seconds;
 const minAfter=Math.min(100,min+gain),maxAfter=Math.min(100,max+gain);
 return {rate,gain,minAfter,maxAfter,maxAfterInclusive:!!max_inclusive||max+gain>100,
  minSeconds:rate>0?(100-max)/rate:null,maxSeconds:rate>0?(100-min)/rate:null,
  fullRecovery:minAfter>=100?"all":maxAfter>=100&&(max+gain>100||max_inclusive)?"some":"none"};
}

// Estimate continuous medicine coverage using the pinned modifier's nominal
// fixed tick, including changing integer disease levels and concurrent growth.
// This excludes further exposure, existing timers, perks and real tick jitter.
export function recoveryTime(model,start,strength){
 const {kind,max,tick,decay}=model;
 if(![start,max,tick,decay].every(Number.isFinite)||start<0||start>max||tick<=0||decay<=0)throw Error("Invalid recovery inputs");
 if(["influenza","rabies","poison","biohazard","radiation"].includes(kind)&&(!Number.isInteger(strength)||strength<1||strength>3))throw Error("Invalid medicine strength");
 let value=start,elapsed=0;
 for(let n=0;value>1e-9&&n<100000;n++){
  const before=value;
  value=recoveryStep(model,value,strength??1);
  elapsed+=tick;
  // For these models, a stationary/increasing value cannot cross downwards
  // under unchanged assumptions. Report no clearance rather than a huge time.
  if(value>=before&&value>0)return null;
 }
 return value<=1e-9?elapsed:null;
}
export function treatmentCoverage(model,range,strength,seconds){
 if(!Number.isFinite(seconds)||seconds<=0||!range||range.min>range.max)throw Error("Invalid treatment coverage inputs");
 const low=range.min,high=range.max_inclusive===false?Math.max(low,range.max-1e-7):range.max;
 const minSeconds=recoveryTime(model,low,strength),maxSeconds=recoveryTime(model,high,strength);
 return {minSeconds,maxSeconds,minApplications:minSeconds===null?null:Math.ceil(minSeconds/seconds),maxApplications:maxSeconds===null?null:Math.ceil(maxSeconds/seconds)};
}

// Energy-drink rates are not medicine tiers. The config specifies time per
// consumed ml. This is a continuous-rate estimate, not a tick-exact simulation.
export function sleepDrinkEstimate(raw,ml,range,defaults){
 const rate=raw.medSleepingIncrementValue,secondsPerMl=raw.medSleepingIncrementTimeSec;
 const loss=defaults.awake_loss_per_second,max=defaults.max_reserve;
 if(![rate,secondsPerMl,ml,range.min,range.max,loss,max].every(Number.isFinite)||rate<=0||secondsPerMl<=0||ml<=0||loss<0||range.min<0||range.max>max||range.min>range.max)throw Error("Invalid energy drink inputs");
 const seconds=secondsPerMl*ml,netRate=rate-loss,gain=netRate*seconds;
 const clamp=v=>Math.max(0,Math.min(max,v));
 const minAfter=clamp(range.min+gain),maxAfter=clamp(range.max+gain);
 const perMl=netRate*secondsPerMl;
 return {rate,secondsPerMl,seconds,netRate,gain,minAfter,maxAfter,maxAfterInclusive:!!range.max_inclusive||range.max+gain>max,
  minMl:perMl>0?(max-range.max)/perMl:null,maxMl:perMl>0?(max-range.min)/perMl:null};
}
export function sleepEffectStack(active,incoming){
 if(![active.rate,active.seconds,incoming.rate,incoming.seconds].every(Number.isFinite)||active.rate<0||incoming.rate<=0||incoming.seconds<=0)throw Error("Invalid sleep effect");
 if(incoming.rate>active.rate)return {...incoming};
 if(incoming.rate===active.rate)return {rate:active.rate,seconds:active.seconds+incoming.seconds};
 return {...active};
}

export function sharedEffectItems(item,entries){
  const channels=item.pharmacology?.channels || [];
  return entries.filter(other=>other.id!==item.id && other.scope!==0 &&
    other.presentation?.kind!=="technical_base" &&
    other.pharmacology?.channels.some(id=>channels.includes(id)));
}


// One nominal update. Zero strength means no medicine, including the
// unusual poison comparison at integer level zero. See W20 audit.
export function recoveryStep(model,value,strength,warm=true){
 const {kind,max,tick,decay,growth=0,growthThreshold=0,warmThreshold,warmFactor,medicineMultiplier=1}=model;
 if(value<=0)return 0;
  switch(kind){
   case "influenza":
    if(warm&&value<warmThreshold)value-=warmFactor*decay*tick;
    else if(value>growthThreshold)value+=growth*tick;
    if(strength>0&&strength>=Math.trunc(value))value-=(strength-Math.trunc(value)+1)*decay*tick;
    break;
   case "rabies":
    if(value>growthThreshold)value+=growth*tick;
    if(strength>0&&strength>=Math.trunc(value))value-=(strength-Math.trunc(value)+1)*decay*tick;
    break;
   case "poison": {
    const level=Math.trunc(value);
    value-=decay*tick;
    if(strength>=level)value-=(strength-level+1)*decay*medicineMultiplier*tick;
    break;
   }
   case "biohazard":value-=decay*(1+strength*medicineMultiplier)*tick;break;
   case "sepsis":case "zvirus":value+=(growth-(strength?decay:0))*tick;break;
   case "radiation":value-=(strength?(strength-Math.trunc(value)+1)*decay:model.naturalDecay)*tick;break;
   case "hematoma":case "concussion":value-=(strength?decay:model.naturalDecay)*tick;break;
   default:throw Error("Unknown recovery model");
  }
  return value<1e-10?0:Math.min(max,value);
}

// Apply a single accepted consumption event to one catalogue timer.
// Missing inputs and channels with unresolved conversions fail closed.
export function previewTimer(rules,item,id,state){
 const rule=rules.channels[id],raw=item.raw_config,route=rules.routes[item.pharmacology.route];
 const {amount,seconds,strength,pharmac,perks,modules}=state;
 if(!rule?.timer_preview||!route||!modules?.includes(rule.module)||!Array.isArray(perks)||
    ![amount,seconds,strength,pharmac].every(Number.isFinite)||amount<=0||seconds<0||
    strength<0||pharmac<0||(route.amount!=null&&amount!==route.amount)||!(raw[rule.time]>0))return null;
 let level=rule.strength?raw[rule.strength]:1;
 if(!(level>0))return null;
 if(rule.level_perk&&perks.includes(rule.level_perk)&&level<3)level++;
 if(rule.strength&&level<strength)return {seconds,strength};
 const added=raw[rule.time]*amount*(1+pharmac);
 if(rule.mode==="replace")return {seconds:added,strength:level};
 const cap=Math.trunc(raw[rule.cap_key]);
 return {seconds:Math.min(cap>0?cap:1800,seconds+added),strength:id==="hemostasis"?Math.min(1,level):level};
}

export function overdoseClearance(load,decay=.0015,intoxicres=0){
 if(![load,decay,intoxicres].every(Number.isFinite)||load<0||load>5||decay<0||intoxicres<0)throw Error("Invalid overdose inputs");
 const rate=decay*(1+intoxicres);
 const ticks=points=>Math.ceil(points/(rate*.5)-1e-10);
 return {hiddenAt:load<1?0:rate?Math.floor((load-1)/(rate*.5)+1e-10)*.5+.5:null,
  clearedAt:load===0?0:rate?ticks(load)*.5:null};
}
