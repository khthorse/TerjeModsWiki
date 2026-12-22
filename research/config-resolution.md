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
