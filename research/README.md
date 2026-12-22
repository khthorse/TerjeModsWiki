# Research methodology

See the [project coverage audit, validation results and proposed backlog](project-backlog.md).

Use the immutable revision in source-lock.json, not a moving branch, for evidence links.

For each entry:
1. Identify configuration class and resolve inherited properties.
2. Resolve in-game English names/descriptions through localization.
3. Trace runtime code from application through effect, modifier, condition and HUD.
4. Check settings, thresholds, units, formulas, stage boundaries and interactions.
5. Link exact source paths, symbols and ideally line ranges at the pinned commit.
6. Compare official wiki explanations and record conflicts.
7. Separate server overrides and recommendations from upstream facts.

## Evidence labels

- verified: traced implementation at pinned revision.
- raw_config: declared value not yet traced through runtime.
- configurable: default subject to server overrides.
- server_verified: supported by evidence for a named server/version.
- recommendation: editorial gameplay guidance based on explicit evidence.
- unknown: unresolved; never silently infer a value.

## Initial research scope

TerjeMedicine: Pills, Injectors, Ampouls, Salves, Tools, Scripts, medicine.hpp, immunity.hpp and stringtable.csv.
TerjeSkills: skill .hpp definitions, Scripts and stringtable.csv.
TerjeCore: shared mechanics, settings and UI.
TerjeRadiation: radiation mechanics and treatments.
WIKI/en: existing official documentation.

Initial priority is medical item inventory and effect pipeline, then conditions and icons. Treat IntenZ settings as unknown until independently verified.


## Medical content plan

See [infection, sterility and disinfection research](infection-sterility.md) and [the detailed medical content and tools backlog](medical-content-backlog.md) for the planned short-form and long-form medicine/condition guides, ampoule and injector instructions, glove/disinfection research, infection-risk model, calculators and validation gates. Keep research notes and structured data ahead of publication; do not infer unknown mechanics.

## Independent verification

See the [W08 quality audit](quality-audit.md) for the reviewed baseline, corrections, evidence gaps and regression proposals.

## Definition of done

Every mechanic change must preserve written research with pinned source evidence, structured values and units, reusable extraction code where practical (or an explicit reason it needs manual analysis), player-facing explanation, and regression validation. Update the roadmap and README. Distinguish extracted declarations from runtime-verified semantics. Review upstream changes before publication. See [HUD notifier research](hud-notifiers.md).

## Radiation

[Player guide](radiation-guide.md) · [R01–R06 audit and calculator contract](radiation.md) · [Structured defaults](../data/radiation.json)

## W23 · Character lifecycle

[Player guide](character-guide.md) · [C02–03 and T01–06 evidence](character-lifecycle.md) · [Rules](../data/character-lifecycle.json) · [Generated module index](../data/start-screen.raw.json)

Rebuild from the pinned Git objects with `python scripts/index_character.py /path/to/TerjeMods`. The browser planner remains independent.

- [Survival mechanics](survival.md) links [structured evidence](../data/survival.json), [local calculations](../website/survival.mjs) and player guides for C06, M06, S02 and S03.
