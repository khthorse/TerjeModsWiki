# W16 · DayZ configuration snapshots and drink verification

[Sample manifest](config-sample.json) · [Reader](../tools/dayz_config.py) · [Resolver and diff](../tools/config_snapshot.py) · [Regression fixtures](../tests/test_config_snapshot.py)

## Evidence and W20 handoff

TerjeMods [e924a028ac68bd433786c4394ee5ec4759998984](https://github.com/TerjeBruoygard/TerjeMods/tree/e924a028ac68bd433786c4394ee5ec4759998984) and the maintainer's local DayZ Tools extraction dated 20 December 2026. The manifest fingerprints the config inputs. The extraction's exact game build and parity with any running server remain unknown. Preserve volume input for other builds, partially used items and server overrides.

**Verified configuration.** All five scope-2 items inherit TerjeEnergyDrink (scope 0) → SodaCan_ColorBase → Edible_Base → Inventory_Base → Static → All. Exclude the separate StaticObj classes. See [Drinks/config.cpp lines 18–98](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Drinks/config.cpp#L18-L98), local bin/config.cpp:1340,1784, DZ/data/config.cpp:3035,3087,3162,3349 and DZ/gear/drinks/config.cpp:788–868.

The soda can overrides the edible base. Configured initial and maximum quantities are both **330 ml**, minimum 0. Size is 1 × 2, raw weight 15 and GlobalHealth.Health.hitpoints 30. Raw Nutrition values are energy 50, water 90, fullnessIndex 1, nutritionalIndex 1 and toxicity 0. These are input values. Actual stomach transfer and resulting stat gains require separate analysis.

| Runtime ID | Sleep points/s | s/ml | Timer contribution at 330 ml |
| --- | ---: | ---: | ---: |
| TerjeDrinkMadBull | 8 | 1 | 330 s |
| TerjeDrinkGang | 6 | 1 | 330 s |
| TerjeDrinkYaguar | 10 | 1 | 330 s |
| TerjeDrinkPrayboy | 4 | 1 | 330 s |
| TerjeDrink6Energy | 8 | 0.8 | 264 s |

Timer column is calculated for exactly 330 ml accepted at the same strength. The config comments specify time per ml. [Existing modifier trace](hud-notifiers.md) covers duration × consumed amount, strength replacement, stacking, simultaneous awake loss and tick timing. These figures do not guarantee time remaining when drinking finishes.

**Mask and routing.** No declaration of liquidContainerType occurs on the resolved chain. Preserve the field as absent. In local scripts/4_world/entities/itembasetype.c:80 the mask comes from ConfigGetInt("liquidContainerType"). itembase.c:825–828 tests for nonzero. The expected missing-key result is zero, implying **item-class effects**. This is an inference pending an engine observation. [TerjeCore EdibleBase.Consume](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeCore/Scripts/4_World/Entities/EdibleBase.c#L18-L27) forwards successful consumption. [ItemBase.ApplyTerjeConsumableEffects](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeCore/Scripts/4_World/Entities/ItemBase.c#L302-L325) uses CfgVehicles + item type on the dedicated server for a false container check. A nonzero mask routes to CfgTerjeCustomLiquids or CfgLiquidDefinitions instead. A name containing “Drink” does not determine the route.

**Consumption.** Local paths below start at scripts/4_world. Under entities/itembase/gear/drinks, sodacan_colorbase.c:8 adds ActionDrinkCan. Under classes/useractionscomponent:

- actions/continuous/actiondrinkcan.c inherits ActionDrink. actiondrink.c:5 selects CAContinuousQuantityEdible. actions/actionconstants.c:14,29,178 sets 65 quantity units/s, a 1 s repeat interval and a hot slowdown divisor of 5.
- actioncomponents/cacontinuousquantityedible.c:16–59 divides the rate to 13 ml/s above the heat threshold and passes spent quantity through PlayerConsumeData. cacontinuousquantityrepeat.c:35–71 accumulates rate × player delta time and dispatches on repeats or completion. No fixed 65 ml dose is guaranteed. The last increment can cross the remaining quantity.
- entities/manbase/playerbase.c:7718–7748 checks consumability and forwards m_Amount. entities/itembase/edible_base.c:95–100 subtracts the amount. Verify actual final amount, timer increments, current quantity and IsLiquidContainer on a matching dedicated server before asserting exact full-can behavior. Record build, loaded addons and overrides. No additional game files were needed for this local result.

## Reproduce privately

Python 3.10+ standard library. From the wiki root, copy the sample manifest outside the repository, adjust the three root paths and use a clean locked TerjeMods checkout. The two vanilla sources share a root containing bin, DZ and scripts. All file names and SHA-256 values including ten included headers are listed in the manifest. Hashes normalize CRLF to LF. Keep extracted configs, snapshots and diffs private. No rendering, review, publication, raw catalog refresh or source-lock update is performed.

```powershell
$env:DAYZ_SAMPLE = '../local-sample.json'
python -m unittest discover -s tests -p test_config_snapshot.py -v
python tools/config_snapshot.py ../local-sample.json ../baseline.json
python tools/config_snapshot.py ../candidate.json ../changes.json --compare ../baseline.json
```

The local test skips without DAYZ_SAMPLE. For another revision supply its own manifest, stable source IDs, new revision labels and independently verified fingerprints. Hash mismatch aborts. Other diagnostics yield a partial JSON report and nonzero CLI exit, including the known sample warnings. Never promote a partial snapshot unattended.

### Sample results

Nine tests passed locally, including the optional sample. 16 translation units produced 591 CfgVehicles classes including bases. A repeat comparison found zero additions, removals or changes. The sample has four diagnostics. Man changes parent from All to AllVehicles across bin/config.cpp:1703 and DZ/data/config.cpp:3055. Three case collisions in DZ/data/config.cpp involve halfLight, CfgAmmo and CfgWeapons. Review these separately. The drink chains have no unresolved parents.

| Catalog ID | Effective fields | Evidence |
| --- | --- | --- |
| TerjePillsAnalgin | quantity max 10, painkiller level 1, 500 s | TerjeMedicine/Pills/config.cpp:28,320–321 |
| TerjeBookAthletic1 | athlc, 300 XP, 2 × 2 | TerjeSkills/Books/config.cpp:19–29 via TerjeCore TerjeBookBase and vanilla ItemBook |
| TerjeFirstAidKitAdvance_Black | 4 × 4, cargo 8 × 4 | TerjeMedicine/FirstAidKit/config.cpp:46,60,96 |
| TerjePlaster | initial and maximum 10 | TerjeMedicine/Tools/config.cpp via BandageDressing |
| SodaCan_Pipsi | maximum 330 | DZ/gear/drinks/config.cpp:801,888 |

## Schema 1 and integration

- Input `sources[]` entries require unique id, revision and root (relative to current working directory or absolute). Optional files lists root-relative translation units. Alternatively index points to the existing Asset Studio schema-2 vanilla-config-index.json. Reuse text_configs, flag binary_configs and reparse original files because the renderer's flattened classes omit declaration history. Without either selector, discover config.cpp recursively. Supply engine and script roots separately when an index covers only DZ. Optional sha256 maps relative paths to normalized hashes. Labels alone are not revision verification.
- Higher integer priority loads later (default 0). Use separate sources for optional addons and explicit server config patches. Equal-priority units use CfgPatches.requiredAddons edges. A deterministic tie break only orders traversal. Unordered writes to the same property give an unresolved null. Missing addons, duplicate providers, parent conflicts and priority/dependency cycles are reported. Cyclic addon order stops resolution. Check global issues even when individual class paths look complete.
- Output revisions identifies sources. addons maps unit IDs to provides/requires, order lists traversal, forwards preserves declarations without defining a class, and issues lists diagnostics. classes is keyed by existing CfgVehicles identifier. Recursively each node carries parent, declarations, properties, children and unresolved. Keep scope 0/1 and absent scope for research. Join public candidates by exact catalog ID after review. Keep aliases, translations, presentation profiles and approved appearance hashes in their existing registries.
- Properties retain original keys, including descriptionShort, displayName, weight, itemSize, varQuantity*, attachments, itemsCargoSize, model, hiddenSelections*, medical keys and nested DamageSystem, Nutrition and Cargo fields. Each has value, status (declared, inherited, overridden or unresolved) and ordered history. Entries contain unit, assignment file:line at the use site, qualified owner, op and operand. Missing keys remain absent. Optional runtime maps exact class IDs to field/evidence pairs exposed separately as runtimeModified. It documents script effects without simulating runtime values or interpreting server settings files.
- W19 comparison reports revisions, addon maps and issues before/after, added and removed class IDs and changed fields by class and dotted path. Each delta has kind, before, after and effectiveChanged. Property tuples contain status, value and ordered [owner, unit, operator, operand] history. Changes masked by a later assignment remain visible with effectiveChanged false. Metadata keys begin with @. Line movement alone is ignored. Recompute all descendants for each snapshot.

### Boundaries and follow-up

The reader handles nested classes, reopenings, same-scope parents, inherited nested classes extended with an explicit same-name parent, arrays including nested arrays, += and -=, quoted strings and localization keys, decimal/hex numbers, unary signs, parentheses and arithmetic + - * /. Array subtraction removes matching entries. A fresh nested class without a parent replaces its inherited subtree. These are extractor rules pending wider engine parity tests. Double quotes escape embedded quotes. Backslashes remain literal. Quoted expressions stay strings. Resolve quoted numeric masks separately only with verified engine semantics.

Quoted includes are relative to the including file or rooted with a leading slash. Object macros expand in token order. Unsupported directives (including conditionals and function macros), malformed syntax, unsupported operators, unknown expressions and missing includes exclude the entire translation unit with diagnostics. No binary decoding, cross-root virtual include mappings, full preprocessor, automatic script analysis or general engine load simulation. Case differences are flagged for review. Class reparenting and ambiguous partial results require manual inspection. Next steps are wider mod fixtures, engine checks of nested replacement and array removal, and live W20 confirmation.
