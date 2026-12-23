import {surgery} from "./model.mjs";

// The sewing kit slider is illustrative. Its vanilla capacity is unknown.
export const attemptLimit = tool => tool.resources.full_attempts ?? 20;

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
