import {showCrafting,itemRecipes} from "./crafting-pages.mjs";
import {surgeryCalculator} from "./surgery-calculator.mjs";
import {storageKey} from "./site-edition.mjs";
import {simulateTreatment} from "./treatment.mjs";
import {setSkillVisuals,showSkills,showSkill,showCharacter,showActiveCharacter,showGuides,skillRecords,skillCard,skillbookGuide,skillbookCell,pageSources,levelingGuide,trainingTable} from "./skill-pages.mjs";
import {sharedEffectItems,treatmentEffect,itemEffects,itemEffectSummary,itemUseGuide,itemRisks,itemDirectEffects,itemRiskSummary,overdoseMechanics,effectStackingMechanics,searchRecords,groupCatalog,visualVariants,itemPropertyRows,inventoryFootprint,sepsisCoverage,mindRecovery,treatmentCoverage,sleepDrinkEstimate,hudBadgeText,hudDisplayRows} from "./model.mjs";
const root=document.querySelector("#app"), search=document.querySelector("#search");
const paths=["item-catalog.raw.json","medical-conditions.json","medical-injuries.json","surgery-tools.raw.json","medical-icons.raw.json","appearance-groups.json","skills.raw.json","skill-mechanics.json","skill-sources.json","skill-training.json","medical-skill-interactions.json","skill-visuals.json","beginner-guides.json","crafting.json","../research/crafting-reviewed.json","survival-tools.json"];
const el=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n};
const localAsset=path=>new URL("../"+path,import.meta.url).href;
const add=(parent,...nodes)=>{parent.append(...nodes);return parent};
const a=(text,href)=>{const n=el("a",text);n.href=href;return n};
const fmt=x=>x==null?"Unknown":String(x);
const field=(label,value)=>[el("dt",label),el("dd",fmt(value))];
const dl=rows=>add(el("dl"),...rows.flatMap(r=>field(...r)));
const details=(label,...nodes)=>add(el("details"),el("summary",label),...nodes);
const title=(name,sub)=>add(el("section",undefined,"page-heading"),el("h1",name),el("p",sub,"muted"));
const grid=()=>el("div",undefined,"grid");
const itemName=i=>i.presentation?.family_name||i.name||i.id;
const cats={Pills:"Tablets",Ampouls:"Ampoules",Injectors:"Injectors",Salves:"Salves",Tools:"Medical tools",FirstAidKit:"First aid kits",Drinks:"Drinks",FixVanilla:"Vanilla overrides"};
const pct=x=>(x*100).toFixed(1).replace(/\.0$/,"")+"%";
const duration=s=>s==null?"Unknown":s+" s"+(s>=60?" ("+(s/60).toFixed(1).replace(/\.0$/,"")+" min)":"");
let pharmacology,items,conditions,medicalConditions,medicalInjuries,tools,icons,source,records,groups,skillData,skillMechanics,skillSources,skillTraining,medicalSkills,skillVisuals,beginnerGuides;

function getCatalogView(key){
 try{return localStorage.getItem(storageKey("terje-view-v2-"+key))==="list"?"list":"grid";}
 catch{return "grid";}
}
function viewToggle(key,current,onChange){
 const group=el("div",undefined,"view-toggle");
 group.setAttribute("role","group");
 group.setAttribute("aria-label","View mode");
 for(const [value,label] of [["grid","Grid"],["list","List"]]){
  const button=document.createElement("button");
  button.type="button";
  button.className="view-option";
  button.textContent=label;
  button.setAttribute("aria-pressed",String(current===value));
  button.addEventListener("click",()=>{
   if(value===current)return;
   try{localStorage.setItem(storageKey("terje-view-v2-"+key),value)}catch{}
   onChange(value);
  });
  group.append(button);
 }
 return group;
}
function catalogControls(...nodes){return add(el("div",undefined,"catalog-controls"),...nodes);}
const linkSource=(path,line)=>a(path,source.repository+"/blob/"+source.commit+"/"+path+(line?"#L"+line:""));
const itemSection=i=>i.wiki_section||"items";
const itemCategory=i=>i.wiki_category||cats[i.category]||i.category;
const itemLink=i=>a(itemName(i)+" · "+itemCategory(i),"#item/"+encodeURIComponent(i.id));
const condLink=c=>a(c.name,"#condition/"+encodeURIComponent(c.id));
const associated=i=>conditions.filter(c=>(c.treatment?.matching_item_ids||c.medicine_links?.item_ids||[]).includes(i.id));
const toolFor=i=>tools.find(t=>t.id===i.id||t.id===i.parent);
const variantsFor=i=>groups.find(g=>g.variants.some(v=>v.id===i.id))?.variants||[i];
const ns="http://www.w3.org/2000/svg";
function uiIcon(name){const svg=document.createElementNS(ns,"svg"),use=document.createElementNS(ns,"use");svg.setAttribute("class","ui-icon");svg.setAttribute("aria-hidden","true");use.setAttribute("href","#ico-"+name);svg.append(use);return svg;}
const catIcons={Pills:"pill",Ampouls:"bottle",Injectors:"syringe",Salves:"salve",Tools:"kit",FirstAidKit:"kit",Drinks:"bottle",FixVanilla:"items"};
const action=(label,href,name,primary=false)=>{const link=a("",href);link.className="action"+(primary?" primary":"");return add(link,uiIcon(name),el("span",label));};
const iconName=id=>icons.find(i=>i.id===id)?.display_name||id.replace(/^TERJE_(BADGE|NOTIFIER)_/,"").toLowerCase().replace(/_/g," ").replace(/\b\w/g,c=>c.toUpperCase());
function statusTile(icon){const c=conditions.find(x=>x.icon_id===icon.id);const link=a("",c?"#condition/"+encodeURIComponent(c.id):"#icon/"+encodeURIComponent(icon.id));link.className="status-tile";return add(link,iconImage(icon.id),el("span",c?.name||iconName(icon.id)));}
function statusGrid(entries){return add(el("div",undefined,"status-grid"),...entries.map(statusTile));}
function categoryTiles(){const panel=el("div",undefined,"category-grid");for(const [k,label] of Object.entries(cats)){const n=groups.filter(g=>itemSection(g.item)==="items"&&g.item.category===k).length;if(!n)continue;const link=a("","#items/"+encodeURIComponent(k));link.className="category-tile";panel.append(add(link,uiIcon(catIcons[k]),el("span",label),el("small",String(n)),uiIcon("chevron")));}return panel;}
function itemFilters(category){const bar=el("nav",undefined,"filters");bar.setAttribute("aria-label","Item categories");for(const [key,label] of [["","All"],...Object.entries(cats)]){const link=a("","#items"+(key?"/"+encodeURIComponent(key):""));link.className="filter-chip";if(key===category)link.setAttribute("aria-current","page");if(key)link.append(uiIcon(catIcons[key]));link.append(el("span",label));bar.append(link);}return bar;}
// Project section registry. Route IDs are stable; planned entries never imply released gameplay.
const sections=[
 {id:"home",label:"Overview",icon:"home"},
 {id:"guides",label:"Guides",icon:"research"},
 {id:"medicine",label:"Medicine",icon:"kit",children:[
  {id:"items",label:"Medical items"},{id:"conditions",label:"Conditions & injuries"},{id:"icons",label:"Status icons"},{id:"procedures",label:"Medical procedures"}]},
 {id:"progression",label:"Skills & perks",icon:"research",children:[
  {id:"skills",label:"Skill encyclopedia"},{id:"training",label:"Skill Leveling"},{id:"skillbooks",label:"Skillbooks"},{id:"planner",label:"Progression planner"}]},
 {id:"survival",label:"Survival",icon:"items",children:[
  {id:"crafting",label:"Crafting"},
  {id:"equipment",label:"Equipment"},
  {id:"environment",label:"Environmental mechanics",status:"Planned",note:"Research will cover temperature, weather, fire, survival conditions and map-specific mechanics."}]},
 {id:"radiation",label:"Radiation",icon:"icons"},
 {id:"electronics",label:"Electronics",icon:"tools",status:"In development",children:[
  {id:"devices",label:"Devices",status:"Planned",note:"The upstream Electronics folder is marked IN PROGRESS. Device availability and behavior are not yet verified."},
  {id:"applications",label:"Applications",status:"Planned",note:"Upstream application implementations require research before publication."},
  {id:"electronic-mechanics",label:"Mechanics",status:"Planned",note:"Power, device interactions and program behavior will be documented from verified sources."}]},
 {id:"character",label:"My character",icon:"kit"},
 {id:"server-profiles",label:"Server profiles",icon:"research",status:"Planned",note:"Configuration imports and selectable server profiles are planned. Current calculators use upstream defaults."},
 {id:"tools",label:"Calculators",icon:"tools"},
 {id:"whats-new",label:"What's new",icon:"research",status:"Planned",note:"Automated upstream change detection and revision comparisons are planned. Current project changes are available in the repository history."},
 {id:"research",label:"Sources",icon:"research"}
];
const sectionPages=sections.flatMap(section=>section.children||[section]);
let mobileMenuToggle;
function setupNavigation(){
 const menu=document.querySelector(".sidebar nav");
 if(!menu)return;
 menu.id="section-navigation";menu.classList.add("section-navigation");
 mobileMenuToggle=el("button","Menu","nav-mobile-toggle");mobileMenuToggle.type="button";
 mobileMenuToggle.setAttribute("aria-controls",menu.id);mobileMenuToggle.setAttribute("aria-expanded","false");
 function close(){menu.classList.remove("is-mobile-open");mobileMenuToggle.setAttribute("aria-expanded","false");}
 mobileMenuToggle.addEventListener("click",()=>{const open=menu.classList.toggle("is-mobile-open");mobileMenuToggle.setAttribute("aria-expanded",String(open));});
 menu.before(mobileMenuToggle);
 function navLink(entry){
  const link=a("","#"+entry.id);link.dataset.nav=entry.id;
  if(entry.icon)link.append(uiIcon(entry.icon));
  link.append(el("span",entry.label,"nav-label"));
  if(entry.status)link.append(el("small",entry.status,"nav-pending"));
  link.addEventListener("click",close);return link;
 }
 menu.replaceChildren(...sections.map(section=>{
  if(!section.children)return navLink(section);
  const group=el("details",undefined,"nav-group"),summary=el("summary");
  group.dataset.section=section.id;
  summary.append(uiIcon(section.icon),el("span",section.label,"nav-label"));
  if(section.status)summary.append(el("small",section.status,"nav-pending"));
  group.append(summary,add(el("div",undefined,"nav-children"),...section.children.map(navLink)));
  return group;
 }));
}
function activeNav(view){
 const active={item:"items",skill:"skills",condition:"conditions",icon:"icons",search:"home"}[view]||view||"home";
 document.querySelectorAll("[data-nav]").forEach(link=>{
  if(link.dataset.nav===active)link.setAttribute("aria-current","page");else link.removeAttribute("aria-current");
 });
 document.querySelectorAll(".nav-group").forEach(group=>{
  const selected=Boolean(group.querySelector('[aria-current="page"]'));
  group.classList.toggle("is-active",selected);if(selected)group.open=true;
 });
}
function showPlannedSection(page){
 root.append(title(page.label,page.status||"Under research"),el("p",page.note||"Source research is pending."));
 for(const [label,id] of page.related||[])root.append(action(label,"#"+id,"items"));
 root.append(add(el("p"),a("Project roadmap","https://github.com/khthorse/TerjeModsWiki/blob/main/ROADMAP.md")));
}
function showTrainingCatalogue(books=false){
 root.append(title(books?"Skillbooks":"Skill Leveling & XP Sources","Verified upstream defaults; server settings and active perks may affect results."));
 if(!books)root.append(levelingGuide(skillTraining));
 const filter=el("select");filter.setAttribute("aria-label","Filter by skill");
 const all=el("option","All skills");all.value="";filter.append(all);
 for(const skill of skillData.skills){const option=el("option",skill.displayNameEn);option.value=skill.id;filter.append(option);}
 const panel=el("div");
 root.append(add(el("label","Skill: "),filter),panel);
 function draw(){
  panel.replaceChildren();
  const notes=pageSources(skillTraining.commit);if(books)panel.append(skillbookGuide(skillTraining,notes));
  let count=0;
  for(const skill of skillData.skills.filter(x=>!filter.value||x.id===filter.value)){
   if(!books){if(skillTraining.events.some(e=>e.skill===skill.id)){panel.append(add(el("h2"),a(skill.displayNameEn,"#skill/"+encodeURIComponent(skill.id))),trainingTable(skillTraining,skill.id,notes));count++;}continue;}
   const rows=skillTraining.books.filter(b=>b[1]===skill.id);
   if(!rows.length)continue;count++;
   const table=el("table",undefined,"severity-table"),head=el("thead"),body=el("tbody");
   head.append(add(el("tr"),...["Book","Eligible levels","Base XP"].map(x=>el("th",x))));
   for(const row of rows){
    const cell=add(el("td"),skillbookCell(row[0],skillVisuals,bookThumbnail));body.append(add(el("tr"),cell,el("td",row[2]+"–"+row[3]),add(el("td",String(row[4])),notes.cite([[skillTraining.files[row[5]],row[6]]]))));
   }
   panel.append(add(el("h2"),a(skill.displayNameEn,"#skill/"+encodeURIComponent(skill.id))),add(el("div",undefined,"table-scroll"),add(table,head,body)));
  }
  if(!count)panel.append(el("p","No verified entries for this skill."));
  if(count||books)panel.append(notes.section());
 }
 filter.addEventListener("change",draw);draw();
}
function showRadiationOverview(){
 root.append(title("Radiation","Optional TerjeRadiation module · upstream defaults"));
 const c=conditions.find(x=>x.id==="radiation");
 if(c)root.append(iconHeading(c.icon_id,el("h2",c.name)),el("p",c.summary),action("Radiation sickness & treatment","#condition/radiation","condition"));
 root.append(el("h2","Radiation status icons"),severityTable(icons.filter(i=>i.id==="TERJE_BADGE_RADIATION"||i.id==="TERJE_BADGE_ANTIRAD")),action("Immunity skill & radiation perks","#skill/immunity","research"));
}
function iconImage(id){const icon=icons.find(x=>x.id===id);if(!icon?.visual)return uiIcon("icons");const img=el("img",undefined,"hud-icon"+(icon.visual.kind==="upstream_documentation_icon"?" doc-icon":icon.visual.kind==="upstream_hud_atlas_sprite"?" atlas-icon":""));img.src=new URL("../"+icon.visual.path,import.meta.url).href;img.alt=icon.id.replace("TERJE_BADGE_","").toLowerCase()+(icon.visual.kind==="upstream_hud_atlas_sprite"?" (game HUD sprite)":" (upstream documentation icon)");img.loading="lazy";img.addEventListener("error",()=>img.replaceWith(uiIcon("icons")));return img;}
const romans=["","I","II","III","IV","V"];
function badgeColor(icon,level){const rule=icon.hud_color;return rule?.rule==="threshold"?(level<=rule.warning_max?"warning":"critical"):rule?.rule==="warning"?"warning":rule?.rule==="critical"?"critical":"default";}
function coloredBadge(icon,value){const color=badgeColor(icon,value),node=iconImage(icon.id),badge=el("span",undefined,"game-badge game-badge-"+color);if(icon.visual)node.classList.add("hud-"+color);badge.append(node);const label=hudBadgeText(icon.type,value);if(label && value!=null)badge.append(el("span",label,"game-badge-value"));return badge;}
function statusDescription(icon,c,level){if(c?.stages&&icon.type==="LEVELED")return c.stages[level-1]||c.summary;if(c?.id==="pain")return ["Mild pain; strength I pain relief can suppress it.","Moderate pain; strength II pain relief can suppress it.","Severe pain; strength III pain relief can suppress it. Treat the underlying injury."][level-1];return c?.summary||({"TERJE_BADGE_OVERDOSE":"Medication toxicity; stop adding overdose load and allow recovery.","TERJE_BADGE_ZVIRUS":"Zombie virus infection; the icon is red at all displayed levels.","TERJE_BADGE_BANDAGED_DIRTY":"Dirty bandages; rebandage or disinfect.","TERJE_BADGE_SUTURES_DIRTY":"Dirty sutures; disinfect or bandage as appropriate."}[icon.id]||"");}
function notifierDescription(c,level){const v=c?.notifier_levels?.find(x=>x.level===level);return v?`${v.min}–${v.max_inclusive?"":"<"}${v.max}${c.notifier_unit||""}. ${v.description||""}`:c?.summary||"Original notifier appearance";}
function statusRows(icon){const c=conditions.find(x=>x.icon_id===icon.id);return hudDisplayRows(icon).map(row=>({...row,description:statusDescription(icon,c,row.value)||icon.description}));}
function severityTable(entries,includeUnlinked=false){const table=el("table",undefined,"severity-table"),head=el("thead"),body=el("tbody");head.append(add(el("tr"),...["Status","Level / count","Description",""].map(t=>el("th",t))));for(const icon of entries){const c=conditions.find(x=>x.icon_id===icon.id);if(icon.type==="NOTIFIER"){for(const variant of icon.visual_variants||[]){const href=c?"#condition/"+encodeURIComponent(c.id)+"/"+(variant.index+1):"#icon/"+encodeURIComponent(icon.id);const img=notifierImage(icon,variant);body.append(add(el("tr"),add(el("td"),add(el("div",undefined,"severity-icon"),img,a(c?.name||iconName(icon.id),href))),el("td","Level "+romans[variant.index+1]+(variant.index===4?" · Blinking":"") ,"stage-value"),el("td",notifierDescription(c,variant.index+1)),add(el("td"),a("Details →",href))));}continue;}for(const row of statusRows(icon)){const href=c?"#condition/"+encodeURIComponent(c.id)+(icon.type==="LEVELED"?"/"+row.value:""):"#icon/"+encodeURIComponent(icon.id);const link=a(c?.name||iconName(icon.id),href),cell=add(el("td"),add(el("div",undefined,"severity-icon"),coloredBadge(icon,row.value),link));body.append(add(el("tr"),cell,el("td",row.label,"stage-value"),el("td",row.description||"Mechanics not yet documented."),add(el("td"),a(c?"Treatment →":"Details →",href))));}}if(includeUnlinked){const represented=new Set(entries.map(i=>i.id));for(const c of conditions.filter(c=>!represented.has(c.icon_id))){const href="#condition/"+encodeURIComponent(c.id);body.append(add(el("tr"),add(el("td"),add(el("div",undefined,"severity-icon"),conditionIcon(c),a(c.name,href))),el("td",c.wiki_icon?.kind==="editorial"?"Unconscious state · wiki symbol":"See condition"),el("td",c.summary||"Detailed explanation pending."),add(el("td"),a("Details →",href))));}}return add(el("div",undefined,"table-scroll"),add(table,head,body));}
function treatmentPanel(c,initial=1){
 const icon=icons.find(i=>i.id===c.icon_id);
 const ids=c.treatment?.matching_item_ids||c.medicine_links?.item_ids||[];
 const prop=c.treatment?.config_property||c.medicine_links?.config_property;
 const requiresMatching=["influenza","food_poisoning","rabies","pain"].includes(c.id);
 const candidates=groups.map(group=>{
  const matching=visualVariants(group.variants).filter(v=>ids.includes(v.id));
  if(!matching.length)return null;
  return matching.find(v=>Number.isFinite(v.raw_config?.[prop])&&v.raw_config[prop]>0)||matching[0];
 }).filter(Boolean);
 const notifierLevels=c.notifier_levels||[];
 const hasNotifierLevels=icon?.type==="NOTIFIER"&&notifierLevels.length>0;
 const hasSeverity=hasNotifierLevels||(icon?.type==="LEVELED"&&icon.hud_color?.rule!=="no_override");
 const severityLevels=hasNotifierLevels?notifierLevels.map(x=>x.level):[1,2,3];
 function severityLabel(level){return "Level "+romans[level];}
 function severityBadge(level){if(!hasNotifierLevels)return coloredBadge(icon,level);const v=icon.visual_variants?.find(v=>v.index===level-1);if(!v)return iconImage(icon.id);return notifierImage(icon,v);}
 function severityRange(level){const v=notifierLevels.find(x=>x.level===level);return v?notifierDescription(c,level):"";}
 if(!candidates.length)return null;

 const section=el("section",undefined,"calculator treatment-calculator");
 const severityPanel=el("div",undefined,"treatment-severity-panel");
 const statusPanel=el("div",undefined,"treatment-status-panel");
 const candidatePanel=el("div",undefined,"treatment-candidate-panel");
 const candidateGrid=el("div",undefined,"treatment-candidate-grid");
 const results=el("div",undefined,"calc-results treatment-results");
 const modifiersPanel=el("section",undefined,"treatment-modifiers");
 const candidateHeading=el("h4","Related treatment candidates");
 const candidateHelp=el("p",c.id==="mind"?"Every antidepressant strength works at every mind depletion level. Stronger medicine restores mental health faster, while duration determines how much is restored. The estimates assume no ongoing mental loss or other recovery bonuses.":"Choose an available medicine tile to calculate its effects. Treatments that do not meet the selected level remain visible but cannot be selected.","muted");
 let selectedSeverity=severityLevels.includes(initial)?initial:1;
 let selectedItemId=null;
 const bruiseCount=el("input");bruiseCount.type="number";bruiseCount.min="1";bruiseCount.max=String(c.recovery_calculator?.max||16);bruiseCount.step="1";bruiseCount.value="1";bruiseCount.setAttribute("aria-label","Number of bruises shown in HUD");

 const immunity=el("input");
 immunity.type="range";
 immunity.min="0";
 immunity.max="100";
 immunity.step="10";
 immunity.value="0";
 const immunityValue=el("output","0%");

 function mindEstimate(effect){
  const range=notifierLevels.find(x=>x.level===selectedSeverity);
  return mindRecovery(range,effect.level,effect.seconds,c.recovery_defaults);
 }
 function mindRange(est){
  const fmt=x=>String(Number(x.toFixed(2)));
  if(est.minAfter===est.maxAfter)return fmt(est.minAfter)+"%";
  return fmt(est.minAfter)+"–"+(est.maxAfterInclusive?"":"<")+fmt(est.maxAfter)+"%";
 }
 function eligibility(item){
  if(!prop)return {available:false,reason:"Treatment rule not mapped"};
  const effect=treatmentEffect(item.raw_config,prop);
  if(!effect)return {available:false,reason:"Missing or invalid effect configuration"};
  const value=effect.level;
  if(prop.endsWith("Level")){
   if(!Number.isFinite(value)||value<=0)return {available:false,reason:"No configured treatment strength"};
   if(c.id==="mind"){
    const estimate=mindEstimate(effect);
    return {available:true,reason:"Strength "+romans[value]+" · "+Number(estimate.gain.toFixed(2))+" points restoration",projection:"After effect: "+mindRange(estimate)};
   }
   if(c.id==="food_poisoning")return {available:true,reason:"Strength "+value+(value<selectedSeverity?" · can help later if still active":" · works below "+(value+1)+" internal points")};
   if(requiresMatching&&value<selectedSeverity)return {available:false,reason:"Strength "+value+" · needs level "+selectedSeverity};
   if(["influenza","rabies"].includes(c.id)&&selectedSeverity===3)return {available:true,reason:"Strength 3 · only helps below 4 internal points"};
   if(c.id==="radiation")return {available:true,reason:"Strength "+value+(value<selectedSeverity?" · may stall or worsen disease; still clears buffer":" · reduces radiation buffer")};
   if(c.id==="biohazard"&&value<selectedSeverity)return {available:true,reason:"Strength "+value+" · recovery only; level "+selectedSeverity+" suppresses symptoms"};
   if(c.id==="biohazard"&&selectedSeverity===3)return {available:true,reason:"Strength 3 · faster recovery, symptoms may persist at 4 or more points"};
   if(c.id==="biohazard")return {available:true,reason:"Strength "+value+" · suppresses symptoms at this level"};
   return {available:true,reason:"Strength "+value+(requiresMatching?" · meets level "+selectedSeverity:" · active treatment")};
  }
  const prefix=value==null?"":"Strength "+value+" · ";
  return {available:true,reason:prefix+"Effect duration · "+duration(effect.seconds)};
 }

 function updateResults(){
  results.replaceChildren();
  if(hasSeverity){
   results.append(
    add(el("div",undefined,"treatment-selected-severity"),severityBadge(selectedSeverity),el("strong",severityLabel(selectedSeverity))),
    el("p",hasNotifierLevels?severityRange(selectedSeverity):statusDescription(icon,c,selectedSeverity))
   );
  }
  const item=candidates.find(v=>v.id===selectedItemId);
  if(!item){
   results.append(el("p","Choose an available medicine above to see its calculated effect.","treatment-empty"));
   return;
  }
  const raw=item.raw_config;
  const {seconds,level:strength}=treatmentEffect(raw,prop);
  results.append(add(el("div",undefined,"treatment-selected-item"),el("span","Selected treatment","tag"),itemLink(item)));
  const grid=el("div",undefined,"result-grid");
  const metric=(label,value)=>add(el("div",undefined,"result"),el("small",label),el("div",value,"metric"));
  if(strength!=null)grid.append(metric(c.id==="hemostasis"?"Effective strength":"Treatment strength",String(strength)));
  grid.append(
   metric("Effect duration per application",duration(seconds)),
   metric("Overdose load added per application",Number.isFinite(raw.overdosedIncrement)?((raw.overdosedIncrement>0?"+":"")+raw.overdosedIncrement):"Not configured")
  );
  if(c.id==="mind"&&seconds>0&&strength>0&&c.recovery_defaults){
   const est=mindEstimate({level:strength,seconds});
   grid.append(metric("Restoration per second",est.rate.toFixed(3)+" points"),metric("Restoration during effect",est.gain.toFixed(2)+" points"),metric("Estimated mind after effect",mindRange(est)));
   if(est.rate>0)grid.append(metric("Time to full with continuous effect",duration(Math.ceil(est.minSeconds))+"–"+duration(Math.ceil(est.maxSeconds))));
   if(est.rate>0){const lo=Math.ceil(est.minSeconds/seconds),hi=Math.ceil(est.maxSeconds/seconds);grid.append(metric("Applications for continuous coverage",lo===hi?String(lo):lo+"–"+hi));}
   const coverage=est.fullRecovery==="all"?"One configured effect can reach full mind from this entire range.":est.fullRecovery==="some"?"One configured effect can reach full mind from part of this range.":"One configured effect cannot reach full mind from this range, but still restores mental health.";
   results.append(grid,el("p",coverage),el("p","Estimates use one configured application, no existing antidepressant, no Pharmacology or Iron Mind bonus, no sleep recovery and no ongoing degradation. Restoration caps at 100. Time to full assumes continuous effect at the same rate.","muted"));
  }else if(c.recovery_calculator&&seconds>0){
   const model=c.recovery_calculator;
   const count=Math.max(1,Math.min(model.max,Math.trunc(Number(bruiseCount.value))||1));
   const range=c.id==="hematoma"?{min:count-1+1e-7,max:count,max_inclusive:true}:c.id==="concussion"?{min:1+1e-7,max:model.max,max_inclusive:true}:{min:selectedSeverity,max:selectedSeverity===3?model.max:selectedSeverity+1,max_inclusive:selectedSeverity===3};
   const est=treatmentCoverage(model,range,strength,seconds);
   const timeText=est.minSeconds===null?"Not achieved":est.maxSeconds===null?"From "+duration(est.minSeconds)+"; upper range not cleared":est.minSeconds===est.maxSeconds?duration(est.minSeconds):duration(est.minSeconds)+" – "+duration(est.maxSeconds);
   const countText=est.minApplications===null?"Not achieved":est.maxApplications===null?"From "+est.minApplications+"; upper range not cleared":est.minApplications===est.maxApplications?String(est.minApplications):est.minApplications+"–"+est.maxApplications;
   grid.append(metric("Time to zero with continuous effect",timeText),metric("Applications for continuous coverage",countText));
   results.append(grid,el("p","Starting internal value: "+(c.id==="hematoma"?"More than "+(count-1)+" to "+count: c.id==="concussion"?"Above 1 to 3":range.min+" to "+(range.max_inclusive?"":"below ")+range.max)+". The HUD does not reveal the exact value.","muted"),el("p",model.assumptions,"muted"));
   if(est.maxSeconds===null)results.append(el("p","Some or all of the selected range does not clear with this medicine under these assumptions. Recheck the condition and its hidden severity; no finite application count is calculated for those values.","character-warning"));
   if(model.kind==="poison"){
    const starts=[range.min,range.max_inclusive?range.max:range.max-1e-7];
    const compare=events=>starts.map(poison=>{
     const {history}=simulateTreatment(pharmacology,{poison,duration:1800,events});
     return {hidden:history.find(row=>!row.poisonHud)?.at,clear:history.find(row=>!row.poison)?.at};
    });
    const one=compare([{at:0,item,amount:1}]),natural=compare([]);
    const times=(rows,key)=>rows.map(row=>duration(row[key])).join(" – ");
    grid.append(metric("Badge disappears after one application",times(one,"hidden")),
      metric("Zero after one application",times(one,"clear")),metric("Zero without treatment",times(natural,"clear")));
    results.append(el("p","Level III can hide 3 to 5 points. Strength III starts helping below 4 points. Weaker medicine can start helping as the load falls, or expire first. After the badge disappears, some poison can remain."),
      details("Timing assumptions",el("p","Upstream defaults, no perks or new exposure. Each nominal one-second update uses the level read before the timer changes. Below one point even an untreated character clears 0.006 points per second. Live timing varies.")));
   }else if(model.naturalDecay||model.kind==="biohazard"){
    const natural=model.naturalDecay||model.decay;
    results.append(el("p","Without medicine, and under the stated assumptions, natural recovery is "+natural+" internal points per second. Continuous medicine coverage is not the minimum number of applications needed if you allow natural recovery."));
   }
   results.append(el("p","These estimates use nominal game update intervals. Applications are full configured effect units needed to maintain uninterrupted coverage, not instructions to consume them together. Health loss and survival during treatment are not simulated.","muted"));
  }else if(c.id==="sepsis"&&seconds>0){
   const coverage=sepsisCoverage(selectedSeverity,seconds,Number(immunity.value)/100);
   grid.append(
    metric("Continuous effect needed",Math.ceil(coverage.minSeconds/60)+"–"+Math.ceil(coverage.maxSeconds/60)+" min"),
    metric("Full-duration applications",coverage.minApplications===coverage.maxApplications?String(coverage.minApplications):coverage.minApplications+"–"+coverage.maxApplications)
   );
   results.append(
    grid,
    el("p","Uses upstream defaults with sepsis enabled and damage allowed. Assumes the infection source has been removed, no existing antisepsis effect, no pharmacology bonus and uninterrupted coverage. The displayed stage is a range, not an exact disease value."),
    el("p","Applications are coverage estimates, not simultaneous doses or a safe dosing schedule. Monitor overdose and recheck the status.")
   );
  }else{
   results.append(grid,el("p",c.id==="hemostasis"?`Configured strength is ${raw[prop]}. The game caps it at 1, which halves wound bleeding while active. Duration shown is the configured time.`:c.id==="pain"?"Painkillers suppress symptoms; treat the underlying injury as well.":"This shows the configured effect duration and strength. Total doses and estimated time to clear the condition will be added when the recovery model is complete.","muted"));
  }
  const usage=itemUseGuide(item);if(usage)results.append(el("p",usage.text,"muted"));
  const risks=itemRisks(raw).filter(r=>r.id!=="overdose"),direct=itemDirectEffects(raw).filter(d=>d.value<0);
  if(risks.length||direct.length)results.append(el("h4","Other effects to account for"),add(el("ul"),...risks.map(r=>el("li",r.name+" · "+r.display)),...direct.map(d=>el("li",d.name+" · "+d.display))));
  results.append(el("p","Treatment strength is the configured medicine tier (where applicable). Effect duration is active time for one full configured application, before perks or existing effects. Overdose load is a game stat, not a percentage; it accumulates and decays independently of treatment. A coverage count does not establish a safe repeat-treatment interval.","muted"));
 }

 function selectItem(id){
  selectedItemId=selectedItemId===id?null:id;
  renderCandidates();
  updateResults();
 }

 function renderCandidates(){
  candidateGrid.replaceChildren();
  for(const item of candidates){
   const state=eligibility(item);
   const selected=selectedItemId===item.id;
   const card=el("article",undefined,"treatment-candidate"+(state.available?" treatment-candidate-available":" treatment-candidate-unavailable")+(selected?" treatment-candidate-selected":""));
   card.setAttribute("aria-pressed",String(selected));
   if(state.available){
    card.setAttribute("role","button");
    card.setAttribute("aria-label","Select "+itemName(item)+". "+state.reason);
    card.tabIndex=0;
    card.addEventListener("click",event=>{
     if(event.target.closest("a"))return;
     selectItem(item.id);
    });
    card.addEventListener("keydown",event=>{
     if(event.target!==card)return;
     if(event.key==="Enter"||event.key===" "){
      event.preventDefault();
      selectItem(item.id);
     }
    });
   }else{
    card.setAttribute("aria-disabled","true");
    card.tabIndex=-1;
   }

   const preview=el("div",undefined,"treatment-candidate-thumb");
   const image=visualVariants(variantsFor(item)).map(thumbnailImage).find(Boolean);
   if(image)preview.append(image);
   else preview.append(uiIcon(catIcons[item.category]||"items"));

   const info=el("div",undefined,"treatment-candidate-info");
   info.append(
    add(el("h4"),itemLink(item)),
    el("small",cats[item.category]||item.category),
    el("span",state.reason,"treatment-candidate-status")
   );
   if(state.projection)info.append(el("small",state.projection,"treatment-candidate-status"));
   card.append(preview,info);
   candidateGrid.append(card);
  }
 }

 function renderSeverity(){
  severityPanel.replaceChildren();
  if(!hasSeverity)return;
  severityPanel.append(
   el("h4","Select condition severity"),
   el("p",hasNotifierLevels?"Choose the matching notifier. Each level shows a range of remaining mental health, not the medicine strength required.":"Choose the matching in-game badge. Medicine availability updates with the selected level.","muted")
  );
  const tiles=el("div",undefined,"treatment-severity-grid");
  for(const level of severityLevels){
   const button=el("button",undefined,"treatment-severity-option"+(selectedSeverity===level?" is-selected":""));
   button.type="button";
   button.setAttribute("aria-pressed",String(selectedSeverity===level));
   button.append(severityBadge(level),el("span",severityLabel(level)));if(hasNotifierLevels)button.append(el("small",severityRange(level)));
   button.addEventListener("click",()=>chooseSeverity(level));
   tiles.append(button);
  }
  severityPanel.append(tiles);
 }

 function chooseSeverity(level){
  selectedSeverity=level;
  const selected=candidates.find(v=>v.id===selectedItemId);
  if(selected&&!eligibility(selected).available)selectedItemId=null;
  renderSeverity();
  renderCandidates();
  updateResults();
 }

 function renderStaticStatus(){
  statusPanel.replaceChildren();
  if(!icon||hasSeverity)return;
  if(icon.type==="DEFAULT"){
   statusPanel.append(
    el("h4","In-game status indicator"),
    add(el("div",undefined,"treatment-static-status"),
     iconImage(icon.id),
     add(el("div"),el("strong","Active"),el("small","Single HUD icon · no level I–III"))
    ),
    el("p","This condition uses one status icon in the HUD. The game does not display selectable severity levels for it.","muted")
   );
  }else if(icon.type==="COUNTER"){
   if(c.id==="hematoma"){statusPanel.append(el("h4","Number of bruises"),add(el("label","HUD counter: "),bruiseCount),el("p","Enter the count shown in game; each displayed bruise can already be partially healed.","muted"));bruiseCount.addEventListener("input",updateResults);return;}
   const examples=el("div",undefined,"treatment-status-examples");
   for(const row of hudDisplayRows(icon)){
    examples.append(add(el("div",undefined,"treatment-status-example"),coloredBadge(icon,row.value),el("span",row.label)));
   }
   statusPanel.append(
    el("h4","In-game counter display"),
    examples,
    el("p","This HUD icon displays a count rather than severity levels. The examples show the counter presentation; they are not treatment selections.","muted")
   );
  }
 }

 function renderModifiers(){
  modifiersPanel.replaceChildren();
  if(c.id!=="sepsis")return;
  modifiersPanel.append(
   add(el("div",undefined,"treatment-modifier-heading"),
    el("h4","Character stats & modifiers"),
    el("p","Adjust the character stat used by this calculation. The value is an assumption, not a live game reading.","muted")
   )
  );
  immunity.id="sepsis-immunity-range";
  const label=el("label",undefined,"treatment-modifier-label");
  label.htmlFor=immunity.id;
  label.append(el("span","Internal immunity"),immunityValue);
  const ticks=add(el("div",undefined,"treatment-modifier-ticks"),el("span","0%"),el("span","100%"));
  modifiersPanel.append(add(el("div",undefined,"treatment-modifier-control"),label,add(el("div",undefined,"treatment-modifier-range"),immunity,ticks)));
 }

 immunity.addEventListener("input",()=>{
  immunityValue.textContent=immunity.value+"%";
  updateResults();
 });

 section.append(add(el("div",undefined,"calc-header"),uiIcon("tools"),el("h3","Treatment selector & calculator")));
 if(hasSeverity){
  renderSeverity();
  section.append(severityPanel);
 }else{
  renderStaticStatus();
  if(icon)section.append(statusPanel);
 }
 candidatePanel.append(candidateHeading,candidateHelp,candidateGrid);
 section.append(candidatePanel,results);
 if(c.id==="sepsis"){
  renderModifiers();
  section.append(modifiersPanel);
 }
 renderCandidates();
 updateResults();
 return section;
}
// Vanilla DisplayTendencyNormal: status 1–2 white, 3 yellow, 4 red, 5 red/white blinking.
function notifierImage(icon,v){
 const level=v.index+1,color=icon.notifier_color?.levels.find(x=>x.level===level)?.color||"default";
 const img=el("img",undefined,"hud-icon atlas-icon hud-"+color);
 img.src=localAsset(v.path);img.alt="Level "+level+(level===5?" (blinking red/white in game)":"");
 if(level===5)img.title="Flashes red and white in game; shown red here for readability.";
 return img;
}
function hudColorExamples(id){const icon=icons.find(x=>x.id===id),rule=icon?.hud_color;if(icon?.type==="NOTIFIER"){const row=el("div",undefined,"hud-examples");for(const v of icon.visual_variants||[]){const img=notifierImage(icon,v);row.append(add(el("div",undefined,"hud-example"),img,el("span","Level "+romans[v.index+1]+(v.index===4?" · Blinking in game":""))));}return add(el("section",undefined,"hud-reference"),el("h2","HUD notifier appearance"),row,el("p","Original notifier sprites tinted by inherited DayZ severity rules. Level 5 alternates red and white in game; displayed red here.","muted"));}if(!rule)return null;const row=el("div",undefined,"hud-examples");for(const example of hudDisplayRows(icon)){const color=badgeColor(icon,example.value);const label=example.label+" · "+({warning:"Warning",critical:"Critical",default:"Default"}[color]);row.append(add(el("div",undefined,"hud-example"),coloredBadge(icon,example.value),el("span",label)));}return add(el("section",undefined,"hud-reference"),el("h2","HUD appearance"),row,el("p","Counter icons use example numbers. Colors apply when Core.ColorizedHudBadges is enabled (upstream default). Server settings may differ.","muted"),details("Color rule source",linkSource(icon.evidence?.path||"TerjeMedicine/Scripts/5_Mission/IngameHud.c",rule.line),linkSource("TerjeCore/Scripts/5_Mission/IngameHud.c",144),linkSource("TerjeCore/Layouts/BadgeTemplate.layout")));}
function iconHeading(id,node){return add(el("div",undefined,"icon-heading"),iconImage(id),node);}
function conditionIcon(c){
 if(c.wiki_icon?.kind==="editorial"){const svg=uiIcon(c.wiki_icon.symbol);svg.classList.add("editorial-condition-icon","hud-icon");svg.setAttribute("role","img");svg.removeAttribute("aria-hidden");svg.setAttribute("aria-label",c.wiki_icon.label);return svg;}
 return iconImage(c.icon_id);
}
function editorialConditionGrid(){
 const tiles=conditions.filter(c=>c.wiki_icon?.kind==="editorial").map(c=>{const tile=a("","#condition/"+encodeURIComponent(c.id));tile.className="status-tile";return add(tile,conditionIcon(c),el("span",c.name),el("small","Wiki symbol · not a HUD icon"));});
 return add(el("div",undefined,"status-grid"),...tiles);
}
function variantSummary(i){const v=visualVariants(variantsFor(i));return v.length>1?v.length+" appearances / class variants":null;}

const approved=v=>v?.status==="verified"&&v.path;
let viewerModule;
function modelPreview(v,compact=false){
 const model=v.presentation?.model;if(!approved(model))return null;
 const pane=el("div",undefined,"model-pane"+(compact?" model-pane-compact":""));
 const fallback=()=>thumbnailImage(v)||el("p","3D preview unavailable.","model-fallback");
 pane.append(el("div","Loading 3D model…","model-loading"));
 viewerModule??=import(localAsset("assets/vendor/model-viewer.min.js"));
 viewerModule.then(()=>customElements.whenDefined("model-viewer")).then(()=>{
  if(!pane.isConnected)return;
  const viewer=el("model-viewer",undefined,"item-model");
  viewer.setAttribute("src",localAsset(model.path));
  viewer.setAttribute("alt",itemName(v)+" interactive 3D model");
  viewer.setAttribute("camera-controls","");
  viewer.setAttribute("camera-orbit",model.camera_orbit||"auto auto 100%");
   viewer.setAttribute("camera-target","auto auto auto");
  viewer.setAttribute("min-camera-orbit","auto auto 35%");
  viewer.setAttribute("max-camera-orbit","auto auto 180%");
  viewer.setAttribute("interaction-prompt","none");
  viewer.setAttribute("touch-action","pan-y");
  viewer.setAttribute("shadow-intensity","1");
  viewer.setAttribute("loading",compact?"lazy":"eager");
  if(compact)viewer.classList.add("item-model-compact");
  if(approved(v.presentation?.thumbnail)){
    const posterPath=localAsset(v.presentation.thumbnail.path);
    viewer.setAttribute("poster",posterPath);
    const poster=el("img");
    poster.slot="poster";
    poster.className="model-poster";
    poster.src=posterPath;
    poster.alt="";
    poster.setAttribute("aria-hidden","true");
    viewer.append(poster);
   }
  viewer.addEventListener("error",()=>pane.replaceChildren(fallback()),{once:true});
  pane.replaceChildren(viewer);
 }).catch(()=>{viewerModule=undefined;pane.replaceChildren(fallback());});
 return pane;
}
function bookThumbnail(id){const item=items.find(i=>i.id===id);return item?thumbnailImage(item):null;}
function thumbnailImage(v){const t=v.presentation?.thumbnail;if(!approved(t))return null;const img=el("img",undefined,"item-thumbnail");img.src=localAsset(t.path);img.alt=itemName(v);img.loading="lazy";img.addEventListener("error",()=>img.remove());return img;}
function appearanceOptions(i){
 const variants=visualVariants(variantsFor(i));
 const options=[],seen=new Set();
 for(const v of variants){
  const p=v.presentation||{};
  for(const appearance of (p.appearances?.length?p.appearances:[p])){
   if(!approved(appearance.thumbnail)&&!approved(appearance.model))continue;
   const key=appearance.thumbnail?.path||appearance.model?.path;
   if(seen.has(key))continue;seen.add(key);
   options.push({...v,presentation:{...p,...appearance,label:p.state||p.state_labels?.[String(appearance.label||"").toLowerCase()]||appearance.label||p.label||itemName(v),variant:p.variant||"",state:p.state||p.state_labels?.[String(appearance.label||"").toLowerCase()]||""}});
  }
 }
 return options.sort((a,b)=>Number(!!b.presentation.primary)-Number(!!a.presentation.primary));
}
function appearanceSwitcher(i,context="grid"){
 const available=appearanceOptions(i).filter(v=>approved(v.presentation?.thumbnail));
 const wrapper=el("div",undefined,"appearance-switcher appearance-switcher-"+context);
 if(!available.length){wrapper.append(uiIcon(catIcons[i.category]||"items"));return wrapper;}
 const img=el("img",undefined,"item-thumbnail appearance-switcher-image");
 let selected=0,timer=null;
 const show=index=>{img.src=localAsset(available[index].presentation.thumbnail.path);img.alt=itemName(i)+" — "+available[index].presentation.label;};
 const cycle=()=>{selected=(selected+1)%available.length;show(selected);};
 show(0);wrapper.append(img);
 if(available.length>1){
  wrapper.classList.add("has-alternates");wrapper.tabIndex=0;wrapper.setAttribute("role","button");wrapper.setAttribute("aria-label","Preview alternate appearance of "+itemName(i));
  wrapper.addEventListener("pointerenter",e=>{if(e.pointerType==="mouse"){clearInterval(timer);let index=selected;show(index=(index+1)%available.length);timer=setInterval(()=>{if(!wrapper.isConnected){clearInterval(timer);return;}show(index=(index+1)%available.length);},1000);}});
  wrapper.addEventListener("pointerleave",()=>{clearInterval(timer);show(selected);});
  wrapper.addEventListener("pointerup",e=>{if(e.pointerType!=="mouse")cycle();});
  wrapper.addEventListener("keydown",e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();cycle();}});
 }
 return wrapper;
}
// Exact-variant approved art only: never borrow an image or footprint from a
// visually similar class whose inventory size may differ.
function inventoryPreview(size,variants=[],cargo=false,compact=false){
 const f=inventoryFootprint(size),wrap=el("div",undefined,"inventory-preview"+(compact?" inventory-preview-compact":""));
 if(!f){wrap.append(el("span",cargo&&Array.isArray(size)&&size.length===0?"No cargo":"Not resolved","muted"));return wrap;}
 const label=f.columns+" × "+f.rows+" · "+f.slots+" "+(f.slots===1?"slot":"slots");
 const cells=el("div",undefined,"inventory-footprint"+(cargo?" inventory-footprint-cargo":""));
 const cell=Math.min(compact?22:36,(compact?110:216)/Math.max(f.columns,f.rows));
 cells.style.setProperty("--inventory-width",(cell*f.columns)+"px");
 cells.style.setProperty("--inventory-height",(cell*f.rows)+"px");
 cells.style.setProperty("--inventory-columns",String(f.columns));
 cells.style.setProperty("--inventory-rows",String(f.rows));
 cells.setAttribute("role","img");
 cells.setAttribute("aria-label",(cargo?"Cargo capacity: ":"Inventory footprint: ")+label);
 if(!cargo){
  for(const v of variants){
   const appearance=(v.presentation?.appearances||[]).find(a=>approved(a.thumbnail));
   const image=thumbnailImage(v)||(appearance?thumbnailImage({...v,presentation:{...v.presentation,...appearance}}):null);
   if(image){image.alt="";image.classList.add("inventory-footprint-art");cells.append(image);break;}
  }
 }
 wrap.append(cells,el("span",label,"inventory-footprint-label"));
 return wrap;
}
function appearanceGallery(i){
 const options=appearanceOptions(i);
 if(!options.length)return null;
 const panel=el("div"),controls=el("div",undefined,"appearance-options"),caption=el("p"),footprint=el("div",undefined,"appearance-footprint");
 const buttons=[],sections=new Map();
 function choose(index){
  const v=options[index];panel.replaceChildren(modelPreview(v)||thumbnailImage(v)||el("p","Preview unavailable"));
  caption.textContent=[v.presentation.variant,v.presentation.label,v.id].filter(Boolean).join(" · ");
  footprint.replaceChildren();
  if(inventoryFootprint(v.size))footprint.append(el("strong","Inventory footprint"),inventoryPreview(v.size,[v]));
  if(inventoryFootprint(v.cargo))footprint.append(el("strong","Cargo capacity"),inventoryPreview(v.cargo,[],true));
  footprint.hidden=!footprint.childElementCount;
  buttons.forEach((b,n)=>b.setAttribute("aria-pressed",String(n===index)));
 }
 for(const [index,v] of options.entries()){
  const b=el("button");b.type="button";b.title=v.presentation.label;
  const img=thumbnailImage(v);if(img)b.append(img);
  b.append(el("span",v.presentation.label));b.addEventListener("click",()=>choose(index));buttons.push(b);const variant=v.presentation.variant;if(variant){if(!sections.has(variant)){const section=el("div",undefined,"appearance-variant-group");section.append(el("h3",variant));const row=el("div",undefined,"appearance-options");section.append(row);sections.set(variant,row);controls.append(section);}sections.get(variant).append(b);}else controls.append(b);
 }
 choose(0);
 return add(el("section"),el("h2","In-game appearances"),add(el("div",undefined,"appearance-preview-layout"),panel,footprint),caption,controls,el("p","Drag to rotate · scroll or pinch to zoom","model-hint"));
}
function itemCard(i){const effects=itemEffectSummary(i.raw_config),allRisks=itemRisks(i.raw_config),risks=itemRiskSummary(i.raw_config),overdose=allRisks.find(r=>r.id==="overdose"),thumb=appearanceSwitcher(i,"grid");const link=a(itemName(i),"#item/"+encodeURIComponent(i.id));const summary=[effects||(risks?"Harmful: "+risks:i.description||"Effect details pending."),overdose?"Overdose "+overdose.display:null].filter(Boolean).join(" · ");return add(el("article",undefined,"card item-card"),add(el("div",undefined,"item-thumb"),thumb),add(el("div",undefined,"item-copy"),el("div",itemCategory(i),"tag"),add(el("h3"),link),el("p",summary),el("small",variantSummary(i)||"")));}
function conditionCard(c){return add(el("article",undefined,"card condition-card"),conditionIcon(c),add(el("div"),add(el("h3"),condLink(c)),el("p",c.summary)));}
function listCards(list){const g=grid();for(const r of list)g.append(r.kind==="item"?itemCard(r.data):r.kind==="condition"?conditionCard(r.data):r.kind==="skill"?skillCard(r.data):statusTile(r.data));return g;}

function catalogItemCard(i,view){
 const card=itemCard(i),copy=card.querySelector(".item-copy");
 if(view==="grid"){
  card.classList.add("catalog-item-grid");
  const summary=copy.querySelector("p"),effects=itemEffects(i.raw_config);
  const names=effects.slice(0,2).map(e=>e.name);
  if(summary)summary.textContent=names.length?names.join(" · ")+(effects.length>2?" +"+(effects.length-2)+" more":""):itemRiskSummary(i.raw_config)||i.description||"Effect details pending.";
  const variants=copy.querySelector("small");
  if(variants)variants.remove();
  const overdose=itemRisks(i.raw_config).find(r=>r.id==="overdose");
  if(overdose)copy.append(el("small","Overdose "+overdose.display,"item-compact-risk"));
 }else{
  card.classList.add("catalog-item-list");
  const related=associated(i);
  if(related.length)copy.append(el("small","Treatment candidates: "+related.map(c=>c.name).join(" · "),"item-related"));
 }
 return card;
}
function itemAppearanceCell(i){
 return appearanceSwitcher(i,"list");
}
function itemInventoryDetails(i){
 const rows=itemPropertyRows(variantsFor(i));
 const block=el("div",undefined,"item-table-inventory");
 block.append(el("strong","Inventory properties"));
 for(const row of rows){
  const labels=row.variants.map(v=>v.presentation?.label||itemVariantLabel(v)).join(" / ");
  const parts=[
   row.weight_g==null?null:"Weight: "+row.weight_g+" g",
   row.quantity_max==null?null:"Quantity: "+(row.quantity_initial==null?"—":row.quantity_initial)+" / "+row.quantity_max
  ].filter(Boolean);
  const dimensions=el("div",undefined,"inventory-list-dimensions");
  if(inventoryFootprint(row.size))dimensions.append(add(el("div"),el("small","Size"),inventoryPreview(row.size,row.variants,false,true)));
  if(inventoryFootprint(row.cargo))dimensions.append(add(el("div"),el("small","Cargo"),inventoryPreview(row.cargo,[],true,true)));
  if(rows.length>1&&(dimensions.childElementCount||parts.length))block.append(el("p",labels));
  if(dimensions.childElementCount)block.append(dimensions);
  if(parts.length)block.append(el("p",parts.join(" · ")));
 }
 return block;
}
function itemTableDetails(i){
 const cell=el("div",undefined,"item-table-details");
 const guide=itemUseGuide(i);
 if(guide){
  cell.append(add(el("div",undefined,"item-table-usage"),el("strong",guide.title),el("p",guide.text)));
 }else{
  cell.append(add(el("div",undefined,"item-table-usage item-table-usage-pending"),el("strong","Usage"),el("p","Detailed usage instructions have not been documented for this item yet.")));
 }
 const effects=itemEffects(i.raw_config);
 const effectSection=el("div",undefined,"item-table-effects");
 effectSection.append(el("strong","Effects"));
 if(!effects.length)effectSection.append(el("p","No mapped medical effects are currently documented."));
 for(const effect of effects){
  const meta=[effect.level==null?null:effect.levelLabel+" "+effect.level,effect.seconds==null?null:"Duration: "+duration(effect.seconds)].filter(Boolean).join(" · ");
  effectSection.append(add(el("div",undefined,"item-table-effect"),
   el("strong",effect.name),
   el("small",meta||"Timed effect","item-table-effect-meta"),
   el("p",effect.description),
   el("p",effect.mechanics,"muted")
  ));
 }
 cell.append(effectSection);
 const related=associated(i);
 if(related.length){
  const links=el("div",undefined,"item-table-related");
  links.append(el("strong","Related conditions"));
  for(const c of related)links.append(add(el("span"),condLink(c)));
  cell.append(links);
 }
 return cell;
}
function itemTableRisks(i){
 const cell=el("div",undefined,"item-table-risks");
 const risks=itemRisks(i.raw_config),direct=itemDirectEffects(i.raw_config);
 if(risks.length){
  cell.append(el("strong","Risks and harmful effects"));
  for(const risk of risks)cell.append(add(el("div",undefined,"item-table-risk"),el("strong",risk.name+" · "+risk.display),el("p",risk.description)));
 }
 if(direct.length){
  cell.append(el("strong","Immediate effects"));
  for(const effect of direct)cell.append(add(el("div",undefined,"item-table-risk"),el("strong",effect.name+" · "+effect.display),el("p",effect.description)));
 }
 cell.append(itemInventoryDetails(i));
 if(!risks.length&&!direct.length)cell.prepend(el("p","No mapped harmful or immediate effects."));
 return cell;
}
function itemListTable(rows){
 const table=el("table",undefined,"item-list-table");
 const head=el("thead"),body=el("tbody");
 head.append(add(el("tr"),...["Item","Appearance(s)","Use & effects","Risks & inventory"].map(label=>el("th",label))));
 for(const row of rows){
  const i=row.data;
  const item=el("td",undefined,"item-table-item");
  item.append(add(el("h3"),a(itemName(i),"#item/"+encodeURIComponent(i.id))),
   el("div",itemCategory(i),"tag"),
   el("p",i.description||"Description not yet documented."),
   el("small",i.id));
  body.append(add(el("tr"),
   item,
   add(el("td",undefined,"item-table-appearances"),itemAppearanceCell(i)),
   add(el("td",undefined,"item-table-detail-cell"),itemTableDetails(i)),
   add(el("td",undefined,"item-table-risk-cell"),itemTableRisks(i))
  ));
 }
 table.append(head,body);
 return add(el("div",undefined,"table-scroll item-catalog-scroll"),table);
}
function catalogItemPanel(rows,view){
 if(view==="grid"){
  const panel=el("div",undefined,"catalog-grid");
  for(const row of rows)panel.append(catalogItemCard(row.data,"grid"));
  return panel;
 }
 return itemListTable(rows);
}
function conditionCatalogCard(c,kind){
 const card=el("article",undefined,"card condition-card catalog-condition-card");
 const copy=el("div",undefined,"condition-copy");
 copy.append(el("div",kind,"tag"),add(el("h3"),condLink(c)),el("p",c.summary||"Detailed explanation pending."));
 if(c.stages?.length&&!c.wiki_icon)copy.append(el("small",c.stages.length+" documented severity stages"));
 if(c.wiki_icon?.kind==="editorial")copy.append(el("small",c.wiki_icon.label));card.append(conditionIcon(c),copy);
 return card;
}
function conditionCatalogGrid(){
 const panel=el("div",undefined,"condition-grid-groups");
 for(const [heading,kind,entries] of [["Conditions","Condition",medicalConditions],["Injuries","Injury",medicalInjuries]]){
  if(!entries?.length)continue;
  const section=el("section",undefined,"condition-grid-section");
  section.append(el("h2",heading));
  const cards=el("div",undefined,"catalog-grid condition-catalog-grid");
  for(const c of entries)cards.append(conditionCatalogCard(c,kind));
  section.append(cards);
  panel.append(section);
 }
 return panel;
}
function showItems(category,view=getCatalogView("items")){
 const rows=records.filter(r=>r.kind==="item"&&itemSection(r.data)==="items"&&(!category||r.data.category===category));
 root.replaceChildren(title(category?cats[category]:"Items",rows.length+" item entries"));
 root.append(catalogControls(itemFilters(category),viewToggle("items",view,next=>showItems(category,next))),catalogItemPanel(rows,view));
}

function showEquipment(view=getCatalogView("equipment")){
 const rows=records.filter(r=>r.kind==="item"&&itemSection(r.data)==="equipment");
 root.replaceChildren(title("Survival equipment",rows.length+" catalog entries · coverage in progress"),catalogControls(viewToggle("equipment",view,showEquipment)),catalogItemPanel(rows,view));
}
function showConditions(view=getCatalogView("conditions")){
 const entries=icons.filter(i=>conditions.some(c=>c.icon_id===i.id)&&i.hud_color);
 root.replaceChildren(title("Conditions & injuries","Symptoms, causes and treatment. Counter badges show representative numbers."),catalogControls(viewToggle("conditions",view,next=>showConditions(next))));
 root.append(view==="grid"?conditionCatalogGrid():severityTable(entries,true),action("Browse status icons","#icons","icons"));
}

function showSearch(){const q=search.value,found=searchRecords(records,q);activeNav("search");root.replaceChildren(title("Search results",found.length+" matches for “"+q+"”"));for(const [kind,label,icon] of [["item","Items","items"],["condition","Conditions","condition"],["icon","Status icons","icons"],["skill","Skills & perks","research"]]){const rows=found.filter(r=>r.kind===kind);if(!rows.length)continue;const section=el("section",undefined,"search-group");section.append(add(el("h2"),uiIcon(icon),el("span",label+" ("+rows.length+")")),kind==="icon"?statusGrid(rows.map(r=>r.data)):listCards(rows));root.append(section);}if(!found.length)root.append(el("p","No matches. Try an item name, class ID or a broader symptom.","empty"));}
function itemVariantLabel(v){
 if(v.presentation?.variant||v.presentation?.state)return [v.presentation.variant,v.presentation.state].filter(Boolean).join(" · ");
 const kind=v.presentation?.kind;
 if(kind==="vanilla_override")return "Vanilla class";
 if(kind==="optional_visual_replacement")return v.presentation?.label||"TerjeMods replacement";
 if(kind==="cosmetic_variant")return v.id.split("_").at(-1);
 return v.presentation?.label||itemName(v);
}
function itemPropertiesTable(variants){
 const rows=itemPropertyRows(variants),table=el("table",undefined,"severity-table item-properties-table");
 const head=el("thead"),body=el("tbody");
 head.append(add(el("tr"),...["Variant","Inventory size","Cargo size","Weight","Quantity (initial / max)"].map(x=>el("th",x))));
 for(const row of rows){
  const labels=row.variants.map(itemVariantLabel);
  const name=el("td",labels.join(" / "));
  if(row.variants.length>1)name.append(el("small",row.variants.length+" cosmetic classes","property-variant-count"));
  const size=inventoryPreview(row.size,row.variants,false,true);
  const cargo=inventoryPreview(row.cargo,[],true,true);
  const weight=row.weight_g==null?"Not resolved":row.weight_g+" g";
  const quantity=row.quantity_max==null?"Not resolved":(row.quantity_initial==null?"—":row.quantity_initial)+" / "+row.quantity_max;
  body.append(add(el("tr"),name,add(el("td"),size),add(el("td"),cargo),el("td",weight),el("td",quantity)));
 }
 return add(el("div",undefined,"table-scroll"),add(table,head,body));
}
function showItem(i){const bookNotes=itemSection(i)==="skillbooks"?pageSources(skillTraining.commit):null;const raw=i.raw_config,effects=itemEffects(raw),risks=itemRisks(raw),direct=itemDirectEffects(raw),t=toolFor(i),variants=variantsFor(i),usage=itemUseGuide(i),effectGrid=grid(),riskGrid=grid(),directGrid=grid();root.append(title(itemName(i),itemCategory(i)+" · "+i.id),el("p",i.description||(i.vanilla_class?"Vanilla DayZ · "+i.asset_categories.join(" · "):"No localized item description resolved. This entry is based on configuration.")));itemRecipes(root,i.id,craftData,items);const gallery=appearanceGallery(i);if(gallery)root.append(gallery);if(i.vanilla_class){if(itemPropertyRows(variants).some(r=>inventoryFootprint(r.size)||inventoryFootprint(r.cargo)))root.append(el("h2","Item properties"),itemPropertiesTable(variants));return;}if(itemSection(i)==="skillbooks"){const b=skillTraining.books.find(b=>b[0]===i.id);if(b){const skill=skillData.skills.find(x=>x.id===b[1]);root.append(el("h2","Reading requirements"),dl([["Skill",skill?.displayNameEn||b[1]],["Eligible skill levels",b[2]+"–"+b[3]+" inclusive"],["Base XP",b[4]],["Reading time",skillTraining.bookRules.seconds+" s"]]),add(el("p","Book configuration"),bookNotes.cite([[skillTraining.files[b[5]],b[6]]])),skillbookGuide(skillTraining,bookNotes),action("All skillbooks","#skillbooks","research"),action("Skill details","#skill/"+b[1],"research"));}}if(usage)root.append(el("h2","How to use"),add(el("section",undefined,"medicine-usage"),el("strong",usage.title),el("p",usage.text)));if(i.gameplay){root.append(el("h2","Gameplay mechanics"),el("p",i.gameplay.summary),el("h3","How to use"),el("p",i.gameplay.usage),add(el("ul"),...i.gameplay.facts.map(x=>el("li",x))),details("Gameplay source evidence",...i.gameplay.sources.map(([p,l])=>add(el("p"),linkSource(p,l)))));}
const alternatives=sharedEffectItems(i,items);
if(alternatives.length){
  const list=el("ul");
  for(const other of alternatives){
    const names=itemEffects(other.raw_config).filter(e=>i.pharmacology.channels.includes(e.id)).map(e=>e.name);
    list.append(add(el("li"),itemLink(other),el("span"," · "+other.id+" · "+names.join(", "))));
  }
  root.append(details("Other items with a shared effect",el("p","Compare strength, route and risks before substituting. Other effects can differ."),list));
}
root.append(el("h2","Item properties"),itemPropertiesTable(variants),el("p","Some properties are inherited from DayZ base-game classes outside the TerjeMods source. Unresolved values are not assumed to be zero.","muted"));for(const e of effects){const meta=[e.level==null?null:e.id==="sleep_accumulation"?e.level+" reserve points/sec":e.levelLabel+" "+e.level,e.seconds==null?null:e.id==="sleep_accumulation"?e.seconds+" sec/ml":duration(e.seconds)].filter(Boolean).join(" · ");effectGrid.append(add(el("article",undefined,"card effect-card"),el("h3",e.name),el("small",meta||"Timed effect"),el("p",e.description),el("p",e.mechanics,"muted")));}if(itemSection(i)==="items"||effects.length)root.append(el("h2","Medical effects"),el("p","Times are base values. Dose, perks, active timers and server settings can change the result.","muted"),effects.length?effectGrid:el("p","No mapped positive medical effect is declared in this class. Check the adverse effects and raw configuration below."));if(risks.length){for(const r of risks){riskGrid.append(add(el("article",undefined,"card risk-card"),el("h3",r.name),el("strong",r.display),el("p",r.description)));}root.append(el("h2","Overdose and harmful effects"),riskGrid,details("How overdose works",el("p",overdoseMechanics()),linkSource("TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierOverdose.c",1)));}if(direct.length){for(const d of direct)directGrid.append(add(el("article",undefined,"card"),el("h3",d.name),el("strong",d.display),el("p",d.description)));root.append(el("h2","Immediate status changes"),directGrid);}if(effects.length||risks.length||direct.length)root.append(details("How effect strength and duration stack",el("p",effectStackingMechanics()),linkSource("TerjeMedicine/Scripts/4_World/Classes/TerjeConsumableEffects.c",3),linkSource("TerjeCore/Scripts/4_World/Classes/Medicine/TerjeConsumableEffects.c",22)));root.append(dl([...(t||itemSection(i)==="items"?[["Surgical attempts at full capacity",t?.resources.full_attempts??"Unknown / not applicable"]]:[]),["Name evidence",i.name_status]]));if(variants.length>1)root.append(details("Item variants and technical classes",...variants.map(v=>add(el("p"),itemLink(v),el("span"," — "+v.id+" · "+(v.presentation?.kind||"class"),"tag"), ))));const related=conditions.filter(c=>associated(i).includes(c)||i.gameplay?.related_conditions?.includes(c.id));if(related.length)root.append(el("h2","Related conditions and injuries"),add(el("ul"),...related.map(c=>add(el("li"),condLink(c)))));if(t){root.append(el("h2","Try the surgery calculator"),calculator(t.id),el("p",t.resources.notes,"muted"));}root.append(details("Explore configuration and sources",el("p",i.limitations),...(bookNotes?[]:[linkSource(i.source.path,i.source.line)]),el("pre",JSON.stringify(raw,null,2))));if(bookNotes)root.append(bookNotes.section());}
// Sleep is a reserve, and energy drink quantity is measured in ml, not pills.
function sleepRecoveryPanel(c,initial=1){
 const settings=c.sleep_recovery,levels=c.notifier_levels,drinks=c.treatment.matching_item_ids.map(id=>items.find(i=>i.id===id)).filter(Boolean);
 const panel=el("section",undefined,"calculator treatment-calculator"),controls=el("div",undefined,"controls"),tiles=el("div",undefined,"treatment-severity-grid"),tableWrap=el("div"),rest=el("div"),ml=el("input");
 let selected=levels.some(x=>x.level===initial)?initial:1;
 ml.type="number";ml.min="1";ml.max="100000";ml.step="1";ml.value="100";ml.setAttribute("aria-label","Energy drink amount in ml");
 const fmt=n=>Number(n.toFixed(2)).toLocaleString("en-US"),rangeText=(lo,hi,inclusive=true)=>lo===hi?fmt(lo):fmt(lo)+"–"+(inclusive?"":"<")+fmt(hi);
 function draw(){
  tiles.replaceChildren();
  const icon=icons.find(i=>i.id===c.icon_id);
  for(const level of levels){
   const button=el("button",undefined,"treatment-severity-option"+(selected===level.level?" is-selected":""));button.type="button";button.setAttribute("aria-pressed",String(selected===level.level));
   const variant=icon?.visual_variants?.find(v=>v.index===level.level-1);
   if(variant)button.append(notifierImage(icon,variant));else button.append(iconImage(c.icon_id));
   button.append(el("span","Level "+romans[level.level]),el("small",rangeText(level.min,level.max,level.max_inclusive)+" reserve points"));
   button.addEventListener("click",()=>{selected=level.level;draw()});tiles.append(button);
  }
  const range=levels.find(x=>x.level===selected),amount=Number(ml.value);
  const deficitLow=settings.max_reserve-range.max,deficitHigh=settings.max_reserve-range.min;
  function sleepTime(gross){const rate=gross-settings.awake_loss_per_second;return rate>0?duration(Math.ceil(deficitLow/rate))+" – "+duration(Math.ceil(deficitHigh/rate)):"No net recovery";}
  rest.replaceChildren(el("h4","Time to fully rested"),dl([["Ordinary sleep",sleepTime(settings.normal_sleep_gross_per_second)],["Sleep with heat buffer",sleepTime(settings.heat_buffer_sleep_gross_per_second)]]),el("p","Assumes uninterrupted permitted sleep, no Fast Sleep bonus or other effects. Actual sleep also restores health, blood and mental health.","muted"));
  tableWrap.replaceChildren();
  if(!ml.checkValidity()||!Number.isFinite(amount)||amount<=0){tableWrap.append(el("p","Enter a positive amount in ml."));return;}
  const t=el("table",undefined,"severity-table"),head=el("thead"),body=el("tbody");
  head.append(add(el("tr"),...["Energy drink","Boost rate","Effect time added","Net reserve gained","Reserve after effect","Approx. ml to full"].map(x=>el("th",x))));
  for(const item of drinks){
   const e=sleepDrinkEstimate(item.raw_config,amount,range,settings),cell=el("td"),label=itemLink(item),thumb=thumbnailImage(item);
   cell.append(add(el("div",undefined,"skillbook-cell"),...(thumb?[thumb]:[]),label));
   body.append(add(el("tr"),cell,el("td",fmt(e.rate)+" points/s"),el("td",duration(Number(e.seconds.toFixed(2)))),el("td",(e.gain>=0?"+":"")+fmt(e.gain)+" points"),el("td",rangeText(e.minAfter,e.maxAfter,e.maxAfterInclusive)),el("td",e.maxMl===null?"Not achieved":rangeText(Math.ceil(e.minMl),Math.ceil(e.maxMl))+" ml")));
  }
  tableWrap.append(add(el("div",undefined,"table-scroll"),add(t,head,body)));
 }
 ml.addEventListener("input",draw);
 controls.append(add(el("label","Amount consumed (ml)"),ml));
 panel.append(add(el("div",undefined,"calc-header"),uiIcon("tools"),el("h3","Sleep & energy drink calculator")),el("p","Select your in-game sleep indicator and enter how much you drink. The reserve ranges from 0 to 14,000; awake depletion is 1 point per second under default settings."),tiles,rest,el("h4","Energy drink comparison"),controls,tableWrap,el("p","Boost rate is the gross gain per second. Effect time scales with the ml consumed. Net gain is a continuous estimate after awake depletion. The game subtracts elapsed time first and skips the boost on the update when it expires. Reserve caps at 14,000. The volume to full is a continuous-rate estimate, not a count of cans."),el("p",settings.energy_drink.assumption,"muted"),el("p","A stronger drink replaces the current strength and remaining timer. Equal strength extends the timer. Weaker drinks do not add to an active stronger boost. Neither Pharmacology nor Fast Sleep multiplies this drink effect. Normal sleep is blocked while energized."));
 draw();return panel;
}
function conditionNavigation(current){
 const nav=el("nav",undefined,"skill-quick-nav condition-quick-nav");
 nav.setAttribute("aria-label","Condition and injury navigation");
 const back=a("← Conditions & injuries","#conditions");
 back.className="action";
 const grid=el("div",undefined,"skill-quick-grid");
 const shortNames={influenza:"Influenza",biohazard:"Biohazard",coma:"Coma / knockout",hematoma:"Bruises",bullet_wound:"Bullet wound",stab_wound:"Stab wound",internal_injury:"Organ injury"};
 for(const c of conditions){
  const selected=c.id===current.id;
  const item=selected?el("div"):a("","#condition/"+encodeURIComponent(c.id));
  item.className="skill-quick-item";
  item.title=c.name;
  if(selected){
   item.dataset.current="true";
   item.setAttribute("aria-current","page");
  }
  const icon=conditionIcon(c);
  if(c.wiki_icon?.kind!=="editorial")icon.setAttribute("aria-hidden","true");
  item.append(icon,el("span",shortNames[c.id]||c.name));
  grid.append(item);
 }
 return add(nav,back,grid);
}
function showCondition(c,level=1){
 root.append(conditionNavigation(c));
 root.append(add(el("div",undefined,"icon-heading"),conditionIcon(c),title(c.name,"Default configuration · partial runtime audit")),el("p",c.summary),el("p",c.notes||""));
 const symptoms=c.player_symptoms||c.stages;
 if(symptoms?.length)root.append(el("h2",c.wiki_icon?"State progression":"Symptoms & progression"),add(el("ul"),...symptoms.map(x=>el("li",x))));
 const treatment=c.sleep_recovery?sleepRecoveryPanel(c,level):treatmentPanel(c,level);
 if(treatment)root.append(treatment);
 else{
  const hud=hudColorExamples(c.icon_id);if(hud)root.append(hud);
  const ids=c.treatment?.matching_item_ids||c.medicine_links?.item_ids||[];
  if(ids.length)root.append(el("h2","Related treatment candidates"),el("p","Property-based links; check strength, duration, contraindications and source control. Not a guaranteed cure.","muted"),listCards(records.filter(r=>r.kind==="item"&&variantsFor(r.data).some(v=>ids.includes(v.id)))));
 }
 if(c.hud_presentation?.kind==="unconscious_screen_text"){
  const h=c.hud_presentation;root.append(el("h2","What you see in game"),add(el("section",undefined,"unconscious-screen-example"),el("p",h.text)),el("p","Optional centered text, not a HUD badge. Shown when "+h.conditions.join(", ")+".","muted"));
 }
 if(c.thresholds){const t=c.thresholds;root.append(el("h2","Health and blood thresholds"),dl([["Critical health","Below "+t.critical_health_below+" points"],["Critical blood","Below "+t.critical_blood_below+" points"],["Revival health target",t.revival_health_target+" points"],["Revival blood target",t.revival_blood_target+" points"]]),el("p","Critical thresholds and revival targets are different. These numbers use the pinned vanilla script constants.","muted"));}
 if(c.recovery_guide){const guide=c.recovery_guide;root.append(el("h2",guide.title),add(el("ul"),...guide.steps.map(step=>el("li",step))));}
 if(c.related_item_ids?.length)root.append(el("h2","Related medical supplies"),el("p","Adrenaline can trigger the special revival branch; blood and saline supplies help address low blood. These are not interchangeable cures.","muted"),listCards(records.filter(r=>r.kind==="item"&&variantsFor(r.data).some(v=>c.related_item_ids.includes(v.id)))));
 if(c.related_perk)root.append(action("CPR perk requirements","#skill/"+c.related_perk.skill+"/"+c.related_perk.perk,"research"));
 const supportive=records.filter(r=>r.kind==="item"&&variantsFor(r.data).some(v=>v.gameplay?.related_conditions?.includes(c.id)));
 if(supportive.length)root.append(el("h2","Supportive equipment"),el("p","These items can help create conditions for recovery; they are not direct medicines.","muted"),listCards(supportive));
 const surgeryProcedure={bullet_wound:"bullet",stab_wound:"stab",internal_injury:"internal"}[c.id];
 if(surgeryProcedure)root.append(el("h2","Estimate surgical treatment"),el("p","These injuries need a successful procedure rather than a fixed number of medicine applications. Choose your equipment and perks to estimate success and supply usage."),calculator(undefined,surgeryProcedure));
 if(c.settings_defaults?.length)root.append(el("h2","Server settings"),el("p","Upstream defaults; a server can override these.","muted"),dl(c.settings_defaults.map(s=>[s.id,typeof s.value==="boolean"?(s.value?"Enabled":"Disabled"):String(s.value)+(/Time/.test(s.id)?" s":"")])));
 if(c.limitations?.length)root.append(details("Research limitations",add(el("ul"),...c.limitations.map(x=>el("li",x)))));
 const refs=c.evidence_refs?.map(e=>add(el("p"),el("span",e.label+" · "),linkSource(e.path,e.line)))||c.source_paths.map(p=>add(el("p"),linkSource(p)));
 if(c.recovery_calculator)for(const line of c.recovery_calculator.sourceLines)refs.push(add(el("p"),el("span","Recovery calculation · "),linkSource(c.recovery_calculator.source,line)));
 if(c.thresholds?.dependency){const d=c.thresholds.dependency;refs.push(add(el("p"),a("Vanilla PlayerConstants",d.repository+"/blob/"+d.commit+"/"+d.path+"#L"+d.lines[0])));}
 root.append(details("Explore mechanics and sources",...(c.default_rates||c.defaults?[el("pre",JSON.stringify(c.default_rates||c.defaults,null,2))]:[]),...refs));
}
function calculator(initial,initialProcedure="bullet"){
 return surgeryCalculator(initial,initialProcedure,{
   tools,items,conditions,icons,skillData,medicalSkills,appearanceOptions,
   thumbnailImage,coloredBadge,el,add,uiIcon,pct,duration
 });
}
function showHome(){const image=el("img");image.src=localAsset("assets/branding/TerjeMedicine.jpg");image.alt="TerjeMedicine module artwork";root.append(add(el("section",undefined,"home-banner"),add(el("div"),el("div","PLAYER REFERENCE","section-label"),el("h1","TerjeMods Wiki"),el("p","Medical items, conditions, skills, guides and treatment calculators."),add(el("div",undefined,"quick-actions"),action("Browse items","#items","items",true),action("Beginner guides","#guides","research"),action("Skills","#skills","research"),action("Find a status icon","#icons","icons"),action("Calculators","#tools","tools"))),image),el("h2","Find a condition by icon"),statusGrid(icons.filter(i=>i.visual&&conditions.some(c=>c.icon_id===i.id))),el("h3","Other medical states"),editorialConditionGrid(),el("h2","Browse medical items"),categoryTiles(),action("Survival equipment","#equipment","items"),el("h2","Calculators"),calculator());}
let craftData;
function route(){search.value="";root.replaceChildren();let [view,id,level]=location.hash.slice(1).split("/");activeNav(view);let key="";try{key=decodeURIComponent(id||"")}catch{}if(view==="crafting")return showCrafting(root,key,craftData,items,skillData,bookThumbnail);if(view==="skills")return showSkills(root,skillData,skillMechanics);if(view==="character")return showActiveCharacter(root,skillData,skillMechanics);if(view==="planner")return showCharacter(root,skillData,skillMechanics);if(view==="guides")return showGuides(root,beginnerGuides,key,skillData);if(view==="skill"&&showSkill(root,skillData,skillMechanics,skillSources,key,level,skillTraining,medicalSkills,skillVisuals,bookThumbnail))return;if(view==="item"){const i=items.find(x=>x.id===key);if(i){activeNav(itemSection(i));return showItem(groups.find(g=>g.variants.some(v=>v.id===key))?.item||i)}}if(view==="condition"){const c=conditions.find(x=>x.id===key);if(c)return showCondition(c,Number(level)||1)}if(view==="icon"){const i=icons.find(x=>x.id===key);if(i){root.append(iconHeading(i.id,title(iconName(i.id),"Medical status icon")),dl([["Asset",i.asset],["Widget",i.widget],["Type",i.type]]));if(i.description)root.append(el("p",i.description));const hud=hudColorExamples(i.id);if(hud)root.append(hud);root.append(action("All status icons","#icons","icons"));return;}}
 if(view==="equipment"){showEquipment();return}
 if(view==="items"){const category=Object.hasOwn(cats,key)?key:"";showItems(category);return}
 if(view==="conditions"){showConditions();return}
 if(view==="icons"){root.append(title("Medical status icons","Select a status symbol to inspect its condition or effect. Counter badges show representative numbers."),add(el("p",undefined,"hud-legend"),el("span","● Default","legend-default"),el("span","● Warning","legend-warning"),el("span","● Critical","legend-critical"),el("small","Colorized HUD enabled by default; rules vary by icon.")),el("h2","Dynamic HUD notifiers"),severityTable(icons.filter(i=>i.type==="NOTIFIER")),el("h2","Documented icons"),severityTable(icons.filter(i=>i.type!=="NOTIFIER"&&i.hud_color?.rule!=="no_override")),el("h2","Other status indicators"),severityTable(icons.filter(i=>i.hud_color?.rule==="no_override"&&i.type!=="NOTIFIER")),el("h2","Other medical states (wiki symbols)"),el("p","These conditions have no dedicated verified HUD sprite. The symbols are for wiki navigation.","muted"),editorialConditionGrid());return}
 if(view==="training"||view==="skillbooks"){showTrainingCatalogue(view==="skillbooks");return}
 if(view==="radiation"){showRadiationOverview();return}
 if(view==="procedures"){root.append(title("Medical procedures","Surgery and treatment tools using upstream defaults."),calculator(),action("All calculators","#tools","tools"));return}
 const planned=sectionPages.find(page=>page.id===view&&page.status==="Planned");if(planned){showPlannedSection(planned);return}
 if(view==="tools"){root.append(title("Calculators","Medical procedures and treatment coverage."),calculator(),el("h2","Treatment coverage"),treatmentPanel(conditions.find(c=>c.id==="sepsis")));return}
 if(view==="research"){root.append(title("Sources","Pinned upstream source revision: "+source.commit),a("Original source at pinned revision",source.repository+"/tree/"+source.commit),add(el("p"),a("Project research notes","https://github.com/khthorse/TerjeModsWiki/tree/main/research")));return}
 showHome();
}
async function start(){try{const docs=await Promise.all(paths.map(async p=>{const r=await fetch(new URL("../data/"+p, import.meta.url));if(!r.ok)throw Error(p+" failed: "+r.status);return r.json()}));source=docs[0].source;craftData=docs.slice(13);if([craftData[0],craftData[2]].some(d=>d.revisions.terje!==source.commit||d.revisions.dayz!==docs[12].source.dayz)||docs.slice(0,13).some(d=>(d.source?.commit??d.commit)!==source.commit))throw Error("Dataset revisions do not match");[skillData,skillMechanics,skillSources,skillTraining,medicalSkills,skillVisuals,beginnerGuides]=docs.slice(6);setSkillVisuals(skillVisuals);pharmacology=docs[0].pharmacology;items=docs[0].entries;const families=docs[5].groups;for(const family of families){for(const item of items){const member=family.members.find(m=>m.id===item.id)||(family.vanilla_family&&item.presentation?.vanilla_family===family.vanilla_family?{variant:item.presentation.label}:null);if(!member)continue;item.presentation={...item.presentation,group_id:family.id,family_name:family.name,variant:member.variant,state:member.state,state_labels:family.states, label:member.variant||member.state||item.presentation?.label};}}medicalConditions=docs[1].entries;medicalInjuries=docs[2].entries;conditions=[...medicalConditions,...medicalInjuries];tools=docs[3].entries;icons=docs[4].entries;groups=groupCatalog(items);records=[...groups.map(({item:i,variants})=>({kind:"item",data:i,searchText:variants.flatMap(v=>[itemName(v),v.id,v.parent,itemCategory(v),...(v.asset_categories||[]),v.description,v.gameplay?.summary,...(v.gameplay?.facts||[]),v.raw_config?.terjeSkillId,...(v.aliases||[]),...itemEffects(v.raw_config).flatMap(e=>[e.name,e.description,e.mechanics]),...itemRisks(v.raw_config).flatMap(e=>[e.name,e.description]),...associated(v).map(c=>c.name)]).join(" ")})),...conditions.map(c=>({kind:"condition",data:c,searchText:[c.name,c.id,c.summary,c.notes,...(c.stages||[])].join(" ")})),...icons.map(i=>({kind:"icon",data:i,searchText:[i.id,i.asset,i.widget].join(" ")})),...skillRecords(skillData,skillMechanics)];search.addEventListener("input",()=>search.value.trim()?showSearch():route());document.addEventListener("keydown",e=>{if(e.key==="/"&&!e.ctrlKey&&!e.metaKey&&!["INPUT","TEXTAREA","SELECT"].includes(document.activeElement?.tagName)){e.preventDefault();search.focus();}if(e.key==="Escape"&&document.activeElement===search){search.value="";route();search.blur();}});window.addEventListener("hashchange",()=>{route();window.scrollTo(0,0)});route()}catch(e){root.replaceChildren(el("h1","Catalog unavailable"),el("p",e.message),el("p","Serve the repository root over HTTP; see website/README.md."));}}
setupNavigation();
start();
