// Local script operations only. Pass resolved perk coefficients, never tier numbers.
const unit = x => Math.min(1, Math.max(0, x));
function finite(...values) {
  if (!values.every(Number.isFinite)) throw new TypeError("Expected finite inputs");
}
function nonnegative(...values) {
  finite(...values);
  if (values.some(x => x < 0)) throw new RangeError("Negative quantity or time");
}

// One ordinary AddToStomach call before merging. XP uses the original amount.
export function stomachAmount({amount, energy, water, incalorie = 0, incrhydr = 0}) {
  nonnegative(amount);
  finite(energy, water, incalorie, incrhydr);
  const queued = amount * (energy > 0 ? 1 + incalorie : 1) * (water > 0 ? 1 + incrhydr : 1);
  return queued < 0 || queued > 32768 ? 0 : queued;
}

// Profile values per 100. Also applies to the direct custom liquid profile addition.
export function nutrients({energy, water}, amount) {
  nonnegative(amount);
  finite(energy, water);
  return {energy: energy / 100 * amount, water: water / 100 * amount};
}

export function digestEntry({remaining, entries, seconds, profile}) {
  const {digestibility, fullnessIndex} = profile;
  nonnegative(remaining, seconds, digestibility, fullnessIndex);
  if (!Number.isInteger(entries) || entries < 1) throw new RangeError("Invalid stomach count");
  const used = Math.min(remaining, 1.7 / entries * seconds * (digestibility || 1));
  const left = remaining - used;
  return {...nutrients(profile, used), used, left, volume: left * fullnessIndex, remove: left < 0.001};
}

const rates = new Map([["idle", .01], ["walk", .11], ["run", .31], ["sprint", .61], ["other", .01]]);
const branches = {
  energy: ["enrgsave", "enrgcontr", "enrgconta", "reshunger"],
  water: ["watrsave", "hydrcontr", "watrconta", "reswater"]
};

// Positive magnitudes before stat bounds and downstream damage handling.
// Core only by default. Supply the selected Medicine channel's resolved factors.
export function metabolismTick({channel, current, movement, seconds, digesting,
  speedFactor = 1, damageFactor = 1, skills = {}}) {
  nonnegative(current, seconds);
  finite(speedFactor, damageFactor);
  if (!Object.hasOwn(branches, channel) || !rates.has(movement) || current > 5000 ||
      typeof digesting !== "boolean") throw new RangeError("Invalid tick state");
  const [idle, sprint, other, resistance] = branches[channel];
  const perk = movement === "idle" ? idle : movement === "sprint" ? sprint : other;
  function factor(key) {
    const value = Object.hasOwn(skills, key) ? skills[key] : 0;
    finite(value);
    return unit(1 + value);
  }
  const multiplier = (1 + current / 5000) * speedFactor * factor("energconsmod") * factor(perk);
  return {
    drain: rates.get(movement) * multiplier * seconds,
    damage: current <= 300 && !digesting ? .05 * damageFactor * factor(resistance) * seconds : 0
  };
}

// Vanilla HeatComfortMdfr uses Lerp for heat and InverseLerp for cold.
export function thermalLoss(comfort, seconds) {
  finite(comfort);
  nonnegative(seconds);
  return {
    water: comfort > .15 ? seconds * .4 * unit(.15 + .3 * comfort) : 0,
    energy: comfort < -.15 ? seconds * (.2 + .25 * unit((comfort + .15) / -.3)) : 0
  };
}

export function environmentTemperature({ambient, survtempmod = 0, scale = .5, coldres = 0}) {
  finite(ambient, survtempmod, scale, coldres);
  const relative = (ambient - 24) * unit(1 + survtempmod * scale);
  return 24 + relative * (relative < 0 ? unit(1 - coldres) : 1);
}

// Single garment, before slot weighting. Health label 0 pristine through 4 ruined.
export function isolation({heatIsolation, wet, healthLevel}) {
  finite(heatIsolation, wet);
  if (wet < 0 || wet > 1 || !Number.isInteger(healthLevel) || healthLevel < 0 || healthLevel > 4)
    throw new RangeError("Invalid garment state");
  if (wet >= .8) return -.15;
  const wetFactor = wet >= .5 ? .1 : wet >= .25 ? .5 : wet >= .05 ? .9 : 1;
  return heatIsolation * [1, .9, .8, .5, 0][healthLevel] * wetFactor;
}

// After Medicine's enabled/full checks. Inputs are evaluated markers.
export function restBranch({sleeping, unconscious, energized, woundBlocked, comfort, bufferStage, unconsciousRate}) {
  finite(comfort, bufferStage, unconsciousRate);
  if (![sleeping, unconscious, energized, woundBlocked].every(x => typeof x === "boolean"))
    throw new TypeError("Missing rest marker");
  if (!sleeping && !unconscious && !energized) return "awake";
  if (unconscious && unconsciousRate > 0) return "unconscious";
  if (woundBlocked) return "sick";
  if (energized) return "energized";
  if (comfort < -.15) return "cold";
  if (comfort > .45) return "hot";
  return bufferStage > 0 ? "perfect" : "common";
}

export function ignition({base = .2, startfire = 0, overrideSeconds = 15, survfiremod = 0}) {
  finite(base, startfire, overrideSeconds, survfiremod);
  return {
    rollThreshold: base + unit(1 - base) * unit(startfire),
    seconds: overrideSeconds > 0 ? Math.max(1, overrideSeconds * unit(1 + survfiremod)) : null
  };
}

export function specializedWeight({grams, armorGrams, maxweightmod = 0, hvweight = 0, ltarmor = 0}) {
  nonnegative(grams, armorGrams);
  finite(maxweightmod, hvweight, ltarmor);
  return Math.max(0, grams / Math.max(1, 1 + maxweightmod + hvweight) + armorGrams * ltarmor);
}

export function staminaCap({loadGrams, thresholdGrams, maximum, minimum, penaltyPerKg}) {
  nonnegative(loadGrams, thresholdGrams, maximum, minimum, penaltyPerKg);
  if (minimum > maximum) throw new RangeError("Inverted stamina bounds");
  return Math.max(minimum, maximum - Math.max(0, loadGrams - thresholdGrams) / 1000 * penaltyPerKg);
}
