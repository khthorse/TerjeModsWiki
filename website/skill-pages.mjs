import {skillPlan,canPurchase,skillLevel,activePerkInput} from "./skills.mjs";
const h=(tag,text,cls)=>{let e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e};
const link=(text,href)=>{let e=h("a",text);e.href=href;return e};
const button=(text,fn)=>{let e=h("button",text,"action");e.type="button";e.onclick=fn;return e};
const source=(commit,path,line)=>link(path+(line?":"+line:""),"https://github.com/TerjeBruoygard/TerjeMods/blob/"+commit+"/"+path+(line?"#L"+line:""));
const key="terje-character-profile-v1";
const defaultModules=["TerjeMedicine","TerjeSkills","TerjeRadiation"];
let visualData;
export function setSkillVisuals(data){visualData=data;}
function sprite(ref,cls="skill-sprite"){
 const record=visualData?.publication?.sprites?.[ref];
 if(!record||visualData.publication.revision!==visualData.commit)return null;
 const img=h("img",undefined,cls);img.src=new URL("../"+record.path,import.meta.url).href;img.alt="";img.loading="lazy";img.width=record.width;img.height=record.height;return img;
}
function skillIcon(skill,perk,state){
 const entry=visualData?.skills?.[skill.id];
 const ref=perk?entry?.perks?.[perk.id]?.[state===0||state===null?"disabled":"enabled"]:entry?.icon;
 return sprite(ref);
}
function iconLabel(skill,perk,node,state){
 const label=h("div",undefined,"skill-icon-label"),img=skillIcon(skill,perk,state);
 if(img)label.append(img);label.append(node);return label;
}

export function loadProfile(data){
 try{let p=JSON.parse(localStorage.getItem(key));if(p?.schema===1&&p.revision===data.commit&&p.skills&&Array.isArray(p.modules))return p}catch{}
 return {schema:1,revision:data.commit,name:"My character",modules:[...defaultModules],settings:"upstream defaults",skills:{}};
}
function persist(profile){localStorage.setItem(key,JSON.stringify(profile))}
export function skillRecords(data,mechanics){
 return data.skills.flatMap(s=>[{kind:"skill",data:{skill:s},searchText:[s.id,s.displayNameEn,s.descriptionEn,mechanics.xpBeforeGlobalModifiers[s.id]].join(" ")},...s.perks.map(p=>({kind:"skill",data:{skill:s,perk:p},searchText:[s.displayNameEn,p.id,p.symbol,p.displayNameEn,p.descriptionEn,mechanics.operations[s.id+":"+p.id]].join(" ")}))]);
}
export function skillCard({skill,perk}){
 let card=h("article",undefined,"card");card.append(iconLabel(skill,perk,link(perk?.displayNameEn||skill.displayNameEn,"#skill/"+skill.id+(perk?"/"+perk.id:""))),h("p",perk?skill.displayNameEn+" · "+perk.stagesCount+" tiers":skill.perks.length+" perks · "+skill.perkPointsPerLevel+" points / level"),h("p",perk?.descriptionEn||skill.descriptionEn));return card;
}
function table(headers,rows){let t=h("table",undefined,"severity-table"),head=h("thead"),tr=h("tr");headers.forEach(x=>tr.append(h("th",x)));head.append(tr);let body=h("tbody");for(let row of rows){let r=h("tr");row.forEach(x=>{let td=h("td");if(x instanceof Node)td.append(x);else td.textContent=String(x);r.append(td)});body.append(r)}t.append(head,body);let wrap=h("div");wrap.style.overflowX="auto";wrap.append(t);return wrap}
// Shared comparison on both editors and the skills overview.
function characterModeGuide(current){
 const section=h("section",undefined,"character-mode-guide");
 section.setAttribute("aria-label","Choose the right character tool");
 section.append(h("h2","My character or progression planner?"));
 const modes=h("div",undefined,"character-mode-options");
 for(const mode of [
  {id:"character",title:"My character",subtitle:"Your actual character",description:"Record the skill levels and active perk tiers you currently have in DayZ. Use this when you want to understand your current abilities. You do not need to know your XP, previously purchased tiers or remaining points.",action:"Open My character"},
  {id:"planner",title:"Progression planner",subtitle:"Your possible future character",description:"Experiment with target levels, perk purchases and available points. See which tiers you can afford, which level unlocks them, and which purchased tiers remain active if your skill level drops.",action:"Open progression planner"}
 ]){
  const card=h("div",undefined,"character-mode-option");
  const heading=h("div",undefined,"character-mode-heading");heading.append(h("h3",mode.title));if(current===mode.id){card.dataset.current="true";heading.append(h("span","Current page","character-mode-current"));}
  card.append(heading,h("strong",mode.subtitle),h("p",mode.description));
  if(current!==mode.id){const a=link(mode.action,"#"+mode.id);a.className="action";card.append(a);}
  modes.append(card);
 }
 section.append(modes,h("p","Example: if you have Medicine level 15 today but want to plan a level 30 build, record level 15 in My character and experiment with level 30 in the planner. The two profiles are saved separately in this browser; changing one does not change the other or your in-game character.","character-mode-note"),h("p","Both tools use upstream default rules. Integration of recorded character stats into gameplay calculators is planned; it is not yet automatic.","muted character-mode-note"));
 return section;
}
export function showSkills(root,data,mechanics){
 root.append(h("h1","Skills & progression"),h("p","Upstream defaults · 10 skills · 121 perks with optional Radiation. Server settings may differ."),characterModeGuide(),link("Beginner guides","#guides"));
 let grid=h("div",undefined,"grid");for(let skill of data.skills)grid.append(skillCard({skill}));root.append(grid);
 let details=h("details");details.append(h("summary","Cumulative XP thresholds"),table(["Level","Total XP"],data.levels.map((v,i)=>[i+1,v])));root.append(details);
}
// One player-facing explanation shared by the catalog, skill and item pages.
export function skillbookGuide(training){
 const rules=training.bookRules,section=h("section",undefined,"card skillbook-guide");
 section.append(h("h3","How skillbooks work"),h("p",rules.requires),h("p",rules.award));
 if(rules.example)section.append(h("p",rules.example));
 if(rules.settingsNote)section.append(h("p",rules.settingsNote,"muted"));
 const technical=rules.technical;
 if(technical){
  const details=h("details");details.append(h("summary","Technical details and source evidence"),h("p","XP reward: "+technical.scaledXP+". Ordinary XP gain modifiers do not apply."),h("p",technical.outOfMap));
  for(const ref of technical.sources||[]){const path=training.files[ref.file];if(path)details.append(h("br"),source(training.commit,path,ref.line));}
  section.append(details);
 }
 return section;
}
export function showSkill(root,data,mechanics,sources,skillId,perkId,training,medical,visuals){
 let s=data.skills.find(x=>x.id===skillId);if(!s)return false;
 let p=perkId?s.perks.find(x=>x.id===perkId):null;if(perkId&&!p)return false;
 root.append(link("All skills","#skills"),iconLabel(s,p,h("h1",p?.displayNameEn||s.displayNameEn)),h("p",p?.descriptionEn||s.descriptionEn),h("p","Upstream defaults · "+s.id+(p?":"+p.id:""),"muted"));
 if(p){
  root.append(link(s.displayNameEn,"#skill/"+s.id));
  if(p.requires)root.append(h("p","Requires optional module: "+p.requires));
  root.append(h("h2","Unlock requirements"),table(["Tier","Skill level","Point cost","Configured value"],p.values.map((v,i)=>[i+1,p.requiredSkillLevels[i],p.requiredPerkPoints[i],v])),h("p","Configured values are not universal percentages. Only the highest active purchased tier applies."),h("h2","Runtime behavior"),h("p",mechanics.operations[s.id+":"+p.id]||"Runtime operation not verified."),h("h2","Source evidence"),source(data.commit,p.path||s.path));
  const interaction=medical?.operations?.[s.id+":"+p.id];if(interaction)root.append(h("h3","Medical interaction"),h("p",interaction.role+" — "+interaction.rule));
  for(let [f,l] of sources.routes[s.id+":"+p.id]||[])root.append(h("br"),source(data.commit,sources.files[f],l));
 }else{
  root.append(h("p","Maximum level "+data.levels.length+" · "+s.perkPointsPerLevel+" points per level"),h("h2","Experience sources"),h("p",mechanics.xpBeforeGlobalModifiers[s.id]||"Unknown"),h("p","Before global XP multipliers; action conditions and server settings apply."),source(data.commit,s.path));
  for(let m of s.modifiers)root.append(h("h3",m.textEn),h("p",mechanics.operations[s.id+":"+m.id]||"Configured per-level value: "+m.value));
  if(training){
   root.append(h("h2","Training activities"),table(["Activity","Base XP","Conditions"],training.events.filter(e=>e.skill===s.id).map(e=>[e.id.replace(/([a-z])([A-Z])/g,"$1 $2"),e.baseXP??"Variable",e.condition])));
   let books=training.books.filter(b=>b[1]===s.id);
   if(books.length)root.append(h("h2","Skillbooks"),skillbookGuide(training),table(["Book","Min level","Max level","XP"],books.map(b=>[link(visuals?.books?.[b[0]]?.displayName||b[0],"#item/"+encodeURIComponent(b[0])),b[2],b[3],b[4]])));
  }
  root.append(h("h2","Perks"));let grid=h("div",undefined,"grid");for(let perk of s.perks)grid.append(skillCard({skill:s,perk}));root.append(grid);
 }
 root.append(h("p"),link("Plan your character","#planner"));return true;
}
// Shared accordion layout; each skill owns its controls and refreshes only its
// own body. No skill selector and no shared selected-skill state.
function characterSections(root,data,render){
 const toolbar=h("div",undefined,"character-toolbar"),list=h("div",undefined,"character-sections"),sections=new Map();
 toolbar.append(button("Expand all",()=>{for(const {section} of sections.values())section.open=true;}),button("Collapse all",()=>{for(const {section} of sections.values())section.open=false;}));
 root.append(toolbar,list);
 for(const skill of data.skills){
  const section=h("details",undefined,"character-skill"),summary=h("summary",undefined,"character-skill-summary"),heading=h("span",skill.displayNameEn,"character-skill-name"),meta=h("span",undefined,"character-skill-meta"),body=h("div",undefined,"character-skill-body");
  summary.append(iconLabel(skill,null,heading),meta);
  section.append(summary,body);list.append(section);
  sections.set(skill.id,{section,body,meta});
 }
 const refresh=skill=>{const {body,meta}=sections.get(skill.id);render(skill,body,meta);};
 const refreshAll=()=>{for(const skill of data.skills)refresh(skill);};
 refreshAll();return {refresh,refreshAll};
}
function characterSettings(root,profile,onName,onRadiation,status){
 const bar=h("div",undefined,"character-settings");
 const name=h("input");name.value=profile.name;name.setAttribute("aria-label","Character name");name.onchange=()=>{profile.name=name.value;onName();};
 const label=h("label",undefined,"character-field");label.append(h("span","Character name"),name);
 const radiation=h("input");radiation.type="checkbox";radiation.checked=profile.modules.includes("TerjeRadiation");
 radiation.onchange=()=>onRadiation(radiation);
 const radLabel=h("label",undefined,"character-module");radLabel.append(radiation,h("span","Radiation module installed"));
 status.className="character-save-status muted";status.setAttribute("role","status");
 bar.append(label,radLabel,status);root.append(bar);
}
function numberField(label,value,min,max,onChange,placeholder="",allowUnknown=true){
 const field=h(max===null?"label":"div",undefined,"character-field"),input=h("input");input.type="number";input.min=min;input.step="1";if(max!==null)input.max=max;input.value=value??"";input.placeholder=placeholder;input.setAttribute("aria-label",label);
 input.onchange=()=>{if(!input.checkValidity()||(!allowUnknown&&input.value==="")){input.value=value??"";return;}onChange(input.value===""?null:Number(input.value));};
 field.append(h("span",label));
 if(max===null){field.append(input);return field;}
 const stepper=h("div",undefined,"character-level-stepper");
 function step(delta){
  // From an unknown observation, + starts at the first positive level.
  // Never turn unknown into zero without an explicit user action.
  const current=input.value===""?min:Number(input.value);
  if(!Number.isInteger(current))return;
  onChange(Math.max(min,Math.min(max,current+delta)));
 }
 const minus=button("−",()=>step(-1)),plus=button("+",()=>step(1));
 minus.setAttribute("aria-label","Decrease "+label.toLowerCase());plus.setAttribute("aria-label","Increase "+label.toLowerCase());
 minus.disabled=value!==null&&value<=min;plus.disabled=value!==null&&value>=max;
 stepper.append(minus,input,plus);field.append(stepper);return field;
}
function modifierSummary(skill,level,mechanics){
 const mods=skill.modifiers.filter(m=>m.enabled);
 if(!mods.length)return null;
 const section=h("section",undefined,"character-modifiers");section.append(h("h3","Skill-level effects"));
 for(const m of mods){
  const row=h("div",undefined,"character-modifier"),value=level===null?"Unknown":String(Number((m.value*level).toFixed(8)));
  row.append(h("strong",m.textEn||m.id),h("span",level===null?"Unknown · skill level not recorded":value+" · configured modifier","character-value"),h("small",mechanics?.operations?.[skill.id+":"+m.id]||"Runtime operation not yet documented.","muted"));section.append(row);
 }
 return section;
}
function perkDescription(skill,perk,mechanics){
 const box=h("div",undefined,"character-perk-description");
 box.append(h("p",perk.descriptionEn||""));
 const operation=mechanics?.operations?.[skill.id+":"+perk.id];if(operation){const detail=h("details",undefined,"character-operation");detail.append(h("summary","Runtime effect"),h("p",operation));box.append(detail);}
 return box;
}
export function showCharacter(root,data,mechanics){
 const profile=loadProfile(data),status=h("p","Changes are stored in this browser.");
 root.append(h("h1","Character progression planner"),h("p","Plan purchases across all ten skills. Points are skill-local; default budgets assume uninterrupted leveling. Purchased and active tiers can differ."),characterModeGuide("planner"));
 function save(){try{persist(profile);status.textContent="Saved locally."}catch{status.textContent="Browser storage unavailable; changes are only in this page."}}
 characterSettings(root,profile,save,rad=>{
  if(!rad.checked&&data.skills.some(s=>s.perks.some(p=>p.requires==="TerjeRadiation"&&profile.skills[s.id]?.purchases?.[p.id]>0))){rad.checked=true;status.textContent="Remove purchased Radiation tiers before disabling module.";return;}
  profile.modules=defaultModules.filter(m=>m!=="TerjeRadiation"||rad.checked);save();layout.refreshAll();
 },status);
 const layout=characterSections(root,data,render);
 function render(skill,body,meta){
  const entry=profile.skills[skill.id]??={level:0,purchases:{},budget:null};
  let plan;try{plan=skillPlan(data,skill,entry.level,entry.purchases,profile.modules,entry.budget);}catch(error){meta.textContent="Profile needs review";body.replaceChildren(h("p",error.message,"muted"));return;}
  const refresh=()=>{save();layout.refresh(skill);};
  meta.textContent="Level "+entry.level+" / "+data.levels.length+" · "+plan.remaining+" points left";
  const controls=h("div",undefined,"character-controls");
  controls.append(numberField("Skill level",entry.level,0,data.levels.length,v=>{entry.level=v;refresh();},"",false));
  const xp=h("input");xp.type="number";xp.min=0;xp.step=1;xp.placeholder="Cumulative XP";xp.setAttribute("aria-label",skill.displayNameEn+" cumulative XP");
  const xpField=h("label",undefined,"character-field");xpField.append(h("span","Set level from XP"),xp);controls.append(xpField,button("Apply XP",()=>{try{if(xp.value==="")throw Error("Enter cumulative XP.");entry.level=skillLevel(data,Number(xp.value));refresh();}catch(e){status.textContent=e.message;}}));
  controls.append(numberField("Total point budget override",entry.budget,0,null,v=>{entry.budget=v;refresh();},"Default"));
  const stats=h("div",undefined,"character-stats");for(const [name,value] of [["Minimum cumulative XP",data.levels[entry.level-1]||0],["Total points",plan.total],["Spent",plan.spent],["Remaining",plan.remaining]]){const stat=h("div",undefined,"character-stat");stat.append(h("small",name),h("strong",String(value)));stats.append(stat);}
  body.replaceChildren(controls,stats);
  if(plan.remaining<0)body.append(h("p","Over budget. Reduce purchases or correct the total budget.","character-warning"));
  const mods=modifierSummary(skill,entry.level,mechanics);if(mods)body.append(mods);
  const perks=h("div",undefined,"character-perks");
  for(const p of skill.perks.filter(p=>plan.states[p.id])){
   const state=plan.states[p.id],card=h("article",undefined,"character-perk"),main=h("div",undefined,"character-perk-main"),title=iconLabel(skill,p,link(p.displayNameEn,"#skill/"+skill.id+"/"+p.id),state.active);
   main.append(title,h("p","Purchased "+state.purchased+"/"+p.stagesCount+" · Active "+state.active,"character-value"),perkDescription(skill,p,mechanics));
   const side=h("div",undefined,"character-perk-control");
   side.append(h("span",state.active?"Active configured value: "+state.value:"No active tier","character-value"),h("small",state.purchased<p.stagesCount?"Next: level "+p.requiredSkillLevels[state.purchased]+", "+p.requiredPerkPoints[state.purchased]+" point(s)":"All tiers purchased","muted"));
   const buttons=h("div",undefined,"character-tier-buttons"),minus=button("−",()=>{entry.purchases[p.id]=state.purchased-1;if(!entry.purchases[p.id])delete entry.purchases[p.id];refresh();}),plus=button("+",()=>{entry.purchases[p.id]=state.purchased+1;refresh();});
   minus.setAttribute("aria-label","Remove purchased tier: "+p.displayNameEn);plus.setAttribute("aria-label","Purchase next tier: "+p.displayNameEn);minus.disabled=!state.purchased;plus.disabled=!canPurchase(p,state,entry.level,plan.remaining);buttons.append(minus,plus);side.append(buttons);card.append(main,side);perks.append(card);
  }
  body.append(perks);
 }
 root.append(h("p","Purchased tiers may become inactive after a skill-level loss. Removing a tier here edits the plan; it is not an in-game refund.","muted"));
}

export function showGuides(root,guides,id){
 root.append(h("h1","Player guides"),h("p","Practical guidance based on the pinned upstream implementation. Server settings may differ."));
 for(const entry of guides.entries.filter(e=>!id||e.id===id)){
  let section=h("section",undefined,"card");section.append(h("h2",entry.title));
  for(const part of entry.sections){
   section.append(h("h3",part.title),h("p",part.text));
   if(part.sources.length){let details=h("details");details.append(h("summary","Source evidence"));for(const [path,line] of part.sources)details.append(source(guides.source.commit,path,line),h("br"));section.append(details)}
  }
  root.append(section);
 }
 root.append(link("Skill encyclopedia","#skills"));
}
const activeKey="terje-active-character-v1";
export function loadActiveCharacter(data){
 try{let p=JSON.parse(localStorage.getItem(activeKey));if(p?.schema===1&&p.revision===data.commit&&p.skills&&Array.isArray(p.modules))return p}catch{}
 return {schema:1,revision:data.commit,name:"My character",modules:[...defaultModules],settings:"upstream defaults",skills:{}};
}
export function showActiveCharacter(root,data,mechanics){
 const profile=loadActiveCharacter(data),status=h("p","Changes are stored in this browser.");
 root.append(h("h1","My character"),h("p","Record your current skill levels and active perk tiers. Open any skill below to edit it; every category stays on this page. Unknown is not the same as inactive. Values use upstream defaults."),characterModeGuide("character"));
 function save(){try{localStorage.setItem(activeKey,JSON.stringify(profile));status.textContent="Saved locally."}catch{status.textContent="Browser storage unavailable; changes are only in this page."}}
 characterSettings(root,profile,save,rad=>{profile.modules=defaultModules.filter(m=>m!=="TerjeRadiation"||rad.checked);save();layout.refreshAll();},status);
 const layout=characterSections(root,data,render);
 function render(skill,body,meta){
  const entry=profile.skills[skill.id]??={level:null,activeTiers:{}};
  entry.activeTiers??={};
  const perks=skill.perks.filter(p=>p.enabled&&(!p.requires||profile.modules.includes(p.requires)));
  const stateFor=p=>{try{return activePerkInput(data,skill.id,p.id,entry.activeTiers[p.id],profile.modules);}catch{return {status:"unknown",active:null,value:null};}};
  function summary(){
   const states=perks.map(stateFor),known=states.filter(s=>s.status==="active"||s.status==="inactive").length,active=states.filter(s=>s.status==="active").length;
   meta.textContent="Level "+(entry.level??"Unknown")+" · "+active+" active · "+known+"/"+perks.length+" recorded";
  }
  summary();
  const controls=h("div",undefined,"character-controls");
  controls.append(numberField("Current skill level",entry.level,0,data.levels.length,v=>{entry.level=v;save();layout.refresh(skill);},"Unknown"));
  body.replaceChildren(controls);
  const mods=modifierSummary(skill,entry.level,mechanics);if(mods)body.append(mods);
  const grid=h("div",undefined,"character-perks");
  for(const perk of perks){
   const card=h("article",undefined,"character-perk"),main=h("div",undefined,"character-perk-main"),side=h("div",undefined,"character-perk-control"),heading=h("div"),value=h("p",undefined,"character-value"),warning=h("small",undefined,"character-warning"),select=h("select");
   select.setAttribute("aria-label",perk.displayNameEn+" active tier");
   for(const [v,t] of [["","Unknown"],["0","Inactive"],...perk.values.map((_,i)=>[String(i+1),"Tier "+(i+1)])]){const opt=h("option",t);opt.value=v;select.append(opt);}
   function update(){
    const state=stateFor(perk);select.value=state.active??"";
    card.dataset.perkState=state.status;heading.replaceChildren(iconLabel(skill,perk,link(perk.displayNameEn,"#skill/"+skill.id+"/"+perk.id),state.active));
    value.textContent=state.status==="active"?"Active tier "+state.active+" / "+perk.stagesCount+" · configured value "+state.value:state.status==="inactive"?"Inactive · no active tier":"Unknown · not recorded";
    warning.textContent=state.active>0&&entry.level!==null&&entry.level<perk.requiredSkillLevels[state.active-1]?"Tier requires level "+perk.requiredSkillLevels[state.active-1]+" by default. Verify your server settings.":"";
    warning.hidden=!warning.textContent;
   }
   select.onchange=()=>{entry.activeTiers[perk.id]=select.value===""?null:Number(select.value);save();update();summary();};
   const field=h("label",undefined,"character-field");field.append(h("span","Active tier"),select);main.append(heading,perkDescription(skill,perk,mechanics));side.append(field,value,warning);card.append(main,side);update();grid.append(card);
  }
  body.append(grid);
 }
 root.append(h("p","These are recorded inputs and configured modifiers, not a complete simulation of gameplay. Runtime effects can also depend on equipment, other perks, settings and circumstances.","muted"));
}
