# Medical research — condition-specific treatment

Revision: e924a028ac68bd433786c4394ee5ec4759998984. All guidance refers to the game. Values are upstream defaults, not verified server settings.

## Names and lookup

73 of 83 records resolve directly to the English column in the upstream medicine localization file. Ten vanilla-related names are provisional search aliases, not confirmed display strings. Different forms with the same display name retain distinct class IDs. All 83 records have source paths and raw fields; availability and other module overrides are unverified.

## Treatment categories

### Cold / influenza / pneumonia

Warmth can contribute to recovery below a configurable threshold; antibiotic level must match or exceed disease level.

Feet Warm increases both threshold and recovery rate. Cold Resistance (Immunity) reduces infection growth. Other modifiers can change net recovery.

Default parameters: recovery_per_sec = 0.005; natural_heal_threshold = 1.25. Matched 14 preliminary item classes using medAntibioticLevel.

Sources: [TerjePlayerModifierInfluenza.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierInfluenza.c), [TerjeSettingsCollection.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Plugins/TerjeSettingsCollection.c).

### Food poisoning

Food poison, salmonella, cholera and heavy metal agents feed a shared poison value. Natural recovery occurs even without treatment. Matching or higher antipoison level adds recovery.

Poison Resistance multiplies recovery, Safe Dinner reduces food poison agent conversion only. At internal level zero the runtime comparison also accepts antipoison level zero; do not extrapolate the visible-stage formula below level 1.

Default parameters: natural_recovery_per_sec = 0.003; antidote_multiplier = 1. Matched 9 preliminary item classes using medAntipoisonLevel.

Sources: [TerjePlayerModifierPoison.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierPoison.c), [TerjeSettingsCollection.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Plugins/TerjeSettingsCollection.c).

### Chemical contamination / biohazard

Any positive anti-biohazard level increases clearance, even below disease level. Matching or exceeding disease level also doubles the scheduled symptom interval.

Biohazard Resistance multiplies clearance. Ongoing exposure adds contamination; symptom timers and first symptom exception apply.

Default parameters: natural_recovery_per_sec = 0.001; antidote_multiplier = 3. Matched 3 preliminary item classes using medAntibiohazardLevel.

Sources: [TerjePlayerModifierBiohazard.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierBiohazard.c), [TerjeSettingsCollection.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Plugins/TerjeSettingsCollection.c).

### Sepsis

Sepsis grows while positive and is reduced by an active antisepsis timer, independent of ordinary antibiotic level.

Growth is multiplied by immunity factor clamped 0.2–1. Dirty bandages, sutures and syringes can add infection; source control matters. See wounds and syringe scripts.

Default parameters: growth_per_sec = 0.001; treatment_recovery_per_sec = 0.01. Matched 4 preliminary item classes using medAntisepsisTimeSec.

Sources: [TerjePlayerModifierSepsis.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierSepsis.c), [TerjeSettingsCollection.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Plugins/TerjeSettingsCollection.c), [TerjePlayerModifierWounds.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierWounds.c), [TerjeSyringeFull.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Entities/TerjeSyringeFull.c).

### Rabies

Rabies-specific treatment must match or exceed disease level. Ordinary antibiotic level is not the rabies treatment channel.

Rabies vaccine halves growth while active and clears values below 1; Rabies Resistance reduces growth. Exact infection entry points still need audit.

Default parameters: growth_per_sec = 0.0001; recovery_per_sec = 0.001. Matched 3 preliminary item classes using medRabiesAntibioticLevel.

Sources: [TerjePlayerModifierRabies.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierRabies.c), [TerjeSettingsCollection.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Plugins/TerjeSettingsCollection.c).

## Consumption

- [TerjeInjectorBase.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Entities/TerjeInjectorBase.c): applies amount 1.
- [TerjeSyringeFull.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Entities/TerjeSyringeFull.c): applies selected solution at amount 1, and nondisinfected syringes can add sepsis before the medicine effect. Operator sterility and target resistance modify chance.
- [ActionUseSalve.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionUseSalve.c): applies amount 1, then removes one quantity where present.
- Oral consumption pipeline and other item forms still need investigation.

## Example: simultaneous sepsis and influenza

A medicine with both antibiotic and antisepsis properties can affect both channels. The Amoxiclav injector declares level 3 antibiotic for 1800 s and antisepsis for 300 s, with overdose increment 0.6. Those timers are distinct. A medicine with only antibiotic strength cannot be assumed to treat sepsis.

## Caveats

Condition links are based on declared properties and traced runtime categories, not guaranteed cures. No complete decision engine, server override validation or game testing yet. Do not assume matching an item ID means it is available on a server. No real-world medicine guidance.
