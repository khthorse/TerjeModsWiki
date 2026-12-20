# Medical content and tools backlog

Upstream reference: `e924a028ac68bd433786c4394ee5ec4759998984`.
Scope: DayZ gameplay mechanics only, not real-world medical advice. Upstream defaults are not verified IntenZ settings. Keep unknowns visible and do not turn an unverified association into a guaranteed cure.

This document is the detailed checklist behind Phase 2 (Medical knowledge base) and Phase 4 (Website). It is deliberately broader than the current implementation so research and content plans are not lost.

## Current status

### Research already captured

- Initial medicine inventory for pills, ampoules, injectors, salves, tools and related vanilla changes.
- Effect categories, level requirements, duration, stacking behavior, maximum timers, pharmacology modifiers and overdose behavior.
- Partial runtime investigations for influenza, poison, biohazard, sepsis and rabies.
- Partial injury investigations for pain, hematomas, concussion, retained bullets, stab wounds, internal injuries, bandages, sutures, hemostasis and blood regeneration.
- Surgery success, time, equipment consumption, refill behavior and preliminary dirty-equipment infection chances.
- Preliminary administration notes: injectors apply their configured effects directly; ampoules are used to fill an empty syringe; a loaded syringe applies its selected solution; salves apply topically.
- Initial source notes are in `medical-first-pass.md`, `medical-condition-treatment.md`, `medical-injuries-surgery.md` and `surgery-equipment-resources.md`.


### Infection and sterility — source-level first pass

- Traced operator hand/glove checks separately for bandaging and surgery.
- Traced independent dirty-equipment rolls and verified the explicit sewing kit, surgical tool, surgical kit and IFAK/AFAK base chances.
- Traced operator Cleanliness/Sterility and patient Resist Sepsis multipliers.
- Traced refillable syringe contamination, clean-state transfer during filling, post-injection dirtying, and the direct Terje injector base path.
- Traced clean-to-dirty timers, grace periods and continuing sepsis checks for bandages, sutures and bandaged sutures.
- Traced default injury-source sepsis checks for bear traps, barbed wire, sharp melee and firearm damage, plus the custom damage-source config hook.
- Recorded formulas and unresolved in-game checks in \`infection-sterility.md\`. This is not yet a published workflow guide or final calculator.

### Partially implemented in the website

- Searchable medicine and item catalogue with preliminary item summaries.
- Item detail pages with effect strength/duration, explanatory mechanics, overdose and harmful-effect fields, basic usage notes and physical properties where resolved.
- Condition and injury records with short summaries, stages, treatment candidates and source links.
- Surgery calculator and a limited treatment/level panel, including a sepsis coverage estimate.

These are foundations, not completion. Category-level administration notes are not a substitute for full step-by-step guides. The current treatment panel is not yet a general medicine calculator, and the condition pages are not yet complete long-form guides.

### W02 catalogue and dose audit

[Evidence and validation](medical-encyclopedia.md) cover nine configs, 141 catalogue rows, 21 timer channels, oral forwarding, express tests, overdose, hemostatic clamping and sleep direction. The website lists shared effects and the model supports limited timer previews. Open work includes external DayZ inheritance and use counts, liquid dispatch, fractional blood regeneration, IV and purification actions, runtime checks and cross-module completeness.

## 1. Medicine encyclopedia

### Research and data

- [ ] Complete the inventory of every medicine class and visible variant, including pills, ampoules, injectors, salves, drinks, tools and relevant vanilla items.
- [ ] Resolve inherited item properties from verified DayZ base-game configuration: inventory size, cargo, weight, quantity, stack behavior and item availability.
- [ ] Resolve localized names and descriptions; preserve class IDs when visually similar items are mechanically different.
- [ ] For every medicine, trace all positive and harmful effects, including strength/value, duration, applied amount, units, maximum timer, stacking/replacement rules and relevant skill modifiers.
- [ ] Verify how much of each item is consumed per use, whether it can be split/refilled, and what happens when a use is interrupted or rejected.
- [ ] Audit all adverse effects and harmful increments, including overdose, poison, infection, radiation and other condition changes.
- [ ] Identify combinations where one item affects multiple condition channels, and cases where similar-looking effects are not interchangeable.
- [ ] Compare official documentation with source behavior and record discrepancies.
- [ ] Keep upstream defaults separate from verified server overrides, including IntenZ.

### Short form — quick lookup

- [ ] A concise card/summary: what it treats, effective strength, duration, route of administration and key risk.
- [ ] Show the actual item class/variant where relevant, not just a generic medicine name.
- [ ] Surface important caveats immediately: minimum matching level, whether it treats the cause or only symptoms, whether it adds overdose, and whether it has infection/contamination risk.
- [ ] Link directly to the full medicine guide and relevant condition guides.

### Long form — full medicine guide

- [ ] Explain what each effect actually does in gameplay and what it does not do.
- [ ] Explain strength levels, duration, effect stacking, timer caps, skill/perk modifiers and interactions with existing effects.
- [ ] Explain when the medicine is useful, when it is ineffective, and which alternatives cover the same or additional effect channels.
- [ ] Explain overdose contribution and other adverse effects in context, with source-backed game thresholds and configurable-setting warnings.
- [ ] Include administration instructions specific to the item form.
- [ ] Include worked examples for common situations and cross-links to conditions and calculators.

## 2. Conditions, symptoms and treatment

W03 [runtime inventory and overlap rules](conditions-symptoms.md) covers 11 condition entries and links the existing injury records. Live verification and external exposure hooks remain open.

- [ ] Complete the condition inventory and trace each condition from cause/exposure through internal value, visible stages, symptoms, damage and recovery.
- [ ] Document how to recognize a condition from HUD indicators and symptoms, including ambiguous or shared symptoms.
- [ ] Explain natural recovery, ongoing exposure, progression thresholds, stage transitions and the effect of immunity, skills, warmth or other modifiers.
- [ ] Identify the correct treatment property/channel, minimum effective strength, duration and treatment rate.
- [ ] Explain what treatment does not solve: ongoing exposure, underlying injury, dirty wound, retained bullet, or another coexisting condition.
- [ ] Document prevention, risk reduction, source control and when a player should recheck status.
- [ ] Map every relevant medicine to the condition(s) it can affect, and distinguish confirmed mechanics from property-based candidates.
- [ ] Establish simultaneous-condition rules before presenting a symptom checker or multi-condition recommendations.

### Short form — condition quick reference

- [ ] One-screen summary: how to recognize it, immediate priority, relevant treatment and the most important mistake to avoid.
- [ ] Show stages and their symptoms in plain gameplay language.
- [ ] Link to matching medicines, relevant procedures and the full guide.

### Long form — condition guide

- [ ] Cover causes and exposure routes, symptoms, progression, severity, treatment mechanics, prevention and recovery.
- [ ] Explain each treatment option and why it works, including strength/duration requirements and limitations.
- [ ] Include common scenarios, interactions with other conditions and practical treatment sequences.
- [ ] Include source references and a clear upstream/server-configuration qualifier.

## 3. Ampoules, injectors and administration

- [ ] Document each delivery form separately: oral tablets, ampoule + syringe, disposable injector, salve and other relevant item forms.
- [ ] Verify the exact interaction sequence for filling, loading, using, emptying and reusing syringes.
- [x] Verify the upstream ampoule quantity and syringe-fill consumption: the base ampoule has five quantity units and each fill consumes one; server overrides still need checking.
- [ ] Explain which syringe types are compatible and whether loaded syringes preserve the selected medicine and amount.
- [ ] Document direct injector use, target/self-use rules, amount applied, consumption and whether the injector is single-use.
- [ ] Explain how to disinfect syringes and equipment, what items/actions perform disinfection, and when cleanliness is checked.
- [ ] Add concise step-by-step guides with screenshots or verified interaction references where useful.

## 4. Gloves, disinfection and infection risk

- [x] W01 traced DayZ recipe doses, wound action priority, zombie/animal overrides, consumable increments, immunity lookup and progression boundaries. See [evidence and remaining checks](infection-sterility.md#10-remaining-research-and-validation), [defaults](infection-defaults.json) and [21 calculation checks](infection-model.cjs).
- [ ] Confirm loaded DayZ scripts and effective immunity registration. Test target consumption, glove changes and post-injection cleanness on a named build.

This is a priority research area, not yet a complete user-facing guide or calculator.

- [x] Trace the operator's hand sterility and glove state through bandaging, surgery, syringe filling and injection. Identify exactly which actions check gloves and which do not.
- [ ] Trace how gloves are acquired, worn, damaged, contaminated, cleaned or disinfected, and whether different glove classes behave differently.
- [ ] Trace every disinfectant and disinfection action: eligible targets, quantity consumed, resulting clean/dirty state and duration of protection, if any.
- [x] Separate operator-hand contamination risk from dirty-tool risk and from target/player infection susceptibility.
- [x] Verify the upstream bandaging, surgery, syringe and dirty-wound probability formulas, including operator sterility, tool cleanliness, target sepsis resistance and default setting multipliers. Actual server overrides remain unknown.
- [x] Verify the preliminary dirty-equipment chances (sewing kit 80%, surgical tool 80%, field kit 40%, IFAK/AFAK 20%; clean equipment returns zero base chance) at the pinned revision and how the runtime modifies them.
- [x] Trace syringe-specific infection risk and the order of infection application relative to medicine effects.
- [x] Explain the source-level consequences of dirty bandages, sutures, syringes and surgical equipment, including ongoing wound timers and per-use exposure rolls.
- [ ] Write a practical sterile-workflow guide: prepare equipment, clean/disinfect, glove/hand checks, perform the action, and monitor for infection. Only state steps supported by the game mechanics.
- [x] Keep per-action risk and accumulated risk across repeated attempts distinct; the formulas are recorded in `infection-sterility.md`.
- [x] Trace default non-procedure sepsis exposure routes (bear traps, barbed wire, sharp melee and firearm hits) and their patient Resist Sepsis modifier.
- [ ] Compare custom damage-source sepsis properties and all upstream defaults against the actual server profile.

## 5. Interactive medical calculators and decision support

### Medicine effect calculator

- [ ] Select a condition and its displayed stage or verified internal value.
- [ ] Select a medicine and show all effect channels it applies to, not only the primary treatment.
- [ ] Show whether strength meets the condition's requirement, effective strength after verified perks, duration, timer cap and stacking with an existing effect.
- [ ] Show estimated recovery/coverage only where the runtime formula is sufficiently understood.
- [ ] Allow multiple medicines/effect channels to be compared without implying that different channels are interchangeable.
- [ ] Include clear assumptions and server-setting warnings.

### Overdose calculator

- [ ] Show the overdose increment per application and total added load for a chosen number of uses.
- [ ] Account for the verified decay rate, elapsed time and relevant perks/settings.
- [ ] Show the game's overdose thresholds and consequences as warnings, not as a universal safe-dose recommendation.
- [ ] Model rejected or non-qualifying positive effects correctly where they still add overdose.
- [ ] Make it clear when an estimate is incomplete because server settings or current player state are unknown.

### Infection / sterility risk calculator

- [ ] Let the user choose procedure/action, equipment type and cleanliness, glove/hand state, disinfectant state, target resistance and attempt count.
- [ ] Calculate per-attempt risk and cumulative risk only after the full runtime probability formula is verified.
- [ ] Explain which factors are known, assumed or server-configurable; do not present the preliminary equipment base chances as final player infection probabilities.

### Other medical tools

- [ ] Expand treatment coverage beyond the current sepsis example only when each condition's formula is verified.
- [ ] Build a multi-condition symptom checker only after overlap and interaction rules are established.
- [ ] Preserve and complete the planned ABO/Rh donor-to-recipient compatibility table and interactive blood-type lookup for transfusions, including adverse effects and compatibility rules.

## 6. Editorial and technical quality gates

- [ ] Every short-form statement must link to a fuller explanation or source-backed record.
- [ ] Long-form text must be factual, dense and useful during gameplay; avoid anecdotes, marketing language and filler.
- [ ] Use one structured knowledge base for both short and long presentations; do not maintain conflicting duplicate facts.
- [ ] Every numeric value must state its unit, scope and evidence status.
- [ ] Mark upstream defaults, server-configurable values, IntenZ-verified values, assumptions and unknowns distinctly.
- [ ] Do not label a medicine a guaranteed cure based only on a matching config property.
- [ ] Test calculator formulas against traced runtime code and automated tests; document assumptions and edge cases.
- [ ] Keep all content explicitly about in-game mechanics, not real-world medical advice.

## Related research

- `medical-first-pass.md`
- `medical-condition-treatment.md`
- `medical-injuries-surgery.md`
- `surgery-equipment-resources.md`
- `item-variants-and-visuals.md`
- `source-lock.json`
