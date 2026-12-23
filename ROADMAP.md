# Development roadmap

Start with the [coverage matrix, validation record and prioritized issue proposal](research/project-backlog.md) at main 9707a5e. The dispatch order there supersedes the historical queue below. Checked items cover the named milestone only. Runtime and publication require separate evidence.

1. Expose recipes, comparisons, lifecycle and environmental research. Validate current characters and add local server selection before the poison and surgery pilot.
2. Verify medical evidence and build linked guides and tools. Preserve [existing regression ownership](research/project-backlog.md#dispatch-order).
3. Continue Asset Studio, monitoring and operational validation, then remaining module coverage. Broader vanilla and map work stays deferred.

Issue #45 configuration phase L01: [reviewed local facts](research/config-resolution.md#l01-first-configuration-phase-issue-45) now cover flare energy, sewing stock, match/lighter capacities, drill variants and bowl quantity absence. Matching runtime observations and server provenance remain open.

## Phase 1 — Research foundation
- [x] Establish project name, motivation and scope.
- [x] Locate upstream source and review licensing.
- [x] Pin upstream revision and define evidence conventions.
- [x] Establish the first medicine configuration, localization and script inventory.
- [ ] Complete inherited provenance and unresolved routes (MED1).
- [x] Index initial conditions, injuries and HUD records with [notifier evidence](research/hud-notifiers.md).
- [ ] Verify remaining mappings, overlaps and runtime presentation (MED2–3, MED7).

## Phase 2 — Medical knowledge base
- [x] Extract initial medicines and equipment with partial inheritance. Track missing parents under MED1.
- [x] Trace initial duration, strength, stacking and adverse effects in the [treatment audit](research/treatment-audit.md).
- [ ] Verify remaining interactions and expand recovery and overdose coverage (MED2, MED6).
- [ ] Document conditions, stages, symptoms, causes, treatment and prevention.
- [ ] Cross-link treatments and conditions; validate references and unknowns.
- [x] Trace [blood compatibility and reactions](research/blood-transfusion.md) and test the 64 ABO/Rh pairs.
- [ ] Add bidirectional blood lookup and check live interactions (MED4, MED2).
- [ ] Establish multi-condition rules before implementing symptom checker.

## Phase 3 — Skills
- [x] Extract all skills, perks, tiers, costs and unlock levels (W06: 10 skills, 121 perks including optional Radiation).
- [x] Record static modifier operations and XP sources (W06); runtime and server-specific gaps remain.
- [x] Implement initial searchable skill encyclopedia and local default progression planner.
- [ ] Validate profile persistence, point budget and active-tier rules against runtime; add versioned import/export and server configuration provenance.
- [ ] Require verified operator/patient profile inputs and modifier adapters before expanding medical calculators.
- [ ] Document progression and practical priorities for general, winter, combat and medic playstyles.

## Phase 4 — Website
- [x] Implement responsive guides, quick lookup and detail pages. Nine routes sampled at two widths.
- [x] Implement catalogue search, filters, detail links and skill planner.
- [ ] Extend search to recipes and add only verified symptom rules (WEB1, MED7).
- [ ] Test mobile, desktop and offline distribution.
- [x] Confirm [successful release workflow and Pages deployment](https://github.com/khthorse/TerjeModsWiki/actions/runs/51021129966).
- [ ] Confirm the published site loads on desktop and mobile.
- [x] Implement reviewed item renders, HUD extraction and GLB previews for supported assets. See remaining studio work below.

## Phase 5 — Server profiles and maintenance
- [ ] Verify IntenZ-specific configuration where available.
- [ ] Compare upstream revisions and flag affected entries.
- [x] Validate selected data, links and public packaging in deployment CI.
- [ ] Extend drift and source checks to pinned inputs (QA1, UP1).

## Phase 6 — Character profiles and personalized recommendations

- [x] Store one current character and a separate planner locally. Keep preview storage isolated.
- [ ] Design a versioned, portable character profile model: selected server, map and in-game season, skill levels, purchased perks, available points, playstyle and optional character status/inventory.
- [ ] Let players enter and update their character stats manually, with multiple named profiles.
- [ ] Add versioned local JSON import/export with validation (CHR2).
- [ ] Connect profiles to calculators, skill planner, equipment comparisons and contextual recommendations based on verified mechanics.
- [ ] Model map and season context, including IntenZ summer, autumn and winter; verify environmental settings and allow manual selection or unknown season.
- [ ] Explain why each recommendation is relevant, show requirements and tradeoffs, and distinguish server-verified values from assumptions.
- [ ] Explore cross-device synchronization and accounts only if useful; evaluate a backend, privacy and access controls at that stage.
- [ ] Explore authorized server integrations only if server owners provide a supported interface. Never assume access to live character data.

GitHub Pages hosts stable releases. Defer broad recommendations until the core knowledge base and tools are reliable.

Completion means verified coverage, not merely a populated page. Unknowns remain visible.


## Detailed medical content backlog

The medical work is intentionally split into research, short-form quick lookup, long-form guides and interactive tools. Track the detailed checklist in [Medical content and tools backlog](research/medical-content-backlog.md). It explicitly covers medicine effects and adverse effects, condition explanations and treatment, ampoule/syringe and injector administration, gloves and disinfection, infection-risk research and calculators. The existing surgery calculator and limited treatment panel are foundations, not completion.

## Suite coverage beyond medicine and skills

- [x] Inventory module patches, source locations and research ownership in the [W07 assignment queue](research/module-inventory.md).
- [ ] Verify shared Core settings, persistence, conditions, crafting and areas.
- [x] Document radiation, creation, respawns, souls and passports in W21 and W23 research.
- [ ] Publish the remaining guide content and verify live behavior (WEB2–3, RUN1–2).
- [ ] Cover PartyMod, DeathMatch and optional admin and spawn integrations.
- [ ] Audit unfinished Electronics before listing usable devices or apps.

## Current asset studio work (TerjeMods first)

- [x] Batch custom item renders and local thumbnail review.
- [x] Independent GLB approval and browser alpha correction (maintainer tested).
- [x] Correct roll in a stationary 3D viewport (maintainer tested); preserve numeric angles, polar limits, shared model orientations and saved decisions.
- [ ] Match initial wiki 3D view to approved thumbnail, including roll.
- [ ] Inspect named selections and visual geometry; allow manual visibility and saved appearance states.
- [ ] Generate independent PNG/GLB pairs for alternative states; optionally combine state thumbnails.
- [ ] Support reusable appearance profiles and manual presentation choices; do not infer in-game states from geometry alone.
- [x] Resolve explicit vanilla textures/materials on custom geometry; hemostatic bandage verified by maintainer.
- [x] Resolve vanilla geometry with texture overrides for reviewed ampoule and injector examples. See [asset evidence](research/project-backlog.md#decisions-behind-the-ratings).
- [x] Stage reviewed pairs and support partial batch regeneration.
- [ ] Invalidate stale dependencies and test publication gates (AST2).
- [ ] Investigate modular equipment presentation and proxy resolution later; distinguish chosen presentation from actual default item configuration.

## Reusable DayZ Asset Studio — architecture requirement

TerjeMods is the first project profile, not a dependency of the reusable toolkit. Extend the existing working pipeline incrementally; preserve saved reviews, orientations and render outputs.

- [ ] Introduce versioned project profiles for local extracted game data, mod directories and pinned Git sources; support multiple source roots and explicit dependency precedence.
- [ ] Separate source adapters, config/inheritance parsing, asset resolution, discovery, render planning, rendering, review, appearance storage and export. Keep TerjeMods catalog integration in an adapter.
- [ ] Implement a source-driven Batch Render Manager that lists unrendered as well as rendered assets, with search, source/module/category/status filters, individual selection, select matching/missing, device, samples and resolution. Show the job count before rendering; partial batches must preserve other manifest entries.
- [ ] Keep project workspaces and approvals isolated. Use portable, versioned appearance profiles keyed to geometry identity and source fingerprints; permit deliberate reuse across projects without treating stale approvals as valid.
- [ ] Support manual component visibility, named states, texture variants, attachment presentation and preferred camera settings; preserve source evidence and distinguish presentation from gameplay.
- [ ] Group related visual variants and states beneath one wiki item without losing class-specific gameplay differences. Provide selectable thumbnails and 3D appearances, primary appearance choice, optional grid hover slideshow and accessible mobile/keyboard alternatives.
- [ ] Separate generic local export from wiki-specific staging; retain independent PNG/GLB hash approvals and enforce source-dependent publication permissions. No automatic publication.
- [ ] Maintain setup, usage, configuration and migration documentation alongside implementation. Add regression tests for source isolation, partial manifest updates, appearance reuse and export gates.
- [ ] Consider standalone distribution only after the reusable interfaces are proven with TerjeMods and another project.

## Deferred expansion — broader DayZ encyclopedia

Finish a functional TerjeMods wiki and asset studio first. Expand the same structured data and website architecture later rather than starting a competing database.

- [ ] Import versioned vanilla DayZ item classes, inheritance, physical properties, crafting and verified gameplay mechanics.
- [ ] Prioritize item persistence: configured lifetime, cleanup conditions, reset behavior, ruined/buried/container distinctions where supported by evidence. A configured lifetime is not a guaranteed safe storage duration.
- [ ] Compare default economy settings for official maps (Chernarus, Livonia, Sakhal and others as available), Namalsk and community maps with accessible and permitted source files.
- [ ] Extract loot categories, tiers, usage, spawn quantities, building and event locations from mission economy sources (types.xml, mapgroupproto.xml, mapgrouppos.xml, events.xml, cfgeventspawns.xml, cfgspawnabletypes.xml, cfglimitsdefinition.xml, globals.xml and related files).
- [ ] Build searchable item and persistence comparisons, followed by map-based potential loot location tools where data permits.
- [ ] Retain version history and automatically flag lifetime, economy, availability and mechanics changes; record source revision, map and configuration context.
- [ ] Separate vanilla defaults, map defaults, mod defaults and optional server overrides. Do not present default values as verified live server settings.
- [ ] Support voluntary server administrator configuration imports and community profiles later; do not depend on community participation or assume access to private server configurations.
- [ ] Reuse asset review tools for multiple appearances and manually curated presentation profiles. Keep extracted vanilla assets private unless publication rights are established; verify community source and asset permissions separately.

This is a future scope decision, not a claim that every map or server configuration is available. Namalsk backpack lifetime changes remain an example motivating the feature, not a verified historical finding.

## Skills integration update

- [x] Merge W09–W12 research.
- [x] Add beginner guides, detailed training tables and skillbook requirements.
- [x] Separate active character entry from purchase planning.
- [ ] Validate active character storage and add multiple profiles/import/export.
- [x] Extract and approve skill/perk sprites before publishing.
- [x] Test selected skill formulas and treatment actor adapters.
- [ ] Integrate verified role-specific inputs in the calculator UI (CAL1).


## Agreed implementation priorities (2026-12-20)

Historical plan retained for context. W12 assets and the initial W13–16 passes landed. See the current proposal above for sequencing.

1. Stabilize CI and deployment.
2. Extract, review and publish original skill/perk icons (W12); render skillbook thumbnails and GLBs through the existing asset studio.
3. Resolve coma/knockout presentation; use a clearly labeled editorial shock/heartbeat fallback if no genuine dedicated sprite exists.
4. Reorganize navigation with a reusable section registry, preserving existing routes: Overview, Guides, Medicine (items, conditions, status icons, procedures), Skills & perks (encyclopedia, training, books, planner), Survival (crafting, equipment, environment), Radiation, Electronics (devices, applications, mechanics; in development until verified), My Character, Server Profiles, Calculators, What's New.
5. Build bidirectional crafting search from W13–14. Both hooks require Fishing Craftsman I by default, subject to bypass and disabled perks.
6. Expand shared extraction and revision-comparison tools; use GitHub Actions daily and manual checks for upstream changes, produce reviewable reports/PRs, never silently publish unverified runtime changes.
7. Extract registered server settings and support local browser imports of TerjeSettings category .cfg files, plus separately researched XML formats; preserve defaults, explicit overrides, unknowns and source versions. Calculators consume verified mechanics + selected server settings + character inputs.
8. Build reusable economy and persistence extraction, prioritizing searchable item stats, configured lifetime and practical ground/container/buried/ruined cleanup behavior, refresh triggers, restart and proximity effects. Never promise an exact despawn countdown from lifetime alone. Support map/mod/server precedence and provenance.
9. Extend module coverage. Later reuse the same tools for an independent vanilla DayZ and community-map wiki.

## Research queue after W12

W13–16 have [integrated first passes](research/integration-w26.md). W17–18 remain deferred. W19 has comparison primitives but no scheduled monitor.

- W13: crafting inventory, registration, ingredients, results, consumption, tool wear, duration, XP, skill gates and custom recipes.
- W14: systematic vanilla-vs-TerjeMods differences, including removed/modified/added recipes and survival mechanics; player guide Coming from Vanilla DayZ.
- W15: registered settings extraction and exact .cfg loader/import semantics.
- W16: reusable config parser, inheritance and dependency resolution; extend existing tools.
- W17: item lifetime and persistence runtime evidence, including wheels and backpacks left on ground.
- W18: Central Economy XML extraction, map overlays and effective server configuration.
- W19: upstream change detection, dependency invalidation and review workflow.

Each assignment delivers written evidence, structured data, reusable extraction where possible, tests and explicit unknowns. Reuse existing asset pipeline, skill extractor, catalog and site components. Source lock changes require review. See research/hud-notifiers.md for a worked example of written evidence. Future vanilla and map projects remain deferred until TerjeMods is functional.

- [x] Initial W13 inventory and W14 comparisons joined by runtime class and checked against pinned scripts. See [integration review](research/integration-w26.md).

### Navigation implementation

- [x] Implement expandable section registry and preserve existing hash routes.
- [x] Add cross-skill training and skillbook catalogues from existing research datasets, plus medical procedures and radiation entry points.
- [x] Add equipment listing and Coming from Vanilla, food and camp guides.
- [x] Reserve planned routes for crafting, environment, Electronics, server profiles and revision history.
- [ ] Verify navigation on desktop/mobile and replace planned pages as verified datasets become available.

### Skill visual implementation

- [x] Extend W12 audit with PNG extraction, private review and explicit approval staging; integrate published sprite registry in website and build validation.
- [x] Register all 45 skillbooks and add reusable synchronization, detail links and targeted batch rendering support.
- [x] Run extraction and book rendering on the maintainer host; visually approve and commit assets.
- [ ] Validate desktop/mobile display and planner state icons.

### Medical state presentation

- [x] Publish reviewed original skill/perk sprites (267) and all 45 skillbook PNG/GLB pairs; deployment succeeded for both asset commits.
- [x] Resolve coma/knockout wiki symbol separately from genuine HUD sprites; document actual screen text, thresholds, revival methods and setting defaults.
- [ ] Verify desktop/mobile rendering and in-game coma damage interception / finisher attribution.

### Character UI refinement

- [x] Replace single-skill dropdowns in current character and planner with ten independent expandable skill sections, summary counts, original icons, clear tier controls and runtime descriptions.
- [x] Retain distinct existing local-storage profiles and add behavior regression tests for multi-skill editing, unknown/inactive state, optional Radiation and inactive purchased tiers after level loss.
- [ ] Visually check desktop/mobile layout and connect verified formula adapters to selected current-character and server-profile inputs; do not present raw configured values as calculated gameplay results.

### Condition and injury calculator expansion

- [x] Move symptoms and progression above treatment; clarify strength, duration, overdose, applications and harmful effects.
- [x] Add source-backed baseline coverage models for influenza, poisoning, biohazard, rabies, zombie virus, bruises, concussion and zero-buffer radiation; extend mind coverage and reuse sepsis and surgery models.
- [ ] Validate live UI and estimates against runtime observations; extend optional modifiers, accumulated radiation and remaining recovery states (sleep, bandage/suture healing, blood balance, overdose, coma), and distinguish continuous coverage from optimized treatment with natural recovery.
- [ ] Integrate current character, server settings and timing/overdose models without presenting unverified safe dose schedules.

- [x] Add source-backed sleep and energy-drink recovery comparison, volume inputs, item links and stacking rules.
- [x] Record [private extraction evidence](research/drink-extraction.md) for 330 ml and absent mask.
- [ ] Recheck target build, routing, consumption, critical states and character/server inputs (MED2, MED6).

## Integration follow-up

- [x] First configuration resolver, split settings inventory, profile reader and limited treatment timeline. Run all Node tests during deployment.
- [ ] Reproduce private vanilla inheritance on the target build and verify loader conversions, timer ordering and exposure in game.
- [ ] Reconcile alternative regression cases under #26–28. Keep catalogue provenance and new treatment channels separate (MED1, MED6).
- [ ] Connect opt-in server and character inputs with per-value uncertainty (CAL1). Ship static recipe comparisons independently (WEB1).

## Radiation research

- [x] W21 R01–R06 source audit, player guide and tested exposure functions. See [radiation research](research/radiation.md).
- [ ] Check engine timing, stored cargo, shower coverage and optional compatibility on a live server. Connect recovery through W20 and website controls through W26.

## Character lifecycle

- [x] [W23 source audit and player guide](research/character-lifecycle.md) for creation, respawn, progression, souls and passports.
- [ ] Verify engine rounding, interrupted setup, restart saves and optional mod combinations on a test server before publishing server-specific forecasts.

## Survival follow-up

- [x] Trace [survival mechanics](research/survival.md), publish food and camp guides and test local calculations.
- [ ] Join W15 profiles and W16 inherited configs. Verify weather, fuel, clothing and rest traces on a matching server before W26 publishes comparisons. Keep recovery and radiation in W20 and W21.

## Publication architecture

- [x] Separate release-only public deployment from main preview artifact generation; add preview labeling and storage namespaces.
- [ ] Verify release-only Pages environment policy and live rendering. Configure and test iMac private artifact sync, Caddy, DNS and timer (OPS1).
- [ ] Define publication manifests, release metadata, rollback and offline packages. Keep TerjeMods calculators in the wiki; reuse data for future separate vanilla products.
