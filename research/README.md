# Research methodology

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

## Vanilla comparisons (W14)

[Method, pinned revisions and guide](vanilla-differences.md) · [Reviewed records](../data/vanilla-differences.json) · [Unverified leads](vanilla-candidates.json). Recheck both sides on revision changes. Run `node --test tests/vanilla-differences.test.mjs` and use the optional checkout replay before refreshing evidence. Keep recipe details with W13.
