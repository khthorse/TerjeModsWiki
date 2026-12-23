import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {fuelTicks, ignitionTraining} from "../website/ignition-training.mjs";

const read = path => JSON.parse(readFileSync(path + ".json", "utf8"));
const data = read("data/skills.raw"), spawn = read("research/spawn");
const fire = spawn.actions["surv.ignite"], {events, recipes} = read("data/skill-training");
const config = read("data/spawn-config");
const seconds = config.derived.Roadflare.theoretical_burn_seconds;
const run = options => ignitionTraining({data, events, fire}, {
  modules: ["TerjeSkills"], eligible: true, level: 0, budget: 10, queue: [],
  setupSeconds: 0, attemptSeconds: 0, targets: 200, seconds: 15, ...options
});
const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-8, [a,b].join(" vs "));

test("reviewed recipe and nominal per-unit heating ticks", () => {
  assert.equal(config.terje_commit, data.commit);
  assert.equal(config.vanilla_script_commit, spawn.vanilla);
  const {prepared, loose} = fire.targets;
  const recipe = read("data/crafting").recipes[prepared.recipe];
  assert.equal(recipe.behavior, "vanilla");
  assert.equal(recipe.state, "registered");
  assert.equal(Object.values(recipes).flat().includes(prepared.recipe), false);
  assert.equal(prepared.craftSurvivalXP, 0);
  assert.equal(prepared.craftSeconds, recipe.fields.AnimationLength * 4);
  assert.equal(loose.fireEfficiency, false);
  const ticks = (item, bonus = 0) => fuelTicks(fire.fuel, item, "ordinary", bonus);
  assert.equal(ticks("Paper") + ticks("WoodenStick"), 24);
  assert.equal(ticks("Paper", .25) + ticks("WoodenStick", .25), 30);
  assert.equal(ticks("Rag") * 6, 36);
  assert.equal(ticks("Bark_Oak"), 7);
  assert.throws(() => ticks("unknown"));
});

test("blocked or unconfirmed inputs, no targets, no attempt and exact expiry", () => {
  for (const options of [{eligible: null}, {modules: []}, {level: 11}, {targets: null},
    {setupSeconds: -1}, {queue:["missing"]}, {queue:["survinst","survinst"]}, {seconds: 1201}])
    assert.throws(() => run(options));
  for (const options of [{targets: 0}, {seconds: 14}, {maxAttempts: 0}, {attemptSeconds: 1}])
    assert.equal(run(options).meanGain, 0);
  near(run({}).meanGain, 18);
  near(run({level: 1, queue: ["startfire"]}).meanGain, 21.2);
  near(run({level: 1, queue: ["maintngfire", "startfire"]}).meanGain, 18);
});

test("retry reuses target, fresh target costs setup, attempt cap binds", () => {
  near(run({targets: 1, seconds: 30}).meanAttempts, 1.8);
  near(run({setupSeconds: 4, seconds: 34}).meanAttempts, 1.8);
  near(run({setupSeconds: 4, seconds: 38}).meanAttempts, 2);
  near(run({maxAttempts: 1, seconds: 38}).meanAttempts, 1);
  // Six fit after WW, or after WLWWW / LWWWW (level two before action six).
  near(run({seconds: 89, queue: ["startfire"]}).meanAttempts, 5 + .2**2 + 2 * .8 * .2**2 * .28**2);
});

test("paid Instinct at threshold and following one default loss", () => {
  const start = {level: 15, budget: 15, queue: ["survinst"]};
  assert.equal(run(start).instinct, 1);
  assert.equal(run(start).retained, 0);
  near(run({...start, seconds: 21}).retained, .04);
  near(run({...start, level: 16, budget: 16, seconds: 0}).retained, 1);
});

test("full flare dynamic progression and limited materials", () => {
  const options = {seconds, level: 5, queue: ["startfire","startfire","startfire","survinst",
    "startfire","startfire","startfire"]};
  const r = run(options);
  near(r.mass, 1);
  assert.deepEqual([r.initialXP,r.minAttempts,r.maxAttempts,r.maxGain], [500,92,113,5650]);
  assert.equal(r.meanGain.toFixed(1), "2964.6");
  assert.equal(r.retained.toFixed(5), "0.97703");
  const limited = run({...options, targets: 24, setupSeconds: 5, attemptSeconds: 2});
  assert.equal(limited.meanGain.toFixed(1), "1543.5");
  assert.equal(limited.instinct, 0);
});

if (process.env.DAYZ_ROOT && process.env.TERJE_ROOT) {
  test("locked scripts retain loose transfer, recipe split and perk ordering", () => {
    const vanilla = path => readFileSync(process.env.DAYZ_ROOT + "/scripts/4_world/" + path, "utf8");
    const mod = path => readFileSync(process.env.TERJE_ROOT + "/TerjeSkills/Scripts/4_World/" + path, "utf8");
    for (const name of ["paper","rag","bandagedressing","bark_colorbase","itembook","giftwrappaper","eyemask_colorbase"]) {
      const source = vanilla("entities/itembase/" + name + ".c");
      assert.match(source, /CanBeIgnitedBy[^}]+GetHierarchyParent/);
      assert.match(source, /Fireplace\.CanIgniteEntityAsFireplace/);
      assert.match(source, /Fireplace\.IgniteEntityAsFireplace/);
    }
    const base = vanilla("entities/itembase/fireplacebase.c");
    const rates = [...base.matchAll(/new FireConsumableType\(\s*ATTACHMENT_\w+,\s*(\d+),/g)];
    assert.equal(rates.length, Object.keys(fire.fuel.energy).length);
    for (const [id, value] of Object.entries(fire.fuel.energy)) {
      const symbol = base.match(new RegExp("typename (ATTACHMENT_\\w+)\\s*=\\s*" + id + ";"))?.[1];
      assert.ok(rates.some(([line, units]) => line.includes(symbol + ",") && +units === value), id);
    }
    const fireplace = vanilla("entities/itembase/fireplacebase/fireplace.c");
    assert.match(fireplace, /ServerTakeEntityToTargetAttachment\(\s*fireplace, entity\s*\)/);
    const recipe = vanilla("classes/recipes/recipes/craftfireplace.c");
    assert.equal(recipe.match(/\.AddQuantity\(\s*-1\s*\)/g)?.length, 2);
    const action = mod("Classes/UserActionsComponent/Actions/ActionLightItemOnFire.c");
    assert.match(action, /AddSkillExperience[\s\S]*target_item\.IsInherited\(FireplaceBase\)[\s\S]*SetTerjeSkillSurvFuelModifier[\s\S]*super\.OnFinishProgressServer/);
  });
}
