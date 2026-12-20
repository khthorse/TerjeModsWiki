# Development roadmap

## Phase 1 — Research foundation
- [x] Establish project name, motivation and scope.
- [x] Locate upstream source and review licensing.
- [x] Pin upstream revision and define evidence conventions.
- [ ] Inventory upstream medicine configurations, localization and scripts.
- [ ] Inventory all condition and HUD icon implementations.

## Phase 2 — Medical knowledge base
- [ ] Resolve item inheritance and extract medicines and equipment.
- [ ] Trace effect application, duration, strength, stacking and adverse effects.
- [ ] Document conditions, stages, symptoms, causes, treatment and prevention.
- [ ] Cross-link treatments and conditions; validate references and unknowns.
- [ ] Verify DayZ and TerjeMods blood transfusion compatibility and adverse effects; build an ABO/Rh donor-to-recipient table and interactive blood-type lookup for donors and recipients.
- [ ] Establish multi-condition rules before implementing symptom checker.

## Phase 3 — Skills
- [ ] Extract all skills, perks, tiers, costs and unlock levels.
- [ ] Trace actual modifier formulas and experience gains.
- [ ] Document progression and practical priorities for general, winter, combat and medic playstyles.

## Phase 4 — Website
- [ ] Build responsive static interface with Learn, Quick Lookup and Explore.
- [ ] Implement search, filters, detail links, skill planner and verified symptom rules.
- [ ] Test mobile, desktop and offline distribution.
- [ ] Verify GitHub Pages deployment via a tested custom Actions workflow.
- [ ] Confirm the published site loads on desktop and mobile.
- [ ] Automate licensed thumbnail rendering, HUD sprite extraction and interactive GLB previews; review generated assets before publication.

## Phase 5 — Server profiles and maintenance
- [ ] Verify IntenZ-specific configuration where available.
- [ ] Compare upstream revisions and flag affected entries.
- [ ] Automate schema validation and publishing checks.

## Phase 6 — Character profiles and personalized recommendations (future)
- [ ] Design a versioned, portable character profile model: selected server, map and in-game season, skill levels, purchased perks, available points, playstyle and optional character status/inventory.
- [ ] Let players enter and update their character stats manually, with multiple named profiles.
- [ ] Start with local browser storage and JSON import/export; no account required.
- [ ] Connect profiles to calculators, skill planner, equipment comparisons and contextual recommendations based on verified mechanics.
- [ ] Model map and season context, including IntenZ summer, autumn and winter; verify environmental settings and allow manual selection or unknown season.
- [ ] Explain why each recommendation is relevant, show requirements and tradeoffs, and distinguish server-verified values from assumptions.
- [ ] Explore cross-device synchronization and accounts only if useful; evaluate a backend, privacy and access controls at that stage.
- [ ] Explore authorized server integrations only if server owners provide a supported interface. Never assume access to live character data.

GitHub Pages remains the initial hosting platform. Local profiles and client-side recommendations can work without a backend. This phase is deferred until the core knowledge base and tools are reliable.

Completion means verified coverage, not merely a populated page. Unknowns remain visible.


## Detailed medical content backlog

The medical work is intentionally split into research, short-form quick lookup, long-form guides and interactive tools. Track the detailed checklist in [Medical content and tools backlog](research/medical-content-backlog.md). It explicitly covers medicine effects and adverse effects, condition explanations and treatment, ampoule/syringe and injector administration, gloves and disinfection, infection-risk research and calculators. The existing surgery calculator and limited treatment panel are foundations, not completion.

## Suite coverage beyond medicine and skills

- [x] Inventory module patches, source locations and research ownership in the [W07 assignment queue](research/module-inventory.md).
- [ ] Verify shared Core settings, persistence, conditions, crafting and areas.
- [ ] Document radiation, character creation, respawns, souls and passports.
- [ ] Cover PartyMod, DeathMatch and optional admin and spawn integrations.
- [ ] Audit unfinished Electronics before listing usable devices or apps.

## Current asset studio work (TerjeMods first)

- [x] Batch custom item renders and local thumbnail review.
- [x] Independent GLB approval and browser alpha correction (maintainer tested).
- [ ] Correct roll in a stationary 3D viewport; preserve numeric angles, polar limits, shared model orientations and saved decisions.
- [ ] Match initial wiki 3D view to approved thumbnail, including roll.
- [ ] Inspect named selections and visual geometry; allow manual visibility and saved appearance states.
- [ ] Generate independent PNG/GLB pairs for alternative states; optionally combine state thumbnails.
- [ ] Support reusable appearance profiles and manual presentation choices; do not infer in-game states from geometry alone.
- [ ] Resolve mixed vanilla/mod textures and inherited models, including the hemostatic bandage material issue.
- [ ] Add reviewed asset staging, selective regeneration and dependency-based invalidation.
- [ ] Investigate modular equipment presentation and proxy resolution later; distinguish chosen presentation from actual default item configuration.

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
