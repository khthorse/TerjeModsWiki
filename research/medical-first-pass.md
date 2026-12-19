# Medical investigation — first pass

Upstream revision: `e924a028ac68bd433786c4394ee5ec4759998984`. In-game mechanics only; not medical advice. IntenZ configuration is unknown.

## Inventory

- Pills: 33 selected item class definitions.
- Ampouls: 31 selected item class definitions.
- Injectors: 16 selected item class definitions.
- Salves: 3 selected item class definitions.
- 36 HUD widget registrations.
- 295 literal medicine settings registrations.

These are provisional extraction counts, not unique medicine names or full coverage. Compatibility, tools, drinks, vanilla changes, radiation and cross-module inheritance remain to audit. Display-name resolution is pending. Raw records are in data/.

## Effect application and stacking

[Medicine effect implementation](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeConsumableEffects.c) and [core helper](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeCore/Scripts/4_World/Classes/Medicine/TerjeConsumableEffects.c).

For the leveled antibiotic, painkiller, antipoison, anti-biohazard, rabies antibiotic and antidepressant effects, the incoming level must be >= active level and duration positive. The active timer becomes min(max time, existing timer + duration × amount × pharmacology multiplier). Incoming strength replaces the active strength. Default maximum is 1800 s if no positive override. Lower-level medicine can still add overdose. Different categories can coexist. Vaccines set their timers rather than adding to them. Pharmacologist multiplier = 1 + target's perk value for effects using the helper. Expert Antibiotics and Anesthesiologist increase the relevant incoming level by one when below 3. Not all effects use the same logic.

## Influenza

[Runtime](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierInfluenza.c), [settings](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Plugins/TerjeSettingsCollection.c), [stats](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjePlayerStats.c).

Stages use truncated disease value clamped to 0–3 for display; level 1 sneezing, level 2 coughing, level >=3 coughing and damage based on excess above 3. Cold exposure and transferred vanilla influenza agents contribute to infection. Default natural healing requires an active heat buffer and disease value below 1.25. Warmth alone is not sufficient above this threshold unless other modifiers raise it. Immunity Feet Warm perk multiplies the threshold and recovery rate by 1 + perk value. Default tier 1 value 0.25 implies threshold 1.5625. Immunity Cold Resistance reduces the relevant infection growth by its clamped perk value. Distinct from Survival cold resistance. Antibiotic must match or exceed truncated disease level; recovery subtraction per second = (antibiotic level - disease level + 1) × configured recovery rate (default 0.005), also modified by Feet Warm. Other growth/recovery can operate at the same time.

## Overdose

[Runtime](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierOverdose.c).

Positive overdose increments accumulate proportional to consumed amount, even if a positive effect is rejected. Default decay = 0.0015 units/s × (1 + Intoxication Resistance perk value). Above 2, if shock > 50, unconsciousness can occur; above 3, health damage scales with excess above 3 (default multiplier 2.5). Display level is truncated and clamped 0–3. Server settings can change decay and consequences. Avoid interpreting raw increment as a percentage of a universal safe maximum.

## Documentation discrepancy to review

The [official medicine guide](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/WIKI/en/Medicine/README.md) lists Erytromixelin blood regeneration duration as 300 seconds; the [injector config](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Injectors/config.cpp) declares 150 seconds for regeneration and 300 seconds for hemostatic effect. Raw difference recorded; additional module overrides not yet ruled out.

## Next

Resolve localization CSV columns, validate inventory, inspect consumption amount by item form, trace each condition and icon activation, and check for external overrides before publishing a medicine reference.
