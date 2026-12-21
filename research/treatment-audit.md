# W20 · Treatment and recovery audit

[TerjeMods e924a028ac68bd433786c4394ee5ec4759998984](https://github.com/TerjeBruoygard/TerjeMods/tree/e924a028ac68bd433786c4394ee5ec4759998984) · static source verification, upstream defaults. No named server or live gameplay validation.

## Reading the results

A badge is an interval. A medicine can run out while symptoms remain, or natural healing can finish after it expires. The condition page's continuous coverage figures divide estimated time by configured duration and round up. They are neither minimum quantities nor instructions for repeat dosing. A scheduled run instead counts exactly the supplied events, including rejected weaker effects and any unnecessary later events. Compare its untreated run before inferring any benefit.

The overdose page separates losing the badge from clearing the last hidden load. For example, starting at exactly 1 with no further intake, the first nominal half-second tick hides the badge. Zero takes 667 seconds. A visible III can mean anything from 3 through 5. A disappearing badge does not establish that another dose is safe.

## Runtime audit

Paths below are relative to TerjeMedicine/Scripts/4_World/Classes unless qualified. Modifier names expand to TerjeModifiers/TerjePlayerModifierNAME.c. [Modifiers](https://github.com/TerjeBruoygard/TerjeMods/tree/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers) and [stat setters](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjePlayerStats.c) determine the rules, not localized descriptions.

TerjeCore/Scripts/4_World/Classes/TerjePlayerModifierBase.c:5–22 accumulates real elapsed time, calls OnServerFixedTick when it reaches GetTimeout and resets to zero. Default timeout is 1 s. Here ticks align at time zero, each uses its nominal interval, and consumption at a boundary follows that tick. A tenth-second event grid supports both 0.3 and 0.5 s. Real update jitter, float precision, login state and modifier ordering can change boundary results. The model rounds tiny residuals near zero. Time and quantities are estimates.

TerjePlayerStats.c:245–481,1081–1096 and the radiation counterpart :22–34 store separate values and badges. Ordinary disease and overdose badges truncate nonnegative values and saturate at III. Ranges are [1,2), [2,3), [3,cap], with hidden [0,1). Cap 5 except zombie virus 10. Mind and sleep instead select one of five reserve bands **before** changing reserve. The simulation reports the band implied by the resulting value, which may display a tick later. See [notifier intervals](hud-notifiers.md).

In the table, v is internal load, L is its truncated level, S is active strength, I is effective patient immunity and rates are per second. Multiply by the nominal interval. These are baseline equations without new agents, vaccination or bonuses.

| Source and nominal seconds | Verified update and calculator consequence |
| --- | --- |
| Influenza:54–155,209–211 · 1 | Heat buffer with v < 1.25 subtracts .001. Otherwise above .5 add .001 × (1−I). Recompute L, then subtract .005 × (S−L+1) only if S > 0 and S ≥ L. A tick near 2 can cross the gate before treatment. Cold inputs and transferred agents are additional sources. |
| Poison:69–106 · 1 | Take L after transfers but before natural .003 clearance. When S ≥ L subtract another .003 × (S−L+1). This includes S=L=0. Untreated hidden clearance is .006. A weaker antipoison can help later if its timer lasts. The selector previously disabled it outright. |
| Biohazard:59–169 · 1 | Chemical poisoning loses .001 + .003 × S. Matching the internal tier doubles scheduled symptom intervals, with reversal when unmatched. It does not eliminate symptoms or critical damage. Corrected tile and item wording. |
| Sepsis:14–51 · .5 | Add .001 × clamp(1−I,.2,1), subtract .01 while antisepsis is active. Rounded continuous times to the next half tick. Infection prevention and existing sepsis growth are distinct. See [infection routes](infection-sterility.md). |
| Rabies:51–92 · 1 | Above .1 add .0001 × clamp(1−I,.2,1). Positive matching S then subtracts .001 × (S−L+1) using updated L. Like influenza, hidden IV/V defeats III. |
| ZVirus:16–66 · .5 | Add .001 × clamp(1−I,.35,1) and subtract .01 during antidote. No cure tier gate. |
| TerjeRadiation equivalent Radiation:38–112 · 1 | Accumulator cap 5000. Remove .1 or S × 1 first. Strictly above 1500 add .05 disease, else above 500 add .015 only below 2.5, else above 100 add .005 only below 1.5. No fallback through a failed disease gate. Subtract .001 naturally or .003 × (S−L+1) on medicine using updated L. Zero stalls and negative reverses the clearance. Full recovery here requires an empty buffer too. Ambient deposition, clothing and radioactive items require separate inputs. |
| Mind:37–123 · 1 | Restore .005 naturally or .02 × (S+1) on medication, capped at 100. All positive levels work. Ongoing degradation is subtracted per update without a delta multiplier. |
| Sleeping:39–224 · 1 | Awake loss 1 continues during permitted sleep. Common, heat-buffer and unconscious gross gains are 10, 25 and 2.5. Positive ordinary sleep state also requests .25 health, 1 blood and 1 mind per second. Wounds, temperature, level I start gate and full-reserve wake checks can block rest. Cap 14000. |
| Hematomas:13–63 · 1 | Ceiling count, default cap 16. Subtract .003 naturally or .01 while salve timer was positive. A count of 1 includes tiny positive values. |
| Contusion:13–53 · 3 | Cap 3, badge strictly above 1. Subtract .002 × 3 naturally or five times this with medicine. Time to zero exceeds time to hide. |
| Pain:14–156 · .3 | Below 3.1 viscera restores 3.2. Below 2.1 broken leg, stab, bullet or bandage restores 2.2. Below 1.1 splint, ≥4 bruises or sutures restores 1.2. Use highest applicable cause. Truncate and clamp to III, apply Low Pain, store that tier and decay by [.006,.005,.002,.001] × (1+I). Matching relief zeroes the local symptom level after storage. Concussion may still drain shock. |
| Hemostatic:14–24 · 3 and Wounds:44–123 · 1 | Setter :735–755 caps positive active strength at 1. Divide wound blood loss by 1+stored strength. It does not close wounds. A raw value of 5 therefore halves this loss. |

### Consumption, expiration and overdose

[Core TerjeConsumableEffects](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeCore/Scripts/4_World/Classes/Medicine/TerjeConsumableEffects.c):10–112 applies vanilla stat deltas, positive effects and then negative effects. Health, blood, shock, water and energy changes scale with consumed amount. Negative health, blood and shock use the damage path. Returned direct totals are requested deltas before limits and damage handling. Example TerjeInjectorZivirol has −20 health, −10 blood, −100 shock, +2.5 overdose and 1200 s zombie antidote together.

TerjeConsumableEffects.c:16–264 and TerjeRadiation counterpart :3–21 compare medicine against the active strength independently of disease eligibility. Equal or higher strength retains prior seconds and adds configured seconds × amount × (1+patient Pharmacology), limited by incoming positive integer MaxTimeSec or 1800. Weaker positive effects are rejected. Vaccines replace time. Sleep has its own rule. Blood regeneration and hemostasis pass an integer local to float out parameters at :129,145. Fractional comparison behavior needs engine verification. The restored previewTimer export follows the existing catalogue timer_preview flags, including refusing unresolved blood previews.

For level timers such as antibiotic, antirad and painkiller, a positive timer decrements while the setter retains level at zero. On the next tick the modifier clears storage but still uses the level read locally. Duration-only antisepsis, salve, concussion and zombie antidote use the positive pre-decrement timer. These distinctions matter for small amounts. The continuous panels do not credit extra expiration ticks.

Overdose evidence is TerjeConsumableEffects.c:16–19,283–287, TerjePlayerStats.c:422–439, Overdose:3–56 and ../Plugins/TerjeSettingsCollection.c:541–546. A negative increment reduces existing load down to zero on the positive path. A positive increment × amount applies even when a weaker medicine was rejected. Clamp after each event to [0,5]. Disabled Medicine.OverdoseEnabled forces new writes to zero. Every .5 s decay first by Medicine.OverdoseDecPerSec (.0015) × (1+intoxicres) × dt. If damage is disallowed, decay still happens but rolls and damage stop. Otherwise both checks can fire.

- After decay strictly above 2 with shock strictly above 50, RandomFloat01 below Medicine.OverdoseUnconsciousChance (.025) × dt requests shock zero. Default nominal threshold .0125 per eligible tick. The simulator counts possible windows without drawing random numbers or assuming recovery from shock.
- Strictly above 3 request health loss Medicine.OverdoseCriticalDmgMultiplier (2.5) × (v−3) × dt. This is additional to immediate penalties. No direct continuous blood loss in this modifier.
- InjuryAnimationHandler.c:133–150 maps I/II/III to worn, badly damaged and ruined animation states. TerjeMedicine/Scripts/5_Mission/MissionGameplay.c:70,115–117 supplies the badge and visual input clamp((level−.5) × .1,0,.3), scaled separately by Medicine.OverdoseVisualEffects (1). PlayerBase.c:250 also treats III as sickness for sleep gating.

A conditional exposure comparison is possible. Survival, actual blackouts and a safe or optimized schedule cannot be inferred from these inputs.

### Character, wounds, blood and revival

Use W10 [formulas](../data/skill-formulas.json) and W11 [operations](../data/medical-skill-interactions.json) by identifier. Inputs are resolved active values, not owned tiers. TerjeModifiers/TerjePlayerModifierBase.c:3–19 checks IsPerkRegistered for resdiseasesmod even though it is a skill modifier. Stock falls back to internal immunity. Pass the resolved immunityHelper value as immunity. Radiation separately reads the skill modifier and multiplies clearance by (1+resdiseasesmod)(1+radregen).

Patient coldres and rabres reduce growth by their clamped fraction. ftwarm multiplies the heat threshold and influenza clearance. poisonres, biohzres and hematomrec multiply corresponding clearance by 1+value. Iron Mind multiplies restoration by 1+irnmind and ordinary degradation by 1−clamped irnmind. Brain-agent conversion has another reduction before that path. Fast Sleep multiplies sleep gain only. Medicine skill level alone is no universal multiplier. Patient expantib adds one tier below III to influenza and rabies medicine, anestlog does the same for pain relief. Use positive activation flags for unlocks even when the perk's numeric config value is zero.

Operator surgery verification against TerjeMedicine/medicine.hpp, Entities/ItemBase.c:3–160, ActionSurgery{Viscera,Bullet,Stub}.c callbacks and ActionBandageBase.c (e.g. :333) agrees with surgery(). Base ≤0 falls back to .01. Add clamp(1−base,0,1) × surgint/surgbw/surgsw bonus then multiply by server efficiency. Clamp only for displayed probability. Base duration below 1 falls back to 60/30/20 s. Multiply by clamp(1+signed surgeon,0,1) and server time factor, then floor duration at 1 s. Independent repeated rolls require unchanged inputs and eligible targets. See [equipment and costs](equipment-surgery.md).

Wounds:130–476 advances one shared progress value per family. Clean loss precedes conversion, dirty loss follows, so a converting wound can be charged twice that tick. Clean-to-dirty times 300/300/600 s, healing targets 3400/1800/900 and dirty factors .25/.25/.5 for bandaged, sutured and bandaged sutures. Both comparisons are strict >. Prioritize remaining clean wounds, add (1+whealing) × applicable factor and remove at most one per family per tick. Progress persists until an empty update. Dirty infection rolls and death can interrupt this projection. Wound loss uses clamp(1+thkblood,.1,1)/(1+hemostatic).

PlayerModifiers/Modifiers/BloodRegenMdfr.c:3–22 scales the vanilla rate by .1 × (1+bloodreg). BloodRegen:14–30 independently adds medicine value × Medicine.BloodRegenMedsModifier (1). Supply actual vanilla rate and other losses as in [blood research](blood-transfusion.md). No assumption of transfusion compatibility or an automatic net gain.

Coma:11–136 checks health <15 OR blood <3000. In ordinary coma active adrenaline bypasses forced zero shock. Knockout mode also checks delay, protection, timeout (>900 by default), finishers after 3 s and cooldown (3600). UserActionsComponent/Actions/ActionCPR.c:5–57 requires operator brnlife when registered and adds 1 health / 10 blood only below respective low thresholds. Entities/Defibrillator.c:5–35 and Adrenalin:19–56 raise deficient stats to 30/3500 and request GiveShock(100) if enabled during knockout. Thresholds checked in local scripts/3_game/playerconstants.c:26–37. The snapshot helper assumes action eligibility. It cannot predict waking, finisher damage or action completion time.

### Energy drinks and W16

Independent local check agrees with W16 branch research/config-resolution-w16 at 85a7a77. TerjeMedicine/Drinks/config.cpp:18–98 inherits SodaCan_ColorBase. Local DZ/gear/drinks/config.cpp:788–801 (SHA-256 9fdca60517a0f5cb5fcb41aa568d9986762fbd7d2eedd022c77f99acfd36429f) declares 330 ml initial and maximum. No liquidContainerType found through DZ/data/config.cpp All → Static → Inventory_Base → Edible_Base. Local itembasetype.c:80 and itembase.c:825–828 suggest a zero mask and item-class routing. This remains an inference pending runtime observation. No game files are redistributed.

CAContinuousQuantityEdible passes spent quantity through PlayerConsumeData. After successful vanilla consumption, TerjeCore Entities/EdibleBase.c and ItemBase.c dispatch amount to the item or liquid definition. TerjeConsumableEffects.c:182–193 and TerjePlayerStats.c:596–622 extend equal drink timers, replace stronger and ignore weaker incoming rates. Sleeping:65–95 decrements first, so exactly 2 seconds of MadBull as one event yields one 8-point boost and two 1-point losses. Split sipping, timer phase and an already active effect matter. Neither Pharmacology nor Fast Sleep increases the drink boost.

## API and validation

Use [input and result schema](treatment.schema.json) and [executable examples](../tests/treatment.test.mjs). Pass the existing catalogue, conditions, injuries and medicine settings documents to treatmentEngine. No new item database. Example with these documents loaded:

```js
const simulate = treatmentEngine({catalog, conditions, injuries, settings});
const result = simulate({
  id: "influenza", start: 2, seconds: 600,
  patient: {immunity: 0, "med:pharmac": 0, "med:expantib": 1},
  doses: [{at: 0, itemId: "TerjePillsParacetamol", amount: 1}]
});
```

- Seconds are relative to simulation start. Pass successful events before the horizon. Fixed routes require amount 1. consumed sums configured quantities, which can be mixed units. applications counts events. initialEffect seeds the selected channel. Omitted bonuses assume inactive, explicit null yields unknown. Pass modules explicitly for known installations. Disabled targets return disabled. Defaults assume both modules.
- W15 branch research/server-settings-w15 at dd59cf9 uses effectiveSetting. Pass resolved scalar overrides by exact registration ID, including Medicine.PosionEnabled and Radiation.BufferLightDiseaseThrshld. Keep unresolved profiles separate. No profile import or character persistence is performed here.
- exposure is a constant post-transfer input per second, buffer deposition for radiation, reserve drain for sleep or degradation before Iron Mind for mind. injury denotes the strongest persistent pain source tier. rest assumes externally permitted conditions. The model follows one primary target plus overdose and immediate stat requests. Other channels are flagged, not a combined physiological simulation.
- firstHidden records the first hidden badge or reserve band I. fullAt starts the final uninterrupted period at zero or full reserve. natural reruns without doses or initial treatment. incomplete indicates the finite horizon, not proof of impossibility. Use the continuous panel only for its fixed assumptions.
- Run node --test tests/*.test.mjs. The dependency-free route test drives real modules with a small DOM double. For a browser check serve the repository root over HTTP and visit tests/calculator-smoke.html, which reports PASS or the first error. Local browser launch was blocked, so only the Node route test was executed here.

Open work includes live tick phase and rounding, vaccination and changing immunity within a run, fractional blood timer conversion, combined disease damage and exposure, probabilistic infection and shock feedback, dynamic rest eligibility, full knockout state transitions and character/profile UI wiring. Recheck these before claiming a minimum or recommending a schedule.
