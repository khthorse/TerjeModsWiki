# Server profiles and upstream changes

Proposed optional server selector: upstream defaults first, then named verified server profiles. A profile is an overlay of settings, item/perk overrides and installed mod versions with evidence, date and coverage. Unknown overrides remain unknown, not silently labeled verified defaults. Partial profiles should show which entries use baseline assumptions. IntenZ is a candidate; no configuration has been obtained.

Map and season are separate context dimensions within a server profile. Support summer, autumn and winter as selectable seasons; verify server-specific schedules and settings before using them. Record environmental evidence per server/map/season and let players select a season manually. Missing context should not silently imply default or winter conditions.

Accept publicly available gameplay settings or sanitized files voluntarily supplied by administrators. Never request or publish credentials, private keys, player identifiers, logs or unrelated server configuration. Record permission and source revision. Extra server mods may alter runtime behavior beyond settings.

Upstream update strategy: compare pinned commit with latest upstream revision; regenerate raw inventories; produce a reviewable semantic diff and flag linked articles, skill recommendations and symptom rules for manual review. Do not automatically publish changed interpretations without validation. Future GitHub Actions can open a review PR. No workflow is installed yet.

## W15 inventory and reproducibility

All paths and line numbers below refer to [e924a028](https://github.com/TerjeBruoygard/TerjeMods/tree/e924a028ac68bd433786c4394ee5ec4759998984). The two raw files form one catalog. [Medicine](../data/medicine-settings.raw.json) keeps the existing IDs and evidence contract. [Other modules](../data/server-settings.raw.json) excludes Medicine registrations. Never join by numeric registration order. Use the case-preserved ID, including any upstream spelling errors.

| File under `$profile:TerjeSettings` | Owner | Server only | Eligible for sync |
| --- | --- | ---: | ---: |
| Core.cfg | TerjeCore | 10 | 3 |
| Medicine.cfg | TerjeMedicine | 277 | 18 |
| Radiation.cfg | TerjeRadiation | 33 | 3 |
| Skills.cfg | TerjeSkills | 73 | 154 |
| StartScreen.cfg | TerjeStartScreen | 52 | 4 |

Run from the wiki root with a clean checkout at the lock.

```sh
python scripts/extract_settings.py /path/to/TerjeMods --check
node --test tests/server-settings.test.mjs
python -m unittest discover -s tests -p 'test_settings*.py'
```

Omit `--check` to regenerate. W19 can use the exit code and per-ID field diff, then review changed declarations and linked consumers. Regenerate the pinned skill catalog first on any future revision change. The scanner reads tracked Enforce scripts and targets the pinned one-line registration syntax. Review any new calling convention, conditional compilation or registry construction before accepting a new lock. Keep reviewed runtime findings here, outside generated files.

There are 476 literal declarations. Skills adds 10 initial XP, 10 enable, 10 hide and 121 perk switches through `TerjeSkills/Scripts/4_World/Plugins/TerjeSettingsCollection.c` OnInit L192–223, expanded using [skills.raw.json](../data/skills.raw.json). Each generated row records its provider and map symbol. The registry reads enabled classes through TerjeGameConfig before registration. Installed providers, XML edits and other mods can change the available keys. No further TerjeSettings registrations were found in tracked scripts. Separate systems such as DeathMatch settings are outside this catalog.

Each evidence object anchors the declaration. References index literal `TerjeSettingsCollection.SYMBOL` occurrences with estimated enclosing functions. These include indirect map lookups, shared across generated rows. A reference alone cannot establish reachability, units or effect. Eleven rows have empty references, including BiohazardSymptomChance, nine DammagePain settings and HuntingTrapAnimalExpGainModifier. Treat these as registration only. Dynamic lookups, other mods and live behavior remain unverified. Unless reviewed below or in linked research, units, gameplay limits, dependencies and effects on saved characters are unknown. The loader applies no per-key min/max checks.

## Loading and ownership

[PluginTerjeSettings.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeCore/Scripts/4_World/Plugins/PluginTerjeSettings.c) provides the following rules.

- OnInit L11–37 and RegisterSetting methods L340–383 initialize current and default values, index by name and collect categories. The dedicated server creates the directory, loads each existing category, then rewrites that file, including missing defaults, region headings and generated comments (L122–167, 527–535). Original layout, unknown lines and custom comments can disappear. Back up before starting.
- LoadServerSettingLine L70–96 trims, skips empty lines and leading `//`, then splits at the first equals sign and first semicolon in the trimmed remainder. **There must be text after the semicolon**. Even trailing spaces disappear on trim. Any nonempty suffix works and is discarded. No quote-aware escapes, INI sections or second assignment. A value can be empty before the delimiter.
- L98–120 and Find L435–451 pass trimmed names unchanged to the global string map. Use exact case. Unknown keys have no effect. A recognized key in another loaded category can apply. Later successful assignments replace earlier ones, including across files. Category traversal order is unsafe to assume. No assignment leaves the registered value or previous assignment in place.
- FromConfigValue L617–626, 670–672, 716–718, 772–776 strips outer double quotes from strings, logging and retaining the prior value on bad quoting. Integers and floats delegate to engine ToInt and ToFloat. Malformed input, overflow and precision need engine tests. Only case-folded true yields true. All other tokens including 1 and empty yield false.
- All values originate on the server. The final registration flag is serverSideOnly. Getters L175–297 restrict client access. GetSynchSettings L403–418 caches only changed, client-readable values. ApplySynchSettings L420–433 parses by name. See TerjeCore/Scripts/5_Mission/MissionServer.c OnEvent L3–16 and L83–86 for ClientPrepare RPC, 3_Game/DayZGame.c L25 and TerjeSettingSynch.c L5–18 for receipt, and 5_Mission/MissionGameplay.c L18 for cleanup. No live file watcher or cache invalidation was found. Plan a server restart and fresh connection for changed client values. Reconnecting alone cannot reload disk edits. Exact hot-reload support remains untested.

## Reviewed gameplay paths

Paths below start at the named module's Scripts/4_World directory unless specified. The same restart guidance applies across rows.

- Medicine, Classes/TerjeModifiers/TerjePlayerModifierHematomas.c OnServerFixedTick L8–75. Disabling HematomasEnabled clears existing hematomas on tick. With damage allowed, positive hematomas lose HealMedsModifier during salve coverage or HealCommonModifier otherwise, in hematoma units per second scaled by the immunity hematomrec perk. Excess above CriticalCount multiplies CriticalDamage and elapsed time. Classes/TerjePlayerStats.c L241–259 clamps the character value between zero and HematomasMaxCount and rounds displayed count up. This constrains the stat, leaving the setting itself unchecked.
- Radiation, Classes/TerjeModifiers/TerjePlayerModifierRadiation.c OnServerFixedTick L38–112. Positive buffer uses only positive computed decrements. Meds clearance scales with antirad level. After decrement, critical, heavy and light thresholds are strict and ordered, with heavy/light increments additionally gated by disease below 2.5/1.5 respectively. Positive disease uses MedsDecPerSec times (antirad level minus integer disease level plus one) when antirad is positive, otherwise CommonDecPerSec. Both rates scale with immunity, radregen and elapsed seconds. See [recovery research](medical-recovery-calculators.md) for other player-state dependencies.
- Skills, Classes/TerjeSkillsRegistry.c L5–45 and L75–127. Disabled skills and perks are removed from the registry after loading. Saved data deletion is unproven. Entities/PlayerBase.c L40–76 adds positive InitialExpSkill values on first profile creation **and after ResetAllOnDeath on respawn**. Existing characters can therefore receive the configured XP again.
- StartScreen, Classes/TerjeStartScreenParams.c L45 and L109–117. TeleportSafePos becomes a vector. The server sets the player's position on active ticks when OnActiveSafePos is true.
- W13 can check Core.UseCustomCraftConfigs before resolving CustomCrafting/Recipes.xml. Core Plugins/PluginRecipesManager.c OnInit L7–39 loads and converts that separate XML. W16 owns class inheritance and overrides. TerjeCore/Scripts/3_Game/TerjeGameConfig.c OnInit L6–30 creates Core/GameOverrides.xml from a template if missing. ConfigGetFloat L150–164 checks the XML cache before the game config. There is no general XML-over-CFG precedence. Never feed XML or custom protection lists into this importer.

## Local profile v1 and calculator contract

[server-settings.mjs](../website/server-settings.mjs) is the executable validator. Use both public raw datasets from the same build. The module does no networking or storage. Only accept sanitized gameplay files. Never log file contents. Metadata fields are for public labels only. Use a separate server ID on a character profile and match revisions before applying perks.

```js
import {serverSettings} from "./server-settings.mjs";
const api = serverSettings(medicineCatalog, otherCatalog);
const parsed = api.parse(file.name, await file.text());
const profile = api.profile({
  version: 1, revision: api.revision, id: "demo", name: "Example",
  date: new Date().toISOString().slice(0,10), modules: null,
  verified: false, provenance: "Synthetic example", overrides: {}, ...parsed
});
const selected = api.select(JSON.stringify(profile));
const rate = selected.mechanic("Medicine.HematomasHealCommonModifier");
```

Required fields are shown above. Revision is the pinned mod commit. Date is the UTC import date. Modules is either null for unknown coverage or an exhaustive array of installed Terje module names. List extra mods under optional `mods` (string array). Optional `map`, `season`, `compatibility` and `provenance` are short public strings. Omission means unknown. Verification is a curator assertion requiring provenance. Never trust a downloaded profile's claim without independent review. Keep local imports unverified. Pass only validated output to JSON.stringify.

- `imported` maps recognized IDs to typed value, category filename and one-based line. `issues` records code, file, line and recognized ID if available. Unknown names and invalid payloads are redacted. Unknown and duplicate are warnings. Inspect crossFile and resolve cross-file conflicts manually before combining maps. Unsupported syntax is skipped. Invalid conversions remove the candidate, even after an earlier value. This deliberately avoids claiming runtime parity. Re-import replaces the file's previous contributions. Combine disjoint maps and concatenate issues.
- The browser accepts canonical booleans, signed 32-bit integers, finite decimal floats within conservative representability checks and a quoted three-number position only. It rejects private-key blocks and unsupported filenames. These import limits are independent of gameplay limits. Provide synthetic or sanitized inputs only.
- W20 should use `api.select()` for upstream or `api.select(profile)` for a server. `read(id)` resolves typed local `overrides` first, imported values second and the original upstream default last. An explicit override can equal the default. Compare `changed`, `override`, `source`, `serverVerified`, `verified` and `assumed` separately. Missing IDs appear in `selected.unresolved` and never inherit verification. Unknown module coverage leaves availability uncertain.
- Use `mechanic(id, [[booleanId, true], [numericId, n => n > 0]])` with predicates established for that mechanic. Automatic gates cover hematoma recovery and critical settings, safe position and generated perk switches. Other gates and player-state checks belong to the caller. Show the returned label and dependency assumptions even for disabled outcomes. Disabled mechanics yield null. Do not calculate with raw disabled values, silently replace missing values or treat an unverified estimate as a server prediction. Keep upstream defaults in the catalog.

## W15 regression reconciliation (#27)

Compared [the reviewed #16 tests](https://github.com/khthorse/TerjeModsWiki/blob/dd59cf9903cda5b5a26d6799a4f4e4d3e4bed2f5fd8ff31a58b3b392504453fc/tests/server-settings.test.mjs) with main at `9707a5e7`. The commands above run the migrated cases offline with a local locked checkout. The unit tests use synthetic inputs and require no server files.

| Reviewed case | Coverage in the selected implementation |
| --- | --- |
| Locked catalog, annotations and dynamic keys | The site build already rejects overlapping IDs and the integration test checks annotation revision and symbol membership. The server settings tests now check dependencies, lexical references, the untraced biohazard key, sepsis units, provider and imports of all 627 defaults. Checking both generated files against Git replaces the old medicine row digests. |
| Registration mutations | `test_settings.py` already rejected duplicates and unknown types. New tests change a default, comment out and restore a declaration, reject a computed default and locate the consumer by file, function and line. |
| Committed sources | `test_settings_checkout.py` checks HEAD and skills revision failures, dirty script rejection and an edit hidden from status. The extractor reads locked blobs even when the worktree looks clean. It generates both catalogs, so a stale medicine file is an output mismatch. Each stale file fails `--check` without being rewritten. |
| Conditional and seasonal context | Existing module, provider and mechanic gates now have complementary disabled skill/perk expansion tests. Profile JSON retains explicit map and season and leaves omitted context unknown. A season label supplies no schedule or automatic overrides. The lexical scanner cannot evaluate preprocessor branches or identify installed providers on a live server. |
| Delimiters, coercion and conflicts | Existing case, position, duplicate and numeric tests now include a trimmed suffix, noncanonical booleans, ambiguous integers, recovery on a later valid line and both manual choices for a cross-file conflict. The importer rejects ambiguous values. Engine numeric conversion and category order remain unverified. Neither choice clears the conflict diagnostic. |
| Calculator round trip | Existing revision, module and local override tests now include an explicit zero, file and line provenance, typed value tampering and a missing key marked assumed and unresolved. Unknown keys retain only a redacted diagnostic. Verification never extends to fallback values. |

These checks use the loading evidence above. They cannot establish runtime reload or client cache behavior on a particular installation. Configuration inheritance (#26), treatment simulation (#28) and the project audit (#29) remain separate.
