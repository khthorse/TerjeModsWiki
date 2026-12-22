import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import * as s from "../website/survival.mjs";

const read = name => JSON.parse(readFileSync(new URL("../" + name + ".json", import.meta.url)));
const data = read("data/survival");
const close = (actual, expected) => assert.ok(Math.abs(actual - expected) < 1e-9, actual + " vs " + expected);

test("lock, skills, conditions and equipment resolve", () => {
  assert.deepEqual(data.sources.terje, read("research/source-lock"));
  assert.equal(data.sources.dayz.commit, "806f1085c4f350b96ea2adfb314d16738f634659");
  const skills = read("data/skill-mechanics").operations;
  const items = read("data/item-catalog.raw").entries;
  const conditions = read("data/medical-conditions").entries;
  for (const row of Object.values(data.mechanics)) {
    assert.ok(row.evidence.length);
    for (const [repo,path,line] of row.evidence) assert.ok(data.sources[repo] && path.endsWith(".c") && line > 0);
    for (const id of row.skills) assert.ok(Object.hasOwn(skills,id), id);
    for (const id of row.items || []) assert.ok(items.some(item => item.id === id), id);
    for (const id of row.conditions || []) assert.ok(conditions.some(c => c.id === id), id);
  }
  assert.equal(data.context.map, null);
  assert.equal(data.context.season, null);
});

test("shared quantity, partial servings, direct profile and sanity limit", () => {
  const p = {amount: 50, energy: 200, water: 20, incalorie: .2, incrhydr: .5};
  assert.equal(s.stomachAmount(p), 90);
  assert.equal(s.stomachAmount({...p, energy: 0}), 75);
  assert.equal(s.stomachAmount({...p, amount: 32768}), 0);
  assert.deepEqual(s.nutrients(p, 50), {energy: 100, water: 10});
  const profile = {...p, fullnessIndex: 2, digestibility: 0};
  const tick = s.digestEntry({remaining: 90, entries: 2, seconds: 3, profile});
  close(tick.energy, 5.1);
  close(tick.volume, 174.9);
  assert.equal(s.digestEntry({remaining: 1, entries: 1, seconds: 3, profile}).remove, true);
  assert.throws(() => s.digestEntry({remaining: 1, entries: 0, seconds: 3, profile}));
});

test("Core, Medicine, Skills and both, with distinct movement and damage perks", () => {
  for (const channel of ["energy","water"]) {
    const base = {current: 2500, channel, movement: "sprint", seconds: 1, digesting: false};
    const skills = {energconsmod: -.2, enrgcontr: -.5, hydrcontr: -.5, enrgconta: -1, watrconta: -1};
    for (const speedFactor of [1,.5]) {
      close(s.metabolismTick({...base,speedFactor}).drain, .915 * speedFactor);
      close(s.metabolismTick({...base,speedFactor,skills}).drain, .366 * speedFactor);
    }
    assert.equal(s.metabolismTick({...base,skills,movement:"walk"}).drain, 0);
    close(s.metabolismTick({...base,skills,movement:"idle"}).drain, .012);
    const low = {...base,current:300,damageFactor:.2,skills:{reshunger:-.5,reswater:-.5}};
    close(s.metabolismTick(low).damage,.005);
    assert.equal(s.metabolismTick({...low,current:300.1}).damage,0);
    assert.equal(s.metabolismTick({...low,digesting:true}).damage,0);
  }
});

test("ambient, relative comfort and insulation remain distinct", () => {
  const skills = {survtempmod:-1,coldres:.5};
  assert.equal(s.environmentTemperature({...skills,ambient:4}),19);
  assert.equal(s.environmentTemperature({...skills,ambient:34}),29);
  close(s.thermalLoss(.45,1).water,.114);
  close(s.thermalLoss(-.45,1).energy,.45);
  assert.equal(s.thermalLoss(-.15,1).energy,0);
  close(s.isolation({heatIsolation:.8,healthLevel:2,wet:.25}),.32);
  assert.equal(s.isolation({heatIsolation:.8,healthLevel:4,wet:.8}),-.15);
  assert.throws(() => s.isolation({heatIsolation:null,healthLevel:0,wet:0}));
});

test("unconscious priority, precedence and strict sleep boundaries", () => {
  const state = {sleeping:true, unconscious:false, energized:false, woundBlocked:false,
    comfort:-.15, bufferStage:1, unconsciousRate:2.5};
  const branch = changes => s.restBranch({...state,...changes});
  assert.equal(branch({}),"perfect");
  assert.equal(branch({comfort:.45,bufferStage:0}),"common");
  assert.equal(branch({comfort:.451}),"hot");
  assert.equal(branch({comfort:-.151}),"cold");
  assert.equal(branch({energized:true,comfort:-1}),"energized");
  assert.equal(branch({unconscious:true,woundBlocked:true,energized:true}),"unconscious");
  assert.equal(branch({unconscious:true,unconsciousRate:0,woundBlocked:true,energized:true}),"sick");
  assert.equal(branch({sleeping:false}),"awake");
});

test("fire threshold is conditional, duration can defer to vanilla", () => {
  const fire = s.ignition({startfire:.5,survfiremod:-2});
  close(fire.rollThreshold,.6);
  assert.equal(fire.seconds,1);
  assert.equal(s.ignition({overrideSeconds:-1}).seconds,null);
});

test("W10 weight example and independent gameplay cap", () => {
  assert.equal(s.specializedWeight({grams:16000,armorGrams:2000,maxweightmod:.5,hvweight:.1,ltarmor:-.1}),9800);
  assert.equal(s.specializedWeight({grams:1,armorGrams:2,ltarmor:-1}),0);
  const cfg = {thresholdGrams:10000,maximum:100,minimum:5,penaltyPerKg:4};
  assert.equal(s.staminaCap({...cfg,loadGrams:9800}),100);
  assert.equal(s.staminaCap({...cfg,loadGrams:11500}),94);
  assert.equal(s.staminaCap({...cfg,loadGrams:40000}),5);
});
