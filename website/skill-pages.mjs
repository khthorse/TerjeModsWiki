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
 const ref=perk?entry?.perks?.[perk.id]?.[state===0?"disabled":"enabled"]:entry?.icon;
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
export function showSkills(root,data,mechanics){
 root.append(h("h1","Skills & progression"),h("p","Upstream defaults · 10 skills · 121 perks with optional Radiation. Server settings may differ."),link("My character","#character"),h("br"),link("Progression planner","#planner"),h("br"),link("Beginner guides","#guides"));
 let grid=h("div",undefined,"grid");for(let skill of data.skills)grid.append(skillCard({skill}));root.append(grid);
 let details=h("details");details.append(h("summary","Cumulative XP thresholds"),table(["Level","Total XP"],data.levels.map((v,i)=>[i+1,v])));root.append(details);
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
   if(books.length)root.append(h("h2","Skillbooks"),h("p",training.bookRules.requires+" "+training.bookRules.award),table(["Book","Min level","Max level","XP"],books.map(b=>[link(visuals?.books?.[b[0]]?.displayName||b[0],"#item/"+encodeURIComponent(b[0])),b[2],b[3],b[4]])));
  }
  root.append(h("h2","Perks"));let grid=h("div",undefined,"grid");for(let perk of s.perks)grid.append(skillCard({skill:s,perk}));root.append(grid);
 }
 root.append(h("p"),link("Plan your character","#planner"));return true;
}
export function showCharacter(root,data,mechanics){
 const profile=loadProfile(data);
 let selected=data.skills[0].id;
 const panel=h("div"),status=h("p");
 root.append(h("h1","Character progression planner"),h("p","Local browser profile using upstream defaults. This is a planning model, not a live server character. Points are skill-local; default budget assumes uninterrupted leveling."),status);
 const name=h("input");name.value=profile.name;name.setAttribute("aria-label","Character name");name.onchange=()=>{profile.name=name.value;save()};
 const radiation=h("input");radiation.type="checkbox";radiation.checked=profile.modules.includes("TerjeRadiation");radiation.onchange=()=>{if(!radiation.checked&&Object.entries(profile.skills.immunity?.purchases||{}).some(([id,n])=>n&&data.skills[0].perks.find(p=>p.id===id)?.requires)){radiation.checked=true;status.textContent="Remove purchased Radiation tiers before disabling module.";return}profile.modules=defaultModules.filter(m=>m!=="TerjeRadiation"||radiation.checked);save();draw()};
 let label=h("label"," Include optional Radiation module ");label.prepend(radiation);
 let chooser=h("select");chooser.setAttribute("aria-label","Skill");for(let s of data.skills){let option=h("option",s.displayNameEn);option.value=s.id;chooser.append(option)}chooser.onchange=()=>{selected=chooser.value;draw()};
 root.append(name,h("br"),label,h("br"),chooser,panel);
 function save(){try{persist(profile);status.textContent="Saved locally."}catch{status.textContent="Browser storage unavailable; changes are only in this page."}}
 function draw(){
  let s=data.skills.find(x=>x.id===selected),entry=profile.skills[s.id]??={level:0,purchases:{},budget:null};
  let plan=skillPlan(data,s,entry.level,entry.purchases,profile.modules,entry.budget);
  panel.replaceChildren(h("h2",s.displayNameEn));
  let level=h("input");level.type="number";level.min=0;level.max=data.levels.length;level.value=entry.level;level.setAttribute("aria-label","Skill level");level.onchange=()=>{if(!level.checkValidity()||level.value==="")return;entry.level=Number(level.value);save();draw()};
  let xp=h("input");xp.type="number";xp.min=0;xp.placeholder="Enter cumulative XP";xp.setAttribute("aria-label","Cumulative XP");let apply=button("Set level from XP",()=>{try{entry.level=skillLevel(data,Number(xp.value));save();draw()}catch(e){status.textContent=e.message}});
  let budget=h("input");budget.type="number";budget.min=0;budget.placeholder="Default";budget.value=entry.budget??"";budget.setAttribute("aria-label","Total point budget");budget.onchange=()=>{if(!budget.checkValidity())return;entry.budget=budget.value===""?null:Number(budget.value);save();draw()};
  panel.append(h("label","Skill level "),level,h("p","Minimum cumulative XP: "+(data.levels[entry.level-1]||0)),xp,apply,h("p","Optional total point budget override (spent + available)"),budget,h("p","Budget "+plan.total+" · Spent "+plan.spent+" · Remaining "+plan.remaining));
  if(plan.remaining<0)panel.append(h("p","Over budget. Reduce purchases or correct the recorded total budget."));
  for(let m of s.modifiers)panel.append(h("p",m.id+": "+plan.modifiers[m.id]+" raw modifier"));
  let grid=h("div",undefined,"grid");
  for(let p of s.perks.filter(p=>plan.states[p.id])){
   let state=plan.states[p.id],card=h("article",undefined,"card");card.append(iconLabel(s,p,link(p.displayNameEn,"#skill/"+s.id+"/"+p.id),state.active),h("p","Purchased "+state.purchased+"/"+p.stagesCount+" · Active "+state.active),h("p",state.active?"Active configured value: "+state.value:"No active tier"),h("p",state.purchased<p.stagesCount?"Next: level "+p.requiredSkillLevels[state.purchased]+", "+p.requiredPerkPoints[state.purchased]+" point(s)":"All tiers purchased"));
   let minus=button("−",()=>{entry.purchases[p.id]=state.purchased-1;if(!entry.purchases[p.id])delete entry.purchases[p.id];save();draw()});minus.disabled=!state.purchased;
   let plus=button("+",()=>{entry.purchases[p.id]=state.purchased+1;save();draw()});plus.disabled=!canPurchase(p,state,entry.level,plan.remaining);card.append(minus,plus);grid.append(card);
  }
  panel.append(grid);
 }
 draw();
 root.append(h("p","Purchased tiers can become inactive after a skill-level loss. This planner retains purchases when level changes. Removing a tier here edits the plan; it is not an in-game refund."));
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
export function showActiveCharacter(root,data){
 let profile=loadActiveCharacter(data),selected=data.skills[0].id;
 const panel=h("div"),status=h("p");
 root.append(h("h1","My character"),h("p","Enter current levels and active perk tiers as observed in game. No XP history or point budget required. Unknown is different from inactive. Upstream default values only."),link("Plan future perk purchases instead","#planner"),status);
 const name=h("input");name.value=profile.name;name.setAttribute("aria-label","Character name");name.onchange=()=>{profile.name=name.value;save()};
 const chooser=h("select");chooser.setAttribute("aria-label","Skill");for(const skill of data.skills){let option=h("option",skill.displayNameEn);option.value=skill.id;chooser.append(option)}chooser.onchange=()=>{selected=chooser.value;draw()};
 const rad=h("input");rad.type="checkbox";rad.checked=profile.modules.includes("TerjeRadiation");rad.onchange=()=>{profile.modules=defaultModules.filter(m=>m!=="TerjeRadiation"||rad.checked);save();draw()};let label=h("label"," Radiation installed");label.prepend(rad);
 root.append(name,h("br"),label,h("br"),chooser,panel);
 function save(){try{localStorage.setItem(activeKey,JSON.stringify(profile));status.textContent="Saved locally."}catch{status.textContent="Storage unavailable."}}
 function draw(){
  const skill=data.skills.find(s=>s.id===selected),entry=profile.skills[selected]??={level:null,activeTiers:{}};
  const level=h("input");level.type="number";level.min=0;level.max=data.levels.length;level.placeholder="Unknown";level.value=entry.level??"";level.setAttribute("aria-label","Current skill level");level.onchange=()=>{if(!level.checkValidity())return;entry.level=level.value===""?null:Number(level.value);save();draw()};
  panel.replaceChildren(h("h2",skill.displayNameEn),h("p","Current skill level"),level);
  const grid=h("div",undefined,"grid");
  for(const perk of skill.perks.filter(p=>p.enabled&&(!p.requires||profile.modules.includes(p.requires)))){
   const card=h("article",undefined,"card"),select=h("select");select.setAttribute("aria-label",perk.displayNameEn+" active tier");
   for(const [value,text] of [["","Unknown"],["0","Inactive"],...perk.values.map((_,i)=>[String(i+1),"Tier "+(i+1)])]){let option=h("option",text);option.value=value;select.append(option)}
   select.value=entry.activeTiers[perk.id]??"";select.onchange=()=>{entry.activeTiers[perk.id]=select.value===""?null:Number(select.value);save();draw()};
   const state=activePerkInput(data,skill.id,perk.id,entry.activeTiers[perk.id],profile.modules);
   card.append(iconLabel(skill,perk,link(perk.displayNameEn,"#skill/"+skill.id+"/"+perk.id),state.active),h("p",state.status==="active"?"Active configured value: "+state.value:state.status),select);
   if(state.active>0&&entry.level!==null&&entry.level<perk.requiredSkillLevels[state.active-1])card.append(h("p","Tier exceeds default level requirement; verify server settings."));
   grid.append(card);
  }
  panel.append(grid);
 }
 draw();
}
