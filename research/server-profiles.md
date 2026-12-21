# Server profiles and upstream changes

Proposed optional server selector: upstream defaults first, then named verified server profiles. A profile is an overlay of settings, item/perk overrides and installed mod versions with evidence, date and coverage. Unknown overrides remain unknown, not silently labeled verified defaults. Partial profiles should show which entries use baseline assumptions. IntenZ is a candidate; no configuration has been obtained.

Map and season are separate context dimensions within a server profile. Support summer, autumn and winter as selectable seasons; verify server-specific schedules and settings before using them. Record environmental evidence per server/map/season and let players select a season manually. Missing context should not silently imply default or winter conditions.

Accept publicly available gameplay settings or sanitized files voluntarily supplied by administrators. Never request or publish credentials, private keys, player identifiers, logs or unrelated server configuration. Record permission and source revision. Extra server mods may alter runtime behavior beyond settings.

Upstream update strategy: compare pinned commit with latest upstream revision; regenerate raw inventories; produce a reviewable semantic diff and flag linked articles, skill recommendations and symptom rules for manual review. Do not automatically publish changed interpretations without validation. Future GitHub Actions can open a review PR. No workflow is installed yet.

## W15 · TerjeSettings inventory and import v1

[Locked source](https://github.com/TerjeBruoygard/TerjeMods/tree/e924a028ac68bd433786c4394ee5ec4759998984).
The full upstream module set yields 627 possible keys. Core has 13, Medicine 295,
Radiation 36, Skills 227 and StartScreen 56. This inventory covers the shared
TerjeSettings registry. Independent systems such as DeathMatch's DmServerSettings
are outside that loader. No IntenZ settings or installed module list are known.

### Reproduce

Run from the wiki with Node and Git. Omit `--check` to regenerate the raw index.

```sh
node scripts/extract-settings.mjs /path/to/TerjeMods --check
node --test tests/server-settings.test.mjs tests/website-model.test.mjs
```

The CLI requires HEAD equal to research/source-lock.json and reads committed
objects, ignoring local edits. It reports added, removed and changed registry IDs
and reference symbols. It never edits the lock, skill data, medicine data or
review notes. Reconcile medicine mismatches in the canonical inventory before
regenerating. A medicine digest covers the UTF-8 JSON.stringify of its canonical
row, including key order. It detects changes after coordinated refreshes.

**Index schema 1.** Join data/server-settings.raw.json with medicine-settings.raw.json
by exact registry key using settingsCatalog. Medicine entries carry only category,
unitHint and digest in the new index. Other rows carry symbol, type, typed default,
description, registration_flag (serverSideOnly) and evidence.path/line in OnInit.
File is category + .cfg under $profile:TerjeSettings. Consumers maps each symbol
to [path, one-based line, enclosing method candidate]. The 591 references include
map lookups and guards. Multiple dynamic keys share each map. An untraced row
has no direct qualified symbol reference. This applies to ten Medicine keys
(including deprecated BiohazardSymptomChance) and Skills.HuntingTrapAnimalExpGainModifier.
Absence of a reference cannot exclude another mod or indirect access.

The scanner handles the pinned single-line literals and four skill loops.
It strips comments and skips string contents for references. It does not
evaluate preprocessor conditions, prove reachability or follow aliases. Method
names are lexical hints. Inspect the cited line before using a formula. Review
new syntax on refresh. Skill expansion reuses enabled entries in skills.raw.json
and requires matching revisions. TerjeSkills/Scripts/4_World/Plugins/TerjeSettingsCollection.c
197, 203, 214 and 222 generate initial XP, enable, perk enable and hide keys
(10 + 10 + 121 + 10). The requires path identifies the contributing module.
Classes/TerjeSkillsRegistry.c 5–43, 78–128 reads enabled config and later removes
disabled skills and perks. Hide is a UI gate. Entities/PlayerBase.c 40–78 grants
positive initial XP on first profile creation **and** on reset respawn when
Skills.ResetAllOnDeath is true. An installed server can have a different registry.

**Review schema.** data/server-settings.review.json is keyed by symbol within
symbols at a specific commit. Reviewed means at least one checked consumer.
gatedReads tuples are [required true setting ID, path, guard line, read line]
for individual modifier branches. dependencies records relevant keys, including
conditional ones. Apply each dependency only on its documented path. unit is
reviewed, unitHint is description-only. consumerRange describes a clamp at use.
Null means unresolved. No common numeric range is enforced during registration.
Scope indicates access, not which side executes a particular effect.
Plugin initialization is the observed reload boundary. Plan a server restart for
edits. A mandatory full process restart and live reload have not been demonstrated.

### Verified loader behavior

Line numbers below refer to [PluginTerjeSettings.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeCore/Scripts/4_World/Plugins/PluginTerjeSettings.c).

* OnInit 11–37 and registration 321–383 set current and default values.
  A dedicated server creates the directory, loads each existing category and
  immediately rewrites that category. SaveServerSettingsFile 122–162 and
  ToConfigStr 527–535 emit region comments and padded assignments followed
  by type, default and description. Unknown entries and custom comments do
  not survive normal rewriting. Missing keys retain their initialized value
  unless already set by another file. This does not prove any omitted server value.
* LoadServerSettingsFile / LoadServerSettingLine 48–120 trim the line, ignore
  blanks and leading //, split on the first =, trim both sides and take text
  before the first semicolon. Both delimiters must have following text after
  trimming. Thus `Core.PersistBloodType=true;` is ignored and
  `Core.PersistBloodType=true; x` works. Quotes do not escape a semicolon.
  The callback count includes unknown keys. Find 435–453 does a global map lookup
  without case folding or a category check. The importer matches exact spelling.
  Later accepted assignments replace earlier ones. Category set iteration order
  is not established. Cross-file duplicates remain unresolved in the wiki.
* FromConfigValue 617–626, 670–673, 716–719 and 772–777 require surrounding
  double quotes for strings, trim then call native ToInt or ToFloat for numbers,
  and compare lowercased trimmed booleans to true. Even 1 and empty tokens
  become false. Invalid quoting logs an error and leaves the previous value.
  No generic reset-to-default branch exists. Native prefix parsing, exponent
  syntax, overflow, engine float precision, BOM, Unicode trimming and native
  map case behavior still need engine fixtures. Browser policy accepts ordinary
  decimal forms, checks signed 32-bit integers and float representability,
  retains JS precision and marks uncertain numbers invalid. Do not infer engine
  rejection from a wiki error.
* GetSynchSettings 403–418 caches only changed, non-server-only entries.
  TerjeCore/Scripts/5_Mission/MissionServer.c 83–87 writes game config then
  settings. 3_Game/DayZGame.c 25 and TerjeSettingSynch.c 5–18 receive them.
  ApplySynchSettings 420–433 applies named values then marks ready. Find/Get
  435–469 block pre-ready and server-only client access. Failed convenience
  getters 175–296 can return empty string, zero or false. Check the out-parameter
  overload and consumer fallback before interpreting such values. Reconnect
  cache invalidation and mixed client versions need runtime validation.

### Local browser and calculator contract

```js
import {settingsCatalog, parseSettings, serverProfile, effectiveSetting}
  from "./server-settings.mjs";
const catalog = settingsCatalog(index, medicine, review);
const parts = await Promise.all(Array.from(files, async file =>
  parseSettings(await file.text(), file.name, catalog)));
const profile = serverProfile(catalog, {name: "Example", map: null}, parts);
const input = effectiveSetting(catalog, "Medicine.SepsisIncPerSec", profile);
```

Use only sanitized category files. The module has no network, storage or DOM
access. Keep diagnostics local. Treat raw text as untrusted and render as text.
Profile v1 is JSON with schema 1, name, modules (array of exact Terje module
names or null), revision (server mod hash or null), map, season, source
(operator evidence reference or null), verification (initially unverified),
defaultsRevision (upstream catalogue reference), files (names), overrides
(ID to {file,line,id,raw,value}), unknown (raw records), warnings and errors
(records with code), unresolved (ID to invalid record or file conflict),
and overlays (reserved external evidence references). Missing metadata stays
null. Import never verifies authorship or deployment. A partial registry,
unknown module set or unknown revision must be disclosed alongside a result.

| Request | Status | Calculator action |
| --- | --- | --- |
| No server profile | upstream-default | Label upstream revision |
| Explicit, typed assignment including zero, false or the default | server-override | Show file, line and verification |
| Absent key with explicit fourth argument {assume:true} | assumption | Label estimate |
| Absent key, module excluded or unknown ID | missing | Withhold calculation |
| Unresolved conversion, conflict, incompatible revision or malformed value | invalid | Withhold calculation |

W20 should resolve every required input separately and retain its status.
For sepsis check Medicine.SepsisEnabled before IncPerSec and DecPerSec under
the same prefix. TerjePlayerModifierSepsis.c 20–51 clears disabled sepsis,
scales growth by clamp(1 − immunity, 0.2, 1) and concurrently subtracts
recovery during antisepsis. For surgery map Medicine.MedicineBulletSurgeryEffMod
and Medicine.MedicineBulletSurgeryTimeMod to the existing surgery options
efficiency and time, substituting Stub or Viscera as appropriate. TerjeMedicine/
Scripts/4_World/Entities/ItemBase.c 22–160 applies multipliers after perks.
Missing inputs must not fall through to JavaScript parameter defaults.

### Independent overlays and remaining work

TerjeCore/Scripts/3_Game/TerjeGameConfig.c 6–67, 71–160 and 182–192 loads
Core/GameOverrides.xml, caches lowercase paths including inheritance, and
uses matching overrides before engine values in wrapped reads. It synchronizes
XML separately. W16 should own class/property resolution including item and
skill overrides. Direct engine calls require separate checks. Core.UseCustomCraftConfigs
gates CustomCrafting/Recipes.xml creation, registration and client conversion
in TerjeCore/Scripts/4_World/Plugins/PluginRecipesManager.c 3–35. W13 should
resolve recipe identities and XML content. A true flag alone establishes no
recipe. ScriptableAreasSpawner.xml (PluginTerjeScriptableAreas.c 25–26) and
StartScreen loadouts and world-specific respawn templates (PluginTerjeStartScreen.c
1139–1198) also need separate evidence. Store references under overlays and
leave their effects unresolved until the responsible parser supplies them.

Remaining C01 work includes engine conversion probes, a second pass on units,
consumer clamps, dependencies and saved-character effects outside reviewed
branches, plus operator-approved profile verification. Browser UI and character
state remain separate from this import API.
