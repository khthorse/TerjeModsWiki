import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {attemptLimit, surgeryPlan, supplyPlan} from "../website/surgery-plan.mjs";
import {surgery} from "../website/model.mjs";

const {entries: tools} = JSON.parse(readFileSync(new URL("../data/surgery-tools.raw.json", import.meta.url)));
const field = tools.find(tool => tool.id === "TerjeSurgicalKit");
const plan = (n, wounds, efficiency = 1) => surgeryPlan(field, "bullet", 0, 0, n, wounds, {efficiency});

test("two bullets in three 50% rolls stop early only after two initial successes", () => {
  const v = plan(3, 2);
  assert.equal(v.complete, 4/8);
  assert.equal(v.expectedRemaining, (2 + 3)/8);
  assert.equal(v.expectedAttempts, 2.75);
  assert.equal(v.expectedSeconds, 2.75 * 25);
  assert.equal(v.maxSeconds, 75);
  assert.equal(v.expectedSupplies, 2.75);
  assert.equal(v.maxSupplies, 3);
  assert.equal(v.insufficient, false);
});

test("no injuries, no supplies, impossible and certain rolls", () => {
  for (const n of [0, 5]) {
    const v = plan(n, 0);
    assert.equal(v.complete, 1);
    assert.equal(v.expectedRemaining, 0);
    assert.equal(v.expectedSeconds, 0);
    assert.equal(v.expectedSupplies, 0);
  }
  for (const n of [0, 1]) {
    const v = plan(n, 2, 2);
    assert.equal(v.insufficient, true);
    assert.equal(v.complete, 0);
    assert.equal(v.expectedRemaining, 2 - n);
    assert.equal(v.expectedAttempts, n);
  }
  const fail = plan(5, 2, 0);
  assert.equal(fail.complete, 0);
  assert.equal(fail.expectedRemaining, 2);
  assert.equal(fail.expectedSupplies, 5);
  const success = plan(5, 2, 2);
  assert.equal(success.complete, 1);
  assert.equal(success.expectedRemaining, 0);
  assert.equal(success.expectedAttempts, 2);
});

test("single wound matches existing results for every tool and procedure", () => {
  for (const tool of tools) for (const procedure of ["bullet", "stab", "internal"]) {
    const n = attemptLimit(tool);
    const roll = surgery(tool, procedure, 2, 3, n);
    const v = surgeryPlan(tool, procedure, 2, 3, n, 1);
    assert.equal(v.seconds, roll.seconds);
    assert.equal(v.p, roll.p);
    assert.ok(Math.abs(v.complete - roll.atLeastOne) < 1e-14);
    assert.ok(Math.abs(v.expectedRemaining - (1-roll.atLeastOne)) < 1e-14);
  }
  assert.throws(() => surgeryPlan(field, "internal", 0, 0, 1, 2), /injury/);
  for (const count of [-1, 0.5, NaN, Infinity, 10]) assert.throws(() => plan(1, count), /injury/);
  assert.throws(() => plan(6, 1), /attempts/);
});

test("completed failures and successes both cost supplies", () => {
  const sewing = tools.find(t => t.id === "SewingKit");
  const v = surgeryPlan(sewing, "stab", 0, 0, 2, 3);
  assert.equal(v.insufficient, true);
  assert.ok(Math.abs(v.expectedRemaining - 2.4) < 1e-14);
  assert.equal(v.expectedSupplies, 100);
  assert.equal(v.maxSupplies, 100);
  const bowl = tools.find(t => t.id === "TerjeSurgicalTool_ColorBase");
  assert.equal(surgeryPlan(bowl, "stab", 0, 0, 1, 2).expectedSupplies, 1);
});

test("rare completion tails survive cancellation and stab includes ordinary bandages", () => {
  const v = surgeryPlan(tools.find(t => t.id === "SewingKit"), "bullet", 0, 0, 9, 9, {efficiency: 0.01});
  assert.ok(Math.abs(v.complete / 1e-27 - 1) < 1e-14);
  assert.equal(surgeryPlan(field, "stab", 6, 0, 5, 27).expectedRemaining, 22);
  assert.throws(() => surgeryPlan(field, "stab", 0, 0, 5, 28), /injury/);
});

test("stab treatment counts only the first two successes and stops on the second", () => {
  const v = surgeryPlan(field, "stab", 0, 0, 3, 2);
  // Three ways to get two successes plus a third hypothetical success.
  assert.ok(Math.abs(v.complete - (3 * 0.7**2 * 0.3 + 0.7**3)) < 1e-14);
  assert.ok(Math.abs(v.expectedRemaining - (2 * 0.3**3 + 3 * 0.7 * 0.3**2)) < 1e-14);
  assert.ok(Math.abs(v.expectedAttempts - (3 - 0.7**2)) < 1e-14);
});

test("three bullets across full items at all goals", () => {
  // Independent integer check: sum C(n,k) a^k (100-a)^(n-k) for k=0..2
  // against (100-goal) * 100^(n-1), with a in percent.
  for (const [index,target] of [0.9,0.95,0.99].entries()) {
    const plans=tools.map(tool=>supplyPlan(tool,"bullet",0,0,3,target));
    assert.deepEqual(plans.map(v=>v.attempts),[[52,25,9,7,7],[61,30,11,8,8],[81,39,14,11,11]][index]);
    if (index===1) assert.deepEqual(plans.map(v=>v.items),[null,30,3,1,1]);
  }
  const sewing=tools.find(t=>t.id==="SewingKit");
  assert.equal(supplyPlan(sewing,"bullet",0,0,3,.95,4).items,16);
  assert.equal(supplyPlan(sewing,"bullet",0,0,0,.95).items,0);
  assert.throws(()=>supplyPlan(sewing,"bullet",0,0,1,.95,0));
});

test("planning handles equality, impossible rolls, rare events and invalid goals",()=>{
  const budget=(p,w=1,target=.95)=>supplyPlan(field,"bullet",0,0,w,target,null,{efficiency:2*p});
  assert.equal(budget(.95).attempts,1);
  assert.equal(budget(.9499999999999998).attempts,2);
  assert.equal(budget(.9,1,.99).attempts,2);
  assert.equal(budget(.5,2,.5).attempts,3);
  assert.equal(budget(1,9).attempts,9);
  assert.equal(budget(0).reason,"Impossible");
  assert.equal(budget(1e-8).attempts,Math.ceil(Math.log(.05)/Math.log1p(-1e-8)));
  assert.match(budget(1e-15).reason,/Over/);
  for(const t of [NaN,0,1,Infinity])assert.throws(()=>budget(.5,1,t));
  assert.throws(()=>budget(.5,10));
});
