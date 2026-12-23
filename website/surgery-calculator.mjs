import {surgeryTiles} from "./calculator-tiles.mjs";
import {surgerySkills} from "./surgery-skills.mjs";
import {attemptLimit,surgeryPlan,woundLimit} from "./surgery-plan.mjs";

export function surgeryCalculator(initial, initialProcedure, context){
 const {tools,skillData,medicalSkills,el,add,uiIcon,pct,duration}=context;
 let tool=tools.find(t=>t.id===initial)??tools.find(t=>t.id==="TerjeSurgicalKit"), procedure=initialProcedure;
 const counts={bullet:1,stab:1};
 const card=el("section",undefined,"calculator surgery-calculator");
 const output=el("div",undefined,"calc-results");
 output.setAttribute("aria-live","polite");
 const skills=surgerySkills(skillData,medicalSkills,procedure,update);
 const tiles=surgeryTiles({...context,onTool(id){
   if(id===tool.id)return;
   tool=tools.find(t=>t.id===id);
   resetAttempts();
 },onProcedure(id){
   procedure=id;
   skills.setProcedure(id);
   update();
 }});

 function counter(){
   const input=el("input");
   input.type="number";
   input.min="0";
   input.step="1";
   input.max=String(woundLimit.bullet);
   input.inputMode="numeric";
   return input;
 }
 const wounds=counter();
 const woundName=el("span");
 const woundLabel=add(el("label",undefined,"wound-count"),woundName,wounds);
 const bandages=el("div",undefined,"bandage-counts");
 const pools=["clean","dirty"].map(kind=>{
   const input=counter();
   input.value="0";
   input.required=true;
   const badge=el("span");
   const label=kind==="clean"?"Clean bandages":"Dirty bandages";
   input.setAttribute("aria-label",label);
   bandages.append(add(el("label",label,"wound-count"),badge,input));
   input.addEventListener("input",update);
   return {input,badge,kind};
 });
 const attempts=el("input"), available=el("span");
 attempts.type="range";
 attempts.min="0";
 const supplies=add(el("label",undefined,"attempt-control"),
   add(el("span",undefined,"range-head"),el("span","Available attempts"),available),attempts);
 wounds.addEventListener("input",()=>{
   counts[procedure]=wounds.valueAsNumber;
   update();
 });
 attempts.addEventListener("input",update);

 function metric(label,value,prob,primary=false){
   const row=add(el("div",undefined,"result"+(primary?" primary-result":"")),el("small",label),el("div",value,"metric"));
   if(prob!==undefined){
     const bar=el("progress");
     bar.className="meter";
     bar.max=1;
     bar.value=prob;
     bar.setAttribute("aria-label",label);
     row.append(bar);
   }
   return row;
 }
 function update(){
   const flag=procedure==="internal", stab=procedure==="stab";
   const count=flag?1:counts[procedure];
   woundName.textContent=stab?"Open stab wounds":"Retained bullets";
   bandages.hidden=!stab;
   let total=count;
   if(stab)for(const {input,badge,kind} of pools){
     const value=Number(input.value);
     total+=value;
     badge.replaceChildren(...(input.checkValidity()&&Number.isInteger(value)?[tiles.bandageBadge(kind,value)]:[]));
   }
   woundLabel.hidden=flag;
   if(!flag && !Object.is(wounds.valueAsNumber,count))wounds.value=Number.isFinite(count)?String(count):"";
   const n=Number(attempts.value);
   available.textContent=n+" / "+attempts.max;
   const valid=flag || (wounds.checkValidity() && Number.isInteger(count));
   tiles.update(tool.id,procedure,valid?count:undefined);
   if(!valid || (stab && pools.some(({input})=>!input.checkValidity() || !Number.isInteger(Number(input.value))))){
     output.replaceChildren(el("p","Enter a whole number from 0 to "+wounds.max+" for each counter."));
     return;
   }
   const {rank,speed}=skills.tiers();
   const v=surgeryPlan(tool,procedure,rank,speed,n,total);
   const grid=el("div",undefined,flag?"result-grid":"result-grid counted-results");
   const probability=p=>p>0&&p<0.0005?"<0.1%":p<1&&p>0.9995?">99.9%":pct(p);
   grid.append(metric(flag?"Clear injury":"Treat all wounds ("+total+")",probability(v.complete),v.complete,true));
   if(!flag)grid.append(metric("Expected wounds left",v.expectedRemaining.toFixed(2)));
   grid.append(metric("Success per attempt",probability(v.p),v.p),
     metric("Failure per attempt",probability(1-v.p),1-v.p),
     metric("At least one success in "+n+" rolls",probability(v.atLeastOne),v.atLeastOne),
     metric("Expected successes in "+n+" rolls",v.expected.toFixed(2)),
     metric("Time per attempt",duration(+v.seconds.toFixed(2))),
     metric("Time for all attempts",duration(+v.maxSeconds.toFixed(2))),
     metric("Expected attempts used",v.expectedAttempts.toFixed(2)),
     metric("Expected time",duration(+v.expectedSeconds.toFixed(2))));
   const capacity=tool.id==="TerjeSurgicalTool_ColorBase"?"One use assumed from bowl configuration.":
     tool.resources.full_attempts==null?"Capacity unknown. The slider maximum is illustrative.":attempts.max+" attempts at full capacity.";
   output.replaceChildren(grid);
   if(v.insufficient)output.prepend(el("strong","Insufficient supplies even if every attempt succeeds.","supply-warning"));
   if(!total)output.prepend(el("strong","No wounds to treat."));
   const units=value=>value+(Number(value)===1?" unit":" units");
   output.append(el("p",capacity+" Each completed attempt costs "+units(v.cost)+", even on failure. Expected use is "+units(v.expectedSupplies.toFixed(2))+" of the "+units(v.maxSupplies)+" available.","calc-capacity"),
     el("p","Expected use and time stop when treatment finishes or supplies run out. Roll totals assume all attempts are made. Each success "+(flag?"clears the internal injury.":procedure==="stab"?"removes one eligible wound or ordinary bandage.":"removes one bullet.")),
     el("p","Upstream defaults, independent rolls and unchanged perks. Server settings may vary. Excludes mixed injuries, pain, damage and infection. These estimates do not predict survival."));
 }
 function resetAttempts(){
   attempts.max=String(attemptLimit(tool));
   attempts.value=String(tool.resources.full_attempts??1);
   update();
 }
 const controls=add(el("div",undefined,"surgery-controls"),
   el("h4","Injury"),tiles.wounds,woundLabel,bandages,el("h4","Equipment"),tiles.equipment,supplies,skills.element);
 card.append(add(el("div",undefined,"calc-header"),uiIcon("tools"),el("h3","Surgery calculator")),
   add(el("div",undefined,"calc-layout"),controls,output));
 resetAttempts();
 return card;
}
