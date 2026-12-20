# W07 · Suite coverage and assignment queue

[Source tree](https://github.com/TerjeBruoygard/TerjeMods/tree/e924a028ac68bd433786c4394ee5ec4759998984) · [Coverage matrix](../data/module-inventory.json) · [Wiki baseline](https://github.com/khthorse/TerjeModsWiki/tree/ca61d5c8df2db2935f3ee1f907dc53aa05224acc5746c964a3a355e77674a6cc)

The pinned revision matches master at review. Its ten module directories include two admin bridges, two CF-based projects and unfinished electronics. WIKI contains documentation and a modding example. Exclude its example patch from install requirements.

## What to schedule

Start C01–C04 in parallel. They define how to interpret settings, saved characters, conditional selections and overlapping zones. R01–R03 and T01–T03 can inventory their own inputs immediately and use those shared results for integration tests. Party and DeathMatch can proceed independently. Leave electronics out of player guides until reachability is established.

The roadmap explicitly schedules medical and skill research. Its profile and asset plans touch other systems but leave the Core runtime, radiation environment, start sequence, party, arena, admin integrations and experimental devices without dedicated tracks. The research README mentions radiation and Core. A scope mention alone gives no verified gameplay coverage.

## Module map

Direct dependencies come from CfgPatches.requiredAddons (raw_config). Each system inherits the module entry patch. Consult modules[].patches for additional item-specific requirements, including vanilla gear and animal packs. Script integrations below are separate from required addons.

Module | Entry requirements | Scripts | Additional patch families
---|---|---:|---
TerjeCompatibilityCOT | TerjeCore, JM_COT_Scripts | 7 | —
TerjeCompatibilityVPP | TerjeCore, DZM_VPPAdminTools | 2 | —
TerjeCore | DZ_Data, DZ_Gear_Books, DZ_Scripts | 142 | —
TerjeDeathMatch | JM_CF_Scripts | 15 | —
TerjeElectronics (IN PROGRESS) | TerjeCore, DZ_Data | 58 | Laptop, Pda, Sounds
TerjeMedicine | TerjeCore, DZ_Gear_Medical | 142 | Ampouls, Areas, Books, Drinks, FirstAidKit, FixVanilla, Headgear, Injectors, Pills, Protection, Salves, Sounds, Tools
TerjePartyMod | JM_CF_Scripts | 10 | —
TerjeRadiation | TerjeCore | 48 | Areas, Container, Dosimeter, Injectors, Liquids, Protection, Tent, Tools
TerjeSkills | TerjeCore | 69 | Ammo, Animals, Books, Fishing, GearCrafting, Knifes, UndergroundStash
TerjeStartScreen | TerjeCore | 56 | Passport

The family names preserve upstream spelling. They include patches to existing items and support assets. A patch does not establish loot availability. The configuration index includes localization, settings scripts, HPP definitions, XML templates, economy files and JSON exports. Check profile-generated files separately.

## Shared implementation boundaries

- **C01 / C02** — PluginTerjeSettings.OnInit loads dedicated server settings under $profile:TerjeSettings. Medicine, Skills, Radiation and StartScreen extend TerjeSettingsCollection.OnInit. Keep GameOverrides.xml distinct from settings and from per-map templates. PlayerBase.OnStoreLoad and OnStoreSave and MissionServer connection callbacks are shared persistence boundaries.
- **C06 / M03 / S03** — Core overrides HungerMdfr.OnTick. Medicine and Skills both override GetTerjeMetabolicSpeedModifier. Test each combination before publishing a combined result. For skinning compare Medicine.HandlePlayerBody with Radiation and Skills OnFinishProgressServer and CreateOrgan in ActionSkinning.
- **C04 / M06 / R01 / S04** — All three feature modules extend PluginTerjeScriptableAreas. Verify configured area instances separately from class registration. Radiation also extends ItemBase and ActionSkinning. Follow transfers before treating a harvested item as safe.
- **S01 / T02** — Skills loads CfgTerjeSkills via TerjeSkillsRegistry.OnInit. Medicine includes immunity.hpp and medicine.hpp. Core supplies shared accessors. Medicine and StartScreen both extend TerjeStartScreenParams. Compare Build, SetPlayerStats and OnServerDone with optional modules disabled.
- **T06 / R06** — A6_SecureContainers and WRDG_DOGTAGS guard compatibility code in both modules. StartScreen also checks SATORU_SAVE_LOOT_ON_DEATH_MOD and EXPANSIONMODSPAWNSELECTION. Check MissionServer.InvokeOnConnect and ExpansionRespawnHandlerModule.StartSpawnSelection alongside vanilla spawning.
- **A01 / A02** — Compare JMPlayerModule.Exec_Heal with PlayerBase.VPPHealPlayer. VPP adds TerjePlayerManager through PermissionManager.OnInit and a stats button through VPPAdminHud.InsertButton. These are admin features.
- **P01 / D01** — PluginTerjeParty handles invites and saves party data. MapMenu.Update alters the map. DeathMatch has its own DM_ServerSettings, MissionServer.CreateCharacter and PlayerBase.EEKilled. Treat its mission files as a separate game mode.
- **E01 / E02** — TerjeGadgetBase has RPC, storage and action hooks. Browser and Messenger program classes declare widget, name and icon methods. Neither these declarations nor phone and floppy assets prove usable features.

## Work packages

Each ID owns one evidence table and its tests. Use the JSON sources as starting points. Return pinned symbols, defaults and override paths, vanilla comparison where relevant, one normal and one boundary or disabled case, and explicit unknowns. Link adjacent IDs instead of reimplementing their formulas.

P1 covers shared dependencies and core player questions, P2 feature guides and P3 specialist or experimental work. H spans multiple state transitions or modules. M has a narrower surface. These are editorial estimates. Assigned means reserved for W01–W06. Scoped means inventoried with gameplay verification pending. A dash indicates no dedicated baseline record identified. A roadmap link indicates plans only.

ID | Module / system | Priority / size | Baseline | Assignment
---|---|---|---|---
C01 | Core / Settings and synchronization | P1 H | [record](../research/server-profiles.md) | Map profile files, override precedence, reconnect and missing keys.
C02 | Core / Player lifecycle and storage | P1 H | — | Compare save, death, disconnect, restart and profile migration across modules.
C03 | Core / Conditions and spawning | P1 H | — | Test nested conditions, skill and perk predicates, timeouts, points and invalid selectors.
C04 | Core / Areas and protection | P1 H | — | Trace entry, overlap, immunity and exit for psi, XP and radiation areas.
C05 | Core / Recipes and crafting | P2 M | — | Resolve custom ingredients, output, cancellation and skill gates.
C06 | Core / Food, liquids and survival | P2 H | — | Compare transfer, nutrition and temperature hooks with each optional module.
C07 | Core / Inspection, books and inventory | P2 M | — | Map item text, reading, badges and cargo display to localized data.
C08 | Core / Entity and world infrastructure | P2 H | — | Separate shared callbacks from active vehicle, animal, time and underground effects.
C09 | Core / UI and network services | P3 M | — | Document menu registration, XML errors and server versus client ownership.
M01 | Medicine / Infection and sterility | P1 H | [record](../research/infection-sterility.md) | W01 owns exposure and prevention.
M02 | Medicine / Drugs and consumables | P1 H | [record](../data/medical-items.raw.json) | W02 owns dosing, side effects and variants.
M03 | Medicine / Conditions, injuries and HUD | P1 H | [record](../data/medical-conditions.json) | W03 owns symptoms, sleep, mind, disease and injury state transitions.
M04 | Medicine / Procedures and tools | P1 H | [record](../research/surgery-equipment-resources.md) | W04 owns reusable equipment, tests and procedure costs.
M05 | Medicine / Blood and fluids | P1 H | [record](../ROADMAP.md) | W05 owns vanilla comparison and compatibility.
M06 | Medicine / Environmental hazards and equipment | P2 H | — | Map zone sources, masks, filters, clothing and protection to W03 states.
M07 | Medicine / Vanilla replacements and distribution | P2 H | — | Compare vanilla edits, sound and visual settings, trader lists and optional economy packs against W02 IDs.
S01 | Skills / Progression, perks and books | P1 H | [record](../ROADMAP.md) | W06 owns eight local definitions plus Medicine immunity and medicine, XP, costs and resets.
S02 | Skills / Survival and gathering actions | P2 H | — | Index fishing, trapping, farming, hunting, fire, crafting and stash actions against W06 IDs.
S03 | Skills / Movement, combat and perception | P2 H | — | Map melee, stealth, stamina, damage and gear hooks to W06 outputs.
S04 | Skills / Experience areas and interface | P2 M | — | Check area registration, tooltip rounding and displayed versus awarded XP.
R01 | Radiation / Exposure and protection | P1 H | — | Compare rain, zone power, shielding and filter consumption.
R02 | Radiation / Contamination transfer | P1 H | — | Test parent cargo, nearby objects, food, vehicles, animals and harvested organs.
R03 | Radiation / Dose and recovery | P1 H | — | Trace buffer, disease, immunity XP, symptoms and medicine integration with W02 and W03.
R04 | Radiation / Detection and artifacts | P2 M | — | Compare four meters, readings, power and artifact effects. Verify spawn availability.
R05 | Radiation / Cleaning and containment | P2 H | — | Test tent liquid use, washing, containers and player decontamination separately.
R06 | Radiation / External item exceptions | P3 M | — | Compare guarded item overrides with each external mod present and absent.
T01 | StartScreen / Character creation and safety | P1 H | — | Trace rules, name uniqueness, faces, active protections, overview and deletion.
T02 | StartScreen / Starting gear and skills | P1 H | — | Test budgets, conditions, equipment placement and stat initialization with Medicine and Skills.
T03 | StartScreen / Map selection and respawn objects | P1 H | — | Validate eight map templates, ownership, cooldowns and fallback spawn.
T04 | StartScreen / Souls and lifespan | P2 H | — | Trace kill and survival rewards, death costs and deletion settings.
T05 | StartScreen / Passports | P2 M | — | Check issuance, uniqueness, displayed identity and replacement.
T06 | StartScreen / External spawn integrations | P2 H | — | Test guarded spawn, naming and retained gear paths separately.
P01 | PartyMod / Friend lifecycle | P2 M | — | Test proximity, acceptance, removal, death and persistence in TerjeParty.dat.
P02 | PartyMod / HUD and map markers | P2 M | — | Check Config.json, distance cutoff, visibility and VanillaPlusPlusMap support.
D01 | DeathMatch / Arena and mission | P2 H | — | Map trails, zone scaling, gas, regeneration, respawn and mission economy restrictions.
D02 | DeathMatch / Shop and ranking | P2 H | — | Verify presets, purchases, kill feed, XP, cash, rank and database expiry.
A01 | CompatibilityCOT / Community Online Tools | P2 M | — | Test healing, ESP, spawning and admin actions per installed module.
A02 | CompatibilityVPP / VPP Admin Tools | P2 M | — | Compare permissions, heal and menu callbacks with each optional module.
E01 | Electronics (IN PROGRESS) / Gadget framework | P3 H | — | Check PDA and laptop activation, battery, persistence, sound and storage asset registration.
E02 | Electronics (IN PROGRESS) / Software and widgets | P3 H | — | Classify every app and widget by registration, launch and functional behavior. Keep placeholders unpublished.

## Validation and limits

Checked the untruncated pinned Git tree, all 42 module config.cpp files and their addon arrays, 549 script paths, 40 unique assignments and 156 source references including reuse. All ten directories have assignments. Baseline links resolve. selectedHooks indexes sampled implementation overrides, including third-party and shared classes. It is not an exhaustive method list. On revision changes compare patches, configuration paths, script counts and hook bodies, then revisit affected IDs. No live DayZ, server profile or load-order tests were performed.

Run `python tools/validate-module-inventory.py PATH_TO_TERJEMODS` from the wiki root with a Git checkout of the locked revision. The check reads committed upstream objects.
