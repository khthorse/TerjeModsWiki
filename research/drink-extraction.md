# W16 · DayZ configuration snapshots and drink verification
Historical [input manifest](config-sample.json) from PR #15. Use [the shared parser](config-resolution.md) for new work. This extraction was not rerun in W26.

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

## Reproducing the extraction locally (#26)

Comparison with [PR #15 at the reviewed commit](https://github.com/khthorse/TerjeModsWiki/tree/85a7a77be2704cb8d63bed9fc5f0c93af40223d21df9a8009bd165860e178297)
uses the shared resolver on main. No second snapshot format is required.

- **Fingerprint guard migrated.** `scripts/dayz_config/manifest.py` checks the SHA-256 of each listed input after replacing CRLF with LF. A pinned source must cover every parsed config and include. The parser consumes the verified bytes. `tests/test_config_manifest.py` covers changed files, missing and malformed pins, path validation and explicit priority. Higher priorities load after lower ones. Equal priorities retain the shared resolver's addon ordering and ambiguity checks.
- **Discovery migrated.** Each source selects either a list of relative `files` or an `index` naming an Asset Studio schema-2 inventory. Both `root` and `index` resolve relative to the manifest. The index supplies file names only. The resolver reparses text under the source root and reports binary configs as unsupported. Discovery without a hash map is exploratory and cannot verify a revision. Use the ordinary shared scanner for recursive discovery.
- **Evidence limits.** The historical manifest's revision strings and runtime notes are context. Hashes identify individual inputs only. They cannot establish the game build, load order on a live server, or the missing-key result returned by the engine. Keep the 330 ml initial and maximum quantities and absent mask separate from the routing inference above.

### Coverage and maintainer checks

The existing `tests/test_dayz_config.py` covers addon overrides and history, ambiguity, semantic differences, atomic rejection of unsupported units, missing parents and inheritance or dependency cycles. `tests/test_asset_index.py` builds an index with the existing pipeline and checks stale flattened data, excluded files, binary diagnostics and invalid indexes.

`tests/test_private_extraction.py` exercises the five drink chains, quantities, effect pairs, Nutrition, absent mask and four item checks with synthetic inputs. To compare the actual sample, copy `research/config-sample.json` outside the repository. Change only the three root paths to point at the matching private extraction and clean locked TerjeMods checkout. Run from the wiki root.

```sh
DAYZ_SAMPLE=/absolute/path/to/local-sample.json python -m unittest discover -s tests -p test_private_extraction.py -v
```

The optional test also checks the historical count of 591 direct CfgVehicles classes and the conflicting parent declarations for Man. These checks need the maintainer's files and have not been rerun here. Review any differences locally using `scripts.dayz_config.manifest.resolve_manifest(path)['diagnostics']`. Exact diagnostic parity is deferred because the shared parser reports additional scopes and unsupported units, while #15 filtered case collisions. Check collisions separately before interpreting a mismatch. Keep local manifests, indexes, snapshots and game files private. A matching dedicated server is still required for the consumption checks above.
