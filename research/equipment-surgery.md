# W04 · Medical equipment and procedures

DayZ gameplay at e924a028ac68bd433786c4394ee5ec4759998984. Defaults only. [Procedure data](../data/medical-procedures.json) maps filenames below to upstream paths and contains exact setting keys, perk levels, point costs, variants and salvage tools. Join to [tool records](../data/surgery-tools.raw.json) by base class. See [injuries](medical-injuries-surgery.md) for progression and [W01](infection-sterility.md) for contamination rolls.

## Choosing a procedure

[ItemBase.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Entities/ItemBase.c) AddAction intercepts ActionSewSelf and ActionSewTarget and registers three surgeries in their place. Bandage actions retain their original behavior and gain rebandaging. This dispatch also matters for third-party items. A config value alone does not register an action.

[PlayerBase.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Entities/PlayerBase.c) reads stats directly for self and replicated wound bits for others. [ActionSurgeryStub.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionSurgeryStub.c), [ActionSurgeryBullet.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionSurgeryBullet.c) and [ActionSurgeryViscera.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionSurgeryViscera.c) require a non-ruined instrument and either no quantity system or quantity strictly above its minimum. Crouch for self. For another player use standing or crouching at CCTMan default range. Target completion checks CanReceiveAction. No minimum medicine level, painkiller, sterile state or separate anesthetic is checked here. The operator supplies both perks, including when operating on someone else.

| Procedure | Self gate | Success | Pain floor | Failure health / blood / shock loss | Success XP |
|---|---|---|---:|---:|---:|
| Stab (Stub) | Stub wounds or total bandages positive | Remove one in priority order of open stub, clean bandage, dirty bandage. Add one clean suture | 2.5 | 0 / 0 / 40 | 500 |
| Bullet | Bullet count positive | Remove one bullet. Add one clean suture only if pre-roll bullets exceed open stubs plus ordinary clean and dirty bandages | 3.5 | 0 / 100 / 60 | 750 |
| Internal | Viscera flag | Clear flag and add 1–3 clean sutures | 4.5 | 10 / 200 / 90 | 1000 |

Animation loop start raises lower pain to the floor even before completion. Failure queues heavy pain and calls the three damage methods, leaving the injury. These are requested amounts before downstream modifiers. Positive XP goes to the operator's med skill on success. Both outcomes run CheckInfectionSurgery then spend supplies. Interruption before ApplySurgery does not reach that debit. See [ActionBandageBase.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionBandageBase.c) ApplySurgery* and [TerjeSettingsCollection.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Plugins/TerjeSettingsCollection.c). Suture count is inclusive random for 0 < min < max, otherwise positive min or zero. With one bullet and one stub, bullet first creates no suture on extraction. Closing the stub first makes extraction add another suture.

## Supplies and refill

| Tool | Internal, bullet, stab (base % / seconds) | Completed attempts |
|---|---|---|
| SewingKit | 1/300, 10/120, 30/60 | 50 quantity each; local config maximum 100 gives 2 attempts |
| White or Ceramic bowl | 5/90, 20/40, 40/30 | One inferred if no inherited quantity |
| TerjeSurgicalKit | 20/40, 50/25, 70/20 | 5, destroyed at minimum |
| Individual (IFAK) | 30/60, 60/30, 80/15 | 10, persists empty |
| Advanced (AFAK) | 30/40, 60/30, 80/20 | 20, persists empty |

[Tools](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Tools/config.cpp), [FixVanilla](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/FixVanilla/config.cpp) and [FirstAidKit](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/FirstAidKit/config.cpp) config.cpp. Black, Brown, Green and Camo inherit each wearable kit's procedure fields. Both bowls and the three kits declare 100 hitpoints. No separate tool HP debit in ApplySurgery or ChangeBandage. They subtract a positive terjeOverrideSurgeryConsumeQuantity or 1, deleting non-quantity items. Even 1 remaining above minimum passes the SewingKit gate. See the partial charge evidence below for the vanilla script path.

[TerjeRefillSurgicalKit.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/Recipes/TerjeRefillSurgicalKit.c) consumes one bowl for +1 on a non-full Inventory_Base with terjeSurgeryKitRefill. Both damage levels must be at most 3. Non-instant recipe, no HP repair. A zero-cleanness bowl sets the kit to zero cleanness. A clean bowl does not sterilize it. Refill the field kit before its last use. The bowl base itself declares the flag but no local quantity, so bowl-to-bowl refill is unverified. Medium and Large are medicalItem-filtered storage (8×8 and 10×10 cargo), with no local surgery registration. IFAK and AFAK also filter cargo and register both bandaging and sewing.

## Dressing wounds

Initial self bandaging adds HasTerjeBleedingSelf to vanilla eligibility. Target uses vanilla eligibility. Both check remaining quantity. For initial and replacement dressings use max(1, UATimeSpent.BANDAGE / E × (1 + mastdress) × Medicine.MedicineBandagingTimeMod). E is positive GetBandagingEffectivity or 1. Plaster returns 2.5, both surgical first aid kits return 3. Default time multiplier is 1. Master dressing reduces time by 10/20/30/40/50/75%.

ApplyBandage applies effects at amount 1, checks infection, requests 50 med XP and delegates to vanilla. [BleedingSourcesManagerServer.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/BleedingSources/BleedingSourcesManagerServer.c) RemoveMostSignificantBleedingSource converts one stub to a clean bandage, else one clean then dirty exposed suture to a clean covered suture, else delegates. [ActionRebandageBase.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionRebandageBase.c) uses surgical stances and dirty ordinary or covered-suture eligibility. ChangeBandage cleans one ordinary dressing first, else one covered suture, checks infection, requests 50 XP and spends the surgery-style cost without replaying medicine effects. ActionDisinfectSuture and ActionDisinfectBandagedWound convert one dirty state to clean and call inherited Apply.

Plaster has 10 units and hemostatic bandage 1, destroyed at minimum. Raw hemostatic strength / seconds are 5/270 on that bandage and 3/60 on AFAK. BandageDressing, Bandana_ColorBase and Rag declare medBloodStop 2. No script consumer for that key was located. Do not interpret it as wounds per use. Exact initial debit and base duration require vanilla code.

## Syringes and injectors

1. TerjeSyringeNew is a box with one standard empty syringe. UnboxLambda propagates disinfected state. Disinfect while empty. New and full classes reject direct disinfection.
2. [TerjeSyringeFill.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/Recipes/TerjeSyringeFill.c) instantly converts an empty standard or improvised syringe, retaining health fraction and cleanness. Both ingredients have maximum damage level 3. TerjeAmpouleBase requires at least 1 quantity. On successful conversion the solution class is stored and one unit spent (delete branch for non-quantity items). Base ampoules start at 5 and disappear at zero. Alcohol starts at 10 and also supports disinfection (quantity 1) and hand washing. Recipe compatibility alone is no evidence of a useful injectable effect.
3. ActionInjectSyringeSelf requires crouching. Target permits standing or crouching at default range. Both use non-ruined single-action syringes. [TerjeSyringeFull.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Entities/TerjeSyringeFull.c) OnApply on dedicated server checks contamination, applies the stored class at amount 1 when populated and deals 5 absolute item damage. The actions set cleanness to zero before replacement with the matching empty type. Replacement explicitly copies health fraction. Full and empty HP are 80 standard and 30 improvised, giving nominal 16 and 6 damage steps from pristine. Verify final ruined replacement and cleanness transfer in game. Aiming at the ground permits ActionEmptySyringe without OnApply or refund.
4. [TerjeInjectorBase.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Entities/TerjeInjectorBase.c) binds direct self and target injection and applies amount 1. No local refill or explicit deletion in OnApply. Disposable behavior depends on vanilla ActionInject. Alternatively [TerjeCraftSyringeFromInjector.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/Recipes/TerjeCraftSyringeFromInjector.c) destroys a medicalInjectorsCategory item (also set on Epinephrine, Morphine and AntiChemInjector) to create an empty improvised syringe inheriting injector health. The listed tool loses 2 HP. Both damage levels ≤3, animation length 1 relative unit. No medicine recovered. Recognition perks affect identification, no recognition check in fill or syringe application.

## Other procedures

- ActionTerjeExpressTestBlood uses blood-test actions on self or another player. Virus Z, sepsis and rabies tests require the corresponding value strictly above 0.01 for a positive and delete the test either way. ActionTerjeExpressTestAgents spends one of ten units per item test at UATimeSpent.DEFAULT, including present liquid agents.
- ActionStethoscopeInspect requires standing, empty hands, functional stethoscope in Eyewear and a living target. Five-second cycles. Dedicated-server setup with skills fills inspection data at positive stethscp rank or tier 3 if unregistered. A registered zero rank does not populate results.
- ActionCPR requires vanilla eligibility and brnlife if registered. KnockoutReviveByCPR defaults true. While knocked out, health below SL_HEALTH_LOW gains 1 and blood below SL_BLOOD_LOW gains 10. Either deficit delays vanilla completion until another stable cycle. Disabled blocks knockout CPR completion.
- CollectBlood, GiveBlood, GiveSaline, TestBlood and Splint action overrides request 50, 50, 25, 50 and 100 med XP respectively. Vanilla timing, compatibility and resource handling remain external.

## Calculator audit

[medicine.hpp](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/medicine.hpp) defines distinct surgsw, surgbw and surgint ranks. Each closes 10/20/30/50/75/100% of the remaining gap. Surgeon reduces duration by 5/10/20/30/50/75%. Stab and bullet unlock at med levels 1/5/10/15/20/25, internal and speed at 5/10/15/20/25/30. Rank zero has no bonus. Manual choices are hypothetical and do not enforce a skill budget.

- Replace nonpositive base success with 0.01. Threshold = (base + clamp(1 − base, 0, 1) × procedure perk) × EffMod. The game compares RandomFloat01() strictly below threshold. Clamp only the displayed probability.
- Replace base seconds below 1 with 60 internal, 30 bullet or 20 stab. Repeat interval = max(1, seconds × clamp(1 + signed surgeon perk, 0, 1) × TimeMod). Both server factors default to 1.
- Existing normal defaults matched. The previous model missed fallbacks, gap clamping and server factors. The revised model accepts optional efficiency and time factors. The page still uses defaults. A tier-six bullet attempt with efficiency 0.5 gives 50%, even with perfect perk contribution.
- For n independent completed attempts, expected successes = np and chance of any = 1 − (1 − p)^n. Total time n × interval assumes all attempts run. A single injury can stop the sequence. SewingKit stock is manual and independent of per-item capacity. Bowl capacity was presented too definitively and is now labeled inferred in the calculator.

### Planning repeated surgery

**Verified at the locked revision.** [TerjePlayerStats.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjePlayerStats.c#L262-L289) and [Constants.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/3_Game/Constants.c) clamp retained bullets and open stabs separately to 0–9. [Clean and dirty ordinary bandages](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjePlayerStats.c#L905-L924) each have a separate 0–9 clamp. Thus stab surgery can target up to 27 entries across the three pools. Exclude covered sutures. GetViscera returns a boolean. **Configurable.** Medicine.BulletsEnabled, Medicine.StubsEnabled and Medicine.VisceraEnabled default to true in TerjeSettingsCollection.c. Their respective setters force zero or false when disabled.

**Derived estimate.** [ApplySurgeryViscera, ApplySurgeryBullet and ApplySurgeryStub](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionBandageBase.c#L261-L484) remove one target per success and charge the tool after either outcome. For w eligible targets, n available completions and fixed independent success probability p, let X follow Binomial(n, p). Complete treatment has probability P(X ≥ w). Expected remaining targets equal E[max(w − X, 0)]. Zero targets need no attempts. Fewer attempts than targets make completion impossible.

[`surgeryPlan`](../website/surgery-plan.mjs) accumulates probability directly into a final bin at w successes. Summing the probability still unfinished before each roll gives expected attempts with early stopping. Multiply by the repeat interval in seconds or the nominal tool debit for expected time or supplies. For two bullets and three field kit attempts at 50%, four of eight equally likely sequences finish treatment. Two sequences stop after two rolls, giving 2.75 expected attempts and 68.75 seconds against a 75-second budget.

The mixed-wound suture check above depends on treatment order. This estimate covers one procedure and one tool with unchanged eligibility apart from successful removals. It excludes mixed sequencing, tool changes, evolving damage, pain, infection and interruptions. Completion probability measures treatment only, with no survival prediction.

Run `node --test tests/website-model.test.mjs tests/surgery-plan.test.mjs`. Coverage includes five tools × three procedures × seven success tiers × seven speed tiers plus boundary cases. No live server values verified. Next checks are vanilla costs and injector deletion, last-use syringe replacement, partial sewing charges and interrupted multiplayer actions.

### Partial charge evidence and remaining checks

**Verified in source.** At the [TerjeMods lock](source-lock.json),
[FixVanilla/config.cpp L316–325](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/FixVanilla/config.cpp#L316-L325)
patches SewingKit on Inventory_Base with terjeOverrideSurgeryConsumeQuantity=50.
The surgery actions linked above accept a quantity item while
[ItemBase.IsTerjeEmptyQuantity](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Entities/ItemBase.c#L177-L180)
is false (quantity strictly above minimum). ActionBandageBase.c lines 315, 389
and 470 read the override after the roll and request AddQuantity(-50, true).

At the separate [vanilla comparison revision](../data/vanilla-differences.json),
[SewingKit](https://github.com/BohemiaInteractive/DayZ-Script-Diff/blob/806f1085c4f350b96ea2adfb314d16738f634659/scripts/4_world/entities/itembase/gear/tools/sewingkit.c)
inherits Inventory_Base without a quantity setter override.
[ItemBase.AddQuantity and SetQuantity](https://github.com/BohemiaInteractive/DayZ-Script-Diff/blob/806f1085c4f350b96ea2adfb314d16738f634659/scripts/4_world/entities/itembase.c#L3319-L3396)
add the signed debit and snap results at or below minimum + 0.001 to minimum.
With destroy_config true, varQuantityDestroyOnMin controls deletion.
**Derived, conditional on this server path.** A positive remainder below 50
can fund a last roll and clamp to minimum. The nominal debit can exceed the
actual quantity removed.

**Historical gap (superseded by L01 local extraction below).** The script checkout lacks CfgVehicles configs. No matching
private extraction manifest was available locally. Neither the Terje patch nor
the script class establishes effective min, max, initial quantity or deletion.
TerjeMedicine/Tools/config.cpp gives TerjeSurgicalTool_ColorBase an Inventory_Base
parent without local quantity fields. Bowl deletion assumes HasQuantity is false.
The vanilla comparison pin does not prove the server build or mod load order.

Maintainers can resolve this privately on the matching build.

1. Record build, mod order and extraction fingerprints. Resolve CfgVehicles
   inheritance through Inventory_Base and all overrides for SewingKit and both
   bowl variants. Compare varQuantityInit, varQuantityMin, varQuantityMax and
   varQuantityDestroyOnMin with runtime HasQuantity and min/max getters.
2. With an undamaged item and eligible targets, log quantity before and after
   completed successes and failures at full, minimum + 50, just under that,
   minimum + 1 and minimum where representable. Check eligibility, deletion and
   repeatability. Test interruption separately. Count actual completed attempts
   from maximum and compare a freshly spawned item. Keep extracts private.

### L01 local configuration follow-up

[Configuration review and provenance](config-resolution.md#l01-first-configuration-phase-issue-45)
resolve SewingKit init/max 100, min 0 and inherited destroy-on-min 1. Thus a full
configured kit funds two 50-unit completions. For positive current quantity q,
ceil(q/50) is the conditional attempt bound on the traced partial-charge path.
Actual spawn quantity and deletion were not observed. Both concrete bowls have no
quantity init/min/max anywhere on their complete chains; expected missing-key zeros
imply non-quantity single use, but engine HasQuantity and deletion remain unverified.
This resolves the configuration gap, not the runtime or server-build checks above.
