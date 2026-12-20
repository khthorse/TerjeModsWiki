# Infection, sterility and disinfection mechanics

**Upstream revision:** `TerjeBruoygard/TerjeMods@e924a028ac68bd433786c4394ee5ec4759998984`  
**Scope:** TerjeMedicine source-level gameplay research. These are upstream defaults, not verified IntenZ/server settings and not real-world medical advice.

## Executive findings

1. TerjeMedicine has separate infection checks for the operator's hands/gloves and the medical item being used. Bandaging and surgery can therefore make two separate sepsis rolls in one action.
2. Surgery is substantially stricter than bandaging about bare-hand hygiene. Clean, unbloodied bare hands have no hand-contamination roll when bandaging, but do have an 80% base hand roll for surgery unless the hands are disinfected.
3. The operator's **Cleanliness/Sterility** perk reduces contamination chances. The patient's **Resist Sepsis** perk reduces the same exposure chances from the patient's side. These are different from the general Immunity skill modifier that slows sepsis progression after infection.
4. Cleanliness of tools is checked independently of hand/glove state. Explicit dirty-item base chances include sewing kit 80%, Terje surgical tools 80%, surgical kit 40%, and IFAK/AFAK 20%; clean items return zero for these overrides.
5. Dirty bandages and sutures create a continuing time-based infection hazard after they have become dirty and a further grace period has elapsed.
6. Refillable syringes have a dedicated 20% default contamination chance when used dirty. A clean empty syringe passes its cleanness state into the filled syringe, so it must be disinfected **before** filling. A loaded syringe cannot be disinfected.
7. Terje's custom disposable injector base applies its configured effect directly and contains no equivalent dirty-syringe check. This matches the official guide's distinction between disposable injectors and refillable syringes.
8. Medical boiling is enabled by default in the upstream settings. The implementation sets a disinfectable item to clean when processed in a bottle containing a liquid at or above that liquid's boiling threshold.

## 1. Roles and multipliers

The infection code distinguishes three actors/factors:

- **Operator:** the player performing bandaging, surgery or administering a syringe. Bandaging and surgery check hand or glove state. The refillable syringe roll reads the operator’s Cleanliness/Sterility perk when available, with no hand or glove term in `TerjeSyringeFull.OnApply` (lines 57–93).
- **Patient/target:** the player receiving the procedure or injection. Their Resist Sepsis perk reduces exposure chance.
- **Equipment:** the item used for bandaging/surgery or the refillable syringe. Its own cleanliness/infection chance is checked separately.

### Operator Cleanliness/Sterility perk

The Medicine perk `cleanstr` has six values: `-0.05, -0.10, -0.15, -0.25, -0.50, -0.75`. Runtime code adds the value to 1 and clamps the result to 0–1. The resulting operator risk multiplier is:

| Perk stage | Configured value | Risk multiplier | Reduction |
|---:|---:|---:|---:|
| 0 | — | 1.00 | 0% |
| 1 | -0.05 | 0.95 | 5% |
| 2 | -0.10 | 0.90 | 10% |
| 3 | -0.15 | 0.85 | 15% |
| 4 | -0.25 | 0.75 | 25% |
| 5 | -0.50 | 0.50 | 50% |
| 6 | -0.75 | 0.25 | 75% |

This is a multiplier on contamination checks; it does not clean an item or make hands/gloves disinfected.

### Patient Resist Sepsis perk

The Immunity perk `sepsisres` has values `0.1, 0.25, 0.5, 0.75, 1.0`. Runtime code uses `1 - clamp(value, 0, 1)` as the patient-side multiplier.

| Perk stage | Configured value | Exposure multiplier | Reduction |
|---:|---:|---:|---:|
| 0 | — | 1.00 | 0% |
| 1 | 0.10 | 0.90 | 10% |
| 2 | 0.25 | 0.75 | 25% |
| 3 | 0.50 | 0.50 | 50% |
| 4 | 0.75 | 0.25 | 75% |
| 5 | 1.00 | 0.00 | 100% |

At the maximum configured stage, the checks that use this multiplier are reduced to zero. This is exposure resistance, not treatment of existing sepsis.

### General Immunity is a third, separate factor

The Immunity skill also registers `resdiseasesmod` with value `0.01`. Sepsis progression calls `GetPlayerImmunity`, then applies `clamp(1 - immunity, 0.2, 1.0)` to the natural sepsis increase. The growth rate therefore has a floor of 20% of its unmodified value. This modifier is not the same thing as the `sepsisres` perk used in exposure checks.

## 2. Hands and gloves

### Bare hands

- Disinfecting bare hands clears bloody hands and starts the configurable hand-disinfection timer (default **180 seconds**).
- The timer counts down. If the player has bloody hands, the disinfected-hands timer is cleared.
- The self-disinfection action is unavailable while the player has gloves equipped. The target-disinfection action is likewise blocked when the target has gloves.
- Washing hands with a liquid of type `LIQUID_DISINFECTANT` also grants the hand-disinfection timer after a successful wash action.

### Gloves

The vanilla `SurgicalGloves_ColorBase` class is amended by TerjeMedicine with:
- `varCleannessInit=1` (starts clean/disinfected),
- `canBeDisinfected=1`,
- `medGloves=1`.

The infection checks themselves look for an item in the player's `Gloves` slot; they do not test the `medGloves` property. Any equipped glove item therefore enters the glove branch, and its `IsDisinfected()` state determines whether the glove-hand contamination chance is zero or non-zero.

The server modifier starts a glove-disinfection timer when it detects a different equipped glove item that is currently disinfected. The default timer is **300 seconds**. When it expires, the modifier sets the glove's cleanness to zero. A ruined disinfected glove is also made dirty immediately.

**Potential edge case to verify in-game:** the timer is reset when the equipped glove object changes. If a still-clean glove is removed long enough for the modifier to process the empty slot, then re-equipped, the code appears to start a fresh 300-second timer. This is a source-level observation, not yet a confirmed gameplay exploit.

### Hand contamination during bandaging

Default hand/glove component of the bandaging check:

| Operator state | Base hand contamination chance |
|---|---:|
| No gloves; bare hands clean and not bloody | 0% |
| No gloves; bloody hands | 25% |
| Disinfected gloves | 0% |
| Non-disinfected gloves | 15% |

Important: the bandaging branch only assigns a bare-hand chance when `HasBloodyHands()` is true. It does **not** require the bare hands to have an active disinfection timer if they are clean and unbloodied.

### Hand contamination during surgery

Default hand/glove component of the surgery check:

| Operator state | Base hand contamination chance |
|---|---:|
| No gloves; disinfected bare hands | 0% |
| No gloves; clean but not disinfected bare hands | 80% |
| No gloves; bloody hands | 100% |
| Disinfected gloves | 0% |
| Non-disinfected gloves | 80% |

This is a meaningful difference from bandaging. The official guide's general advice to disinfect hands before procedures is especially important for surgery, and the source code makes the difference explicit.

### Detailed sanitary display

When enabled (default), the hand-status modifier maps states to levels:
1. disinfected hands or disinfected gloves;
2. bare hands not disinfected;
3. non-disinfected gloves;
4. bloody bare hands.

This is a display state; the action-specific infection branches above are the authoritative risk behavior.

## 3. Dirty equipment and procedure risk

Bandaging and surgery each perform two separate random checks:

- an operator-hand/glove check; and
- an equipment check using `item.GetInfectionChance()`.

The equipment check is not replaced by the hand check. A clean operator can still get an infection roll from dirty equipment, and clean equipment does not remove a dirty-hand/glove roll.

### Explicit equipment base chances in the pinned source

| Equipment | Dirty base chance | Clean base chance | Disinfectable in Terje code? | Initial state in mod config |
|---|---:|---:|---|---|
| Sewing kit | 80% | 0% | Depends on vanilla base-game `CanBeDisinfected`; not overridden here | Not set by this mod override |
| Terje surgical tool/bowl | 80% | 0% | Yes | Dirty (`varCleannessInit=0`) |
| Terje surgical kit | 40% | 0% | Yes | Clean (`varCleannessInit=1`) |
| IFAK / AFAK | 20% | 0% | Yes | Clean (`varCleannessInit=1`) |

For these overrides, the clean branch tests `m_Cleanness == 1`; otherwise it returns the dirty base chance. The generic `IsDisinfected()` helper uses a range test, so the calculator should use each item's actual `GetInfectionChance()` behavior rather than infer the equipment chance from a generic label alone.

### Bandaging formula

Let:
- `H` = hand/glove base chance from the table above;
- `E` = `item.GetInfectionChance()`;
- `S` = operator Cleanliness/Sterility multiplier;
- `R` = patient Resist Sepsis multiplier;
- `M_b` = `Medicine.BandagingSepsisModifier` (default 1.0).

The code makes separate random draws. Assuming independence, the probabilities are:

```text
p_hand = H × S × R
p_equipment = E × M_b × S × R
p_any = 1 - (1 - p_hand) × (1 - p_equipment)
```

Each successful roll adds **0.1 sepsis value**. If both rolls succeed, both increments can occur in the same bandaging action.

### Surgery formula

Let `H_s` be the surgery hand/glove base chance, and `M_s` be `Medicine.SurgerySepsisModifier` (default 1.0):

```text
p_hand = H_s × S × R
p_equipment = E × M_s × S × R
p_any = 1 - (1 - p_hand) × (1 - p_equipment)
```

Each successful surgery roll adds **0.25 sepsis value**. The code calls the surgery infection check from each of the three surgery paths (stub, bullet and viscera), after the outcome handling; infection risk is separate from whether the operation succeeds.

### Repeated attempts

For a single independent per-attempt chance `p`, the chance of at least one trigger over `n` attempts is:

```text
P(at least one) = 1 - (1 - p)^n
```

For bandaging/surgery, calculate `p_any` from the two rolls first. Keep the chance of at least one infection separate from the number of sepsis-value increments: the two rolls can both succeed during one action.

## 4. Dirty bandages and sutures over time

The wound modifier tracks clean and dirty counts. Clean items transition to dirty after a configurable period. Once any dirty item of a category exists, a shared category timer advances; infection checks begin after the corresponding grace period. The code uses one progress timer per category and moves one clean item to dirty when that timer crosses its threshold, rather than converting every clean item simultaneously.

| Wound state | Clean → dirty | Grace after dirty state appears | Chance rate after grace | Sepsis added on a successful check |
|---|---:|---:|---:|---:|
| Bandaged wound | 300 s | 180 s | 0.005 per second per dirty bandage | +0.10 |
| Unbandaged suture | 300 s | 60 s | 0.010 per second per dirty suture | +0.05 |
| Bandaged suture | 600 s | 300 s | 0.005 per second per dirty bandaged suture | +0.05 |

The actual per-update probability is `baseRate × patientResistSepsisMultiplier × dirtyCount × deltaTime`. It is one random check per modifier update, with the dirty count multiplying the chance. It is not a separate independent roll for each wound.

For a constant update interval, the cumulative chance while the timer is eligible is the product complement:

```text
P(at least one over time) = 1 - product(1 - baseRate × R × dirtyCount × deltaTime)
```

For small update probabilities this can be approximated by `1 - exp(-baseRate × R × dirtyCount × elapsedSeconds)`, but the exact calculator should reproduce the tick-based formula.

### Additional effects of dirty wounds

Default settings also apply ongoing penalties while dirty:
- Dirty bandages: health loss 0.04 per second and blood loss 0.3 per second per dirty bandage.
- Dirty sutures: health loss 0.01 per second per dirty suture.
- Dirty bandaged sutures: health loss 0.005 per second per dirty bandaged suture.

The disinfect actions change one dirty counter back to clean:
- `ActionDisinfectSuture`: one dirty suture → one clean suture.
- `ActionDisinfectBandagedWound`: one dirty bandage → clean bandage; if there are no dirty bandages, one dirty bandaged suture → clean bandaged suture.

These actions clean the wound state; they do not directly remove existing sepsis value.

## 5. Refillable syringe and ampoule workflow

### New syringe package

- `TerjeSyringeNew` is a sealed box with `varCleannessInit=1`.
- The box contains one `TerjeSyringeEmpty`.
- The unbox lambda copies clean state to the new item when the box is disinfected.
- `TerjeSyringeEmpty` can be disinfected.

This is the intended sterile starting path for a new refillable syringe.

### Fill

- The fill recipe combines `TerjeSyringeEmpty` with a `TerjeAmpouleBase`.
- The ampoule must have at least one quantity unit.
- The fill lambda copies the empty syringe's health **and cleanness** to the full syringe.
- It then consumes one ampoule quantity unit (or deletes the ampoule if it has no quantity system).
- The standard `TerjeAmpouleBase` starts with five quantity units (0–5), so the default config supports five fill actions per full ampoule, subject to server changes.

**Practical consequence:** disinfect the empty syringe before filling. `TerjeSyringeFull.CanBeDisinfected()` returns false, so the loaded syringe cannot be cleaned after filling.

### Use

On the server, `TerjeSyringeFull.OnApply()`:
1. Calculates the operator Cleanliness/Sterility multiplier.
2. Calculates the patient's Resist Sepsis multiplier.
3. If the syringe is not disinfected, rolls the configurable dirty-syringe chance (default **0.20**).
4. On success, adds **0.1 sepsis value** to the patient.
5. Applies the selected ampoule's consumable effects at amount 1.0.
6. Applies 5 damage to the syringe.

The self- and target-injection actions then explicitly set the used full syringe's cleanness to zero and replace it with an empty syringe. The replacement lambda copies health but not the old clean state. The empty result should therefore be treated as needing disinfection before the next fill; verify the exact resulting cleanness in-game during the next test session.

The dirty-syringe formula is:

```text
p_syringe = 0.20 × operatorSterilityMultiplier × patientResistSepsisMultiplier
```

There is no explicit glove-slot or hand-disinfection check in this syringe-specific formula.

### Improvised syringe

The mod also has a recipe to craft an improvised empty syringe from a medical injector and a suitable tool. It creates `TerjeImprovisedSyringeEmpty`, which inherits the empty-syringe disinfectability. The recipe does not explicitly copy cleanness from the injector, so disinfect the improvised empty syringe before filling it.

### Direct injectors

The Terje custom `TerjeInjectorBase` uses the standard self/target injection actions and its `OnApply` only applies the configured consumable effects at amount 1. It does not contain the dirty-syringe sepsis roll. The official guide describes injectors as disposable and as not requiring a syringe. This finding is specific to the Terje base class; compatibility/vanilla injector variants should be audited separately before generalizing to every injector-like item.

## 6. Disinfection routes

### Hands

- `ActionDisinfectSelf` clears bloody hands and starts the 180-second hand-disinfection timer.
- It is unavailable while gloves are equipped.
- A successful hand-wash action using a liquid of type `LIQUID_DISINFECTANT` also grants the timer.
- The hand timer is not a substitute for disinfecting gloves: while a glove is equipped, the sterile-state indicator and procedure checks use the glove's own cleanness.

### Items and gloves

- TerjeMedicine's `ItemBase.CanBeDisinfected()` returns true if the base game allows it or the item's config has `canBeDisinfected=1`.
- Surgical gloves, Terje surgical tools, Terje surgical kits, IFAK/AFAK, and empty syringes have explicit mod support for disinfection.
- The mod extends the existing DayZ `DisinfectItem` recipe by adding `TerjeAmpouleAlcohol` as an additional ingredient. The base recipe's complete ingredient/quantity behavior is inherited from DayZ and still needs a separate check.
- The official guide lists alcoholic tincture (`DisinfectantAlcohol`) and disinfectant spray (`DisinfectantSpray`) for disinfection.
- The `Medicine.EnableMedicalBoiling` setting defaults to true. On the server, the cooking hook sets a disinfectable item to cleanness 1 when processed in a `Bottle_Base` containing a non-empty liquid at or above that liquid's boil threshold. The code does not explicitly restrict this check to water, despite the setting description referring to boiling in water; verify which container/liquid combinations are actually available in game.

### Special wound disinfection

Dirty sutures and dirty bandaged wounds have separate actions that move one dirty count to clean. These are not the same as disinfecting the operator's hands or a loose tool.

## 7. Other sepsis entry routes

The source has additional exposure checks that do not depend on the operator's gloves or Cleanliness/Sterility perk. These checks use the **patient's Resist Sepsis multiplier**.

| Event | Default base chance | When the roll is made | Sepsis added on success |
|---|---:|---|---:|
| Bear trap | 20% | Damage/wound processing succeeds and the player is not in knockout | +0.10 |
| Barbed wire | 1% | The hit results in damage and the wire wound handler runs | +0.10 |
| Sharp/penetrating melee | 5% | Actual damage is taken and the melee wound path marks the event for a sepsis check | +0.10 |
| Firearm | 5% | The shot penetrates the calculated protection and damage is actually taken | +0.10 |

Details:
- **Bear trap:** the 20% check is conditional on the bear-trap wound path actually applying damage.
- **Barbed wire:** the branch starts with a 20% damage gate, then applies the 1% sepsis check if damage is taken. Under the default handler this is approximately 0.2% per contact before the patient's Resist Sepsis multiplier. Do not confuse the 20% damage gate with a 20% sepsis chance.
- **Melee:** the 5% roll is in the sharp/penetrating wound branch. The blunt/low-bleed-threshold branch creates hematoma/contusion effects and does not run this sepsis check. The sharp branch must also reach the wound-processing condition; a stub wound or bleeding source is recorded before the sepsis roll.
- **Firearm:** the 5% roll is only reached when the ballistic protection calculation says the hit penetrates and damage is taken. A blocked hit follows the hematoma path instead.
- These injury-source rolls use \`1 - ResistSepsis\` as the patient multiplier. They do not use the operator Cleanliness/Sterility perk because there is no medical operator performing a procedure.

### Configurable custom damage sources

The bleeding-source handler also reads \`sepsisInfectionChance\` and \`sepsisInfectionValue\` from the relevant damage-source config. If the configured chance is above zero, it rolls \`chance × patientResistSepsisMultiplier\` and adds the configured value on success. The default template values are zero; the official modding guide shows how a server/mod author can set them. This is a possible source of additional infection routes on modded servers, so a server-specific audit must inspect these properties rather than assume the four built-in routes are exhaustive.

For repeated independent damage events with the same chance \`p\`, the cumulative probability remains \`1 - (1 - p)^n\`. If an event has a separate damage gate (as with barbed wire), model the gate and the conditional sepsis roll separately.

## 8. Sepsis after exposure

Once sepsis value is above zero:
- The default natural increase is 0.001 per second, multiplied by the general Immunity progression factor.
- While the antisepsis timer is active, the default decrease is 0.01 per second.
- The antisepsis timer itself counts down in seconds.
- Symptoms are checked above sepsis values 1 and 2; health damage begins above 3.

This means the exposure calculator and the treatment/progression calculator should be separate:
- Exposure predicts the probability of adding sepsis value at an action or over a dirty-wound period.
- Progression predicts how existing sepsis value changes under immunity and antisepsis.

## 9. Official guide comparison

The official guide says:
- Ampoules require a syringe and the syringe becomes contaminated after injection.
- Injectors are disposable and do not require a syringe.
- Hands should be disinfected before medical procedures.
- Dirty medical items should be disinfected.
- Surgical sutures should be disinfected regularly.

The source supports the syringe contamination, direct injector distinction, and ongoing dirty-suture mechanics. It adds important detail that the guide does not spell out: bandaging and surgery use different hand-risk rules, and operator-hand and equipment risks are separate rolls. The broad advice to disinfect hands is sensible guide language, but the code does not impose the same bare-hand requirement on every bandaging action.

## 10. Remaining research and validation

1. Inspect the DayZ base `DisinfectItem` recipe to document all accepted products, quantity consumed and exact cleanness change. Verify whether vanilla `SewingKit` is disinfectable.
2. Audit all glove classes, not only `SurgicalGloves_ColorBase`: initial cleanness, `canBeDisinfected`, damage behavior and whether they are practical for medical actions.
3. In game, verify the glove timer, especially the remove/re-equip edge case; test clean gloves, dirty gloves, ruined gloves and bare hands.
4. In game, verify syringe package → empty → disinfect → fill → inject → empty → disinfect → refill. Confirm the empty syringe's cleanness after injection.
5. Audit all injector classes, including compatibility/vanilla classes, for effect amount, consumption and any other contamination path.
6. Audit bandage variants and all surgery equipment variants, including their starting cleanliness and item-specific infection chance.
7. Verify any server/mod-specific custom damage-source sepsis properties and compare them with the actual server profile.
8. Compare all upstream defaults with the actual server profile before publishing server-specific advice.

## 11. Source map

All links below point to the pinned upstream revision used for this pass.

- [Bandaging and surgery infection rolls](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionBandageBase.c)
- [Glove and hand disinfection timers](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierDisinfected.c)
- [Hand and glove status display](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierHand.c)
- [Hand disinfection actions](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionDisinfectHands.c)
- [Dirty bandage and suture progression](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierWounds.c)
- [Default infection and timer settings](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Plugins/TerjeSettingsCollection.c)
- [Injury-source sepsis checks and custom damage-source hook](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/BleedingSources/BleedingSourcesManagerServer.c)
- [Official custom injury configuration guide](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/WIKI/en/Modding/README.md)
- [Syringe contamination check](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Entities/TerjeSyringeFull.c)
- [Syringe fill and cleanness transfer](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/Recipes/TerjeSyringeFill.c)
- [Syringe injection and post-use replacement](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionInjectSyringeSelf.c)
- [Disposable injector base](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Entities/TerjeInjectorBase.c)
- [Surgical equipment infection chances](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Entities/TerjeSurgicalKit.c)
- [Surgical tool infection chances](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Entities/TerjeSurgicalTool_ColorBase.c)
- [IFAK/AFAK infection chances](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Entities/TerjeFirstAidKitAdvancedBase.c)
- [Surgical glove config](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/FixVanilla/config.cpp)
- [Syringe and surgical kit item config](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Tools/config.cpp)
- [Ampoule quantity and alcohol ampoule config](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Ampouls/config.cpp)
- [Cleanliness/Sterility perk](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/medicine.hpp)
- [Resist Sepsis and general Immunity modifiers](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/immunity.hpp)
- [Sepsis progression and antisepsis](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierSepsis.c)
- [Medical boiling](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/Cooking.c)
- [Terje alcohol added to the vanilla disinfection recipe](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/Recipes/TerjeDisinfectItem.c)
- [Official Medicine guide](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/WIKI/en/Medicine/README.md)
