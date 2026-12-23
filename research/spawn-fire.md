# Fresh spawn • Survival and ignition

**Verified** means static trace in [TerjeMods](https://github.com/TerjeBruoygard/TerjeMods/tree/e924a028ac68bd433786c4394ee5ec4759998984) and separately [DayZ scripts](https://github.com/BohemiaInteractive/DayZ-Script-Diff/tree/806f1085c4f350b96ea2adfb314d16738f634659). Below, T = `TerjeSkills/Scripts/4_World/`, V = `scripts/4_world/`, I = V + `entities/itembase/`, A = V + `classes/useractionscomponent/actions/`. No live observations. Defaults are configurable (T `Plugins/TerjeSettingsCollection.c:107–108,143–151`). Reuse [XP events](../data/skill-training.json), [crafting](crafting.md) and [camp model](survival.md).

## Which action pays?

1. A `continuous/actionlightitemonfire.c:22–102` checks non-ruined items, range, unlit recipient outside cargo and both sides of the pairing. Holding a source needs held.CanIgniteItem(target) and target.CanBeIgnitedBy(held). Reverse both for a held recipient. The ordinary continuation rechecks eligibility (fireworks exception). Cancellation before finish misses both awards.
2. [Mod callback and finish](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionLightItemOnFire.c#L1-L105) replace ordinary time for living skill users with positive override by max(1, 15 × clamp(1 − 0.02 × Survival level, 0, 1)) seconds at defaults. Otherwise vanilla time is 4 s (A `actionconstants.c:97`). With target item and player skills, require random float below base + clamp(1 − base) × clamp(Pyromaniac value), clamps to [0,1]. Default 0.20 rises to 0.28 at tier I.
3. Then Streatman_CanIgnite tests held.CanIgniteItem and target.**IsThisIgnitionSuccessful**, or held.CanBeIgnitedBy and target.**IsTargetIgnitionSuccessful**. Both success methods default true (`scripts/3_game/entities/entityai.c:580–607`). A failed roll or check awards 10 base XP and calls source.OnIgnitedTargetFailed and recipient.OnIgnitedThisFailed. Passing awards 50 **before** vanilla repeats the applicable check (held source takes precedence, A same file lines 104–137). Vanilla calls source.OnIgnitedTarget and recipient.OnIgnitedThis on success or the failure pair otherwise. A changed result need not reverse XP. Without the mod branch, vanilla alone handles finish.

### Location first

I `fireplacebase/fireplace.c:573–691,728–747` and `fireplacebase.c:47–85,2390–2441`. Place an unattached, unlit fireplace with kindling off water. Non-oven placement checks can block the action early, including exposed rain ≥0.1 and an interior roof inside the 5 m smoke clearance test. At finish wetness ≥0.2 fails even under cover. A non-oven checks interior clearance and, if unroofed, rain ≥0.1 or wind ≥80% of weather maximum. A blocked prompt earns nothing. Shelter can help, but a low ceiling can remove the option.

I `fireplacebase/fireplaceindoor.c:303–360` and `ovenindoor.c:284–338` check kindling and wetness separately from outdoor weather. I `fireplacebase/barrelholes_colorbase.c:470–532` needs an open barrel with kindling, rejects water at finish and lacks the same wetness check. Continued burning is separate (I `fireplacebase.c:1802–1876`, including wetness >0.40).

### Source costs per completed attempt

Paths relative to I. Count current usable condition or quantity, never infer full stock from a class name.

| Source | Eligibility and resource trace |
| --- | --- |
| Matchbox, `matchbox.c:9–38` | Quantity >0 and wetness <0.05 (STATE_DAMP in `scripts/3_game/constants.c:936`). Both callbacks take 1 quantity. |
| Petrol lighter, `petrollighter.c:3–40` | Quantity >0. Both take 0.5 quantity. |
| Hand drill, `handdrillkit.c:4–42` | CanIgniteItem returns true. Both take 20 health, including birch and palm subclasses. |
| Road flare, `roadflare.c:28,226–291,442–462` | Turn on in hands first. CanIgniteItem requires energy manager working. No discrete per-finish debit found. The 60 constant marks a final phase and the smoke timer is separate. Neither establishes total burn seconds. |
| Torch and portable gas stove, `torch.c:141–157,765`, `portablegasstove.c:403–417` | Require working energy manager. Budget ongoing consumption. Burning fireplaces above can supply the reverse direction, including open burning barrel. Check the held item accepts ignition. |
| Blowtorch, `blowtorch.c:80–107` | A `continuous/actionlightitemonfirewithblowtorch.c` has its own 4 s component, energy precheck, switch-on, interruption if stopped and switch-off. Finish delegates to parent so expect the mod roll under this inheritance. Success explicitly deducts usage × 4 from canister. No corresponding explicit failure debit found. Measure total running cost locally. |

**Local configuration / derived:** [L01 extraction](config-resolution.md#l01-first-configuration-phase-issue-45) gives 1200 energy units at 1 unit/s: theoretical 1200 s (20 min), with capacity supplied by the script fallback. Matches hold 100 units (100 nominal attempts), lighter 20 (40 attempts), and all three drill classes resolve to 100 HP with TerjeSkills (five full-health 20 HP debits). Actual spawned stock, usable flare duration and repeated finishes remain **unknown**. `scripts/3_game/tools/component/componentenergymanager.c:181–189,228–229` reads usage, initial energy and capacity from game config outside these scripts. Given measured remaining usable seconds B and fixed ordinary time t, floor(B/t) is only an ideal action-time bound at that level. Setup, relighting another target, expiry and interruptions reduce opportunities. A lit target no longer qualifies. No flare advantage in the roll or guaranteed spawn supply found.

**Derived**, assuming reliable target checks, no XP scaling and repeated eligible finishes at fixed level, mean base XP = 10 + 40 × roll probability. Level zero gives 18 per match, 36 per whole lighter unit or 0.9 per drill HP for full debits. That's 72 XP per minute of ordinary action time alone versus a theoretical 270 with the special 4 s component. Level one with Pyromaniac I gives 21.2 per finish in 14.7 ordinary seconds. These comparisons exclude travel, materials and successful fires ending a sequence. Don't convert them into expected food or server XP rates.

## Spending the first point

[Survival config](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/survival.hpp), `TerjeSkills/stringtable.csv:122–133,217` and [tier data](../data/skills.raw.json). Each choice below starts at level 1 for one local point.

- **No igniter** — Ancestral Technologies (anctech) opens CraftHandDrillKit with oak bark and a short stick. Check birch or palm access first. V `classes/recipes/recipes/{pluginrecipesmanagerbase,crafthanddrillkit,crafthanddrillkitbirch,crafthanddrillkitpalm}.c` registers independent variants. Only oak has the observed gate and helper award. Bushcrafter (bushcraft) may solve a missing cutting tool first via CraftBoneKnife or CraftStoneKnife. T `Classes/Recipes/CraftSurvivalSkill.c:1–24,121–168` and `Classes/TerjeSkillsCraftingHelper.c` require registered rank by default, set tier I recipe result health to 35% and award 10 for enabled gain calls. AllowCraftingWithoutPerks can bypass rank with 10% fallback health. Avoid assuming a fresh drill has maximum HP.
- **Few attempts** — Pyromaniac (startfire) improves the roll. **Long camp** — Fire Efficiency (maintngfire) stores 1.25 on a passing FireplaceBase target. T `Entities/FireplaceBase.c:5–19` divides fuel rate by that factor, so 80% consumption at equal conditions (I `fireplacebase.c:1720,1849`). No duration guarantee or reset on an unperked light seen there.
- **Exposure while travelling** — T `Classes/Environment/Environment.c:3–32` scales the signed distance from comfort by clamp(1 − 0.01 × level × 0.5). The [official summary](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/WIKI/en/Skills/README.md#L147-L154) lists 1% per level before the configurable factor. Cold Resistance (coldres) I then multiplies only negative distance by 0.95. Skip this purchase for heat alone.
- **Stay alive** — T `Entities/PlayerBase.c:214,374–390` adds back a clamped 1% per level of zombie hit-zone Health damage on dedicated server with damage allowed. No shock refund in this handler. Prefer useful stick cooking (5 on non-burned code 1, T `Classes/Cooking.c`) over seeking infected kills (5, T `Entities/ZombieBase.c:41`). `TerjeCore/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierLifetime.c:3–12` increments lifetime at one-second timeout. T `Entities/PlayerBase.c:270–284` awards 100 at exact multiples of 3,600 seconds. Both this and `TerjeStartScreen/Scripts/4_World/Entities/PlayerBase.c:74–97` override the callback without super. Verify which runs with both modules before budgeting passive XP.

**Local observation plan** — record build, module order, settings, level, ranks and XP before and after. Compare identical dry targets in both directions where supported, then vary rain, roof, wetness and wind one at a time. Log prompts, cancellations, completed time, callbacks, actual fire, resource deltas and useful cooking time. Time flare activation to loss of working state, count finishes on prepared targets and retries separately, repeat across fresh samples. Check lifetime crossing 3,600 with and without StartScreen.

## Loose kindling or a prepared fire? (#45 L02)

**Recommendation.** For XP alone, split surplus material into individual eligible ground targets where possible. Retry a failed target only while still eligible. For a winter stop, gather dry fuel and find a sheltered, smoke-clear site first. Prepare the fireplace before starting a scarce flare if you want Fire Efficiency. Keep dressings for injuries and useful books or access cards for their original purpose. A successful loose light also creates a fireplace that can take more fuel if slots and conditions permit.

**Verified, held ordinary source.** I `{paper,bark_colorbase,rag,bandagedressing,giftwrappaper,eyemask_colorbase,itembook}.c` implement CanBeIgnitedBy (no hierarchy parent), IsThisIgnitionSuccessful and OnIgnitedThis. Include Paper descendants MorsecodeLeaflet_blood/fire/coffee and PunchedCard (`paper.c`, `punchedcard.c`). Check actual inheritance and inventory permissions before generalizing. WoodenStick and Firewood are fuel. Neither is a substitute for ignition kindling.

| Stage | Loose on ground | Prepared ordinary Fireplace on ground |
| --- | --- | --- |
| Prompt and continuation | Common pairing checks above. No Fireplace-only location precheck. | Requires kindling. A `continuous/actionlightitemonfire.c:56–101` also calls CanIgniteEntityAsFireplace for non-oven Fireplace. |
| Recipient check | I `fireplacebase/fireplace.c:728–747` rejects water, exposed rain ≥0.1 or a roofed interior failing the 5 m test. No explicit wetness or wind test here. A completed failed check can still pay 10. | Same file :573–691, checks in Location first above. A missing prompt or interruption pays zero. |
| Passing mod check | 50 base XP. The target is still the loose item when the perk hook runs. | Same XP and time. Active maintngfire applies to this existing target, even before the vanilla recheck. |
| Vanilla success | :697–726 creates Fireplace at the item, requests attachment of the **entity**, calls StartFire then OnIgnitedThis (which calls StartFire again, guarded by burning state). No split or transfer-result check here. | :592–627 starts the existing fire. No second material pair required for a failed attempt. |

The extra roll, ordinary timing and source debits above apply to both. No kindling debit found in the loose failure callbacks. Verify actual retries, attachment and condition changes. I `fireplacebase.c:1760–1850,1957–1958` can stop even a newly created fire in strong exposed wind or above 0.40 wetness. StopFire calls SpendFireConsumable(0), which can exhaust a partly used unit. The absence of a loose wind check does not guarantee useful heat.

**Verified crafting.** V `classes/recipes/recipes/pluginrecipesmanagerbase.c:17` registers [CraftFireplace](../data/crafting.json). In sibling `craftfireplace.c` Init/CanDo/Do (:3,82,95), check the ingredient lists, damage ≤3, minimum quantity setting 1 and different types **and** first slot IDs. A short stick plus a rag, paper or bark is an example. Firewood is also listed. The recipe does not mandate a stick. Each positive-quantity input creates a matching attachment, transfers properties, sets quantity 1 and cleanness 0 and subtracts one from the original. Otherwise it requests transfer of the entity. A stick stack and an oak stack of eight each thus leave seven each on successful splitting. Directly lighting that oak stack requests all eight as one target.

Ordinary world crafting adds **4 s once per prepared target** (relative length 1 × 4 s, excluding debug, handling and travel). See V `classes/recipes/recipebase.c:95–97`, `scripts/3_game/constants.c:675`, V `plugins/pluginbase/pluginrecipesmanager.c:140–143`, A `continuous/actionworldcraft.c:16` and V `classes/useractionscomponent/actioncomponents/cacontinuouscraft.c:19–28`. **No Survival award found** for CraftFireplace. The pinned tree has no Terje override of this recipe. TerjeCore `Scripts/4_World/Classes/Crafting/RecipeBase.c`, T `Classes/Recipes/PluginRecipesManagerBase.c` and `Classes/TerjeSkillsCraftingHelper.c::DoCraftPerkRequired` show no automatic blanket award. The enabled gain call on CraftHandDrillKit is separate. Budget zero crafting XP here.

**raw_config.** [L02 selection](../data/spawn-config.json) from the same private resolution as L01, under kindling. CfgVehicles initial/max for Bark_Oak, Bark_Birch and Bark_Palm are 1/8 each, WoodenStick 1/50 and BandageDressing 4/4. Their CfgSlots Slot_OakBark/BirchBark/PalmBark stackMax are 8 each, Slot_WoodenStick 10, Slot_MedicalBandage absent. Paper quantity and Slot_Paper limit absent. Bandage and paper canBeSplit 0, bark and stick 1. Manual splitting and recipe code are distinct. Slot_Rags gives 6 although `TerjeMedicine/FixVanilla/config.cpp:234–242` declares Rag max 10 with splitting. The resolver reports ambiguous Rag quantity and splitting, so leave those unknown. I `rag.c:19–40` limits multi-rag attachment to a player and splitting on a working torch. Neither establishes fireplace transfer above the slot limit. Compare 1, 6 and (if available) >6 rags, recording ground remainder and actual attachments. No assumed automatic split.

### How long can it feed the fire?

**Verified inputs, derived depletion.** I `fireplacebase.c:53–74,239–258,748–756,1402–1537`, I `fireplacebase/fireplace.c:225–235`, V `classes/cooking/fireconsumable.c:1–12` and T `Entities/FireplaceBase.c`. Start at full type energy E. Selection favors lowest type energy. Every 3 s of Heating deduct 1.5 × rate / factor energy from one current unit. Rate is 1 ordinary, 0.92 stones or 0.85 oven. Factor starts at 1 and becomes 1 + active perk value on a qualifying prepared light. Depletion takes ceil(E / debit) ticks in ideal arithmetic. Excess debit is discarded. Paper descendants, books, gift wrap and eye masks delete the entity. Other stacks decrement one unit and reset energy if more remain. Sum ticks **per unit**. Six successfully attached rags give 108 nominal seconds and one successful ignition opportunity. Six singles can support six successes.

| Material per unit | E | Ordinary seconds | Prepared tier I seconds (factor 1.25) |
| --- | ---: | ---: | ---: |
| Paper, gift wrap, punched card, eye mask | 5 | 12 | 15 |
| Rag, bandage, birch or palm bark | 8 | 18 | 21 |
| Oak bark | 10 | 21 | 27 |
| ItemBook | 20 | 42 | 51 |
| WoodenStick | 30 | 60 | 75 |
| Firewood | 100 | 201 | 252 |

Paper plus one stick gives 72 nominal seconds, or 90 with tier I on the prepared fire. These are scheduled spending intervals. Empty stock is checked before the next debit. Floating-point boundaries, engine timing, previous depletion, wetness, interruptions and cooling make observed flame and warmth windows unknown.

**Winter and food.** I `fireplacebase.c:41–48,72,87–88,1825–1907,2580–2583` adds a nominal 30 °C per heating step before weather penalties and clamps. An exposed open non-oven can soak at rain ≥0.4 or combined wind/snow ≥1.5. CanCookOnStick requires fireplace temperature ≥100 °C. Starting at 0 °C with no penalties takes four ideal updates, already the entire paper budget. A `continuous/actioncookonstick.c:1–55` also needs compatible food on the held stick and excludes a base oven. V `classes/useractionscomponent/actioncomponents/cacontinuoustimecooking.c:39–78` uses the food's own baking time and minimum temperature. Direct food slots on a regular Fireplace require oven stage (I `fireplacebase/fireplace.c:90–124`). Bring extra fuel, allow for food heating and monitor cold, shelter and exposure separately. See [camp heat transfer](survival.md).

## One-flare progression for #41

**Derived, no observations.** Run `node scripts/compare_ignition.mjs` for the tables. [Model](../website/ignition-training.mjs) uses [action evidence](spawn.json), L01 seconds and stock, training events, skillPlan, canPurchase, perkState, skillLevel and survival.ignition. Inputs are hypothetical eligible fresh allocations within ten levels, Skills enabled, in bounds, default XP ×1, no competing XP, immediate purchases, no profile writes. See [allocation and loss order](spawn-risk.md#starting-levels-paid-tiers-and-loss). Do not use this fresh-only model for returning profiles, disabled Skills, unconfirmed eligibility or unknown server modifiers.

Each finish branches into +50 with probability p and +10 otherwise. Assume independent rolls, reliable vanilla checks, a reusable failed target and one target consumed per success. Recompute level, affordable queue prefix, probability and time before every action. One repeated perk ID buys one more tier. The first unaffordable entry blocks later purchases. Pyromaniac I–VI needs levels 1/5/10/15/20/25 and costs 1/1/1/1/1/2. The default thresholds give 28/36/52/68/84/100% conditional rolls. Bank saves for Survival Instinct alone. Pyro buys I–III as available, then Instinct, then IV–VI. Camp buys Fire Efficiency I first, delaying Pyromaniac I until level 2 from a one-point start.

The dynamic program merges paths only at equal attempt count, successes and elapsed action/handling tenths. These determine XP and used targets. Charge setup for successes plus the current target before testing the next finish. Stop at stock, target or time limit, including a finish exactly at expiry. Sum terminal probability mass, with no sampled rolls or fractional XP awards. Work scales with reachable states and memory with two adjacent layers. Whole-second setup and handling inputs and a 1,200 s computational horizon bound this comparison. Other timing, expiry order and actual stock need measurement.

**Ideal envelope.** One continuously working flare, unlimited ready dry targets, zero handling, gathering, buying or switching time. A frozen level 0 would fit 80 actions. Even failures level the player here. Gain excludes starting XP. The upper endpoint times 50 is the all-pass XP ceiling for these rows. Instinct columns are unconditional chances of buying the perk by the end and still having it active after one subsequent default −100 XP loss. Arithmetic rounded, tiny positive tails shown as inequalities.

| Start level (XP) | Queue | Finishes min–max | Mean finishes | Mean successes | Mean XP gain | Instinct | After loss |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 (0) | Bank | 85–107 | 89.70 | 17.94 | 1,615 | <0.01% | <0.01% |
| 0 (0) | Pyro | 85–107 | 92.21 | 34.88 | 2,317 | 5.62% | 2.86% |
| 1 (100) | Bank | 87–108 | 91.14 | 18.23 | 1,641 | <0.01% | <0.01% |
| 1 (100) | Pyro | 87–108 | 94.25 | 37.93 | 2,460 | 22.72% | 15.75% |
| 1 (100) | Camp | 87–108 | 93.93 | 37.01 | 2,420 | 18.83% | 12.69% |
| 5 (500) | Bank | 92–113 | 96.36 | 19.27 | 1,735 | 0.26% | 0.06% |
| 5 (500) | Pyro | 92–113 | 100.99 | 48.87 | 2,965 | 99.08% | 97.70% |
| 10 (1,500) | Bank | 104–123 | 108.09 | 21.62 | 1,946 | >99.99% | 99.99% |
| 10 (1,500) | Pyro | 104–123 | 115.14 | 72.90 | 4,068 | >99.99% | >99.99% |

Instinct costs two local points at level 15 (2,750 XP). Aim for 2,850 to retain activity in this single-loss scenario. At level 5 the Pyro queue starts with three unspent points, needs another 2,250 XP to buy Instinct and 2,350 to buffer it. At 15, after Pyro IV and Instinct, nine points remain. Loss can deactivate paid ranks. Percentage loss, reset, deletion and different settings invalidate this buffer. Instinct only removes an extra targeting check while unconscious. Spending all ten creation levels on Survival leaves none for other skills.

**Resource sensitivity.** Same level 5 Pyro start, 1,200 s window and ready targets. All ordinary sources initially take 13.5 s with 24.4 mean XP per eligible finish. Use each source alone. Costs per failure and success are above.

| Stock assumption | Mean finishes | Mean action seconds | Mean XP gain |
| --- | ---: | ---: | ---: |
| One full working flare | 100.99 | ≈1,200 | 2,965 |
| Dry full Matchbox, 100 attempts | 99.80 | 1,183 | 2,920 |
| Full PetrolLighter, 40 attempts | 40 | 517 | 984 |
| Full-health HandDrillKit, five attempts | 5 | 67.5 | 122 |

A flare spends time while handling gear. Unused matches and lighter stock can be saved. A crafted drill may have much less health. Count bark and stick for the drill separately from the fire. The special blowtorch and continuously powered sources lack comparable usable stock here.

**Illustrative field constraints, not measured timings.** Give the same flare user 24 separate eligible singles, 5 s placement per new target and 2 s handling per attempt. Loose targets average 58.76 finishes, 23.90 successes and 1,544 XP (maximum 1,730). Give them 24 additional sticks and charge another 4 s per new target for crafting during the flare. Prepared fires average 58.22 finishes, 23.62 successes and 1,527 XP (maximum 1,660). Neither reaches Instinct. Pre-crafting outside the clock removes this modeled time difference. More frequent successes can exhaust limited kindling sooner. One useful sustained fire may be worth more than additional XP. No optimal allocation follows from these examples.

**Observation extension v1, n = 0.** Pair both methods at the same starting XP, paid ranks, source condition, site and weather. Record build, module order, settings and season or mark unknown. Log XP before/after construction separately, ground and slot quantities, first prompt, start/finish times, interruptions, source and target deltas, XP, actual flame, depletion by unit, extinction, cooking prompt and completed food. Repeat with a fresh target at tier 0 and I of Fire Efficiency, plus one weather change at a time. Count attempts per flare from activation to loss of working state, separating retries from target changes. Use only controlled test characters for loss checks.
