# W03 · Reading symptoms together

[Upstream e924a028ac68bd433786c4394ee5ec4759998984](https://github.com/TerjeBruoygard/TerjeMods/tree/e924a028ac68bd433786c4394ee5ec4759998984) · [Condition records](../data/medical-conditions.json) · [Injury records](../data/medical-injuries.json)

Source audit of TerjeMedicine and TerjeRadiation. The matching policy is a proposal. No live server profile or observed diagnostic accuracy is implied.

## What can a player distinguish?

| Observation | Compatible mechanisms | Useful next check |
|---|---|---|
| Cough and vomiting | Biohazard II+ can explain both. Internal injury plus poisoning can also explain both. | Check viscera, biohazard, influenza and poison badges independently. Check Z-virus and radiation as additional vomiting sources. |
| Hot symptom and shaking hands | Rabies II+ can explain both. Sepsis can still contribute the hot symptom. | Use separate rabies and sepsis tests. Heat alone has environmental causes. |
| Vomiting, light pain and new bleeding | Both Z-virus and radiation above 2 can roll light pain and attempt a bleeding source together. | Check the radiation badge and Z test. An attempted bleed may fail. |
| Collapse | Concussion, overdose, coma and extreme exhaustion have separate shock-zero paths. | Check injuries, blood, health, sleep and recent doses. Shock zero is internal. Collapse alone cannot identify its source. |

### Proposed matching contract

Preserve actor, time, module set and provenance. Return the union of compatible IDs per observed event with the supporting observations grouped by ID. Show unknown inputs separately. Never require a single explanation, rank by symptom count, infer a probability or reject candidates from silence. Distinguish direct test evidence from possible event sources. Keep older observations separate when stages change.

In JSON, observations point to runtime paths and one-based lines. V means the local float at the branch, L the local stage, effectiveL the pain stage after suppression. Gates are necessary context for a particular path, not executable predicates or sufficient conditions. Rolls, timers, damage permissions and server switches still apply. A queued symptom need not play. A lone indexed source does not establish uniqueness in DayZ.

ActionTerjeExpressTestBlood.c checks raw value **strictly above 0.01** for each self and target action. Positive identifies that channel at sampling time, without proving the event source. At 0.01 the check fails. Missing stats also take the negative branch. A rabies reading of 0.05 can test positive below both autonomous growth and stage I. ActionTerjeExpressTestAgents.c inspects items and liquids, not the player's disease stage.

## Timing and intervention

Read the named TerjePlayerModifier files through runtime.path, primarily OnServerFixedTick. Defaults are extracted from the corresponding settings registrations, preserving spelling. Skills list direct modifier lookups only. Raw chances are event parameters. Do not convert them into diagnostic odds. A fixed incubation period cannot be derived from a stage alone.

- **Influenza** (74–195). Cold comfort bands and transferred agents feed load. Reduce exposure and seek a positive heat buffer below the modified healing threshold. Above the reproduction threshold, growth can continue. See [treatment channels](medical-condition-treatment.md) for antibiotic strength and the simultaneous sepsis example. Environment.GetPlayerHeat adds both influenza and rabies level times their respective temperature modifiers. This calculation differs from the HOT symptom.
- **Poison** (46–150). FOOD_POISON enters below 2.5, then the below-3.5 check admits salmonella, cholera and heavy metal. Avoid contaminated sources. Transfer scales with clamp(1 − immunity, 0.2, 1). svdinner affects the first route. poisonres scales clearance. On a recorded zero-to-positive level transition the first timer starts at deltaTime. Vomiting can roll earlier or trigger when the timer exceeds 5, 3 or 1 seconds at I, II or III+. Initial previous level is −1. A loaded character need not take this transition.
- **Biohazard** (48–169). CHEMICAL_POISON transfers at 0.01 per agent by default and is removed. Stop exposure. Default cough intervals are 20–40 seconds, vomiting 200–400 at II+. Matching treatment doubles scheduled intervals. The separate first timer above 5 seconds can still trigger vomiting at II+. CoughSymptom and VomitSymptom check current biohazard value ≥1 and ≥2 respectively for contamination, regardless of which modifier queued the event. Vomiting can drop face equipment if enabled. Recheck protection.
- **Rabies** (50–130). medRabiesVirusIncrement can seed load. Animal_CanisLupus rolls carrier status, which alone does not establish transmission. Above 0.1, growth uses the configured rate, clamp(1 − immunity, 0.2, 1), rabres reduction and half speed with vaccine timer >1. Matching cure subtracts (strength − stage + 1) × rate per second. Vaccine timer >1 clears remaining load below 1. Symptoms use the earlier local stage.
- **Sepsis and wounds**. Use [infection research §§2–8](infection-sterility.md) for exposure, prevention and progression and [surgery](medical-injuries-surgery.md) for source control. Pain (24–137) sets floors of 3.1 for viscera, 2.1 for broken legs, bullet/stab wounds or bandages and 1.1 for splinted legs, ≥4 hematomas or sutures. Matching painkillers suppress this modifier's local stage. Separate sepsis, radiation and Z-virus calls remain possible. Contusion (3–59) decays faster with the healing multiplier when above unity. Above 1 it removes 20 shock if shock exceeds the unconscious threshold +25. Above 2 it rolls separately every modifier tick.
- **Radiation** (40–139). Zone exposure and bidirectional object transfer can sustain exposure after moving. Check attachments, held items and parent when transfer is enabled. Default buffer clearance is 0.1/s or 1/s × antirad level. At disease 3 and antirad I the disease clearance factor is −1. Subtracting a negative adds load before clamping. This is a source-derived warning pending gameplay verification. The badge stays warning through II even though damage begins above 2.
- **Z-virus and overdose**. See entries for rates and gates. Z-virus voice requires a timer above 5 and another roll. Repeated medication can add overdose while addressing another channel. Natural overdose decay defaults to 0.0015/s before perk adjustment. No universal safe dose follows from the badge.
- **Mind, sleep and coma**. PsionicScriptableAreas adds degradation scaled by area power and remaining protection. Mind laughter rolls below 20 and LaughterSymptom gates superclass activation. Critical sleep losses default to 0.5 health, zero blood and zero mind per second. Coma.IsPlayerStateCritical checks blood OR health below the respective DayZ critical constant. Knockout defaults include 900 seconds maximum, a 3-second safe threshold and 3 finishers. See Coma (33–116) for timer, protection and adrenaline branches.

## Cross-condition effects

Medicine PlayerBase.GetHealthRegenSpeed zeros ordinary regeneration when HasTerjeSicknesOrInjures returns true. This includes ≥8 hematomas, >3 bullet or >3 stab wounds separately, viscera, pain/sepsis/Z level >1, influenza/overdose >2 or mind >3. Radiation PlayerBase extends the check at level >0. Otherwise qhealing can boost regeneration. Sleeping (125–164) also consults this predicate when wound blocking is enabled, after the unconscious recovery check. Other healing channels require separate checks.

Medicine PlayerBase.OnCallTerjeVomitSymptom subtracts configured loss × drain force from poison above 2 on dedicated servers without testing the originating disease. Verify callback delivery during overlapping events. Medicine TerjePlayerModifierBase.GetPlayerImmunity uses clamped resdiseasesmod when registered, zero on failed registered lookup, otherwise internal immunity. Do not add both.

Use [HUD rules](hud-colors.md) and medical-icons.raw.json for medicine badges. The supplemental hud map covers remaining registrations. Hand levels 1–4 represent disinfected, ordinary bare, non-disinfected gloves and bloody bare respectively when enabled. Gloves take precedence. Mind and sleep use notifiers. Knockout information depends on its UI setting.

## Validation and open work

Six Python tests passed in a focused checkout including both existing enrichment tests. Run python -m unittest discover -s tests -p test_conditions.py from the repository root for the four W03 checks. Static inspection covered the 24 concrete modifier files in both module directories, 188 direct settings references with defaults, 41 HUD registrations and 24 observation links. No full site build or DayZ session was run.

Still open for W03 and W01 coordination

- Trace external hit and animal transmission hooks, vanilla fracture transitions and mod load order. A carrier or consumable property alone cannot prove exposure on a particular server.
- Verify queue arbitration, notifier refresh, post-treatment stage lag, knockout recovery and simultaneous effects in game. Compare isolated and combined cases from the table with identical settings and timestamped tests.
- Check server overrides, inherited item properties and actual dose delivery with W02. An empty match list means no positive property in the selected raw inventory. Review sleep increment timing and understrength radiation treatment before any calculator release.
