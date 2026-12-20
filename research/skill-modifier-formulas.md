# W10 · Skill effects at the current character state

[Upstream e924a028ac68bd433786c4394ee5ec4759998984](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/config.cpp) · [W06 research](skills-progression.md) · [Formula data](../data/skill-formulas.json) · [Calculation vectors](../tests/skill-formula-cases.json)

The 146 operations below cover 121 perks and 10 passive modifiers across ten skills. These are static results for the locked source. A server can change registration, settings, recipes or item configuration. No specific server profile has been verified.

## Reading a calculation

Start with the eligible action in `when`. Each row describes one local result, such as a threshold, timer or argument passed to a game method. Keep the base result when the branch does not run, or omit the event if it was an extra action. Do not chain every operation sharing an ID. For instance, one knife hit uses either `skinWear` or `prepareWear`.

1. Join each ordered `refs` entry to [skills.raw.json](../data/skills.raw.json) by skill ID and perk or modifier ID. Use the actor on that route. For contamination, the first input belongs to the operator and the second to the patient. Resolve the installed modules, skill and perk enable settings, and any extension requirement before evaluating. Radiation adds two Immunity perks. A missing module can remove an entire action.
2. For a passive, supply the current integer skill level from 0 through the number of level thresholds. For a perk supply its **active** integer tier from 0 through stagesCount. Match [activePerkInput](../website/skills.mjs). For a proposed profile check requiredSkillLevels[tier − 1] against the current level. A contradictory observation needs review. Never infer a purchase or simulate progression.
3. Use [GetPerkLevel](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/TerjePlayerSkillsAccessor.c#L372), [GetPerkValue](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/TerjePlayerSkillsAccessor.c#L420) and [GetSkillModifierValue](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/TerjePlayerSkillsAccessor.c#L533) semantics. The accessor already resolves level eligibility. Tier values replace one another. A zero-valued active tier still passes a presence gate. [XML conditions](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeCore/Scripts/4_World/Classes/TerjeConditions/TerjePlayerConditionPerk.c#L12) can compare this tier against a configured requiredLevel.
4. Supply `inputs` from the runtime context. Use the matching named settings in [skill-sources.json](../data/skill-sources.json) and additional `settingDefaults` tuples [default, file, line] only under an explicitly chosen upstream profile. Apply overrides by exact name. A value of zero is a valid override. The local base may itself contain other settings, equipment, damage, disease, temperature or movement terms.
5. Follow the prefix arrays in `expr`. The [test evaluator](../tests/skill-formulas.test.mjs) implements a closed set of arithmetic, comparison, Boolean and rounding operators. Strings are keys or operator names. Never run data as code. A source tuple contains a zero-based file key, one-based line and class.method. Numeric keys join the W06 files array. Keys starting with x join extraFiles. Sources include all W06 routes for the operands, so some are related branches.

| Observed state at index N | rN registered | aN active | tN | vN contribution |
|---|---|---|---|---|
| Active perk | true | true | tier | values[tier − 1], including 0 |
| Inactive registered perk | true | false | 0 | 0 |
| Available passive | true | level > 0 | level | level × value |
| Unavailable, known unregistered | false | false | 0 | 0 before branch-specific fallback |
| Unknown or omitted | unknown | unknown | unknown | withhold result |

`requires` applies to the first reference. An unmet requirement returns skip. Unknown input is distinct from skip and an invalid index. The zero contribution above is internal arithmetic only. Preserve the status in the UI. A missing profile, remote player without replicated data or unknown server configuration is insufficient evidence of an inactive perk.

Units follow the output field. Base, original and delta use the units of the affected term. Rates multiply elapsed seconds (dt) where shown. A roll is a supplied RandomFloat01 draw. Each distinct roll needs a fresh draw. Thresholds can exceed one. Only clip where explicitly indicated. Truncation is toward zero, ceil rounds upward and round denotes the engine's nearest integer on nonnegative worm counts. No general display rounding is applied.

## Results that change a calculator

- **Immunity.** [GetPlayerImmunity](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierBase.c#L7) asks [IsPerkRegistered](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/TerjePlayerSkillsAccessor.c#L575) about resdiseasesmod. The [registry](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/TerjeSkillsRegistry.c) separates perks and modifiers. For the stock definitions set sameNamePerk to false and use internal immunity. [Radiation](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeRadiation/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierRadiation.c#L88) directly adds the passive to its recovery multiplier. A weak antirad can yield a signed negative decrement here. Keep the later stat setter separate.
- **Medicine.** Pharmacology scales the recipient's duration increment. [Timed channels](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeConsumableEffects.c#L35) include painkiller, antibiotics including rabies, antipoison, antibiohazard, antidepressant, hemostatic, blood regeneration, immunity gain, health gain, Z antidote, antisepsis, concussion, hematoma and adrenaline. [Antirad](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeRadiation/Scripts/4_World/Classes/TerjeConsumableEffects.c#L18) also participates. Where strength is checked, require positive configured level, adjusted strength at least current strength and positive duration. Use the item's channel maximum or 1800 seconds when nonpositive. Vaccines replace their timer. Sterility affects separate rolls, including the [dirty syringe](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Entities/TerjeSyringeFull.c#L85) check. Do not apply that check to every injector.
- **Inspection.** A registered inactive stethoscope perk fills no stats. Unregistered passes tier 3 with the accessor present. [Tier 2](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjePlayerInspectableStats.c#L74) adds severity or count detail to selected findings, including [radiation severity](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeRadiation/Scripts/4_World/Classes/TerjePlayerInspectableStats.c#L12). At tier 3 the additional incubation checks use strict greater-than comparisons only where the disease level is not already positive.
- **Crafting.** [The helper](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/TerjeSkillsCraftingHelper.c#L13) checks tier 1 for these recipes unless the bypass setting applies. A registered inactive crafter allowed through gets 10% result health. Unregistered leaves the result alone. Trimming rotten food checks active level separately.
- **Combat and sound.** Delayed coefficients are inputs to dummy ammunition. Do not label them final HP damage. Strength skips Dummy_ ammunition. [Client waves](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeCore/Scripts/4_World/Entities/DayZPlayerImplement.c#L7) multiply the channel and night factors, then reset after the event. Server noise and AI sight are distinct. [Stamina](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/StaminaHandler.c#L105) refreshes on a ten-second check. Strength entries are written on successful lookups. A previously cached value after deactivation cannot be inferred from a current snapshot.
- **Farming and hunting.** Use the planter at stamping and the harvester for quantity and decay. Harvest efficiency is not a final crop count. A cached duplicate survives an equality roll. A knife time override replaces the preceding quick-cut and tool factors, then the animal factor applies.

## Worked boundaries

| Operation | Inputs | Local result |
|---|---|---|
| weight | Strength 25, heavy weight 1, light armor 1, 16,000 g total, 2,000 g armor | 16,000 ÷ 1.6 − 200 = 9,800 g. Final minimum 0 g |
| capacity | Athletics 50, Enduring 6 | max(1, 1 + 1 + 3) = 5 times the check inputs |
| ingest | 10 units, positive energy and water, both tiers 5 | 10 × 2 × 2 = 40 units passed to stomach |
| maturity | 101 timer units, both growth perks at 6 in greenhouse | trunc(101 × 0.2) = 20 |
| contamination | Base 0.4, operator tier 6, patient tier 1 | 0.4 × 0.25 × 0.9 = 0.09 per eligible roll |
| skinWear vs prepareWear | Knife tier 1, body factor 1, setting 100 | 80 vs 90 HP |
| StubEffect | Base 0.3, tier 6, efficiency override 1.2 | 1.2 before outcome resolution, no final clip in getter |

## Validation and limits

Run `node --test tests/skill-formulas.test.mjs` from the repository root. Four tests passed with Node 26.13.0. Coverage includes 565 active perk stages, all passive levels, both registered endpoints for 146 expressions, 65 independent vectors and three conditional range checks. The vector order is [formula ID, observations in refs order, context, expected result, optional settings overrides]. Null means unknown. The separate source review checked 456 source tuples across 70 pinned files. The offline test checks joins and source metadata without fetching GitHub.

Bounds below describe the raw active operand or passive over levels 0–50. The minimum and maximum **output** depend on action inputs. Use the test range helper to enumerate eligible tiers at fixed levels for numeric rows, excluding skipped actions. This gives an envelope without assuming any purchase history or budget. Unregistered branches and server overrides need separate runs. Boolean results are false or true. No universal upper bound exists for an arbitrary configured base rate or item weight.

Unverified in a live game are engine setter caps, half-tie and floating-point edge behavior, synchronization timing, cached values after a reset, and other mods' overrides. Use in-game checks for those before presenting exact end-to-end outcomes.

## Operand and route index

Each link opens a pinned lookup. Use the JSON for all participating methods, inputs, units and conditions.

### IMMUNITY

| ID | Active value range or passive range | Operations |
|---|---|---|
| [resdiseasesmod](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierBase.c#L7) | 0 to 0.5 | `immunityHelper`, `radiation` |
| [coldres](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierInfluenza.c#L67) | 0.05 to 0.5 | `coldresReduction` |
| [poisonres](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierPoison.c#L56) | 0.1 to 1.5 | `poisonres` |
| [biohzres](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierBiohazard.c#L86) | 0.1 to 1.5 | `biohzres` |
| [hematomrec](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierHematomas.c#L46) | 0.2 to 1.5 | `hematomrec` |
| [whealing](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/BleedingSources/BleedingSource.c#L11) | 0.2 to 1.5 | `whealing`, `bleedClock` |
| [intoxicres](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierOverdose.c#L24) | 0.1 to 2 | `intoxicres` |
| [fsleep](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierSleeping.c#L117) | 0.1 to 2 | `fsleep` |
| [irnmind](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierMind.c#L80) | 0.1 to 1 | `irnmindReduction`, `irnmind` |
| [recshock](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/PlayerModifiers/Modifiers/ShockMdfr.c#L9) | 0.1 to 2 | `recshock` |
| [impactres](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/BleedingSources/BleedingSourcesManagerServer.c#L161) | 0.1 to 1 | `impactresReduction` |
| [durleath](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/BleedingSources/BleedingSourcesManagerServer.c#L166) | 0.1 to 1 | `durleathReduction` |
| [zmbvirres](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/BleedingSources/BleedingSourcesManagerServer.c#L226) | 0.1 to 1 | `zmbvirresReduction` |
| [sepsisres](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/BleedingSources/BleedingSourcesManagerServer.c#L171) | 0.1 to 1 | `sepsisresReduction`, `contamination` |
| [ftwarm](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierInfluenza.c#L123) | 0.25 to 3 | `ftwarm` |
| [svdinner](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierPoison.c#L61) | -0.8 to -0.1 | `foodPoison` |
| [qhealing](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Entities/PlayerBase.c#L117) | 0.1 to 1 | `health` |
| [bloodreg](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/PlayerModifiers/Modifiers/BloodRegenMdfr.c#L16) | 0.1 to 1 | `blood` |
| [thkblood](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierWounds.c#L37) | -0.5 to -0.1 | `bloodLoss` |
| [rabres](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierRabies.c#L63) | 0.05 to 0.5 | `rabresReduction` |
| [lowpain](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierPain.c#L85) | 0 to 0 | `pain` |
| [radres](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeRadiation/Scripts/4_World/Entities/PlayerBase.c#L147) | 0.05 to 0.5 | `shield` |
| [radregen](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeRadiation/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierRadiation.c#L93) | 0.1 to 1 | `radiation` |

### MEDICINE

| ID | Active value range or passive range | Operations |
|---|---|---|
| [surgsw](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Entities/ItemBase.c#L120) | 0.1 to 1 | `StubEffect` |
| [surgbw](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Entities/ItemBase.c#L67) | 0.1 to 1 | `BulletEffect` |
| [surgint](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Entities/ItemBase.c#L14) | 0.1 to 1 | `VisceraEffect` |
| [cleanstr](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionBandageBase.c#L129) | -0.75 to -0.05 | `contamination` |
| [pharmac](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeCore/Scripts/4_World/Classes/Medicine/TerjeConsumableEffects.c#L73) | 0.05 to 1 | `duration`, `vaccine` |
| [mastdress](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionBandageBase.c#L11) | -0.75 to -0.1 | `bandaging` |
| [surgeon](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Entities/ItemBase.c#L41) | -0.75 to -0.05 | `StubTime`, `BulletTime`, `VisceraTime` |
| [brnlife](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionCPR.c#L10) | 0 to 0 | `cpr` |
| [pillrecog](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Entities/ItemBase.c#L235) | 0 to 0 | `pillrecog` |
| [amplrecog](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Entities/ItemBase.c#L242) | 0 to 0 | `amplrecog` |
| [injrecog](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Entities/ItemBase.c#L249) | 0 to 0 | `injrecog` |
| [stethscp](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionStethoscopeInspect.c#L164) | 0 to 0 | `inspect`, `zVirusEarly`, `sepsisEarly`, `rabiesEarly`, `influenzaEarly` |
| [expantib](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeConsumableEffects.c#L43) | 0 to 0 | `expantib` |
| [anestlog](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeConsumableEffects.c#L25) | 0 to 0 | `anestlog` |

### ATHLETICS

| ID | Active value range or passive range | Operations |
|---|---|---|
| [maxstaminamod](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/StaminaHandler.c#L112) | 0 to 1 | `capacity` |
| [quickf](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/StaminaHandler.c#L191) | -0.8 to -0.05 | `sprint` |
| [marathon](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/StaminaHandler.c#L198) | 0.05 to 1 | `marathon` |
| [pbreath](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/StaminaHandler.c#L205) | 0.1 to 1 | `pbreath` |
| [swimmer](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/StaminaHandler.c#L241) | 0.05 to 0.5 | `swimmer` |
| [ladder](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/StaminaHandler.c#L220) | 0.1 to 0.75 | `ladder` |
| [npant](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/StaminaHandler.c#L266) | -1 to -0.1 | `cooldown` |
| [enduring](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/StaminaHandler.c#L117) | 0.1 to 1 | `capacity` |
| [stuntman](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/DayZPlayerImplementFallDamage.c#L9) | -0.75 to -0.05 | `fall` |
| [strbones](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/PlayerBase.c#L347) | -0.75 to -0.05 | `saveLimbs` |

### FARMING

| ID | Active value range or passive range | Operations |
|---|---|---|
| [cropyieldmod](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/GardenBase.c#L20) | 0 to 1 | `yield` |
| [richhrv](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/PlantBase.c#L100) | 0.1 to 0.7 | `crop` |
| [freshhrv](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/PlantBase.c#L124) | 0.25 to 3 | `decay` |
| [fastgrow](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/GardenBase.c#L32) | -0.7 to -0.1 | `maturity` |
| [quickdig](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionDigGardenPlot.c#L14) | -0.85 to -0.1 | `dig`, `till` |
| [toughcrp](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/GardenBase.c#L38) | 0.2 to 1.5 | `wither` |
| [wtrbal](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/UserActionsComponent/Actions/CAContinuousWaterSlot.c#L32) | -0.7 to -0.1 | `water` |
| [weathprf](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/GardenBase.c#L44) | 0.15 to 1 | `advance` |
| [hothouse](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/GardenBase.c#L50) | 0.1 to 0.6 | `yield`, `maturity` |
| [seedgain](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/Recipes/CutOutSeeds.c#L24) | 0.15 to 1.2 | `seeds` |
| [richsoil](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionFertilizeSlot.c#L39) | 0.15 to 1 | `fertilizer` |
| [remrotv](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/Recipes/TerjeCutRottenMeat.c#L65) | 0 to 0 | `remrotv` |
| [coldgrnd](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/PlayerBase.c#L32) | 0 to 0 | `coldArea` |

### FISHING

| ID | Active value range or passive range | Operations |
|---|---|---|
| [catchmod](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionFishingNew.c#L10) | 0 to 1 | `catch` |
| [masterf](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/Recipes/PrepareFish.c#L66) | 0.1 to 1 | `fillet` |
| [quickclean](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/Recipes/PrepareFish.c#L95) | -0.95 to -0.1 | `fishTime` |
| [strgarms](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/Recipes/PrepareFish.c#L24) | -1 to -0.1 | `fishKnife`, `fishHook`, `fishRod` |
| [mastrap](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/TrapSpawnBase.c#L17) | 0.1 to 1 | `mastrap` |
| [skfishman](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionFishingNew.c#L124) | 0.1 to 2.5 | `signal`, `signalStart` |
| [fishmluck](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionFishingNew.c#L53) | 0.1 to 1 | `extraFish`, `quality` |
| [reliabgear](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionFishingNew.c#L186) | -1 to -0.1 | `loss` |
| [wormhunt](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionDigWorms.c#L12) | 0.25 to 3 | `worms` |
| [craftsman](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/Recipes/CraftFishingSkill.c#L11) | 0.35 to 1 | `craftsmanAccess`, `craftsmanHealth` |
| [remrotf](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/Recipes/TerjeCutRottenMeat.c#L60) | 0 to 0 | `fish_remrotf` |

### HUNTING

| ID | Active value range or passive range | Operations |
|---|---|---|
| [meatcountmod](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/Recipes/PrepareAnimal.c#L130) | 0 to 1 | `deleteDuplicate`, `bones` |
| [meathunt](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/Recipes/PrepareAnimal.c#L154) | 0.1 to 1 | `meat` |
| [quickcut](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/Recipes/PrepareAnimal.c#L226) | -0.8 to -0.1 | `smallTime`, `skinTime` |
| [mknife](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/Recipes/PrepareAnimal.c#L78) | -0.9 to -0.1 | `prepareWear`, `skinWear` |
| [trapexp](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/TrapSpawnBase.c#L12) | 0.1 to 1 | `hunt_trapexp` |
| [plmaster](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/Recipes/PrepareAnimal.c#L163) | 0.1 to 1 | `pelt` |
| [exphunter](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/AnimalBase.c#L177) | 0.1 to 1.5 | `hunt_exphunter` |
| [knwanatomy](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/AnimalBase.c#L185) | 0.1 to 1.5 | `hunt_knwanatomy` |
| [remvrot](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/Recipes/TerjeCutRottenMeat.c#L55) | 0 to 0 | `hunt_remvrot` |
| [pathfindr](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/AnimalBase.c#L85) | 0 to 0 | `tracks` |

### METABOLISM

| ID | Active value range or passive range | Operations |
|---|---|---|
| [energconsmod](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/PlayerModifiers/HungerMdfr.c#L9) | -0.5 to 0 | `enrgsave`, `watrsave`, `enrgcontr`, `hydrcontr`, `enrgconta`, `watrconta` |
| [incalorie](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/PlayerStomach.c#L65) | 0.1 to 1 | `ingest` |
| [incrhydr](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/PlayerStomach.c#L73) | 0.1 to 1 | `ingest` |
| [enrgsave](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/PlayerModifiers/HungerMdfr.c#L17) | -0.75 to -0.05 | `enrgsave` |
| [watrsave](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/PlayerModifiers/ThirstMdfr.c#L17) | -0.75 to -0.05 | `watrsave` |
| [enrgcontr](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/PlayerModifiers/HungerMdfr.c#L25) | -0.5 to -0.05 | `enrgcontr` |
| [hydrcontr](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/PlayerModifiers/ThirstMdfr.c#L25) | -0.5 to -0.05 | `hydrcontr` |
| [enrgconta](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/PlayerModifiers/HungerMdfr.c#L33) | -0.75 to -0.05 | `enrgconta` |
| [watrconta](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/PlayerModifiers/ThirstMdfr.c#L33) | -0.75 to -0.05 | `watrconta` |
| [reswater](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/PlayerModifiers/ThirstMdfr.c#L49) | -0.75 to -0.05 | `reswater` |
| [reshunger](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/PlayerModifiers/HungerMdfr.c#L49) | -0.75 to -0.05 | `reshunger` |
| [wmlover](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/PlayerStomach.c#L80) | 0 to 0 | `salmonella` |

### STEALTH

| ID | Active value range or passive range | Operations |
|---|---|---|
| [qtstep](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/DayZPlayerImplement.c#L25) | -0.75 to -0.05 | `qtstep` |
| [coldbldd](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/DayZPlayerImplement.c#L51) | -1 to -0.1 | `coldbldd` |
| [qshooter](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/DayZPlayerImplement.c#L65) | -0.75 to -0.05 | `qshooter` |
| [fitequip](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/DayZPlayerImplement.c#L58) | -0.8 to -0.1 | `fitequip` |
| [invisman](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/AITargetCallbacksPlayer.c#L21) | -0.75 to -0.05 | `Zombies`, `noise` |
| [catvis](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/5_Mission/MissionGameplay.c#L23) | 0.25 to 1.5 | `catEyes` |
| [wolfinst](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/AITargetCallbacksPlayer.c#L39) | -0.9 to -0.1 | `Wolves` |
| [bearfrnd](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/AITargetCallbacksPlayer.c#L51) | -0.9 to -0.1 | `Bears` |
| [silentkilr](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/DayZPlayerImplementMeleeCombat.c#L6) | 0 to 0 | `finisher` |
| [ninja](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/DayZPlayerImplement.c#L30) | -0.5 to -0.5 | `qtstep`, `coldbldd`, `qshooter`, `fitequip` |
| [shadowtrc](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/DayZPlayerImplement.c#L14) | 0 to 0 | `mute` |

### STRENGTH

| ID | Active value range or passive range | Operations |
|---|---|---|
| [maxweightmod](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/PlayerBase.c#L244) | 0 to 1 | `weight` |
| [hvweight](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/PlayerBase.c#L250) | 0.1 to 1 | `weight` |
| [jumper](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/StaminaHandler.c#L136) | -0.8 to -0.1 | `jumper` |
| [mrdefence](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/StaminaHandler.c#L144) | -0.8 to -0.1 | `mrdefence` |
| [mrevasion](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/DayZPlayerMeleeFightLogic.c#L15) | 0.1 to 1 | `block` |
| [lattkspeed](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/StaminaHandler.c#L150) | -0.8 to -0.1 | `lattkspeed` |
| [lattkforce](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/TerjeDamageHandler.c#L76) | 0.1 to 1 | `lattkforce` |
| [hattkspeed](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/StaminaHandler.c#L156) | -0.8 to -0.1 | `hattkspeed` |
| [hattkforce](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/TerjeDamageHandler.c#L53) | 0.1 to 1 | `hattkforce` |
| [ltarmor](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/PlayerBase.c#L261) | -1 to -0.1 | `weight` |
| [strhands](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierPerkStrongHands.c#L17) | 0 to 0 | `drop` |
| [mrstroke](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/TerjeDamageHandler.c#L101) | 0 to 0 | `strike` |

### SURVIVAL

| ID | Active value range or passive range | Operations |
|---|---|---|
| [survtempmod](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/Environment/Environment.c#L10) | -0.5 to 0 | `temperature` |
| [survzmbmod](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/PlayerBase.c#L379) | -0.5 to 0 | `survzmbmodRefund` |
| [survfiremod](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionLightItemOnFire.c#L13) | -1 to 0 | `fireTime` |
| [startfire](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionLightItemOnFire.c#L53) | 0.1 to 1 | `ignition` |
| [coldres](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/Environment/Environment.c#L20) | 0.05 to 0.5 | `temperature` |
| [rghfeet](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/BleedingSourcesManagerBase.c#L10) | -1 to -0.1 | `rghfeet` |
| [rghhands](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/BleedingSourcesManagerBase.c#L17) | -1 to -0.1 | `rghhands` |
| [anctech](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/Recipes/CraftSurvivalSkill.c#L11) | 0.35 to 1 | `surv_anctechAccess`, `surv_anctechHealth` |
| [maintngfire](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionLightItemOnFire.c#L74) | 0.25 to 3 | `fuel`, `burn` |
| [durequip](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/ItemBase.c#L14) | -0.85 to -0.1 | `durequipRefund`, `contents` |
| [bushcraft](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/Recipes/CraftSurvivalSkill.c#L35) | 0.35 to 1 | `surv_bushcraftAccess`, `surv_bushcraftHealth` |
| [expert](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/EdibleBase.c#L10) | 0 to 0 | `foodInfo` |
| [stashes](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionTerjeMaskStash.c#L40) | 0 to 0 | `mask` |
| [survinst](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/PlayerBase.c#L227) | 0 to 0 | `targetable` |
| [mushprem](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Entities/MushroomBase.c#L33) | 0 to 0 | `mushroom` |
