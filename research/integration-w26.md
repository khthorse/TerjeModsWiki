# W26 integration and QA

Baseline c8e368b after the W01–W12 research merges and sleep link fixes. All eight PRs were open at review. Compared branch deltas against their merge bases and checked current main for existing data, skill formulas, catalogue links, sleep and pharmacology behavior. This is a compatible subset. Only the selected combination was tested end to end.

## Decision matrix

All eight submissions target [the locked Terje revision](source-lock.json). Head IDs identify the exact reviews even if branches move. Evidence is static unless explicitly qualified.

| Worker and PR | Head | Selection, evidence and compatibility | Tests and remaining risk |
|---|---|---|---|
| W13 #14 | fc7e33e | Keep [inventory](crafting.md), extractor, class lookup and optional XML overlay. Separate registration from declarations and output names. | Rebuilt from both pins. Tests cover inheritance, removal, skill gates and XML. Dynamic registrations need server files. |
| W14 #13 | cb0f06e | Keep [comparisons](vanilla-differences.md), guide, reviewed references and candidate scanner. Match W13 by class. | Source anchors and cross-dataset join pass. Scanner candidates remain leads. |
| W15 #16 | dd59cf9 | Keep [115 symbol annotations](settings-annotations.json) as research. Its JS scanner and single inventory overlap the existing medicine file. Prefer #18 to avoid maintaining two loaders. | Symbol join passes. Retain scanner mutation, committed-object, seasonal context and profile round-trip cases for migration before retirement. |
| W15 #18 | e9e163c | Keep [Python extraction and browser profile API](server-profiles.md). Two disjoint files retain the 295 medicine keys and add 332 others with ownership and references. | Pinned regeneration, duplicate rejection, numeric parsing, gates and provenance tested. Verify engine coercion and reload behavior. |
| W16 #15 | 85a7a77 | Keep [private extraction findings and fingerprints](drink-extraction.md). Separate snapshot API would duplicate #19. Its local game inputs are unavailable here. | Preserve hash guard, Asset Studio discovery and private sample cases for porting. Local extraction alone cannot establish server parity. |
| W16 #19 | fe879b9 | Keep [shared package](config-resolution.md), provenance and semantic diff. Reproducible with mod alone, explicit incomplete parents. | Nine examples reproduced byte for byte. Nested overrides, cycles, ambiguity and unsupported units tested. Partial config language coverage. |
| W20 #17 | 411848b | Keep [runtime audit](treatment-audit.md). Its model-level preview and broader treatment engine would create two timer implementations alongside #20. | Preserve revival, illness-specific progression, worsening radiation and route fixture cases for migration. No claim of full disease simulation. |
| W20 #20 | 6da88be | Keep [timeline](treatment-simulation.md), actor adapter and poisoning UI. One timer implementation in treatment.mjs re-exported by model.mjs keeps existing callers working. | Original pharmacology tests unchanged. Timer, shock, wound, sleep, blood and actor tests plus Chromium checks. Exposure is an input and clocks are nominal. |

Use the original PR heads for deferred fixtures. Leave them open until reconciliation. After merge, mark #13, #14, #18, #19 and #20 incorporated after checking for newer commits. Track the outstanding cases on #15, #16 and #17 before maintainers close them as superseded. Avoid merging overlapping engines.

## Independent checks and interfaces

- [Crafting](../data/crafting.json) and comparisons use DayZ-Script-Diff 806f1085c4f350b96ea2adfb314d16738f634659. In scripts/4_world/classes/recipes/recipes/pluginrecipesmanagerbase.c lines 36–37 and 45–48 bait and arrow calls are commented. The two bait IDs have no inventory record. Both arrow definitions lack registration. TerjeSkills/Scripts/4_World/Classes/Recipes/CraftFishingSkill.c applies fish:craftsman to both hooks, default tier I subject to bypass and perk settings. TerjeCore PluginRecipesManager.c:102 registers custom recipes dynamically. Keep the unsupported wooden crate name expression unresolved.
- Sleep consumption evidence retains e3dda95b2b9730bdc0dba931abb35304b484bbfc. TerjeMedicine/Drinks/config.cpp:19–98 declares the hidden parent and five variants. The mod scan stops at SodaCan_ColorBase. The local-Dec20 extraction reports 330 ml and an absent mask. Zero-mask routing is an inference. Config examples carry declaring class, source and status. Integration tests check both drink properties against the shared catalogue. Full medical provenance migration remains open.
- TerjeCore/Scripts/4_World/Plugins/PluginTerjeSettings.c:72–93 trims, skips comments and splits at the first equals and semicolon. Use serverSettings(...datasets).select(profile), then treatmentSettings(selection). Pass its settings into simulateTreatment only when non-null. Preserve evidence and verified alongside results. Null indicates a disabled module. Missing keys in a profile assume defaults. Medicine.PosionEnabled preserves the actual spelling. No uploaded server data or automatic character selection.
- In TerjeMedicine/Scripts/4_World/Classes, TerjeConsumableEffects.c and TerjePlayerStats.c distinguish duration, strength and overdose. Weaker treatment can still add load. TerjeModifiers/TerjePlayerModifierOverdose.c decays with patient immunity/intoxicres before strict checks above 2 with shock above 50 and damage above 3. Poison uses the integer level before decay, including a hidden tier below 1. Sepsis growth scales with clamped 1 minus immunity, minimum 0.2. Keep operator surgery perks separate from patient pharmacology. See the two W20 traces for tick limitations.
- Resolved the build manifest conflict by packaging both browser modules. Replaced the deployment test allowlist with the full glob. No asset changes.

## Local validation

Node 24 and Python 3.12. Main passed both syntax checks, 29 workflow Node tests, 13 Python tests, skillbook check and build. Full Node discovery passed 33 and failed loading pharmacology.test.mjs because previewTimer was missing.

Integrated validation passed node --check for app and skill-pages, node --test tests/*.test.mjs (66, or 67 with TERJE_ROOT and DAYZ_ROOT), python -m unittest discover -s tests (27), python scripts/sync_skillbooks.py --check and python scripts/build_site.py. Rechecked 627 settings, 163 recipes and config examples. Checked file signatures for 507 PNGs and 191 GLBs. Chromium tests/smoke_treatment.py exercised home, catalogue, detail, sleep, procedures, skills, character, planner and poisoning at 1280 and 390 pixels, with severity, medicine, volume and surgery changes. No page errors or failed HTTP responses observed. This samples navigation and does not certify every link, model rendering, live DayZ behavior or Pages deployment.

Next verify the target game build and loader, migrate outstanding regression cases, then connect profile and catalogue evidence to more calculators before publishing broader recipe and comparison views.
