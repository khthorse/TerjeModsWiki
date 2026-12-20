import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {showActiveCharacter,showCharacter,setSkillVisuals,skillbookGuide,showSkill,pageSources,trainingTable} from "../website/skill-pages.mjs";

const read=name=>JSON.parse(readFileSync(new URL("../data/"+name+".json",import.meta.url),"utf8"));
const data=read("skills.raw"), mechanics=read("skill-mechanics"), visuals=read("skill-visuals");

// Minimal DOM harness: exercise actual rendering/event callbacks and persistence.
// CSS and browser layout still need browser verification.
class Element{
 constructor(tag){this.tagName=tag.toUpperCase();this.children=[];this.attrs={};this.dataset={};this.style={};this.open=false;this._text="";this._value="";}
 set textContent(v){this._text=String(v);this.children=[];}
 get textContent(){return this._text+this.children.map(x=>x.textContent).join("");}
 set value(v){this._value=String(v);}
 get value(){return this._value;}
 append(...xs){this.children.push(...xs);}
 replaceChildren(...xs){this._text="";this.children=xs;}
 setAttribute(k,v){this.attrs[k]=String(v);}
 focus(){this.focused=true;}
 scrollIntoView(){this.scrolled=true;}
 checkValidity(){return this.value===""||this.type!=="number"||(Number.isInteger(Number(this.value))&&Number(this.value)>=Number(this.min??0)&&(!this.max||Number(this.value)<=Number(this.max)));}
}
function setup(){
 const storage=new Map();
 globalThis.document={createElement:tag=>new Element(tag)};
 globalThis.Node=Element;
 globalThis.localStorage={getItem:k=>storage.get(k)??null,setItem:(k,v)=>storage.set(k,v)};
 setSkillVisuals(visuals);
 return new Element("main");
}
function all(root,p){return [ ...(p(root)?[root]:[]),...root.children.flatMap(x=>all(x,p))];}
const one=(root,p)=>{const n=all(root,p)[0];assert(n,"control missing");return n;};
const cls=(root,name)=>all(root,x=>x.className?.split(" ").includes(name));
const button=(root,name)=>one(root,x=>x.tagName==="BUTTON"&&x.textContent===name);
const input=(root,label)=>one(root,x=>x.attrs["aria-label"]===label);
const change=(n,v)=>{n.value=v;n.onchange();};
const activeKey="terje-active-character-v1",planKey="terje-character-profile-v1";
const get=key=>JSON.parse(localStorage.getItem(key));

test("active character keeps ten independent sections, saved observations and distinct unknown state",()=>{
 const root=setup();
 localStorage.setItem(activeKey,JSON.stringify({schema:1,revision:data.commit,name:"Existing",modules:["TerjeMedicine","TerjeSkills"],skills:{immunity:{level:20,activeTiers:{coldres:1}}}}));
 showActiveCharacter(root,data,mechanics);
 const sections=cls(root,"character-skill");
 assert.equal(sections.length,10);
 assert(sections.every(s=>!s.open));
 assert.match(sections[0].children[0].textContent,/Level 20/);
 assert.match(sections[1].children[0].textContent,/Level Unknown/);
 sections[0].open=true;sections[1].open=true;
 const perk=data.skills[0].perks.find(p=>p.id==="coldres");
 const select=input(sections[0],perk.displayNameEn+" active tier");
 assert.equal(select.value,"1");
 change(select,0);
 assert.equal(get(activeKey).skills.immunity.activeTiers.coldres,0);
 assert.match(sections[0].children[0].textContent,/0 active · 1\//);
 change(select,"");
 assert.equal(get(activeKey).skills.immunity.activeTiers.coldres,null);
 assert.match(sections[0].children[0].textContent,/0 active · 0\//);
 change(input(sections[1],"Current skill level"),15);
 assert.equal(get(activeKey).skills.med.level,15);
 assert.equal(get(activeKey).skills.immunity.level,20);
 assert(sections[0].open&&sections[1].open);
 assert.equal(input(root,"Character name").value,"Existing");
 button(root,"Expand all").onclick();assert(sections.every(s=>s.open));
 button(root,"Collapse all").onclick();assert(sections.every(s=>!s.open));
 const rad=one(root,n=>n.tagName==="INPUT"&&n.type==="checkbox");
 const radPerk=data.skills[0].perks.find(p=>p.requires==="TerjeRadiation");
 assert(!all(sections[0],x=>x.attrs["aria-label"]===radPerk.displayNameEn+" active tier").length);
 rad.checked=true;rad.onchange();change(input(sections[0],radPerk.displayNameEn+" active tier"),1);
 rad.checked=false;rad.onchange();assert.equal(get(activeKey).skills.immunity.activeTiers[radPerk.id],1);
 rad.checked=true;rad.onchange();assert.equal(input(sections[0],radPerk.displayNameEn+" active tier").value,"1");
});

test("planner keeps purchased tiers separate from active tiers after a level decrease",()=>{
 const root=setup();
 showCharacter(root,data,mechanics);
 const sections=cls(root,"character-skill");assert.equal(sections.length,10);
 const skill=data.skills[0],p=skill.perks.find(p=>p.enabled&&!p.requires&&p.requiredSkillLevels[0]>0);
 sections[0].open=true;sections[1].open=true;
 change(input(sections[0],"Skill level"),50);
 const plus=input(sections[0],"Purchase next tier: "+p.displayNameEn);
 assert.equal(plus.disabled,false);plus.onclick();
 assert.equal(get(planKey).skills[skill.id].purchases[p.id],1);
 change(input(sections[0],"Skill level"),0);
 const card=cls(sections[0],"character-perk").find(c=>c.textContent.includes(p.displayNameEn));
 assert.match(card.textContent,/Purchased 1\/\d+ · Active 0/);
 assert.equal(get(planKey).skills[skill.id].purchases[p.id],1);
 assert(sections[0].open&&sections[1].open);
 assert.equal(get(planKey).skills.med.level,0);
 change(input(sections[0],"Skill level"),"");
 assert.equal(input(sections[0],"Skill level").value,"0");
});

test("large skill steppers respect level bounds and preserve manual input",()=>{
 const root=setup();
 showActiveCharacter(root,data,mechanics);
 const section=cls(root,"character-skill")[0];
 section.open=true;
 const level=()=>input(section,"Current skill level"),minus=()=>input(section,"Decrease current skill level"),plus=()=>input(section,"Increase current skill level");
 assert.equal(level().value,"");
 plus().onclick();assert.equal(level().value,"1");
 minus().onclick();assert.equal(level().value,"0");assert.equal(minus().disabled,true);
 change(level(),49);plus().onclick();assert.equal(level().value,"50");assert.equal(plus().disabled,true);
 change(level(),"");assert.equal(get(activeKey).skills.immunity.level,null);
 assert(section.open);
 const planner=setup();showCharacter(planner,data,mechanics);
 const first=cls(planner,"character-skill")[0];
 input(first,"Increase skill level").onclick();
 assert.equal(input(first,"Skill level").value,"1");
 assert.equal(get(planKey).skills.immunity.level,1);
});

test("both character pages explain the separate observed and planning profiles",()=>{
 for(const [render,target] of [[showActiveCharacter,"#planner"],[showCharacter,"#character"]]){
  const root=setup();render(root,data,mechanics);
  const guide=cls(root,"character-mode-guide")[0];assert(guide);
  assert.match(guide.textContent,/Your actual character/);
  assert.match(guide.textContent,/Your possible future character/);
  assert.match(guide.textContent,/saved separately/);
  assert.equal(cls(guide,"character-mode-option").filter(n=>n.dataset.current==="true").length,1);
  assert(all(guide,n=>n.tagName==="A"&&n.href===target).length);
 }
});

test("skillbook guide explains additive XP, inclusive bounds and source evidence",()=>{
 setup();
 const training=read("skill-training"),guide=skillbookGuide(training);
 assert.match(guide.textContent,/add experience/i);
 assert.match(guide.textContent,/too easy, too difficult or already learned gives no XP/i);
 assert.doesNotMatch(guide.textContent,/fixed level or lower it/i);
 assert.match(guide.textContent,/level 11 or higher/);
 assert.equal(training.bookRules.technical.awardMode,"additive");
 assert.equal(training.bookRules.technical.rangeInclusive,true);
 assert.deepEqual(training.books.find(b=>b[0]==="TerjeBookFishing1").slice(1,5),["fish",0,10,300]);
 assert(all(guide,n=>n.tagName==="A"&&n.href.includes("ActionTerjeReadSkillbook.c#L112")).length);
 assert(all(guide,n=>n.tagName==="A"&&n.href.includes("TerjePlayerSkillsAccessor.c#L133")).length);
});

test("skill pages provide fast icon navigation, readable XP activities and bottom references",()=>{
 const root=setup(), training=read("skill-training"), sources=read("skill-sources"), medical=read("medical-skill-interactions");
 assert(showSkill(root,data,mechanics,sources,"immunity",null,training,medical,visuals));
 const nav=cls(root,"skill-quick-grid")[0];
 assert.equal(nav.children.length,10);
 assert.equal(nav.children.filter(x=>x.dataset.current==="true").length,1);
 assert.equal(nav.children.find(x=>x.dataset.current==="true").attrs["aria-current"],"page");
 assert(all(nav,x=>x.tagName==="IMG").length===10);
 assert(all(root,x=>x.tagName==="A"&&x.href==="#skills").length);
 assert.match(root.textContent,/Training activities are actions or recovery milestones/);
 assert.match(root.textContent,/Recover from bruises/);
 assert.match(root.textContent,/XP award cooldown: 15 min/);
 assert.doesNotMatch(root.textContent,/Positive gainForce accumulates deltaTime/);
 const bottom=root.children.at(-1);
 assert.equal(bottom.className,"page-sources");
 assert(all(bottom,x=>x.tagName==="A"&&x.href.includes("TerjePlayerModifierImmunity.c#L33")).length);
 assert.equal(all(root,x=>x.tagName==="A"&&x.href?.startsWith("https://github.com/")).length,all(bottom,x=>x.tagName==="A"&&x.href?.startsWith("https://github.com/")).length);
 const first=cls(root,"source-note")[0];first.onclick();
 assert(all(bottom,x=>x.focused&&x.scrolled).length===1);
 for(const event of training.events){assert(event.player.activity);assert(event.player.description);}
 const perkRoot=setup();assert(showSkill(perkRoot,data,mechanics,sources,"immunity",data.skills[0].perks[0].id,training,medical,visuals));assert.equal(perkRoot.children.at(-1).className,"page-sources");
});
test("page references deduplicate matching paths and lines",()=>{
 setup();const notes=pageSources(data.commit);
 const a=notes.cite([["a.c",1],["a.c",2]]),b=notes.cite([["a.c",1]]);
 assert.equal(a.textContent,"[1][2]");assert.equal(b.textContent,"[1]");
 const section=notes.section();assert.equal(all(section,x=>x.tagName==="LI").length,2);
 b.children[0].onclick();assert(all(section,x=>x.focused&&x.scrolled).length===1);
});

test("all skill encyclopedia book lists use approved item thumbnails and item links",()=>{
 const root=setup(),training=read("skill-training"),sources=read("skill-sources"),medical=read("medical-skill-interactions"),items=read("item-catalog.raw").entries;
 const thumbnailForBook=id=>{
  const t=items.find(i=>i.id===id)?.presentation?.thumbnail;
  if(t?.status!=="verified"||!t.path)return null;
  const image=document.createElement("img");image.className="item-thumbnail";image.src=t.path;return image;
 };
 let rendered=0;
 for(const skill of data.skills){
  root.replaceChildren();
  assert(showSkill(root,data,mechanics,sources,skill.id,null,training,medical,visuals,thumbnailForBook));
  const books=training.books.filter(b=>b[1]===skill.id),cells=cls(root,"skillbook-cell");
  assert.equal(cells.length,books.length);
  for(const [index,book] of books.entries()){
   const cell=cells[index],id=book[0],image=cls(cell,"item-thumbnail")[0];
   assert.equal(cell.href,"#item/"+encodeURIComponent(id));
   assert(image,"Missing published thumbnail: "+id);
   assert.equal(image.src,items.find(i=>i.id===id).presentation.thumbnail.path);
   assert.equal(cell.textContent,visuals.books[id].displayName);
   rendered++;
  }
 }
 assert.equal(rendered,training.books.length);
 assert.equal(rendered,45);
 const app=readFileSync(new URL("../website/app.mjs",import.meta.url),"utf8");
 assert.match(app,/showSkill\(root,skillData,skillMechanics,skillSources,key,level,skillTraining,medicalSkills,skillVisuals,bookThumbnail\)/);
 assert.match(app,/skillbookCell\(row\[0\],skillVisuals,bookThumbnail\)/);
});
