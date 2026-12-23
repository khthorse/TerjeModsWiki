import {integerCounter} from "./calculator-counter.mjs";
import {capacityLabel,equipmentChoice,surgeryTiles} from "./calculator-tiles.mjs";
import {surgerySkills} from "./surgery-skills.mjs";
import {attemptLimit,supplyPlan,surgeryPlan,woundLimit} from "./surgery-plan.mjs";

export function surgeryCalculator(initial, initialProcedure, context){
 const {tools,skillData,medicalSkills,el,add,uiIcon,pct,duration}=context;
 let tool=tools.find(t=>t.id===initial)??tools.find(t=>t.id==="TerjeSurgicalKit"), procedure=initialProcedure;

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

 function counter(label,value=1){
   const field=integerCounter(el,{label,value,max:woundLimit.bullet,onChange:update});
   field.node.className+=" wound-count";
   return field;
 }
 const wounds={bullet:counter("Retained bullets"),stab:counter("Open stab wounds")};
 const bandages=el("div",undefined,"bandage-counts");
 const pools=["clean","dirty"].map(kind=>{
   const field=counter(kind==="clean"?"Clean bandages":"Dirty bandages",0);
   const badge=el("span");
   field.title.append(badge);
   bandages.append(field.node);
   return {field,badge,kind};
 });
 const attempts=integerCounter(el,{label:"Available attempts",max:attemptLimit(tool),value:0,onChange:update});
 attempts.node.className+=" attempt-control";
 const equipmentInfo=el("p");
 const manual=integerCounter(el,{label:"Observed attempts per full sewing kit (optional)",min:1,
   max:Number.MAX_SAFE_INTEGER,optional:true,onChange:update});
 const target=el("select");
 for(const percent of [90,95,99]){
   const option=el("option",percent+"%");
   option.value=String(percent);
   target.append(option);
 }
 target.value="95";
 target.addEventListener("change",update);
 const comparison=el("div",undefined,"supply-comparison");
 comparison.setAttribute("aria-live","polite");
 const rows=tools.map(item=>{
   const choice=equipmentChoice(item,context.items,context.appearanceOptions,context.thumbnailImage);
   const preview=el("span",undefined,"treatment-candidate-thumb");
   const fallback=()=>preview.replaceChildren(el("small","No image"));
   if(choice.image){
     choice.image.addEventListener("error",fallback,{once:true});
     preview.append(choice.image);
   }else fallback();
   const values=el("div",undefined,"supply-values");
   comparison.append(add(el("div",undefined,"supply-row"),preview,el("strong",choice.label),values));
   return (rank,speed,total)=>{
     const observed=item.resources.full_attempts==null;
     const capacity=observed?manual.value:null;
     const v=supplyPlan(item,procedure,rank,speed,total,Number(target.value)/100,capacity);
     const stat=(label,value)=>add(el("div"),el("small",label),el("strong",value));
     values.replaceChildren(stat("Full item",capacity?capacity+" attempts (manual)":capacityLabel(item)),
       stat("Per attempt",pct(v.p)),stat("Attempts",v.reason??String(v.attempts)),
       stat("Whole items",v.reason?"—":v.items===null?"Unknown":String(v.items)));
   };
 });
 const source=el("a","Surgery sources and assumptions");
 source.href="https://github.com/khthorse/TerjeModsWiki/blob/main/research/equipment-surgery.md";
 const planner=add(el("section",undefined,"supply-planner"),el("h3","How many kits do I need?"),
   el("p","Choose a chance of clearing every target. Each row uses full items of one type. It ignores current stock and refills. A single success treats only one target. Any roll below 100% can fail, so no finite supply guarantees completion."),
   add(el("label","Chance to finish "),target),manual.node,comparison,
   add(el("details"),el("summary","How the comparison works"),
     el("p","For w targets and success chance p, find the fewest independent attempts n with P(Binomial(n, p) ≥ w) at least your goal. Divide by attempts per full item and round up. You may stop earlier. The search stops at one billion attempts. A bowl counts as one attempt assuming it has no quantity. Sewing capacity depends on your server."),source));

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
   wounds.bullet.node.hidden=procedure!=="bullet";
   wounds.stab.node.hidden=!stab;
   bandages.hidden=!stab;
   const count=flag?1:wounds[procedure].value;
   let total=count;
   if(stab)for(const {field,badge,kind} of pools){
     total+=field.value;
     badge.replaceChildren(...(Number.isInteger(field.value)?[tiles.bandageBadge(kind,field.value)]:[]));
   }
   tiles.update(tool.id,procedure,Number.isInteger(count)?count:undefined);
   const r=tool.resources, bowl=r.delete_if_no_quantity;
   const cost=bowl?"1 bowl":r.quantity_per_completed_attempt===1?"1 charge":r.quantity_per_completed_attempt+" quantity (nominal)";
   const refill=r.refill_recipe?"A bowl restores one charge. "+(r.destroy_on_empty?"Refill before zero or the kit disappears.":"The empty kit remains."):
     bowl?"Assumes the bowl is consumed whole. Refill unverified.":
     "No surgical refill recipe. A partial last charge may count. Empty behavior depends on configuration. One attempt is a starting assumption. Enter your own stock (calculator limit 10,000).";
   equipmentInfo.textContent=capacityLabel(tool)+". Each completed attempt costs "+cost+" on success or failure. Interruptions are excluded. "+refill+" Adjust attempts below to match what you have.";
   const {rank,speed}=skills.tiers();
   const valid=Number.isInteger(total) && skills.valid;
   comparison.hidden=!valid || Number.isNaN(manual.value);
   if(!comparison.hidden)rows.forEach(render=>render(rank,speed,total));
   const n=attempts.value;
   if(!valid || !Number.isInteger(n)){
     output.replaceChildren(el("p","Correct the highlighted input to see results."));
     return;
   }
   const v=surgeryPlan(tool,procedure,rank,speed,n,total);
   const grid=el("div",undefined,flag?"result-grid":"result-grid counted-results");
   const probability=p=>p>0&&p<0.0005?"<0.1%":p<1&&p>0.9995?">99.9%":pct(p);
   // A rounded tail must never promise certainty on a fallible roll.
   const cumulative=p=>v.p<1 && p>=.9995?">99.9%":probability(p);
   grid.append(metric(flag?"Clear injury":"Treat all wounds ("+total+")",total?cumulative(v.complete):"100%",v.complete,true));
   if(!flag)grid.append(metric("Expected wounds left",v.expectedRemaining.toFixed(2)));
   grid.append(metric("Success per attempt",probability(v.p),v.p),
     metric("Time per attempt",duration(+v.seconds.toFixed(2))),
     metric("Maximum time budget",duration(+v.maxSeconds.toFixed(2))),
     metric("Expected attempts used",v.expectedAttempts.toFixed(2)),
     metric("Expected time",duration(+v.expectedSeconds.toFixed(2))));
   const advanced=add(el("details"),el("summary","What if you rolled all "+n+" times?"),
     el("p","These hypothetical rolls continue even after treatment ends. One success may leave other wounds untreated."),
     metric("Failure per attempt",probability(1-v.p),1-v.p),
     metric("At least one success",cumulative(v.atLeastOne),v.atLeastOne),
     metric("Expected successes",v.expected.toFixed(2)));
   advanced.open=rollsOpen;
   advanced.addEventListener("toggle",()=>{rollsOpen=advanced.open});
   output.replaceChildren(grid);
   if(v.insufficient)output.prepend(el("strong","Insufficient supplies even if every attempt succeeds.","supply-warning"));
   if(!total)output.prepend(el("strong","No wounds to treat."));
   const supplies=value=>value+(bowl?(+value===1?" bowl":" bowls"):v.cost===1?(+value===1?" charge":" charges"):" quantity (nominal)");
   output.append(el("p","Expected use "+supplies(v.expectedSupplies.toFixed(2))+" · Maximum budget "+supplies(v.maxSupplies)+" across "+n+(n===1?" attempt.":" attempts."),"calc-capacity"),
     el("p","Expected values are averages. Stop when treatment finishes or supplies run out. Each success "+(flag?"clears the internal injury.":stab?"removes one eligible wound or ordinary bandage.":"removes one bullet.")),advanced,
     el("p","Upstream defaults, independent rolls and unchanged perks. Server settings may vary. Excludes mixed injuries, pain, damage and infection. These estimates do not predict survival."));
 }
 let rollsOpen=false;
 function resetAttempts(){
   attempts.set(tool.resources.full_attempts??1,attemptLimit(tool));
   update();
 }
 const controls=add(el("div",undefined,"surgery-controls"),
   el("h4","Injury"),tiles.wounds,wounds.bullet.node,wounds.stab.node,bandages,
   el("h4","Equipment"),tiles.equipment,equipmentInfo,attempts.node,skills.element);
 card.append(add(el("div",undefined,"calc-header"),uiIcon("tools"),el("h3","Surgery calculator")),
   add(el("div",undefined,"surgery-guide"),el("h4","How to use this calculator"),
     el("p","Choose an injury and enter its count. For stab wounds include ordinary clean and dirty bandages separately. Internal injury is present or absent. Choose equipment and available attempts, then enter the operator’s Medicine level and purchased perks. Read your chance and time, then compare full kits below.")),
   add(el("div",undefined,"calc-layout"),controls,output),planner);
 resetAttempts();
 return card;
}
