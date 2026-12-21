import {previewTimer,recoveryStep,sleepEffectStack} from "./model.mjs";

const clamp=(v,max=1,min=0)=>Math.max(min,Math.min(max,v));
const channels={
 influenza:["Influenza","antibiotic"],food_poisoning:["Poison","antipoison"],
 biohazard:["Biohazard","anti_biohazard"],sepsis:["Sepsis","antisepsis"],
 rabies:["Rabies","rabies_treatment"],z_virus:["ZVirus","zombie_antidote"],
 hematoma:["Hematomas","hematoma_recovery"],concussion:["Contusion","concussion_recovery"],
 radiation:["Radiation","anti_radiation"],mind:["Mind","antidepressant"],
 sleep:["Sleeping","sleep_accumulation"],overdose:["Overdose",null],pain:["Pain","painkiller"]
};
const patientKeys=new Set(["immunity","med:pharmac","med:expantib","med:anestlog",
 ...["coldres","rabres","ftwarm","biohzres","poisonres","hematomrec","resdiseasesmod",
     "radregen","lowpain","intoxicres","fsleep","irnmind"].map(k=>"immunity:"+k)]);
const check=ok=>{if(!ok)throw RangeError("Invalid treatment input")};
const radiationKey=/^Radiation\.(CommonDecPerSec|MedsDecPerSec|Buffer(CommonDecPerSec|MedsDecPerSec|(Light|Heavy|Critical)Disease(Thrshld|Increment)))$/;
const positive=v=>Number.isFinite(v)&&v>=0;
const empty={strength:0,seconds:0};

// Pass the existing JSON documents. Settings overrides use registered identifiers.
export function treatmentEngine({catalog,conditions,injuries,settings}){
 const items=new Map(catalog.entries.map(i=>[i.id,i]));
 const records=new Map([...conditions.entries,...injuries.entries].map(c=>[c.id,c]));
 const defaults=Object.fromEntries(settings.entries.map(e=>[e.id,e.default]));
 function run({id,start,seconds,doses=[],exposure=0,buffer=0,overdose=0,shock=null,
               patient={},initialEffect=null,overrides={},modules=["TerjeMedicine","TerjeRadiation"],
               warm=true,rest="awake",injury=0}){
  check(Object.hasOwn(channels,id)&&Number.isInteger(seconds)&&seconds>0&&seconds<=86400);
  const [name,channel]=channels[id],record=records.get(id);
  check(Array.isArray(modules));
  const cfg={...defaults,...overrides};
  const med=k=>cfg["Medicine."+k],rad=(k,d)=>cfg["Radiation."+k]??d;
  const module=id==="radiation"?"TerjeRadiation":"TerjeMedicine";
  const enabled=modules.includes(module)&&med((name==="Poison"?"Posion":name)+"Enabled")!==false;
  const odEnabled=modules.includes("TerjeMedicine")&&med("OverdoseEnabled");
  const limits={sepsis:5,pain:5,overdose:5,sleep:record.sleep_recovery?.max_reserve,mind:100,hematoma:med("HematomasMaxCount")};
  const max=limits[id]??record.recovery_calculator.max;
  check(positive(start)&&start<=max&&positive(buffer)&&buffer<=5000&&positive(overdose)&&overdose<=5&&positive(exposure));
  check((shock===null||positive(shock))&&["awake","normal","comfortable","unconscious"].includes(rest)&&[0,1,2,3].includes(injury));
  for(const [key,v] of Object.entries(overrides)){
   check((Object.hasOwn(defaults,key)||radiationKey.test(key))&&
    (typeof defaults[key]==="boolean"?typeof v==="boolean":positive(v)));
  }
  check(Object.keys(patient).every(k=>patientKeys.has(k)));
  check(typeof warm==="boolean"&&Array.isArray(doses));
  check((!exposure||id!=="overdose")&&(!buffer||id==="radiation"));
  check(!injury||id==="pain");
  const unknown=Object.keys(patient).filter(k=>patient[k]==null);
  const assumptions=["Nominal ticks, successful delivery, damage allowed, no vaccines",
   "Omitted patient bonuses assumed inactive. No survival prediction."];
  if(!enabled||unknown.length)return {status:enabled?"unknown":"disabled",id,unknown,assumptions};
  for(const v of Object.values(patient))check(positive(v));
  const perk=k=>patient["immunity:"+k]??0;
  const immunity=patient.immunity??0;
  check(immunity>=0&&immunity<=1);
  const perks=["expantib","anestlog"].filter(k=>patient["med:"+k]>0);
  const pharm=patient["med:pharmac"]??0;
  const model={...record.recovery_calculator,max};
  if(id==="sepsis")Object.assign(model,{kind:"sepsis",tick:.5});
  if(model.growth!=null||id==="sepsis"){
   const floor=id==="influenza"?0:id==="z_virus" ? .35 : .2;
   const resist=id==="influenza"?perk("coldres"):id==="rabies"?perk("rabres"):0;
   model.growth=med(name+"IncPerSec")*clamp(1-immunity,1,floor)*(1-clamp(resist));
  }
  if(model.kind)model.decay=med(name+"DecPerSec");
  if(id==="influenza"){
   model.warmThreshold=med("InfluenzaImmunityHealThreshold")*(1+perk("ftwarm"));
   model.warmFactor=med("InfluenzaDefaultImmunityStrength");
   model.decay*=1+perk("ftwarm");
  }
  if(id==="food_poisoning"||id==="biohazard"){
   model.medicineMultiplier=med(name+"AntidoteHealMultiplier");
   model.decay*=1+perk(id==="biohazard"?"biohzres":"poisonres");
  }
  if(id==="hematoma"){
   model.decay=med("HematomasHealMedsModifier")*(1+perk("hematomrec"));
   model.naturalDecay=med("HematomasHealCommonModifier")*(1+perk("hematomrec"));
  }
  if(id==="concussion"){
   model.naturalDecay=model.decay;
   model.decay*=med("ContusionHealModifier");
  }
  if(id==="radiation"){
   const mult=(1+perk("resdiseasesmod"))*(1+perk("radregen"));
   model.naturalDecay=rad("CommonDecPerSec",model.naturalDecay)*mult;
   model.decay=rad("MedsDecPerSec",.003)*mult;
  }
  const dt=model.tick??(id==="pain" ? .3 : id==="overdose" ? .5 : 1);
  const reserve=id==="mind"||id==="sleep";
  const timers={},warnings=new Set(),direct={Health:0,Blood:0,Shock:0,Water:0,Energy:0};
  if(initialEffect){
   const {strength,seconds}=initialEffect;
   check(channel&&positive(seconds)&&positive(strength)&&strength>0);
   if(id!=="sleep")check(Number.isInteger(strength)&&strength<=(catalog.pharmacology.channels[channel].strength?3:1));
   timers[channel]={strength,seconds};
  }
  let value=start,od=odEnabled?(id==="overdose"?start:overdose):0;
  let peak=od,damage=0,rolls=0,firstHidden=null,fullAt=null,used=0,suppressed=false;
  if(id==="sleep"&&rest!=="awake"&&rest!=="unconscious"){
   warnings.add("Assumes permitted sleep whenever the drink is inactive. Fullness, temperature and wound gates are external.");
  }
  let painLevel=null;
  const hud=()=>reserve?record.notifier_levels.find(l=>value>=l.min&&
    (value<l.max||l.max_inclusive&&value===l.max))?.level:
    id==="pain"&&painLevel!==null?painLevel:id==="hematoma"?Math.ceil(value):id==="concussion"?Number(value>1):Math.max(0,Math.min(3,Math.trunc(value)-(id==="pain"&&perk("lowpain")>0?1:0)));
  function observe(t){
   if((reserve?hud()===1:hud()===0)&&firstHidden===null)firstHidden=t;
   if(value===(reserve?max:0)&&(!buffer||id!=="radiation"))fullAt??=t;
   else fullAt=null;
  }
  function consume({itemId,amount}){
   const item=items.get(itemId);
   check(item&&positive(amount)&&amount>0);
   const raw=item.raw_config,route=catalog.pharmacology.routes[item.pharmacology.route];
   check(route&&(route.amount==null||route.amount===amount));
   used+=amount;
   for(const stat of Object.keys(direct))direct[stat]+=(raw["terjeAdd"+stat]??0)*amount;
   if(shock!==null)shock=clamp(shock+(raw.terjeAddShock??0)*amount,100);
   if(odEnabled)od=clamp(od+(raw.overdosedIncrement??0)*amount,5);
   peak=Math.max(peak,od);
   if(id==="overdose")value=od;
   if(id==="pain"&&raw.medPainSet>0)value=clamp(raw.medPainSet,max);
   for(const [target,key] of [["food_poisoning","medFoodPoisonIncrement"],["biohazard","biohazardIncrement"]]){
    if(raw[key]>0){
     if(id===target)value=clamp(value+raw[key]*amount,max);
     else warnings.add(key+" also applies");
    }
   }
   for(const key of item.pharmacology.channels){
    const rule=catalog.pharmacology.channels[key];
    if(!modules.includes(rule.module))continue;
    if(key.endsWith("_vaccine")||key==="internal_immunity")warnings.add("Immunity and vaccination changes excluded");
    if(key!==channel&&key!=="sleep_reduction"){
     warnings.add(key+" outside target calculation");
     continue;
    }
    const active=timers[key]??empty;
    if(rule.mode==="compare_rate"){
     const next=sleepEffectStack({rate:active.strength,seconds:active.seconds},
      {rate:raw[rule.strength],seconds:raw[rule.time]*(key==="sleep_reduction"?1:amount)});
     timers[key]={strength:next.rate,seconds:next.seconds};
    }else{
     const next=previewTimer(catalog.pharmacology,item,key,{...active,amount,pharmac:pharm,perks,modules});
     if(next)timers[key]=next;
     if(!next||key!==channel)warnings.add(key+" outside target calculation");
    }
   }
  }
  const events=new Map();
  for(const d of doses){
   check(Number.isInteger(d.at*10)&&d.at>=0&&d.at<seconds);
   if(!events.has(d.at*10))events.set(d.at*10,[]);
   events.get(d.at*10).push(d);
  }
  // At a boundary, finish the previous interval before applying new events.
  for(let n=0;n<=seconds*10;n++){
   if(n&&n%5===0&&od>0){
    od=Math.max(0,od-med("OverdoseDecPerSec")*(1+perk("intoxicres"))*.5);
    if(od<1e-10)od=0;
    if(od>2+1e-10&&(shock===null||shock>50)&&med("OverdoseUnconsciousChance")>0)rolls++;
    if(od>3+1e-10)damage+=(od-3)*med("OverdoseCriticalDmgMultiplier")*.5;
   }
   if(n&&n%(dt*10)===0){
    const active=timers[channel]??empty;
    let strength=active.strength;
    if(id==="overdose")value=od;
    else if(id==="sleep"){
     const boost=active.seconds>dt?strength:0,loss=timers.sleep_reduction;
     const gross=rest==="unconscious"?med("SleepingIncUnconscin"):
      boost||rest==="awake"?0:med(rest==="normal"?"SleepingIncCommon":"SleepingIncComfort");
     value+=boost-(loss?.seconds>dt?loss.strength:0)+gross*(1+perk("fsleep"))-med("SleepingDecPerSecCommon")-exposure;
    }else if(id==="mind"){
     const restore=strength?med("MindRestoreMedsPerSec")*(strength+1):med("MindRestoreCommonPerSec");
     value+=restore*(1+perk("irnmind"))-exposure*med("MindDegradationModifier")*(1-clamp(perk("irnmind")));
    }else if(id==="pain"){
     value+=exposure*dt;
     if(injury&&value<injury+.1)value=injury+.2;
     painLevel=null;
     const level=painLevel=hud();
     suppressed=level>0&&strength>=level;
     value-=med("PainDecLevel"+level)*(1+immunity)*dt;
    }else{
     if(id==="radiation"){
      buffer=clamp(buffer+exposure,5000);
      if(buffer>0){
       buffer=Math.max(0,buffer-(strength?rad("BufferMedsDecPerSec",1)*strength:rad("BufferCommonDecPerSec",.1)));
       for(const [tier,threshold,limit,inc] of [["Critical",1500,Infinity,.05],["Heavy",500,2.5,.015],["Light",100,1.5,.005]]){
        if(buffer>rad("Buffer"+tier+"DiseaseThrshld",threshold)){
         if(value<limit)value+=rad("Buffer"+tier+"DiseaseIncrement",inc);
         break;
        }
       }
      }
     }else value+=exposure*dt;
     value=recoveryStep(model,value,strength,warm);
    }
    value=clamp(value,max);
    // Level setters retain a zero-time level until the next update reads it.
    for(const key of [channel,...(id==="sleep"?["sleep_reduction"]:[])]){
     const a=timers[key];
     if(!a)continue;
     const retain=catalog.pharmacology.channels[key].strength&&id!=="sleep";
     if(a.seconds<=0||(!retain&&a.seconds<=dt))delete timers[key];
     else a.seconds=Math.max(0,a.seconds-dt);
    }
   }
   for(const d of events.get(n)??[])consume(d);
   if(n===0||events.has(n)||n%(dt*10)===0)observe(n/10);
  }
  if(id==="pain"&&injury)fullAt=null;
  const reason=fullAt!==null?null:id==="pain"&&injury?"Injury keeps restoring pain":
   exposure?"Ongoing exposure or loss":id==="overdose"&&!med("OverdoseDecPerSec")?"Overdose decay is zero":
   id==="radiation"&&buffer?"Accumulated radiation remains":
   ["influenza","rabies"].includes(id)&&value>=4?"Hidden load exceeds strength III":
   "Target not reached within the simulated time";
  return {id,status:reason?"incomplete":"recovered",reason,seconds,value,hud:hud(),buffer,
   firstHidden,fullAt,applications:doses.length,consumed:used,active:timers[channel]??null,
   mode:id==="pain"?"symptom relief":doses.length?"scheduled":initialEffect?"existing effect":"untreated",suppressed,
   overdose:{value:od,peak,damage,possibleRolls:rolls,rollChance:med("OverdoseUnconsciousChance")*.5},
   direct,warnings:[...warnings],assumptions};
 }
 return input=>({...run(input),natural:input.doses?.length||input.initialEffect?run({...input,doses:[],initialEffect:null}):null});
}

// One second, one wound family. Apply clean losses before conversion,
// dirty losses after it. The shared progress survives a count decrement.
export function woundTick(state,settings,{whealing=0,thkblood=0,hemostatic=0}={}){
 let {family,clean,dirty,age=0,progress=0}=state;
 check(["Bandaged","Suture","SutureBandaged"].includes(family)&&
  [clean,dirty].every(n=>Number.isSafeInteger(n)&&n>=0)&&[age,progress,whealing,hemostatic].every(positive)&&Number.isFinite(thkblood));
 if(family!=="Bandaged"&&!settings["Medicine.SuturesEnabled"])return {...state,status:"disabled"};
 const type=family==="Bandaged"?"Bandage":family;
 const get=k=>{const v=settings["Medicine."+k];check(positive(v));return v};
 const dirtyAfter=get("CleanToDirty"+type+"Time");
 const original=clean;
 if(clean&&dirtyAfter>0&&++age>dirtyAfter){clean--;dirty++;age=0;}
 const loss=stat=>get("Clean"+family+"Wounds"+stat+"Lose")*original+get("Dirty"+family+"Wounds"+stat+"Lose")*dirty;
 const healthLoss=loss("Health"),bloodLoss=loss("Blood")*clamp(1+thkblood,1,.1)/(1+clamp(hemostatic));
 if(clean||dirty){
  progress+=(1+whealing)*(clean?1:get("Dirty"+type+"WoundsHealModifier"));
  if(progress>get(family+"WoundsHealTime")){
   if(clean)clean--;else dirty--;
  }
 }else progress=0;
 return {family,clean,dirty,age,progress,healthLoss,bloodLoss,status:clean||dirty?"open":"healed"};
}

// Vanilla regeneration and other losses are caller-supplied rates, per second.
export function bloodBalance({vanilla,otherLoss,woundLoss,medicine=0,bloodreg=0},settings){
 const common=settings["Medicine.BloodRegenCommonModifier"],meds=settings["Medicine.BloodRegenMedsModifier"];
 check([vanilla,otherLoss,woundLoss,medicine,bloodreg,common,meds].every(positive));
 return vanilla*common*(1+bloodreg)+medicine*meds-woundLoss-otherLoss;
}

// Snapshot of an already eligible intervention, separate from action gates.
export function revival({health,blood,knockout,action,adrenaline=false},settings){
 check(positive(health)&&positive(blood)&&typeof knockout==="boolean"&&["CPR","Adrnl","Defib","none"].includes(action));
 const get=k=>settings["Medicine."+k];
 if(!get("EnableMedicalComa"))return {status:"disabled"};
 const critical=()=>health<15||blood<3000;
 const normal=!get("EnableKnockoutToComa");
 let shockRequest=0;
 if(!normal&&knockout&&get("KnockoutReviveBy"+action)&&(action!=="Adrnl"||get("AdrenalinEnabled"))){
  if(action==="CPR"){
   if(health<30)health++;
   if(blood<3500)blood+=10;
  }else{
   health=Math.max(30,health);
   blood=Math.max(3500,blood);
   shockRequest=100;
  }
 }
 return {health,blood,shockRequest,critical:critical(),forceZeroShock:critical()&&(!normal||!adrenaline)};
}
