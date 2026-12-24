import {readFileSync} from "node:fs";
import {test} from "node:test";
import assert from "node:assert/strict";
import {treatmentEffect,surgery,itemEffects,searchRecords,groupCatalog,visualVariants,sepsisCoverage,mindRecovery,recoveryTime,treatmentCoverage,sleepDrinkEstimate,sleepEffectStack,hudBadgeText,hudDisplayRows,itemPropertyRows,inventoryFootprint,itemEffectSummary,itemUseGuide,itemRisks,itemDirectEffects,overdoseMechanics,effectStackingMechanics} from "../website/model.mjs";
test("surgery closes remaining probability gap",()=>{const t={procedures:{bullet:{base_success:.1,base_seconds:120}}};assert.equal(surgery(t,"bullet",6,6,2).p,1);assert.equal(surgery(t,"bullet",6,6,2).seconds,30);assert.ok(Math.abs(surgery(t,"bullet",0,0,2).atLeastOne-.19)<1e-10);assert.equal(surgery(t,"bullet",0,0,0).expected,0);assert.throws(()=>surgery(t,"bullet",7,0,1));});
test("effect extraction ignores caps and retains distinct channels",()=>{assert.deepEqual(itemEffects({medAntibioticMaxTimeSec:1800,medAntibioticLevel:3,medAntibioticTimeSec:60,medAntisepsisTimeSec:30}).map(x=>x.name),["Antibiotic","Antisepsis"]);});
test("search accepts multiple words and case",()=>assert.equal(searchRecords([{searchText:"Amoxiclav injector antibiotic"},{searchText:"Amoxiclav tablet"}],"AMOX injector").length,1));

test("group only explicitly linked class variants",()=>{const a={id:"vanilla",name:"Codeine"},b={id:"replacement",name:"Codeine",presentation:{group_id:"vanilla"}},c={id:"different",name:"Codeine"};const g=groupCatalog([a,b,c]);assert.equal(g.length,2);assert.equal(g[0].item.id,"vanilla");assert.equal(g[0].variants.length,2);});

test('visual variants exclude technical bases',()=>assert.deepEqual(visualVariants([{id:'base',presentation:{kind:'technical_base'}},{id:'vanilla'},{id:'alternate'}]).map(v=>v.id),['vanilla','alternate']));

test("sepsis coverage uses a range and concurrent growth",()=>{const x=sepsisCoverage(3,300,0);assert.equal(x.minApplications,2);assert.equal(x.maxApplications,2);assert.ok(x.maxSeconds>x.minSeconds);assert.ok(sepsisCoverage(1,300,1).maxSeconds<sepsisCoverage(1,300,0).maxSeconds);});

test("HUD rows follow displayed labels, not just color changes",()=>{assert.equal(hudDisplayRows({type:"DEFAULT",hud_color:{rule:"critical"}}).length,1);assert.deepEqual(hudDisplayRows({type:"LEVELED",hud_color:{rule:"no_override"}}).map(r=>r.label),["I","II","III"]);assert.deepEqual(hudDisplayRows({type:"LEVELED",hud_color:{rule:"critical"}}).map(r=>r.label),["I","II","III"]);assert.deepEqual(hudDisplayRows({type:"COUNTER",hud_color:{rule:"threshold",warning_max:8}}).map(r=>r.value),[1,9]);assert.equal(hudDisplayRows({type:"COUNTER",hud_color:{rule:"critical"}}).length,1);assert.equal(hudBadgeText("DEFAULT",3),"");assert.equal(hudBadgeText("COUNTER",9),"9");assert.equal(hudBadgeText("LEVELED",3),"III");});

test("inventory footprints preserve orientation, slots and unavailable values",()=>{
 assert.deepEqual(inventoryFootprint([1,3]),{columns:1,rows:3,slots:3});
 assert.deepEqual(inventoryFootprint([3,1]),{columns:3,rows:1,slots:3});
 assert.deepEqual(inventoryFootprint([5,6]),{columns:5,rows:6,slots:30});
 assert.deepEqual(inventoryFootprint([1,1]),{columns:1,rows:1,slots:1});
 for(const invalid of [null,undefined,[],[0,0],[1,0],[2.5,2],[-1,3],["1",2],[1,2,3],[Infinity,1],[Number.MAX_SAFE_INTEGER,2]])assert.equal(inventoryFootprint(invalid),null);
});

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

test("linked blood treatments use their own strength and seconds",()=>{
 const read=name=>JSON.parse(readFileSync(new URL("../data/"+name+".json",import.meta.url),"utf8")).entries;
 const items=read("item-catalog.raw");
 const injuries=read("medical-injuries");
 for(const [id,configured,effective,seconds] of [["hemostasis",3,1,300],["blood_regeneration",2,2,150]]){
  const {config_property,item_ids}=injuries.find(c=>c.id===id).medicine_links;
  assert.ok(item_ids.includes("TerjeInjectorErytromixelin"));
  for(const item of item_ids){
   const raw=items.find(x=>x.id===item).raw_config;
   const effect=treatmentEffect(raw,config_property);
   assert.ok(effect,item);
   assert.equal(effect.id,id);
   if(item==="TerjeInjectorErytromixelin"){
    assert.equal(raw[config_property],configured,id+" configured strength");
    assert.deepEqual([effect.level,effect.seconds],[effective,seconds],id+" effective strength and configured duration");
   }
  }
 }
 assert.equal(treatmentEffect({medBloodRegenValue:2},"medBloodRegenValue"),null);
 assert.equal(treatmentEffect({medBloodRegenTimeSec:150},"medBloodRegenValue"),null);
 assert.equal(treatmentEffect({medAntisepsisTimeSec:60},"medAntisepsisTimeSec").seconds,60);
 assert.equal(treatmentEffect({medAntibioticTimeSec:120,medAntibioticLevel:2},"medAntibioticLevel").level,2);
});

test("hemostasis preserves fractional strength and caps only values above one",()=>{
 for(const [value,expected] of [[0.5,0.5],[1,1],[3,1],[5,1]]){
  const effect=treatmentEffect({medBloodHemostaticValue:value,medBloodHemostaticTimeSec:300},"medBloodHemostaticValue");
  assert.equal(effect.level,expected);
  assert.equal(effect.seconds,300);
 }
});

test("all antidepressant strengths restore mind at every HUD level",()=>{
 const condition=JSON.parse(readFileSync(new URL("../data/medical-conditions.json",import.meta.url),"utf8")).entries.find(c=>c.id==="mind");
 const items=JSON.parse(readFileSync(new URL("../data/item-catalog.raw.json",import.meta.url),"utf8")).entries;
 assert.equal(condition.treatment.severity_rule,"all_strengths_restore");
 for(const id of condition.treatment.matching_item_ids){
  const effect=treatmentEffect(items.find(x=>x.id===id).raw_config,condition.treatment.config_property);
  assert(effect);
  for(const range of condition.notifier_levels){
   const result=mindRecovery(range,effect.level,effect.seconds,condition.recovery_defaults);
   assert(result.rate>0&&result.gain>0);
   assert(result.minAfter>=range.min&&result.maxAfter<=100);
  }
 }
 const critical=condition.notifier_levels[4];
 const weak=mindRecovery(critical,1,150,condition.recovery_defaults);
 assert.deepEqual([weak.rate,weak.gain,weak.minAfter,weak.maxAfter,weak.maxAfterInclusive,weak.fullRecovery],[.04,6,6,16,false,"none"]);
 const strong=mindRecovery(critical,3,600,condition.recovery_defaults);
 assert.deepEqual([strong.rate,strong.gain,strong.minAfter,strong.maxAfter],[.08,48,48,58]);
 const high=mindRecovery(condition.notifier_levels[0],3,600,condition.recovery_defaults);
 assert.equal(high.minAfter,100);assert.equal(high.maxAfter,100);assert.equal(high.fullRecovery,"all");
 const app=readFileSync(new URL("../website/app.mjs",import.meta.url),"utf8");
 assert.match(app,/if\(c.id==="mind"\)\{\s*const estimate=mindEstimate\(effect\);\s*return \{available:true/);
});

test("condition coverage follows changing disease tiers and actual caps",()=>{
 const entries=["medical-conditions","medical-injuries"].flatMap(name=>JSON.parse(readFileSync(new URL("../data/"+name+".json",import.meta.url),"utf8")).entries);
 const m=id=>entries.find(c=>c.id===id).recovery_calculator;
 assert.equal(recoveryTime(m("hematoma"),3,null),300);
 assert.equal(recoveryTime(m("concussion"),3,null),300);
 assert.equal(recoveryTime(m("biohazard"),2,1),500);
 assert.equal(recoveryTime(m("biohazard"),2,3),200);
 assert.equal(recoveryTime(m("z_virus"),10,null),1111.5);
 assert.equal(recoveryTime(m("influenza"),5,3),null);
 assert.equal(recoveryTime(m("rabies"),4,3),null);
 assert.equal(recoveryTime(m("radiation"),3,1),null);
 assert.equal(recoveryTime(m("radiation"),2,1),null);
 assert(recoveryTime(m("radiation"),2,2)>0);
 assert.equal(recoveryTime(m("radiation"),5,3),null);
 assert(recoveryTime(m("influenza"),2,2)>0);
 assert(recoveryTime(m("rabies"),2,2)>0);
 assert(recoveryTime(m("food_poisoning"),5,3)>0);
 assert(recoveryTime(m("food_poisoning"),2,3)<recoveryTime(m("food_poisoning"),2,2));
 const br=treatmentCoverage(m("hematoma"),{min:2.0000001,max:3},null,100);
 assert.deepEqual([br.minApplications,br.maxApplications],[3,3]);
 const severe=treatmentCoverage(m("rabies"),{min:3,max:5},3,300);
 assert(severe.minApplications>0);assert.equal(severe.maxApplications,null);
 assert.throws(()=>recoveryTime(m("rabies"),6,3));
 assert.throws(()=>treatmentCoverage(m("biohazard"),{min:1,max:2},1,0));
});

test("energy drinks restore reserve by consumed volume and respect the reserve cap",()=>{
 const condition=JSON.parse(readFileSync(new URL("../data/medical-conditions.json",import.meta.url),"utf8")).entries.find(c=>c.id==="sleep");
 const items=JSON.parse(readFileSync(new URL("../data/item-catalog.raw.json",import.meta.url),"utf8")).entries;
 const critical=condition.notifier_levels[4],defaults=condition.sleep_recovery;
 const expected={TerjeDrinkMadBull:[100,700],TerjeDrinkGang:[100,500],TerjeDrinkYaguar:[100,900],TerjeDrinkPrayboy:[100,300],TerjeDrink6Energy:[80,560]};
 assert.equal(condition.treatment.matching_item_ids.length,5);
 for(const id of condition.treatment.matching_item_ids){
  const item=items.find(i=>i.id===id),e=sleepDrinkEstimate(item.raw_config,100,critical,defaults);
  assert.deepEqual([e.seconds,e.gain],expected[id]);
  assert.equal(e.minAfter,e.gain);assert.equal(e.maxAfter,e.gain+250);
  assert.equal(e.maxAfterInclusive,false);
  const full=sleepDrinkEstimate(item.raw_config,100,{min:14000,max:14000,max_inclusive:true},defaults);
  assert.equal(full.minAfter,14000);assert.equal(full.maxAfter,14000);
  assert.throws(()=>sleepDrinkEstimate(item.raw_config,0,critical,defaults));
  assert.match(itemEffectSummary(item.raw_config),/s\/ml/);
 }
});
test("energy drink stacking replaces stronger effects and only extends equal strength",()=>{
 const active={rate:8,seconds:120};
 assert.deepEqual(sleepEffectStack(active,{rate:10,seconds:30}),{rate:10,seconds:30});
 assert.deepEqual(sleepEffectStack(active,{rate:8,seconds:30}),{rate:8,seconds:150});
 assert.deepEqual(sleepEffectStack(active,{rate:6,seconds:300}),active);
});
