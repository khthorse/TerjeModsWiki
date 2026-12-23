import {skillLevel, skillPlan, canPurchase, perkState} from "./skills.mjs";
import {ignition} from "./survival.mjs";

// Nominal depletion ticks per intact unit. No carry between units.
export function fuelTicks(fuel, item, rate, efficiency = 0) {
  const debit = fuel.secondsPerTick * fuel.unitsPerSecond * fuel.rates[rate] / (1 + efficiency);
  if (!(fuel.energy[item] > 0 && debit > 0 && Number.isFinite(debit) && efficiency >= 0))
    throw RangeError("Invalid fuel or rate");
  return Math.ceil(fuel.energy[item] / debit);
}

// Fresh allocation only. A strict purchase queue can deliberately bank points.
// Monotone XP makes the paid prefix a function of level until the final loss.
export function ignitionTraining({data, events, fire}, {
  level, budget, queue, targets, seconds, setupSeconds, attemptSeconds,
  eligible, modules, maxAttempts = Infinity
}) {
  const skill = data.skills.find(s => s.id === "surv");
  if (!skill?.enabled || !modules.includes("TerjeSkills") || eligible !== true)
    throw Error("Requires Skills and confirmed eligible attempts");
  if (![level, budget, targets, seconds, setupSeconds, attemptSeconds].every(
    n => Number.isSafeInteger(n) && n >= 0) || level > budget || level > data.levels.length ||
    (maxAttempts !== Infinity && !(Number.isSafeInteger(maxAttempts) && maxAttempts >= 0)) ||
    seconds > 1200 || setupSeconds > 1200 || attemptSeconds > 1200)
    throw RangeError("Invalid allocation, stock or time outside one-flare model");
  const perks = Object.fromEntries(skill.perks.map(p => [p.id, p]));
  const wanted = {};
  for (const id of queue) {
    wanted[id] = (wanted[id] ?? 0) + 1;
    if (!perks[id]?.enabled || wanted[id] > perks[id].stagesCount)
      throw Error("Invalid purchase queue");
  }
  skillPlan(data, skill, level, wanted, modules); // check module requirements
  const plans = new Map();
  function at(l) {
    if (!plans.has(l)) {
      const paid = {};
      let plan = skillPlan(data, skill, l, paid, modules);
      for (const id of queue) {
        if (!canPurchase(perks[id], plan.states[id], l, plan.remaining)) break;
        paid[id] = plan.states[id].purchased + 1;
        plan = skillPlan(data, skill, l, paid, modules);
      }
      const action = ignition({base: fire.extraChance, overrideSeconds: fire.baseSeconds,
        startfire: plan.states.startfire?.value ?? 0, survfiremod: plan.modifiers.survfiremod ?? 0});
      const ticks = Math.round(action.seconds * 10);
      if (!ticks || Math.abs(ticks - action.seconds * 10) > 1e-8 ||
          action.rollThreshold < 0 || action.rollThreshold > 1)
        throw Error("Requires ordinary timing in tenths and a valid roll");
      plans.set(l, {paid, remaining: plan.remaining, ticks, p: action.rollThreshold});
    }
    return plans.get(l);
  }
  const xpFor = key => events.find(e => e.skill + "." + e.id === key).baseXP;
  const pass = xpFor("surv.ignite"), fail = xpFor(fire.failure);
  const initialXP = data.levels[level - 1] ?? 0;
  const out = {initialXP, mass: 0, meanActionAndHandlingSeconds: 0, meanAttempts: 0, meanSuccesses: 0, meanGain: 0,
    minAttempts: Infinity, maxAttempts: 0, maxGain: 0, instinct: 0, retained: 0};
  // Each layer has a fixed attempt count. Success count determines XP and
  // targets consumed. Elapsed tenths distinguish paths with earlier level-ups.
  const limit = seconds * 10, stride = limit + 1;
  let current = new Map([[0, 1]]);
  for (let n = 0; current.size; n++) {
    const next = new Map(), cache = [];
    for (const [key, mass] of current) {
      const wins = Math.floor(key / stride), elapsed = key % stride;
      const gain = wins * pass + (n - wins) * fail;
      const xp = initialXP + gain;
      const plan = cache[wins] ??= at(skillLevel(data, xp));
      // Pay setup for each used target, including the first, never for a retry.
      const end = elapsed + plan.ticks + attemptSeconds * 10;
      if (wins >= targets || n >= maxAttempts || end + (wins + 1) * setupSeconds * 10 > limit) {
        out.mass += mass;
        out.meanActionAndHandlingSeconds += mass * elapsed / 10;
        out.meanAttempts += mass * n;
        out.meanSuccesses += mass * wins;
        out.meanGain += mass * gain;
        out.minAttempts = Math.min(out.minAttempts, n);
        out.maxAttempts = Math.max(out.maxAttempts, n);
        out.maxGain = Math.max(out.maxGain, gain);
        if (plan.paid.survinst) {
          out.instinct += mass;
          const after = skillLevel(data, Math.max(0, xp + data.expLoseOnDeath));
          if (perkState(perks.survinst, after, plan.paid.survinst).active) out.retained += mass;
        }
        continue;
      }
      const retry = wins * stride + end, success = retry + stride;
      if (plan.p < 1) next.set(retry, (next.get(retry) ?? 0) + mass * (1 - plan.p));
      if (plan.p > 0) next.set(success, (next.get(success) ?? 0) + mass * plan.p);
    }
    current = next;
  }
  return out;
}
