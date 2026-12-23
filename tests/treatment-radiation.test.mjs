import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {exposure} from "../research/radiation.mjs";
import {previewTimer} from "../website/model.mjs";
import {radiationTick} from "../website/treatment.mjs";

const read=name=>JSON.parse(readFileSync(new URL("../data/"+name+".json",import.meta.url)));
const near=(actual,expected)=>assert.ok(Math.abs(actual-expected)<1e-9,actual+" != "+expected);

// TerjePlayerModifierRadiation.OnServerFixedTick, one second, damage enabled.
test("buffer decays before strict thresholds, then sickness decays",()=>{
  for(const [buffer,expected] of [
    [100.1,0],[100.2,.004],[500.1,.004],[500.2,.014],[1500.1,.014],[1500.2,.049]
  ]) near(radiationTick({buffer,sickness:0}).sickness,expected);
  near(radiationTick({buffer:200,sickness:1.5}).sickness,1.499);
  near(radiationTick({buffer:600,sickness:2.5}).sickness,2.499);
  near(radiationTick({buffer:0,sickness:2,resistance:.2,radregen:.5}).sickness,1.9982);
});

test("level one antirad uses the integer disease tier after buffer gain",()=>{
  for(const [sickness,expected] of [[1,.997],[2,2],[3,3.003],[4,4.006]]){
    near(radiationTick({buffer:0,sickness,strength:1}).sickness,expected);
  }
  // Critical gain takes 2.98 to 3.03 before the signed .003/s term.
  const result=radiationTick({buffer:1502,sickness:2.98,strength:1});
  near(result.sickness,3.033);
  assert.equal(result.hud,3);
});

test("catalogue injector reduces the buffer while sickness remains capped",()=>{
  const {entries,pharmacology}=read("item-catalog.raw");
  const injector=entries.find(item=>item.id==="TerjeAntiradInjector");
  const timer=previewTimer(pharmacology,injector,"anti_radiation",{
    amount:1,seconds:0,strength:0,pharmac:0,perks:[],modules:["TerjeRadiation"]
  });
  assert.deepEqual(timer,{strength:3,seconds:600});
  assert.deepEqual(radiationTick({buffer:5000,sickness:5,strength:timer.strength}),
    {buffer:4997,sickness:5,hud:3});
});

test("W21 post-field buffer feeds one medical tick without double counting exposure",()=>{
  const data=read("radiation");
  // A 2.5 s field sample at power 4 deposits 10 units before this tick.
  for(const [start,expected] of [[0,0],[95,.004]]){
    const {buffer}=exposure(data,{area:4,buffer:start});
    near(buffer,start+10);
    const result=radiationTick({buffer,sickness:0});
    near(result.buffer,start+9.9);
    near(result.sickness,expected);
  }
});

test("radiation storage clamps before decay and badge truncation saturates at three",()=>{
  for(const [sickness,hud] of [[0,0],[1.5,1],[2.5,2],[3.5,3],[5,3],[6,3]]){
    const result=radiationTick({buffer:0,sickness});
    assert.equal(result.hud,hud);
    if(sickness===6) near(result.sickness,4.999);
  }
});
