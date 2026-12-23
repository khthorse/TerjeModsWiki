# Configuration evidence and the energy drinks

The [sample records](config-examples.json) come from the [locked revision](source-lock.json).
They select nine classes, including a tool, pills, a skillbook and a vanilla override.
Rebuild them with `python scripts/config_examples.py /path/to/TerjeMods` in a clean checkout.
This command checks the locked SHA and prints JSON. The generic scanner accepts other revisions.

## W20 handoff

[Drinks config](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Drinks/config.cpp#L1-L98)
requires TerjeMedicine and DZ_Gear_Drinks. Each scope 2 class below extends
TerjeEnergyDrink (scope 0), which extends SodaCan_ColorBase (forward declaration only).
No other loaded Terje config defines that parent. The script ancestor Edible_Base
does not establish the config ancestor chain.

| Class | Configured gross points/s | Seconds per consumed unit, annotated ml |
|---|---:|---:|
| TerjeDrinkMadBull | 8 | 1 |
| TerjeDrinkGang | 6 | 1 |
| TerjeDrinkYaguar | 10 | 1 |
| TerjeDrinkPrayboy | 4 | 1 |
| TerjeDrink6Energy | 8 | 0.8 |

Vanilla script evidence uses [DayZ-Script-Diff e3dda95](https://github.com/BohemiaInteractive/DayZ-Script-Diff/tree/e3dda95b2b9730bdc0dba931abb35304b484bbfc/scripts/4_world).
Paths below are relative to scripts/4_world. Check build parity locally.

1. Under classes/useractionscomponent/actions/continuous, actiondrinkcan.c:1
   derives from ActionDrink. actiondrink.c:5 passes UAQuantityConsumed.DRINK to
   CAContinuousQuantityEdible. actions/actionconstants.c:14,178 defines 65 units/s
   and a hot divisor of 5. actioncomponents/cacontinuousquantityedible.c:21–59
   uses 13 units/s above the consumption damage temperature threshold and sends
   actual spent quantity as PlayerConsumeData.m_Amount. Partial consumption varies.
2. After successful super.Consume, TerjeCore/Scripts/4_World/Entities/EdibleBase.c:18–27
   forwards amount. Vanilla [itembasetype.c:80](https://github.com/BohemiaInteractive/DayZ-Script-Diff/blob/e3dda95b2b9730bdc0dba931abb35304b484bbfc/scripts/4_world/entities/itembasetype.c#L80)
   reads liquidContainerType as an integer. [itembase.c:825–827](https://github.com/BohemiaInteractive/DayZ-Script-Diff/blob/e3dda95b2b9730bdc0dba931abb35304b484bbfc/scripts/4_world/entities/itembase.c#L825-L827)
   tests whether the cached mask is nonzero.
3. TerjeCore/Scripts/4_World/Entities/ItemBase.c:302–325 runs ApplyTerjeConsumableEffects
   on a dedicated server. Zero selects CfgVehicles plus GetType(). Nonzero
   selects CfgLiquidDefinitions via the current liquid type, or CfgTerjeCustomLiquids
   via GetTerjeLiquidClassname() for LIQUID_TERJE_CUSTOM. Both liquid paths pass
   a null item. The drink's item fields alone cannot prove those effects apply.
4. TerjeMedicine/Scripts/4_World/Classes/TerjeConsumableEffects.c:182–194
   multiplies the selected positive duration by amount and passes the positive
   rate unchanged to AddSleepingIncrement. See [stacking and tick evidence](hud-notifiers.md).
   Keep volume estimates conditional. Do not infer a full-can gain.

For **each of the five classes**, unresolved evidence includes SodaCan_ColorBase
and its config ancestors, varQuantityMax, varQuantityInit, varQuantityMin,
stackedUnit/quantity display and conversion, liquidContainerType, varLiquidTypeInit,
Nutrition and the active effects branch. Verify effective script overrides, actual
spawn quantity, liquid and consumed amount on the target build. An absent key
in a partial scan is unknown. The ml comment establishes designer intent only.

## Private local extraction

Use matching, legally extracted game data outside this repository. Start with
`P:\DZ\gear\drinks\config.cpp` (DZ_Gear_Drinks) and
`P:\DZ\data\config.cpp` (base declarations). These are expected extraction
paths. Verify the patch and class declarations in the installed build. Include
**all** `P:\DZ\**\config.cpp` files and referenced headers to discover further
ancestors, liquid definitions and patches. Where only config.bin exists, convert
a private copy to text config.cpp with DayZ Tools CfgConvert first. Preserve
virtual paths. Supply matching optional mods as additional roots. Keep the game
build, mod SHAs, conversion version and load-order evidence alongside each snapshot.
Use a clean TerjeMods checkout at e924a028ac68bd433786c4394ee5ec4759998984.

From the wiki root in PowerShell, with a private output directory already created,
run the following commands.

```powershell
$roots = @('--root','vanilla=P:\DZ','--root','mod=C:\src\TerjeMods','--exclude','mod/WIKI')
python -m scripts.dayz_config @roots --output C:\private\full.json
python -m scripts.dayz_config @roots --items TerjeDrinkMadBull TerjeDrinkGang TerjeDrinkYaguar TerjeDrinkPrayboy TerjeDrink6Energy --catalogue data/item-catalog.raw.json --output C:\private\drinks.json
python -m scripts.dayz_config --diff C:\private\previous.json C:\private\full.json --output C:\private\changes.json
```

Review diagnostics before using any record. Locate the provider of DZ_Gear_Drinks,
follow each chain, inspect nested Nutrition, and check property history against
source lines. Resolve missing includes or export preprocessed text separately if
necessary. Recheck against loaded config and runtime before sharing conclusions.
Keep full snapshots, game files, and private paths local. Only submit reviewed
facts with build and source references.

## Interface and schema 1

- `scripts.dayz_config.engine.resolve({label: directory}, after=[], exclude=[])`
  scans config.cpp units. Relative includes use the including directory. Rooted
  includes use the labelled directory. Exclusions are labelled directory prefixes.
  WIKI contains non-game examples. The locked scan excluding it parses 42 units.
- Preprocessing handles quoted includes, object defines and undef. Locations
  refer to original file lines, with macro use sites. Parsing accepts declarations,
  nested and reopened classes, scalar assignments, arrays including nested arrays,
  += and -=, quoted strings with doubled or backslash quotes, localization tokens,
  hex, decimal and parenthesized arithmetic (+ - * /). It does not execute code.
  Unsupported directives, function macros, delete, unknown expressions or parse
  errors reject the entire unit with a diagnostic. Match identifier case exactly.
  Binary files receive diagnostics. Use trusted source trees.
- `requires` maps labelled units to direct requiredAddons. `providers` maps
  CfgPatches names to units. Dependencies constrain load order transitively
  within the supplied graph. A config file is one unit. Missing or duplicate
  providers, modified/inherited patch metadata and cycles require review.
  Cycles disable cross-unit ordering. Independent units have no inferred precedence.
  Repeat `--after later/config.cpp earlier/config.cpp` using actual labelled
  paths for documented precedence. Sorting stabilizes output only.
- `classes` maps slash-qualified paths to parent, child-first chain, declarations,
  complete and properties. `complete` covers known ancestry only. Forward declarations
  are separate in `forwards`. A bare reopening preserves an existing base.
  Nested trees inherit unless shadowed. A nested N extending N looks in enclosing
  ancestors. Exotic scope lookup and engine-specific patch behavior need validation.
- Each property includes value, declaring path, inherited flag, status (explicit,
  overridden, ambiguous or unresolved) and history from original to later writes
  with unit, source line, class path, key, operator and literal value. Incomparable
  writes have no effective value unless a known final replacement settles them.
  History order for ties is serialization order. Array subtraction removes matching
  entries. Unknown array bases stay unresolved. Missing keys have no defaults.
- `scripts.dayz_config.items.item(snapshot, identifier, catalogue=None, runtime=None)`
  selects CfgVehicles by stable ID. It retains every field including medical
  rates, durations, caps, penalties, model paths, textures and selections.
  Nested relative paths carry damage, health, nutrition, cargo and other blocks.
  unavailable lists common missing or unresolved fields. Pass separately sourced
  runtime annotations keyed by property (e.g. status runtime-modified and evidence).
  The optional catalogue entry is copied intact, preserving reviewed prose,
  provenance, presentation and states. CLI --items substitutes items for classes
  and forwards. It never writes the input catalogue as part of enrichment.
- `compare(old, new)` consumes two full snapshots with stable labels. It returns
  added, removed, changed and dependencies. Changes include before/after values,
  direct or inherited flags, localization references and newlyUnavailable flags.
  Chain changes expose affected descendants. Source line shifts are ignored.
  Translation-table edits are outside this comparison. No rename evidence exists
  in the lock, so identifiers remain separate additions and removals.
- This research layer leaves the existing Asset Studio schema-2 vanilla index,
  render_all, publication review, enrichment, skillbook sync and site untouched.
  Use resolved model and selection histories to audit those inputs before any
  migration. No rendering, simulation, recipe interpretation or publication occurs.

See also [local extraction evidence](drink-extraction.md) for a separate build. Its reported 330 ml does not establish capacity on the target server.

## L01 first configuration phase (issue #45)

**raw_config, local extraction reviewed 2026-12-23.** [Selected numeric records](../data/spawn-config.json)
retain ancestry, declaring paths, line references and override histories. Full results,
diagnostics and normalized SHA-256 input fingerprints remain private. No game assets
or complete extracted classes are published. Game build, conversion version and live
server load order were unavailable; this is not server_verified evidence.

The existing resolver recursively scanned the private virtual filesystem and clean
locked TerjeMods checkout, excluding mod/WIKI: 285,021 classes, 754 diagnostics.
All ten selected root chains are complete and selected present properties are explicit
or overridden. Diagnostics include unrelated ambiguous properties, missing ancestors
and weather cycles; they do not establish a clean whole-game resolution. No unsupported
unit diagnostics were found. No manual load-order precedence was added. RequiredAddons
orders the observed Terje patches. Vanilla scripts remain separately pinned at
806f1085c4f350b96ea2adfb314d16738f634659, not a fingerprint of this extracted game.

| Item | Local configuration | Conditional calculation |
| --- | --- | --- |
| Roadflare | EnergyManager.energyAtSpawn 1200, energyUsagePerSecond 1 energy unit/s; energyStorageMax absent | Script fallback capacity 1200 energy units; 1200 / 1 = 1200 s (20 min) theoretical working time |
| SewingKit | quantity init/max 100, min 0; inherited destroy-on-min 1; Terje surgery debit 50 | Two completed attempts from maximum; positive partial remainder can fund a last attempt |
| Matchbox | quantity init/max 100, min 0, destroy-on-min 1 | 100 completed attempts at 1 unit each |
| PetrolLighter | quantity init/max 20, min 0, destroy-on-min 0 | 40 completed attempts at 0.5 units each |
| HandDrillKit | vanilla 20 HP overridden to 100 by TerjeSkills/GearCrafting/config.cpp:27 | Five full-health debits of 20 HP with Skills; one without the patch |
| HandDrillKitBirch / HandDrillKitPalm | Both inherit the patched 100 HP without local HP override | Same full-health arithmetic; regional availability is not established |
| Medical bowls | varQuantityInit/Min/Max absent through Inventory_Base → Static → All; destroy-on-min inherited 1 | Expected non-quantity deletion after one completion, pending engine missing-key check |

Source paths and lines: DZ/gear/consumables/config.cpp:1444–1447 (matches),
1621–1624 and 1700–1701 (flare); DZ/gear/cooking/config.cpp:1716–1719 (lighter);
DZ/gear/tools/config.cpp:1101–1103 (sewing); DZ/data/config.cpp:3228 (inherited deletion);
DZ/gear/crafting/config.cpp:1341–1426 (base drill and birch declaration);
DZ/gear_takistan/crafting/config.cpp:18 (palm declaration). These are virtual paths in
the private extraction, not links to redistributed game files.

**Verified script trace / derived behavior.** Vanilla scripts/3_game/tools/component/
componentenergymanager.c:228–234 uses positive spawn energy as capacity when the capacity
key is absent. This is separate from the flare's quantity 20, and from its final-phase
60-second constant. Continuous consumption and activation/expiry timing still need a
matching runtime observation. The ignition callbacks and surgery debit paths are traced
in [spawn-fire](spawn-fire.md) and [equipment-surgery](equipment-surgery.md).
ItemBaseType.c:63–65 reads quantity fields with ConfigGetInt; itembase.c:3485–3488
implements HasQuantity as max != min. Bowl missing keys are preserved as absent,
not silently converted to zero. Expected engine zero defaults imply HasQuantity false,
and the Terje surgery non-quantity branch deletes the bowl. Runtime getter values,
actual spawn stock/health, final-use deletion and interrupted actions remain unobserved.

Reproduce the full scan using the existing CLI with private vanilla and locked mod
roots, then run `py -3.12 -m scripts.extract_spawn_config PRIVATE.json --output data/spawn-config.json`.
Review diagnostics before selecting records. The selector rejects incomplete ancestry
and unresolved selected fields. Its calculations assume unchanged callbacks, no other
resource use and full configured stock/health. Crafted drills may start damaged; the
35% oak result at tier I permits only ceil(35/20) = 2 debits. No gameplay trials were run.

**Validation.** Node syntax checks and all 117 Node tests pass with clean locked
TERJE_ROOT/DAYZ_ROOT checkouts; Python 3.12 discovery passes 52 tests (two optional
private tests skipped) with PYTHONUTF8=1. The Windows suite emits an existing socket
server thread shutdown WinError 10038 despite reporting OK. Without UTF-8 mode,
two existing tests fail on cp1252 decoding/encoding. Skillbook sync and site build
pass. No UI code or calculator defaults changed; local values remain in the research
dataset. No gameplay or Chromium UI observation is claimed in this phase.

## L02 kindling selection (issue #45)

The same command now also selects the numeric fields under `kindling` for seven
CfgVehicles classes and their CfgSlots records. The L01 rejection rules above
still apply to the original ten entries. All 14 added chains are complete.
Only explicit or overridden values are retained. Absent and ambiguous fields
carry separate status with null value, including conflicting Rag declarations.
See [stack limits, transfer and depletion](spawn-fire.md#loose-kindling-or-a-prepared-fire-45-l02).
No new precedence, game build or server assumptions.
