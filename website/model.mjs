export const effects = [
["Antibiotic","medAntibioticLevel","medAntibioticTimeSec"],["Pain relief","medPainkillerLevel","medPainkillerTimeSec"],["Antipoison","medAntipoisonLevel","medAntipoisonTimeSec"],["Anti-biohazard","medAntibiohazardLevel","medAntibiohazardTimeSec"],["Antisepsis",null,"medAntisepsisTimeSec"],["Rabies treatment","medRabiesAntibioticLevel","medRabiesAntibioticTimeSec"],["Concussion recovery",null,"medConcussionHealTimeSec"],["Hematoma recovery",null,"medHematomaHealTimeSec"],["Hemostasis","medBloodHemostaticValue","medBloodHemostaticTimeSec"],["Blood regeneration","medBloodRegenValue","medBloodRegenTimeSec"],["Adrenaline",null,"medAdrenalinTimeSec"],["Antidepressant","medAntidepresantLevel","medAntidepresantTimeSec"],["Health regeneration",null,"medHealthgainTimeSec"],["Zombie virus antidote",null,"medZAntidotTimeSec"],["Influenza vaccine",null,"medInfluenzaVacineTimeSec"],["Rabies vaccine",null,"medRabiesVacineTimeSec"],["Zombie virus vaccine",null,"medZVirusVacineTimeSec"],["Anti-radiation (runtime pending)","medAntiradLevel","medAntiradTimeSec"]];
export function itemEffects(raw={}){return effects.filter(([,level,time])=>(level&&raw[level]>0)||(time&&raw[time]>0)).map(([name,level,time])=>({name,level:level?raw[level]??null:null,seconds:time?raw[time]??null:null}));}
export function searchRecords(records,query){const words=query.trim().toLowerCase().split(/\s+/).filter(Boolean);return records.filter(r=>words.every(w=>r.searchText.toLowerCase().includes(w)));}
export const rankValues=[0,.1,.2,.3,.5,.75,1];
export const speedValues=[0,.05,.1,.2,.3,.5,.75];
export function surgery(tool,procedure,rank,speed,attempts){if(!Number.isInteger(rank)||rank<0||rank>6||!Number.isInteger(speed)||speed<0||speed>6||!Number.isInteger(attempts)||attempts<0)throw Error("Invalid calculator inputs");const row=tool.procedures[procedure];if(!row)throw Error("Unknown procedure");const p=row.base_success+(1-row.base_success)*rankValues[rank];return {p,seconds:Math.max(1,row.base_seconds*(1-speedValues[speed])),atLeastOne:1-(1-p)**attempts,expected:attempts*p};}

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
  const minSeconds=low/rate,maxSeconds=high/rate;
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
