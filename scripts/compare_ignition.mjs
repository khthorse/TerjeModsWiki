// Run from repository root with node scripts/compare_ignition.mjs
import {readFileSync} from "node:fs";
import {ignitionTraining, fuelTicks} from "../website/ignition-training.mjs";

const read = path => JSON.parse(readFileSync(path + ".json", "utf8"));
const data = read("data/skills.raw");
const {events} = read("data/skill-training");
const fire = read("research/spawn").actions["surv.ignite"];
const stock = read("data/spawn-config").derived;
const seconds = stock.Roadflare.theoretical_burn_seconds;
const pyro = Array(3).fill("startfire");
const paths = {
  bank: ["survinst"],
  pyro: [...pyro, "survinst", "startfire", "startfire", "startfire"],
  camp: ["maintngfire", ...pyro, "survinst", "startfire", "startfire", "startfire"],
};
const rows = [];
function compare(source, level, path, options = {}) {
  const r = ignitionTraining({data, events, fire}, {modules: ["TerjeSkills"], eligible: true,
    level, budget: 10, queue: paths[path], seconds, targets: seconds,
    setupSeconds: 0, attemptSeconds: 0, ...options});
  if (Math.abs(1 - r.mass) > 1e-9) throw Error("Probability lost");
  rows.push({source, level, path, attempts: r.meanAttempts.toFixed(2),
    actionPlusHandling: r.meanActionAndHandlingSeconds.toFixed(1), range: [r.minAttempts, r.maxAttempts].join("-"), successes: r.meanSuccesses.toFixed(2),
    gain: r.meanGain.toFixed(1), maxGain: r.maxGain, instinctPct: (100*r.instinct).toFixed(3),
    retainedPct: (100*r.retained).toFixed(3)});
}
for (const l of [0, 1, 5, 10]) {
  for (const path of ["bank", "pyro"]) compare("Roadflare", l, path);
}
compare("Roadflare", 1, "camp");
for (const [method, setupSeconds] of [["loose", 5], ["prepared", 5 + fire.targets.prepared.craftSeconds]]) {
  compare("Roadflare/" + method, 5, "pyro", {targets: 24, attemptSeconds: 2, setupSeconds});
}
for (const id of ["Matchbox", "PetrolLighter", "HandDrillKit"]) {
  compare(id, 5, "pyro", {maxAttempts: stock[id].attempts_from_configured_maximum ??
    stock[id].attempts_from_full_health_with_TerjeSkills});
}
console.table(rows);
const efficiency = data.skills.find(s => s.id === "surv").perks.find(p => p.id === "maintngfire").values[0];
const {fuel} = fire;
const burn = (id, bonus) => fuel.secondsPerTick * fuelTicks(fuel, id, "ordinary", bonus);
console.table(Object.keys(fuel.energy).map(item => ({item, unitSeconds: burn(item, 0),
  tierISeconds: burn(item, efficiency)})));
