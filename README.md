# TerjeMods Wiki

An unofficial, source-code-driven player guide to TerjeMods for DayZ.

## Motivation

TerjeMods adds a rich survival experience, with extensive medical systems, character progression, skills, diseases and gameplay mechanics. Several valuable community wikis already exist, but many feel incomplete, lack detailed explanations or make specific information difficult to find during gameplay.

Our goal is to bring this information together in one accessible resource: help new players get started quickly, let experienced players explore the mechanics in depth, and give everyone a fast way to look up medicines, symptoms and skills without scrolling through pages of information.

## Three ways to use the wiki

- **Learn:** beginner-friendly guides, essential mechanics and practical progression advice.
- **Quick Lookup:** searchable medicines, conditions, status icons, skills and perks.
- **Explore:** detailed explanations, calculations, interactions and links to source code.

These are different views of the same knowledge base, not separate copies of the information.

## Planned features

- Medical encyclopedia with short quick-reference entries and long-form guides covering effects, strengths, durations, adverse effects, alternatives and administration.
- Condition guides explaining causes, symptoms, progression, treatment and prevention; status icon reference and an evidence-based multi-condition symptom checker.
- Medical tools for medicine effects, stacking, overdose and verified infection/sterility risk, plus surgery and blood-transfusion compatibility.
- Skill and perk database, progression planner and environment-specific recommendations.
- Survival guides, including winter maps and solo/group play.
- Server profiles distinguishing upstream defaults from verified server-specific settings, including IntenZ where evidence is available.
- Future character profiles with saved stats, profile-aware calculators and personalized progression and equipment recommendations (see [future design](website/character-profiles.md)).
- Lightweight, mobile-friendly static website suitable for GitHub Pages, offline use and sharing through Discord.

## Accuracy and development

See the [project coverage audit, validation results and proposed backlog](research/project-backlog.md).

The original source code is our primary reference. We distinguish verified behavior, raw configuration values, configurable defaults, recommendations and unknowns. We do not assume that upstream defaults match a particular server.

This project is in early research and development. A searchable static preview is implemented, with preliminary medical items, conditions and a surgery calculator. The catalog includes reviewed interactive item appearances. The skills encyclopedia and local character progression planner expose pinned upstream defaults, tier requirements, XP thresholds and runtime evidence. Character profiles are preliminary and not connected to medical calculators yet. See [local preview and hosting instructions](website/README.md).

The [L01 configuration review](research/config-resolution.md#l01-first-configuration-phase-issue-45) records local flare, ignition-tool and surgery supply values separately from unverified server behavior.

See [roadmap](ROADMAP.md), [research methodology](research/README.md), [data conventions](data/README.md) and [source revision](research/source-lock.json).

## Community and attribution

This is an independent, unofficial, noncommercial project, not affiliated with the original developer or DayZ. Full credit for TerjeMods goes to Terje Bruoygard. We aim to complement existing community resources.

Original project: https://github.com/TerjeBruoygard/TerjeMods

See [credits](CREDITS.md) and [license](LICENSE.md). Wiki content is intended exclusively for in-game use, not real-world medical advice.

## Skills and player guides

W09–W12 research is merged. The wiki now displays beginner progression guides, training activities and skillbook requirements on skill pages, and medical role notes on perk pages. My Character records current active tiers separately from the progression planner; unknown inputs are preserved. The original icon atlas inventory is pending extraction/review and is not published yet. Calculator formula integration is not complete.

### Additional medical HUD icons

Radiation sickness, antirad, mind and sleeping notifier sprites are extracted from the pinned original EDDS atlases at native 70 × 70 resolution, with alpha preserved. Condition pages and list/grid views share the same icon references. Medical coma and knockout retain a generic wiki indicator rather than a fabricated game sprite.

## Implementation direction

See the [agreed priorities and W13–W19 queue](ROADMAP.md#agreed-implementation-priorities-2026-12-20). TerjeMods remains the active wiki; shared extractors, server profiles, crafting, economy/lifetime data and asset tooling are designed for later reuse by vanilla and community-map projects. Every mechanic requires written evidence and structured data, with repeatable extraction wherever practical. See [HUD notifier research](research/hud-notifiers.md).

### Navigation

The site now uses a section registry with expandable Medicine, Skills & perks, Survival and Electronics menus, plus standalone Radiation, My character, Server profiles, Calculators, What's new and Sources. Training and skillbook catalogues reuse W09/W12 data; medical procedures and radiation reuse the existing condition and calculator components. Planned sections are explicitly labeled and do not claim gameplay coverage. Original hash routes remain valid. Mobile navigation uses a collapsible menu.

Survival / Equipment now has its first reviewed camping item, the sleeping bag. Wiki classification is independent of upstream source categories; original item links and appearances are preserved. See [sleeping bag mechanics](research/hud-notifiers.md#sleeping-bags-and-rest-equipment).

### Skill visuals and books

The W12 extractor now supports exact native PNG generation, private review and hash-checked publication. Skill/perk cards and character tools consume approved original sprites. All 45 skillbooks are searchable catalog entries with linked XP/level requirements and approved thumbnails and interactive models. The existing Asset Studio supports a targeted Skillbooks batch using the inherited vanilla book model and original cover textures. All 45 PNG and GLB pairs are published. See [asset pipeline instructions](tools/asset-pipeline/README.md).

Asset Studio's local interactive preview now opens with closer, aspect-aware camera framing and explicit zoom/fit controls; angle edits preserve zoom. No existing render or approval data is changed.

### Medical coma and knockout

The condition page now distinguishes critical thresholds from knockout revival targets, documents CPR/adrenaline/defibrillator routes, displays upstream setting defaults and links original sources. The existing heartbeat symbol is explicitly wiki-only; the actual game presentation is optional centered unconscious-screen text, not a dedicated verified HUD sprite. See [HUD research](research/hud-notifiers.md#medical-coma-and-knockout-presentation-and-revival).

### Character editor and progression planner

Both character views now use independent expandable sections for all ten skills instead of a single skill dropdown. The headers show level and recorded/active perk counts (current character) or remaining points (planner); expand or collapse any combination. Existing local-storage profile keys and revision checks are unchanged. Unknown observations remain distinct from inactive tiers and from hypothetical purchased tiers. Original perk icons use inactive appearance for zero/unknown, with explicit state labels; verified runtime descriptions and configured level modifiers are visible in each section. Full gameplay formula evaluation and server-profile integration remain separate work. Automated DOM-harness tests exercise section independence, profile preservation, Radiation toggling and level-loss behavior; browser layout still requires visual review.

The skills overview and both character tools explain the distinction between observed current levels/active tiers and hypothetical purchases/point budgets, with a concrete example and links between the two. Profiles remain independent; automatic gameplay calculator integration is not yet implemented.

Skillbook pages share a plain-language reading guide, with an additive XP example, level eligibility, consumption rules and expandable technical source evidence. See research/skill-training.md for the verification against the pinned implementation and limitations for server overrides.

### Skill encyclopedia navigation and readable training

Skill and perk pages share a compact ten-skill icon navigator, an overview link, and numbered footnotes leading to a single source list at the bottom. Training activities now explain XP rewards in player-facing language; all 48 researched activity conditions and exact award references remain in the training dataset. The Training and Skillbooks catalogues reuse the same presentation and local footnotes. Skillbook detail pages also place reading evidence at the bottom. Technical skill-level calculations remain accessible separately. Other wiki sections retain their existing source layouts pending a broader presentation review.

Skill encyclopedia book tables and the skillbook catalogue reuse the same verified item thumbnails and clickable book cells. Reading guidance describes only source-supported behavior and relevant configurable defaults; anecdotal server behavior is not presented as a mechanic.

The mind depletion selector keeps all valid antidepressant strengths selectable across HUD levels I–V, displaying estimated restoration and remaining mind after one configured effect. Stronger antidepressants restore faster, but incoming strength is compared with the currently active medicine rather than the HUD severity. See the pinned mind treatment research in research/hud-notifiers.md.

### Condition and injury recovery estimates

The existing treatment selector now estimates continuous medicine coverage and recovery time for influenza, food poisoning, biohazard, rabies, zombie virus, bruises, concussion and radiation after its buffer is removed. Mind and sepsis retain their specialized calculations. Surgical injury pages embed the appropriate existing surgery calculator. Symptoms appear before treatment; duration, strength, overdose and adverse effects are explained in context. See [recovery calculator research](research/medical-recovery-calculators.md) for assumptions, hidden severity ranges, exact source paths and remaining models.

Sleep deprivation now links all five energy drinks and compares volume-dependent fatigue recovery with normal and heat-buffer sleep. The calculator uses source-configured rates per second and duration per ml, subtracts baseline awake depletion, and explains stronger/equal/weaker effect stacking. Full-can capacities and exact live tick timing remain unverified; see research/hud-notifiers.md.

## Research integration

See the [integration review](research/integration-w26.md) for evidence, tests and remaining limits.
Explore [crafting](research/crafting.md) and [changes from vanilla](research/vanilla-differences.md).
The [configuration resolver](research/config-resolution.md), [server profiles](research/server-profiles.md)
and [timed treatment model](research/treatment-simulation.md) are development interfaces.
The poisoning calculator includes a single-application estimate. Site calculators still assume upstream defaults.

## Radiation

See the [player guide](research/radiation-guide.md) and [equipment, exposure and source reference](research/radiation.md).

## Character creation and respawning

[Player guide](research/character-guide.md) · [Server settings, persistence and source evidence](research/character-lifecycle.md)

## Survival research

[Food, weather, camp and carrying weight](research/survival.md) documents the pinned scripts and limits. Open Guides in the wiki for **Food, drinks and travel** and **Cold weather, camp and carrying weight**. Run `node --test tests/survival.test.mjs` for the calculation checks.

## Development and publication

See [deployment architecture](research/deployment.md). Worker PRs target main; successful main builds provide the private iMac preview artifact. The release branch automatically publishes the stable wiki after validation.
