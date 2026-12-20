import {readFileSync} from "node:fs";
import {test} from "node:test";
import assert from "node:assert/strict";
import {surgery,itemEffects,searchRecords,groupCatalog,visualVariants,sepsisCoverage,hudBadgeText,hudDisplayRows,itemPropertyRows,itemEffectSummary,itemUseGuide,itemRisks,itemDirectEffects,overdoseMechanics,effectStackingMechanics} from "../website/model.mjs";
test("surgery closes remaining probability gap",()=>{const t={procedures:{bullet:{base_success:.1,base_seconds:120}}};assert.equal(surgery(t,"bullet",6,6,2).p,1);assert.equal(surgery(t,"bullet",6,6,2).seconds,30);assert.ok(Math.abs(surgery(t,"bullet",0,0,2).atLeastOne-.19)<1e-10);assert.equal(surgery(t,"bullet",0,0,0).expected,0);assert.throws(()=>surgery(t,"bullet",7,0,1));});
test("effect extraction ignores caps and retains distinct channels",()=>{assert.deepEqual(itemEffects({medAntibioticMaxTimeSec:1800,medAntibioticLevel:3,medAntibioticTimeSec:60,medAntisepsisTimeSec:30}).map(x=>x.name),["Antibiotic","Antisepsis"]);});
test("search accepts multiple words and case",()=>assert.equal(searchRecords([{searchText:"Amoxiclav injector antibiotic"},{searchText:"Amoxiclav tablet"}],"AMOX injector").length,1));

test("group only explicitly linked class variants",()=>{const a={id:"vanilla",name:"Codeine"},b={id:"replacement",name:"Codeine",presentation:{group_id:"vanilla"}},c={id:"different",name:"Codeine"};const g=groupCatalog([a,b,c]);assert.equal(g.length,2);assert.equal(g[0].item.id,"vanilla");assert.equal(g[0].variants.length,2);});

test('visual variants exclude technical bases',()=>assert.deepEqual(visualVariants([{id:'base',presentation:{kind:'technical_base'}},{id:'vanilla'},{id:'alternate'}]).map(v=>v.id),['vanilla','alternate']));

test("sepsis coverage uses a range and concurrent growth",()=>{const x=sepsisCoverage(3,300,0);assert.equal(x.minApplications,2);assert.equal(x.maxApplications,2);assert.ok(x.maxSeconds>x.minSeconds);assert.ok(sepsisCoverage(1,300,1).maxSeconds<sepsisCoverage(1,300,0).maxSeconds);});

test("HUD rows follow displayed labels, not just color changes",()=>{assert.equal(hudDisplayRows({type:"DEFAULT",hud_color:{rule:"critical"}}).length,1);assert.deepEqual(hudDisplayRows({type:"LEVELED",hud_color:{rule:"no_override"}}).map(r=>r.label),["I","II","III"]);assert.deepEqual(hudDisplayRows({type:"LEVELED",hud_color:{rule:"critical"}}).map(r=>r.label),["I","II","III"]);assert.deepEqual(hudDisplayRows({type:"COUNTER",hud_color:{rule:"threshold",warning_max:8}}).map(r=>r.value),[1,9]);assert.equal(hudDisplayRows({type:"COUNTER",hud_color:{rule:"critical"}}).length,1);assert.equal(hudBadgeText("DEFAULT",3),"");assert.equal(hudBadgeText("COUNTER",9),"9");assert.equal(hudBadgeText("LEVELED",3),"III");});

test("item properties show visible variants and omit technical bases",()=>{
 const rows=itemPropertyRows([
  {id:"technical",size:[2,2],presentation:{kind:"technical_base"}},
  {id:"vanilla",size:null,weight_g:null,presentation:{kind:"vanilla_override"}},
  {id:"replacement",size:[1,2],weight_g:20,quantity:{initial:10,max:10},presentation:{kind:"optional_visual_replacement"}}
 ]);
 assert.equal(rows.length,2);
 assert.equal(rows[0].variants[0].id,"vanilla");
 assert.equal(rows[1].size.join("x"),"1x2");
 assert.equal(rows[1].weight_g,20);
 assert.equal(rows[1].quantity_max,10);
});
test("cosmetic variants with identical physical properties share one row",()=>{
 const rows=itemPropertyRows([
  {id:"kit_Black",size:[4,4],weight_g:500,quantity:{initial:20,max:20},presentation:{kind:"cosmetic_variant"}},
  {id:"kit_Brown",size:[4,4],weight_g:500,quantity:{initial:20,max:20},presentation:{kind:"cosmetic_variant"}}
 ]);
 assert.equal(rows.length,1);
 assert.deepEqual(rows[0].variants.map(x=>x.id),["kit_Black","kit_Brown"]);
});

test("medicine effects include practical mechanics and exact configured strength/time",()=>{
 const e=itemEffects({medAntibioticLevel:2,medAntibioticTimeSec:1200})[0];
 assert.equal(e.id,"antibiotic");
 assert.equal(e.level,2);
 assert.equal(e.seconds,1200);
 assert.match(e.description,/cold \/ influenza/i);
 assert.match(e.mechanics,/meet or exceed/i);
 assert.equal(itemEffectSummary({medAntibioticLevel:2,medAntibioticTimeSec:1200}),"Antibiotic · Strength 2 · 20 min");
});
test("medicine guide explains route and ampoule consumption",()=>{
 assert.match(itemUseGuide({category:"Ampouls"}).text,/consumes one ampoule unit/i);
 assert.match(itemUseGuide({category:"Injectors"}).text,/amount 1/i);
 assert.match(itemUseGuide({category:"Salves"}).text,/consumes one quantity unit/i);
});
test("adverse effects expose overdose and poisoning instead of hiding them",()=>{
 const risks=itemRisks({overdosedIncrement:0.75,medFoodPoisonIncrement:5});
 assert.equal(risks.length,2);
 assert.equal(risks[0].display,"+0.75");
 assert.match(risks[1].description,/harmful effect/i);
 assert.match(overdoseMechanics(),/even when a medicine's positive effect is rejected/i);
});
test("direct status penalties are surfaced with units",()=>{
 const effects=itemDirectEffects({terjeAddHealth:-25,terjeAddShock:-100,terjeAddWater:-5000});
 assert.equal(effects.length,3);
 assert.equal(effects[0].display,"-25 health points");
 assert.match(effects[1].description,/reduces shock/i);
});
test("stacking guide distinguishes timed effects and vaccine timers",()=>{
 assert.match(effectStackingMechanics(),/Vaccine timers are set directly/i);
});

test("website app retains all catalogue rendering entry points",()=>{
 const app=readFileSync(new URL("../website/app.mjs",import.meta.url),"utf8");
 for(const name of ["showItems","showConditions","showItem","showSearch","thumbnailImage","appearanceSwitcher","iconHeading","hudColorExamples"]){
  assert.match(app,new RegExp("\\bfunction\\s+"+name+"\\s*\\("),name+" must be defined");
 }
});

const readData=name=>JSON.parse(readFileSync(new URL("../data/"+name+".json",import.meta.url),"utf8"));
const equipment=readData("surgery-tools.raw");
const audit=readData("medical-procedures");
test("pinned tool defaults across all 735 procedure and tier combinations",()=>{
 assert.equal(equipment.source.commit,audit.source.commit);
 // Order within each pair is probability, seconds. Tools, FirstAidKit and FixVanilla configs.
 const fixtures={
   SewingKit:[.01,300,.1,120,.3,60],
   TerjeSurgicalTool_ColorBase:[.05,90,.2,40,.4,30],
   TerjeSurgicalKit:[.2,40,.5,25,.7,20],
   TerjeFirstAidKitIndividualBase:[.3,60,.6,30,.8,15],
   TerjeFirstAidKitAdvancedBase:[.3,40,.6,30,.8,20]
 };
 for(const [id,values] of Object.entries(fixtures)){
   const tool=equipment.entries.find(x=>x.id===id);
   for(const [i,key] of ["internal","bullet","stab"].entries()){
     const [p,t]=values.slice(2*i);
     const ranks=[0,...audit.perks[audit.procedures[key].perk].values];
     const speeds=[0,...audit.perks.surgeon.values];
     for(let r=0;r<=6;r++)for(let s=0;s<=6;s++){
       const result=surgery(tool,key,r,s,3);
       const expected=1-(1-p)*(1-ranks[r]);
       assert.ok(Math.abs(result.p-expected)<1e-12,id+" "+key);
       assert.ok(Math.abs(result.seconds-t*(1+speeds[s]))<1e-12);
       assert.ok(Math.abs(result.expected-3*expected)<1e-12);
       assert.ok(Math.abs(result.atLeastOne-(1-(1-expected)**3))<1e-12);
     }
   }
 }
});
test("fallbacks, server modifiers after perks and callback minimum",()=>{
 for(const [key,t] of Object.entries({internal:60,bullet:30,stab:20})){
   const tool={procedures:{[key]:{base_seconds:0,base_success:0}}};
   const v=surgery(tool,key,0,0,0);
   assert.equal(v.seconds,t);
   assert.equal(v.p,.01);
   assert.equal(v.atLeastOne,0);
   assert.equal(surgery(tool,key,6,6,1,{efficiency:.5}).p,.5);
   assert.equal(surgery(tool,key,6,6,1,{time:2}).seconds,t/2);
   assert.equal(surgery(tool,key,6,6,1,{time:0}).seconds,1);
   assert.equal(surgery(tool,key,5,0,1,{efficiency:2}).p,1);
   assert.throws(()=>surgery(tool,key,0,0,-1));
   assert.throws(()=>surgery(tool,key,0,0,1,{time:NaN}));
 }
});
