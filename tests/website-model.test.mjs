import {test} from "node:test";
import assert from "node:assert/strict";
import {surgery,itemEffects,searchRecords,groupCatalog,visualVariants} from "../website/model.mjs";
test("surgery closes remaining probability gap",()=>{const t={procedures:{bullet:{base_success:.1,base_seconds:120}}};assert.equal(surgery(t,"bullet",6,6,2).p,1);assert.equal(surgery(t,"bullet",6,6,2).seconds,30);assert.ok(Math.abs(surgery(t,"bullet",0,0,2).atLeastOne-.19)<1e-10);assert.equal(surgery(t,"bullet",0,0,0).expected,0);assert.throws(()=>surgery(t,"bullet",7,0,1));});
test("effect extraction ignores caps and retains distinct channels",()=>{assert.deepEqual(itemEffects({medAntibioticMaxTimeSec:1800,medAntibioticLevel:3,medAntibioticTimeSec:60,medAntisepsisTimeSec:30}).map(x=>x.name),["Antibiotic","Antisepsis"]);});
test("search accepts multiple words and case",()=>assert.equal(searchRecords([{searchText:"Amoxiclav injector antibiotic"},{searchText:"Amoxiclav tablet"}],"AMOX injector").length,1));

test("group only explicitly linked class variants",()=>{const a={id:"vanilla",name:"Codeine"},b={id:"replacement",name:"Codeine",presentation:{group_id:"vanilla"}},c={id:"different",name:"Codeine"};const g=groupCatalog([a,b,c]);assert.equal(g.length,2);assert.equal(g[0].item.id,"vanilla");assert.equal(g[0].variants.length,2);});

test('visual variants exclude technical bases',()=>assert.deepEqual(visualVariants([{id:'base',presentation:{kind:'technical_base'}},{id:'vanilla'},{id:'alternate'}]).map(v=>v.id),['vanilla','alternate']));

import {sepsisCoverage} from "../website/model.mjs";
test("sepsis coverage uses a range and concurrent growth",()=>{const x=sepsisCoverage(3,300,0);assert.equal(x.minApplications,2);assert.equal(x.maxApplications,2);assert.ok(x.maxSeconds>x.minSeconds);assert.ok(sepsisCoverage(1,300,1).maxSeconds<sepsisCoverage(1,300,0).maxSeconds);});

import {hudBadgeText,hudDisplayRows} from "../website/model.mjs";
test("HUD rows follow displayed labels, not just color changes",()=>{assert.equal(hudDisplayRows({type:"DEFAULT",hud_color:{rule:"critical"}}).length,1);assert.deepEqual(hudDisplayRows({type:"LEVELED",hud_color:{rule:"no_override"}}).map(r=>r.label),["I","II","III"]);assert.deepEqual(hudDisplayRows({type:"LEVELED",hud_color:{rule:"critical"}}).map(r=>r.label),["I","II","III"]);assert.deepEqual(hudDisplayRows({type:"COUNTER",hud_color:{rule:"threshold",warning_max:8}}).map(r=>r.value),[1,9]);assert.equal(hudDisplayRows({type:"COUNTER",hud_color:{rule:"critical"}}).length,1);assert.equal(hudBadgeText("DEFAULT",3),"");assert.equal(hudBadgeText("COUNTER",9),"9");assert.equal(hudBadgeText("LEVELED",3),"III");});

import {itemPropertyRows} from "../website/model.mjs";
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
