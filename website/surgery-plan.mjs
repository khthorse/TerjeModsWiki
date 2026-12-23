import {surgery} from "./model.mjs";
// Runtime work limit for manually reported stock, independent of item capacity.
export const attemptLimit = tool => tool.resources.full_attempts ?? 10000;

// TerjePlayerStats clamps each of the three stab-eligible pools separately.
export const woundLimit = Object.freeze({bullet: 9, stab: 9 + 9 + 9, internal: 1});

// Track the number treated, with the last bin absorbing all later successes.
// Add live probability before each roll to count expected completed attempts.
// Work is bounded by tool capacity even if wounds exceed attempts.
export function surgeryPlan(tool, procedure, rank, speed, attempts, wounds, modifiers = {}) {
  const roll = surgery(tool, procedure, rank, speed, attempts, modifiers);
  if (!Number.isSafeInteger(wounds) || wounds < 0 || wounds > woundLimit[procedure])
    throw Error("Invalid injury count");
  if (attempts > attemptLimit(tool)) throw Error("Too many attempts for this tool");

  const {p, seconds} = roll;
  const insufficient = wounds > attempts;
  const treated = new Float64Array(Math.min(wounds, attempts) + 1);
  treated[0] = 1;
  let expectedAttempts = 0;
  for (let i = 0; i < attempts; i++) {
    // Descend so each mass participates only once per trial. Accumulate
    // directly rather than subtracting a near-one CDF for rare outcomes.
    for (let k = Math.min(i, wounds - 1); k >= 0; k--) {
      expectedAttempts += treated[k];
      treated[k + 1] += treated[k] * p;
      treated[k] *= 1 - p;
    }
  }
  const expectedRemaining = treated.reduce((sum, mass, k) => sum + mass * (wounds - k), 0);
  // A non-quantity bowl is consumed whole.
  const cost = tool.resources.quantity_per_completed_attempt ?? 1;
  return {
    ...roll,
    complete: insufficient ? 0 : Math.min(1, treated[wounds]),
    insufficient,
    expectedRemaining,
    expectedAttempts,
    expectedSeconds: expectedAttempts * seconds,
    maxSeconds: attempts * seconds,
    cost,
    expectedSupplies: expectedAttempts * cost,
    maxSupplies: attempts * cost
  };
}

// Sum P(X < wounds) in log space. At most 27 terms, even for rare rolls.
// Compare the failure tail directly to avoid rounding success to certainty.
function reaches(n, p, wounds, target) {
  if (n < wounds) return false;
  const logQ = Math.log1p(-p);
  let term = n * logQ, failure = 0;
  for (let k = 0; k < wounds; k++) {
    failure += Math.exp(term);
    term += Math.log(n-k) - Math.log(k+1) + Math.log(p) - logQ;
  }
  const delta = failure - (1-target);
  if (Math.abs(delta) > 1e-13 || n > 1000) return delta <= 0;
  // Resolve close decimal boundaries exactly for small budgets.
  const fraction = x => {
    const [digits, exponent = 0] = String(x).split("e");
    return [BigInt(digits.replace(".", "")), 10n ** BigInt((digits.split(".")[1]?.length ?? 0) - exponent)];
  };
  const [a,b] = fraction(p), [c,d] = fraction(target);
  let mass = (b-a) ** BigInt(n), sum = 0n;
  for (let k = 0; k < wounds; k++) {
    sum += mass;
    mass = mass * BigInt(n-k) * a / (BigInt(k+1) * (b-a));
  }
  return sum*d <= (d-c)*b**BigInt(n);
}

export const planningLimit = 1_000_000_000;

export function supplyPlan(tool, procedure, rank, speed, wounds, target, manualCapacity = null, modifiers = {}) {
  const {p} = surgery(tool, procedure, rank, speed, 1, modifiers);
  const capacity = tool.resources.full_attempts ?? manualCapacity;
  if (!Number.isInteger(wounds) || wounds < 0 || wounds > woundLimit[procedure] ||
      !Number.isFinite(p) || !Number.isFinite(target) || target <= 0 || target >= 1 ||
      (capacity !== null && (!Number.isSafeInteger(capacity) || capacity < 1)))
    throw Error("Invalid supply plan");
  if (!wounds) return {p, attempts:0, items:0};
  if (!p) return {p, reason:"Impossible"};
  let low = wounds, high = p === 1 ? wounds : planningLimit;
  if (p < 1 && !reaches(high,p,wounds,target)) return {p, reason:"Over 1 billion attempts"};
  while (low < high) {
    const mid = Math.floor((low+high)/2);
    if (reaches(mid,p,wounds,target)) high = mid;
    else low = mid+1;
  }
  return {p, attempts:low, items:capacity === null ? null : Math.ceil(low/capacity)};
}
