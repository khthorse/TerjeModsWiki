# Fresh-spawn food and fishing access

Verified here means a static trace, with configurable defaults. No server observations. Paths below use two independent roots, [D = DayZ scripts](https://github.com/BohemiaInteractive/DayZ-Script-Diff/tree/806f1085c4f350b96ea2adfb314d16738f634659/scripts) and [T = TerjeSkills](https://github.com/TerjeBruoygard/TerjeMods/tree/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills). W denotes T/Scripts/4_World.

## Check the route before spending

D/5_mission/mission/missionbase.c:108–140 selects world data by name. D/3_game/worlddata.c:132–200 interpolates temperature by game date and time. The monthly anchors below are °C before local effects. Both worlds accept replacement 12-entry min/max arrays via CfgGameplayHandler.

| World and source under D/4_world/classes/worlds | Temperature anchors | InitYieldBank after clearing inherited entries |
| --- | --- | --- |
| Livonia (enoch.c:40–106) | January −7 to −2.5, July 20.4 to 25 | Carp, mackerel, sardines, bitterlings and junk |
| Nasdara (nasdara.c:29–116) | January 3.4 to 17.4, July 14.4 to 38.4 | Carp, catfish, round goby and junk |

D/4_world/systems/animalcatchingsystem/yielditems/yieldsfish.c:82–94,189–201 enables pond and rod masks for both carp and catfish. Thus the vanilla Nasdara scripts support rod candidates. The pins do **not** establish usable surfaces along a spawn route, accessible gear, loot, mission date, water safety or local overrides. Record fishing independently as available, limited, unavailable or unknown. For limited access count travel and time exposed. For unknown access hold a fallback until confirmed. Never select winter by computer date.

**Recommendation.** In mild Livonia, fish near cover when equipped and able to cook. In winter dry off and secure heat before committing to a stationary wait. On a hot dry route prioritize potable water and shade, then ready food. When fishing is unavailable skip rod investment. Nearby poultry can beat a detour if a blade and heat are available. Preparing someone else's fish avoids rod costs entirely. Farming fits a defendable return route with water, seed and time. A plot, sowing, watering and harvest can pay 105 Farming XP, but planting alone cannot solve immediate hunger. Five chickens killed and prepared with neutral tools can give 100 Hunting XP without headshots. These [training examples](skill-training.md) measure progression only. No comparable calories per minute, loot density or time to first meal established.

## Can the player start?

Use [crafting records](../data/crafting.json) and [helper rules](crafting.md). W/Classes/Recipes/CraftFishingSkill.c:1–94 and W/Classes/TerjeSkillsCraftingHelper.c:3–50 gate CraftFishingRod, CraftFishNetTrap, CraftBoneHook and CraftWoodenHook on active fish/craftsman I by default when registered. AllowCraftingWithoutPerks bypasses the rank check. An eligible completion pays 10 base XP once. Tier I sets 35% normalized result health. Budget replacements.

- D/4_world/classes/recipes/recipes/craftfishingrod.c:7–72 consumes rope and an empty long or sharp wooden stick. One wooden stick yields two wooden hooks or one bone yields one bone hook with an accepted cutter (6 base seconds and 3 tool HP per hook recipe).
- A found rod with usable hook skips crafting. Without gear or the 100 XP for level 1, look for supplied fish to prepare or an eligible unread Fishing book. Crafting cannot earn its own prerequisite by default.

## Follow one cast

D/4_world/classes/useractionscomponent/actions/continuous/actionfishingnew.c:22,159–234,430–490 checks fresh/sea surface conditions and a usable attached hook, rolls for a signal and evaluates the player's timing. A hook can pass ActionCondition without bait. D/4_world/systems/animalcatchingsystem/catchingcontexts/catchingcontextfishingrodaction.c:36–46,76–171,210–369 resolves environment, gear modifiers and events. Under ordinary play outside quick fishing:

| Event | Cost and result |
| --- | --- |
| Release outside signal | OnSignalMiss rolls hook and bait loss. No spawn. |
| Let signal pass | OnSignalPass removes bait and calls wear. |
| Hit signal | Roll hook loss first. A missing/deleting hook can prevent spawn. After the attempt remove bait and call wear even on Terje rejection. |

[W/Classes/UserActionsComponent/Actions/ActionFishingNew.c:3–210](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionFishingNew.c#L3) calls super.TrySpawnCatch then deletes rejected results. With skills, retention is b + (1 − b) × clamp(0.02 × Fishing level, 0, 1), b default 0.25. See T/fishing.hpp:1–16, W/Classes/TerjePlayerSkillsAccessor.c:533–564 and W/Plugins/TerjeSettingsCollection.c:165–175. Without a skills accessor the extra chance starts at 1.

Only a retained non-null result invokes TerjeProcessingSpawnCatch. Dedicated-server success XP applies even to junk. Whole-fish recognition gates the duplicate roll. The configured 10 failure XP branch cannot be reached from this caller. T/Fishing/config.cpp:16–29 gives 50 × 1 standard or 50 × 0.5 improvised, truncated before ordinary scaling.

**Derived estimate.** Holding level 0 fixed, each non-null vanilla spawn averages 12.5 or 6.25 base Fishing XP under uniform retention rolls. At level 1 retention reaches 26.5%. These values exclude pre-spawn losses and preparation. XP per cast, per hook and per minute remain unknown. Even against identical spawn opportunities the standard rod pays double catch XP, so avoid spending scarce rope when already equipped.

## Which first Fishing point?

All options below require level 1 and one local point for tier I (T/fishing.hpp, [localized IDs](../data/skills.raw.json)). With a working kit compare the following alternatives to Craftsman.

- Food quantity. Sushi Master (masterf) raises the registered fillet multiplier from 0.20 to 0.28 of vanilla normalized output, a relative 40% increase before rounding. Lucky Fisherman (fishmluck) modifies quality (base × 0.2 + perk when registered and active) and at tier I rolls 5% for an extra whole fish. No second XP call.
- Wear. Skillful Hands (strgarms) reduces the registered dedicated wear override from 5 to 4.5 HP each on surviving hook and rod. Reliable Hooks (reliabgear) scales hook and bait loss roll probabilities by 0.9, leaving direct bait removal intact.
- Time. Clever Fisherman (skfishman) multiplies the vanilla chance coefficient and signal duration by 1.1 and divides signal start time by 1.1. Quick Cleaning (quickclean) reduces the 30 s base preparation to 27 s before other changes.

W/Classes/Recipes/PrepareFish.c:3–105 and T/Animals/config.cpp:247–277 give carp 25 preparation XP before tool adjustments, 12 with stone or 50 with hunting knife under defaults. The registered knife surcharge for carp is 50 × 0.6 = 30 HP before Skillful Hands, in addition to D/4_world/classes/recipes/recipes/preparefish.c:8 declaring −4 HP. Check frozen input (prepareanimal.c:61–65). Catfish has no explicit entry in this Terje list. Verify inherited config before assigning any award.

**Local check.** Record build, enabled modules, in-game date, weather, surface, rod, hook, bait, perks, starting HP and XP. Separate releases, missed signals, hook losses, rejected spawns (server trace needed), junk and retained fish. Log elapsed time, final gear, XP, raw and cooked quantities and fuel. Repeat with matched equipment and fixed level. Mark unobservable branches unknown.
