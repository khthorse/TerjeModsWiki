# Calculator design standard

Follow this guide for every new or substantially changed calculator. Migrate older calculators in separately scoped changes. Surgery on `#procedures` is the reference. Home, `#tools`, surgical items and each surgical injury use the same component.

## From evidence to controls

1. Start with the source lock and a research note. Identify the player action, eligible targets, actor, units, limits, stopping rule, consumed resources, module gates and server settings. Mark unresolved behavior and distinguish defaults from measurements. Keep probability, duration and consumption in shared models. For example, `surgeryPlan` in `website/surgery-plan.mjs` extends `model.mjs`'s single-roll `surgery` and returns both the full budget and expected use when stopping early.
2. Use `calculatorTiles(el, kind, title, choices, select)` from `website/calculator-tiles.mjs` for visual choices. Append its `node` once and call `update(id, count)` as state changes. Each choice has an ID and label, plus an approved image and optional item link, or a badge renderer and counter flag. Keep a native button with visible focus and pressed state. Provide readable labels and fallbacks without images. Keep navigation separate from selection.
3. Follow `surgeryTiles` and `equipmentChoice` for compact square thumbnails. Match the mechanical class to concrete entries in `data/item-catalog.raw.json`, then use `visualVariants`, `appearanceOptions` and `thumbnailImage` with the appearance groups and publication checks. Group cosmetic alternatives while retaining distinct mechanics. Do not load a 3D viewer for each option.
4. Resolve conditions, injuries and statuses through the catalogue's icon ID and `data/medical-icons.raw.json`. Use `coloredBadge`, `badgeColor`, `hudBadgeText` and existing severity rules. Check the actual indicator type and thresholds. Keep severity, count, flags, inventory quantity and completed attempts independent. Include accessible names and values. Preserve each route's initial selection and independent edits when switching targets. Update results and counters immediately without moving focus.

At the pinned revision, TerjeCore/Layouts/BadgeTemplate.layout and TerjeCore/Scripts/5_Mission/IngameHud.c use upper-left numeric text (display range 0–999). TerjeMedicine/Scripts/5_Mission/IngameHud.c assigns constant critical color to all three surgery badges. Bullet and open stab wounds have counters. Internal injury is a flag. Ordinary clean and dirty bandages have separate counters. The [surgery research](../research/equipment-surgery.md) gives the actual state limits. Selecting another tool resets available attempts to capacity, or one for unknown capacity. Selecting the same tool preserves edits.

## Skills and assumptions

Use `surgerySkills` in `website/surgery-skills.mjs` as an example of a contextual panel. Resolve relevant interactions from `data/medical-skill-interactions.json` and verified research for that condition. Distinguish treatment, resistance, recovery and progression. Identify operator, patient or other verified actor, exact skill and perk names, prerequisites, purchased and effective tiers, effects and what the model includes. Use `data/skills.raw.json`, `skill-visuals.json`, `iconLabel`, `perkState` and `activePerkInput`. Never infer purchases from level. Explain missing, gated or disabled bonuses. Keep related effects outside the modeled results unless verified independently.

Label manual inputs, upstream defaults and unknowns. Future current-character input should be opt-in through the verified active-character adapter. Keep planner purchases separate. Apply server overrides only through verified settings with explicit provenance and units. State assumptions and omitted risks alongside estimates. Avoid guarantees.

## PR review

- Identify reused components, datasets and approved assets. Explain any exception. Update this guide when shared conventions change.
- Test route defaults, switching and retained values, missing visuals, prerequisite boundaries, zero and maximum inputs, insufficient resources and numerical extremes.
- Run deployment checks and treatment smoke tests. For surgery, run `python tests/smoke_surgery.py` after building. Inspect desktop and phone screenshots, keyboard focus, touch targets, text equivalents, immediate feedback and overflow.
