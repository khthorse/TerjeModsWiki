# Project audit and proposed issue backlog

[Issue #29](https://github.com/khthorse/TerjeModsWiki/issues/29) · [Roadmap](../ROADMAP.md) · [Validation](#validation-record) · [Dispatch order](#dispatch-order)

**The next useful work is to expose reviewed evidence and make calculator inputs explicit.** Players can already read about crafting changes, enter skill levels and estimate recovery. They cannot look up a recipe by ingredient or apply a selected server profile to the poisoning estimate. Reuse the existing models and IDs. Keep unverified effects out of calculated totals.

## Baseline and release boundary

Audited origin/main `9707a5e76dacfc10a05db3b63a9786406e023e85b6665ba40f18308d91e61a6b`. [PR #25](https://github.com/khthorse/TerjeModsWiki/pull/25) combined #21–24. [W26](integration-w26.md) records selected work from closed #13–20 at d5120813. Its instructions about still-open submissions describe that earlier review. No open PRs at baseline. Preserve reviewed heads and use the three existing issues below.

- [TerjeMods lock](source-lock.json) `e924a028ac68bd433786c4394ee5ec4759998984`. [Evidence labels](README.md#evidence-labels) apply throughout. A traced default can be configurable. No IntenZ build or settings verified here.
- [Crafting](crafting.md), comparisons and [blood](blood-transfusion.md) reference DayZ-Script-Diff `806f1085c4f350b96ea2adfb314d16738f634659`. Sleep consumption retains `e3dda95b2b9730bdc0dba931abb35304b484bbfc`. The [private configuration sample](drink-extraction.md) has separate fingerprints and unknown build parity.
- [Main validation](https://github.com/khthorse/TerjeModsWiki/actions/runs/51023937488) produces a private preview artifact. [Release build and deploy](https://github.com/khthorse/TerjeModsWiki/actions/runs/51021129966) succeeded at `df71b579f8e431cc1ae35fdd1831a5e1314b945a6afcc408f82d24aa7b2cee6d`. Compared with `git diff df71b57..9707a5e`. **Stable** below means present in that release source, **main** means subsequent code or content, **—** means no corresponding public feature. Live devices, environment restrictions and iMac operation still need maintainer checks.

## Coverage matrix

Read each row independently across columns. [W07](module-inventory.md) and [its index](../data/module-inventory.json) cover ten directories and 40 assignments. Inventory records identify leads. File names below refer to [data](../data/), [website](../website/) and [tests](../tests/). Test names identify sampled coverage. See [build allowlists](../scripts/build_site.py) and [router, paths and section registry](../website/app.mjs) for the publication boundary.

| Area and evidence | Structured coverage | Player experience on main | Automation | Manual or runtime gap | Release |
|---|---|---|---|---|---|
| Core C01–06 [settings](server-profiles.md), [lifecycle](character-lifecycle.md), [survival](survival.md) | Partial save, condition, food and recipe rules across module files | Selected guides, no general area model | test_character_lifecycle, survival, crafting | Save order, nested predicates, overlapping areas | main guides |
| Core C07–09 | W07 leads plus book subset | Book reading guidance only | Skill tests, no general callback checks | Inspection, cargo, world and UI/network paths | Stable books |
| Medicine M02/07 [catalogue](medical-encyclopedia.md) | 186 catalogue rows including 45 books, 83 medical subset, partial inherited fields | Search, variants, item effects and adverse effects | test_enrich_medical, pharmacology | Actual amounts, distribution and vanilla overrides | Stable catalogue |
| M03 [conditions](conditions-symptoms.md), [HUD](hud-notifiers.md) | 11 conditions, 10 injuries, 40 icon records | Stage and treatment pages, editorial coma symbol | test_conditions, website-model | Combined symptoms, coma interception and attribution | Stable base |
| M01/04 [sterility](infection-sterility.md), [tools](equipment-surgery.md) | infection-defaults, 5 surgery tools, 3 procedure records | Surgery estimates, no full glove, syringe or cumulative risk workflow | infection-model separately, website-model | Tool depletion, independent rolls, glove transitions | Stable surgery |
| M05 [transfusion](blood-transfusion.md) | blood-compatibility.json in research | No donor/recipient lookup | test-blood separately | Interruptions and agent transfer | — |
| [Treatment](treatment-simulation.md) and [recovery](medical-recovery-calculators.md) | Shared timers, skill interactions and item routes | Continuous coverage, sepsis, surgery, sleep by ml, zero-buffer radiation. Poison compares natural vs one application over 1,800 s | treatment, pharmacology, browser smoke | Tick order, overdose, revival, consumption and critical sleep | Stable panels, main poison timeline |
| Skills S01 [progression](skills-progression.md), [formulas](skill-modifier-formulas.md) | 10 skills, 121 perks, 146 formula records, 45 books | Encyclopedia, training, books and purchase planner | skill-formulas, skillbook sync | Tier activation, point budget and rounding | Stable |
| [Current character](medical-skill-interactions.md) | 51 interaction records, separate local character and plan | Single active editor, no portable profiles or automatic calculator input | character-pages, site-edition | Level loss, invalid saves, cross-device presentation | Stable editor, main preview isolation |
| [Server profiles](server-profiles.md) and [resolver](config-resolution.md) | 295 medicine + 332 other keys, 115 annotations, nine config examples | Local reader API, planned profile route, calculators use defaults | server-settings, integration, test_settings, test_dayz_config | Coercion, reload, seasonal context and private parents | main API, — UI |
| C05/S02 [crafting](crafting.md) and [differences](vanilla-differences.md) | 163 recipe rows, 63 comparison entries, separate scanner leads | Coming from Vanilla guide, planned crafting route | crafting, test_crafting_xml, vanilla-differences | Dynamic XML registrations and cancellation | main guide |
| C06/M06/S02–04 [survival](survival.md) | survival.json and survival.mjs | Food and camp guides, equipment listing, planned environment page | survival | Weather, fuel, clothing, load and XP areas | Stable equipment, main guides |
| Radiation R01–06 [exposure](radiation.md) | radiation.json and research/radiation.mjs | Badge, condition and Immunity links only on radiation landing page | radiation | Buffer, cargo, showers, optional item guards | Stable landing, — exposure tool |
| StartScreen T01–06 [character guide](character-guide.md) | start-screen.raw and character-lifecycle | Repository guide only, distinct from skill editor | test_character_lifecycle | Spawn interruptions, souls, passports, restart and optional mods | — |
| PartyMod P01–02 / DeathMatch D01–02 | W07 PluginTerjeParty and DM_ServerSettings leads | No module guides | Inventory only | Invite persistence, markers, CF mission, shop and ranks | — |
| CompatibilityCOT A01 / VPP A02 | W07 Exec_Heal and VPPHealPlayer leads | No admin guide | Inventory only | Permissions and state reset differences | — |
| Electronics E01–02 | TerjeGadgetBase and widget leads | Planned routes | Inventory only | Prove reachable devices and apps | — |
| Navigation, search and offline | Section registry, five beginner guides | Hash routes, item/variant, condition, icon and skill search. No guide full-text search or offline package | Nine-route smoke | Physical devices, keyboard, disconnected reload | Stable shell, main adds three guides |
| [Assets](asset-pipeline.md) and [skill visuals](skill-visuals.md) | 10 appearance groups, 182/186 catalogue rows with verified pairs, 267 skill sprites | Variant controls, thumbnails and 3D views including all books | test_asset_batch, test_asset_review_javascript, test_stage_codeine, build | Reviewed examples exist. Roll parity, rights and new states need local review | Stable approved assets |
| [Maintenance](deployment.md) and upstream monitoring | Lock, semantic config diff and candidate scanner | Planned What's New, no daily workflow | deploy.yml, site-edition, test_prepare_preview | Host sync, rollback, live Pages | Stable deploy, main preview |

### Decisions behind the ratings

- The build validates eight datasets and copies 16 public JSON files. The app loads 13. Both settings files and skill-formulas are packaged but absent from its startup list. The survival helper, radiation model, lifecycle data, medical-procedures, crafting and comparison tables are outside the site allowlist. Guide prose in beginner-guides is independently available.
- [W26 source anchors](integration-w26.md#independent-checks-and-interfaces) resolve the hook question. CraftFishingSkill.c gates **both** hooks on Fishing Craftsman I by default. Bypass and disabled perks change the result. Arrow declarations lack registration. Keep candidate matches and unresolved output names separate from usable recipes.
- [Timer audit](treatment-audit.md) and [actor adapter](../website/treatment.mjs) support limited calculations. Stronger active effects can block a weaker effect while overdose still rises. Preserve the strict thresholds above 2 with shock above 50 and above 3 for damage. Do not turn nominal coverage into safe schedules. Separate operator surgery from patient pharmacology and preserve the literal setting key `Medicine.PosionEnabled`.
- [Batch rendering](../tools/asset-pipeline/render_all.py) supports partial merges. [Staging](../tools/asset-pipeline/stage_batch.py) checks independent approvals. See [ampoule](../assets/items/TerjeAmpouleAlcohol/provenance.json) and [injector](../assets/items/TerjeInjectorZivirol/provenance.json) for vanilla geometry with overrides. Neither these examples nor build signature checks establish dependency freshness or visual parity.

## Validation record

Clean locked TerjeMods and vanilla comparison checkouts at the revisions above, available as sibling directories. Cloud Node 24.22.3, Python 3.12.14. Ran all [PR validation commands](../.github/workflows/deploy.yml) from the repository root.

| Command | Result |
|---|---|
| `node --check website/app.mjs` | Passed |
| `node --check website/skill-pages.mjs` | Passed |
| `node --test tests/*.test.mjs` | 80 passed |
| `python -m unittest discover -s tests` | 36 passed |
| `python scripts/sync_skillbooks.py --check` | Synchronized |
| `python scripts/build_site.py` | Validated and assembled dist |
| Extra · `TERJE_ROOT=../TerjeMods DAYZ_ROOT=../dayz29 node --test tests/*.test.mjs` | 81 passed including pinned path, line and candidate replay |
| Extra · `python scripts/extract_settings.py ../TerjeMods --check` | 332 + 295 matched |
| Extra · `python tools/validate-module-inventory.py ../TerjeMods` | 10 modules, 40 assignments passed |
| Extra · `node research/test-blood.mjs` and `node research/infection-model.cjs` | 64 pairs plus reaction checks, 21 infection checks passed |
| Extra · `python tests/smoke_treatment.py` | Playwright/Chromium passed at 1280 and 390 px including poison, sleep and surgery changes |

No failed validation commands. The workflow does not fetch the two source trees or run the extra checks. PRs skip preview labeling, artifact uploads and deployment. No private game extracts, live server, GPU review or iMac available for this audit. The sleep-specific vanilla revision was not replayed. No live visual sign-off inferred from browser automation.

## Dispatch order

Proposal only. The maintainer approves scope, creates issues and assigns workers in GitHub. Use the project workspace for planning and review. Keep durable evidence and decisions in GitHub. Cloud owns public source, synthetic tests and implementation. Local owns restricted inputs, GPU and game sessions. Maintainer owns rights, visual acceptance and release. Share only permitted summaries.

**Existing work, outside the proposed issue count**

- [#26](https://github.com/khthorse/TerjeModsWiki/issues/26) owns #15 fingerprint/hash guards, schema-2 Asset Studio discovery and private resolver regression fixtures.
- [#27](https://github.com/khthorse/TerjeModsWiki/issues/27) owns #16 scanner mutation, committed objects, seasonal context and profile round-trip regressions.
- [#28](https://github.com/khthorse/TerjeModsWiki/issues/28) owns #17 revival, illness progression, worsening radiation and calculator route/browser regression reconciliation.

Use the exact heads in those issues and the selected [W26 interfaces](integration-w26.md). A dependency on one of these issues requires disposition of relevant cases, including documented deferrals. Never silently enable deferred behavior.

**Scheduling.** Start P0 pages and character validation alongside #27 and #28. Reserve the shared router for one integration at a time. Land the server selector before CAL1. Run #26 ahead of local config and asset work. Then queue P1 medical verification and tools, P2 assets and monitoring, and P3 remaining modules. Independent local observations can start once inputs are fixed. Priorities express order, dependencies are explicit gates.

**Maintainer decisions.** Approve the first guide surfaces and poison/surgery pilot, supported server build and allowed evidence, profile schema and override precedence, derivative rights, preview retention and release criteria. Keep accounts, live integrations, standalone studio distribution and W17–18 economy, persistence, vanilla and community-map products deferred pending separate scope approval.

**Suggested labels.** Use one each of `P0`–`P3`, `area:<category>` and `lane:cloud`, `lane:local` or `lane:maintainer`. Categories and lanes below are proposals. No label or issue creation in this audit.

Each row is one proposed issue. Evidence names refer to the matrix sources above or the indicated file. A dash means no prerequisite beyond approval. All cloud changes retain pinned provenance, visible unknowns and passing deployment checks. UI changes also run browser smoke. Local deliverables exclude private files.

### P0 · Expose research and connect inputs

| ID and title | Category / lane | Depends on | Evidence and scope | Deliverable | Acceptance criteria |
|---|---|---|---|---|---|
| WEB1 Recipe lookup and comparisons | wiki / cloud | — | crafting and vanilla-differences, C05 | Searchable crafting route with class-based comparison links | Find either hook by input and output, show default and bypass, exclude unregistered arrows and mark dynamic recipes unknown. Test deep links and both directions |
| WEB2 Lifecycle guide | wiki / cloud | — | W23 character-guide, T01–06 | Creation, respawn, soul and passport guide in Guides | Test navigation in both directions, show conditional spawn and save limits, keep planner state untouched |
| WEB3 Radiation and environment references | wiki / cloud | — | W21 radiation-guide, W22 survival | Link detector, protection, weather, camp and load explanations to existing routes | Test badge and camp links, show units and optional gates, preserve existing URLs and flag unsupported transfer paths |
| CHR1 Validate current character | profiles / cloud | — | skill-pages loadActiveCharacter and character-pages tests | Versioned validation and explicit patient/operator selection contract | Invalid revisions, level loss, unknown tiers and disabled Radiation have fixtures. Planner purchases never substitute for current state |
| SRV1 Select a local server | profiles / cloud | #27 | server-settings.mjs and registered .cfg keys | Local import, preview, select and reset on server-profiles route | Show origin per value, conflicts, unknown keys, missing defaults and disabled modules. Test reset and zero uploads. No inferred IntenZ or XML support |
| CAL1 Apply verified inputs to poison and surgery | calculators / cloud | CHR1, SRV1, #28 | medicalActors, treatmentSettings and app poison/surgery calls | Opt-in adapter and result assumptions with manual fallback | Test unchanged defaults, patient vs operator isolation, manual overrides, disabled poison, reset and unsupported modifiers. Distinguish badge loss from zero |

### P1 · Medical verification and use

Keep the [detailed medical checklist](medical-content-backlog.md) as the editorial specification. These proposals divide ownership across evidence, explanation and tools.

| ID and title | Category / lane | Depends on | Evidence and scope | Deliverable | Acceptance criteria |
|---|---|---|---|---|---|
| MED1 Complete catalogue provenance | medical / cloud | #26 | config-examples, M02/07, medical-encyclopedia | Shared resolver to catalogue mapping and generator fixtures | Each supported route links declaring class, units and localization. Flag missing parents, unsupported consumption and vanilla replacements. Rebuild without private inputs |
| MED2 Observe actions and timers | medical / local | #26, #28 | drink-extraction, equipment-surgery, treatment-audit, W01/W05 | Build-tagged observations for consumption, low tool quantity, glove and syringe state, transfusion, coma and timer order | Record settings, expected vs observed and unresolved cases including mask routing, partial volume, interruption and blood rounding. Separate configuration from runtime |
| MED3 Connect quick and full explanations | medical / cloud | MED1 | conditions-symptoms, medical-procedures, HUD and W01 | Linked item, condition, injury and procedure guides | Validate reciprocal links, stages, prevention, adverse effects, five-unit ampoule fill vs direct injector, disinfection and operator vs patient. Flag gaps pending MED2 |
| MED4 Blood lookup | medical / cloud | — | blood-transfusion and test-blood | Donor and recipient filters using W05 table | Test both directions for all 64 pairs, aliases, unknown types and adverse reactions. Label unobserved interactions |
| MED5 Infection risk | calculators / cloud | CAL1, MED2, MED3 | infection-model and sterility traces | Action-specific risk panel | Verify independent hand/tool channels and target modifiers. Test single and repeated attempts, suppress unsupported cumulative estimates |
| MED6 Recovery and overdose | calculators / cloud | CAL1, MED2 | treatment.mjs and medical-recovery-calculators | Extend shared timeline to verified sleep, wound, blood, coma and overdose channels | Test caps, rejected effects adding load, strict boundaries and natural recovery. Distinguish coverage from recovery and omit unsupported schedules |
| MED7 Symptom overlap rules | medical / cloud | MED3 | conditions-symptoms and injury stages | Evidence table and gated symptom lookup | Test ambiguous and simultaneous conditions, show multiple candidates and unknowns, withhold any rule without a traced interaction |

### P2 · Asset pipeline, monitoring and operational checks

| ID and title | Category / lane | Depends on | Evidence and scope | Deliverable | Acceptance criteria |
|---|---|---|---|---|---|
| AST1 Isolate projects and batch selection | assets / cloud | #26 | render_all discovery and merged_results | Versioned roots, adapter boundary, migration and searchable batch manager | Test root precedence, project isolation, missing-only selection, job count and unchanged unselected reviews |
| AST2 Invalidate stale approvals | assets / cloud | AST1 | stage_batch, release-policy and build_site | Dependency manifest and separate local export and wiki gates | Mutate geometry, texture and each derivative hash independently. Test stale and unauthorized rejection, unrelated preservation and no automatic publication |
| AST3 Save visual states and camera | assets / cloud | AST1 | appearance-groups and review_thumbnails | Manual selections, reusable states and roll-aware viewer | Test geometry identity, independent state pairs, primary choice, keyboard/mobile access and preservation of class stats. Mark proxy choices as presentation |
| AST4 Review renders and eligibility | assets / local | AST2, AST3 | Catalogue pair gaps and approved book renders | Private GPU comparison and rights checklist for maintainer | Compare initial view to thumbnail, record decisions separately for PNG and GLB. Classify three base rows and TerjeAntiradInjector before rendering. Keep unapproved files local |
| UP1 Detect upstream drift | maintenance / cloud | — | W19, config-resolution diff, vanilla candidates | Daily/manual read-only comparison and review report | Fixture changes map to affected IDs and tests, unchanged input is quiet, failed fetch visible. Keep pins separate, no lock updates or publishing |
| QA1 Add reproducibility checks | maintenance / cloud | — | Validation record and deploy.yml | Separate pinned CI job for inventory, settings, comparison replay and standalone medical checks | Exercise clean pins and intentional stale fixture. Report missing dependencies explicitly. Keep release branch gates unchanged |
| OPS1 Verify hosted editions | maintenance / maintainer | — | deployment.md and sync-preview.sh | Host runbook and device sign-off | Check release restriction, Pages URLs, mobile icons and planner, private DNS/Caddy/timer, retention and failed download fallback. Record tested SHAs |
| OPS2 Package offline builds | maintenance / cloud | — | build_site, site-edition and deployment.md | Versioned manifest, release history, rollback instructions and offline bundle | Test disconnected launch via documented local server, route reloads, assets, previous-version restore and storage separation |
| CHR2 Portable profiles | profiles / cloud | CHR1, SRV1 | Character editor and Phase 6 | Named local saves, JSON import/export and explicit context | Test migration, round trips and invalid imports, unknown map/season and no cross-edition or planner overwrite |
| RUN1 Verify settings and progression | profiles / local | #27, CHR1 | C01–03, S01 and W23 | Sanitized server and restart trace | Compare load order, reload, season, budget, active tiers, interrupted spawn and persistence across restarts. Limit claims to tested build |

### P3 · Extend verified coverage

| ID and title | Category / lane | Depends on | Evidence and scope | Deliverable | Acceptance criteria |
|---|---|---|---|---|---|
| MOD1 Resolve shared gaps | research / cloud | — | W07 C04, C07–09, M06 and S02–04 | Area precedence, inventory, action and callback tables | Trace overlap and exit, book/cargo, gathering, combat and UI paths. Test active vs declared hooks and identify missing external inputs |
| RUN2 Check environment and radiation | research / local | MOD1 | W21 R01–06 and W22 | Weather, rest, load, exposure and cleaning traces | Record fuel, clothing, cargo, meter readings, showers and guarded combinations with timings and explicit unavailable cases |
| CAL2 Environment and exposure tools | calculators / cloud | WEB3, CAL1, RUN2 | survival.mjs and radiation.mjs | Equipment comparison and exposure inputs linked to shared treatment model | Test units, buffer, disabled modules and missing gear. Explain tradeoffs and avoid double-counting recovery |
| SKL1 Progression advice | wiki / cloud | CHR2, RUN1 | skill-training and skill-modifier-formulas | General, winter, combat and medic paths | Link each priority to requirements, alternatives and skills. Separate recommendations from measured effects and handle unknown season |
| MOD2 Party lifecycle | research / cloud | — | P01–02 | Party guide and state fixtures | Trace invite, removal, save and marker visibility with distance boundaries and CF prerequisites |
| MOD3 Arena rules | research / cloud | — | D01–02 | Mission, shop and ranking evidence | Test zone, respawn, purchase and reward transitions separately from ordinary survival |
| MOD4 Optional bridges | research / cloud | — | A01–02, T06 and R06 | Compatibility matrix for admin, spawn and item exceptions | Trace guarded present/absent paths and permissions, distinguish heal effects, flag missing third-party evidence |
| MOD5 Electronics reachability | research / cloud | — | E01–02 | Device and app register | Trace registration through activation and UI. Keep unreachable widgets and unverified functionality labeled in development |
