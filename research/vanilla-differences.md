# Coming from Vanilla DayZ

> **Rules vary by server.** This guide uses the default TerjeMods settings. Server owners can change perk requirements, starting XP, action times and medical effects. Check your server’s rules before spending perk points.

**Can you still carve wooden hooks?** Yes. By default, TerjeSkills requires Fishing **Craftsman** tier 1. A server can allow crafting without perks or disable Craftsman entirely. With the perk enabled and crafting allowed at rank zero, both hooks start at 10% condition. Disabling the perk skips the quality adjustment too.

## Quick reference

The first two gameplay columns describe the pinned scripts. The last column is advice. Modules and server settings matter.

| Familiar vanilla action | What changes by default | What to try |
|---|---|---|
| Carve two wooden hooks with a short stick and a listed tool | Unless the server waives the requirement, Craftsman also gates the bone hook, improvised rod and fish net trap | Find a rod or borrow tackle. Reach Fishing 1 and spend a point |
| Make a stone or bone knife against a rock | Survival Bushcrafter applies to the rock action and inventory recipes | Save a cutting tool until you unlock it |
| Make a hand drill | Oak uses Ancestral Technologies. Birch and palm are separate recipe classes | Check the bark and your map before blaming the perk |
| Dig worms in cold areas | Farming's cold ground perk bypasses the cold time multiplier as well as the garden placement cold check | Check Farming even if you only want bait |
| Prepare a carcass or carp | Timers start at 60 and 30 seconds respectively before applicable modifiers | Move to cover and compare tools |
| Dress a wound, then use a sewing kit | A covered stab wound can remain. Sewing actions become surgical choices | Check the wound and clean the operator’s hands or gloves and dressing separately |
| Wait for ordinary blood recovery | The default common regeneration multiplier is 0.1 | Plan for a longer recovery. Food and hydration still matter |
| Perform CPR on an unconscious survivor | The rescuer can need a perk. Knockout CPR may correct low reserves instead of giving shock | Check the patient’s condition and recruit a qualified rescuer |

The [structured guide](../data/beginner-guides.json) uses the existing section and source-pair format. Its optional `differences` keys join the [comparison records](../data/vanilla-differences.json). No navigation change.

## How a hook disappears from the menu

1. [Vanilla registration](https://github.com/BohemiaInteractive/DayZ-Script-Diff/blob/806f1085c4f350b96ea2adfb314d16738f634659/scripts/4_world/classes/recipes/recipes/pluginrecipesmanagerbase.c#L14-L167) includes CraftWoodenHook. [Init](https://github.com/BohemiaInteractive/DayZ-Script-Diff/blob/806f1085c4f350b96ea2adfb314d16738f634659/scripts/4_world/classes/recipes/recipes/craftwoodenhook.c#L1-L99) consumes one WoodenStick unit, applies −3 tool health and adds two WoodenHook results inheriting stick health. A stone knife and screwdriver both qualify. The constructor calls CreateAllRecipes and the TerjeSkills, Medicine and Radiation registration overrides each delegate before adding their own recipes.
2. [RecipeBase](https://github.com/BohemiaInteractive/DayZ-Script-Diff/blob/806f1085c4f350b96ea2adfb314d16738f634659/scripts/4_world/classes/recipes/recipebase.c#L479-L566) requires CanDo and ingredient checks and checks again on execution. [CraftWoodenHook](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/Recipes/CraftFishingSkill.c#L73-L95) combines the vanilla check with TerjeCanDo. The [Core helper](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeCore/Scripts/4_World/Classes/Skills/TerjeSkillsCraftingHelper.c#L1-L24) returns true. The [Skills helper](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/TerjeSkillsCraftingHelper.c#L1-L53) adds a rank check only for a player with skills and a registered perk.
3. [Active rank](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/TerjePlayerSkillsAccessor.c#L372-L473) is the highest purchased tier still supported by current XP. Fishing 1 alone is insufficient. [W06](skills-progression.md) gives 100 cumulative XP for level 1. [W09](skill-training.md) gives two retained results with a standard rod under ordinary defaults. The [extra retention roll](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionFishingNew.c#L1-L84) starts at 25% with zero modifier **after** vanilla spawning. That is not the chance per cast.
4. PerformRecipe spawns and applies result and ingredient changes before Do. The mod calls the inherited Do then sets each result’s health fraction. [Craftsman](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/fishing.hpp#L124-L138) supplies 35%, 45%, 55%, 65%, 75% and 100%. Default base XP is 10 once per helper call, even for two hooks. Global XP settings still apply.

| Runtime state after vanilla checks pass | Gate | Health and XP from helper |
|---|---|---|
| Registered, active tier zero, default settings | Blocked | None |
| Registered, tier zero, Skills.AllowCraftingWithoutPerks enabled | Pass | 10% fallback, base XP requested |
| Registered, active tier ≥1 | Pass | Tier fraction clamped to 10–100%, base XP requested |
| No accessor or perk unregistered | Pass through | No helper change |

Skills.EnableSkill_fish and Skills.EnablePerk_fish_craftsman default true. The [registry](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/4_World/Classes/TerjeSkillsRegistry.c#L28-L126) removes disabled entries. [Custom XML](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeCore/Scripts/4_World/Plugins/PluginTerjeSettings.c#L334) defaults off. The [manager](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeCore/Scripts/4_World/Plugins/PluginRecipesManager.c#L7-L105) adds custom recipes. Absence from that XML proves nothing about vanilla availability.

## Boundaries that matter

- **Other crafts.** W09 lists 21 recipe class gates plus two environmental knife actions. Nineteen of those recipes have active registrations in the inspected manager. Both arrow lines are comments. [BaitBase](https://github.com/BohemiaInteractive/DayZ-Script-Diff/blob/806f1085c4f350b96ea2adfb314d16738f634659/scripts/4_world/entities/itembase/gear/consumables/fishingconsumables.c#L1-L44) converts legacy bait on a dedicated server. Debug spawning a worm does not document the player attachment flow. No disabled hook or bait recipe was inferred from a missing file. The inventory covers ghillie variants, leather bags, bats, spears and the three [medical recipe additions](equipment-surgery.md). W13 owns inputs, quantities and variants. Join by exact runtime class in `recipes` until stable W13 IDs are available. Do not join translated labels.
- **Bleeding.** [ApplyBandage](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionBandageBase.c#L69-L149) adds operator and item exposure before delegation. With no perks, non-disinfected gloves give a 15% operator roll, bloody bare hands 25%. Each successful roll adds 0.1 sepsis. These are separate from the dressing roll. [Removal](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/BleedingSources/BleedingSourcesManagerServer.c#L15-L43) can cover a stab wound or suture instead. [ItemBase.AddAction](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Entities/ItemBase.c#L182-L222) substitutes operations for sewing but passes tent and shelter repair requests through. See [W01](infection-sterility.md), [W04](equipment-surgery.md) and [W11](medical-skill-interactions.md) for individual procedure conditions and roles.
- **Resuscitation.** [Vanilla CPR](https://github.com/BohemiaInteractive/DayZ-Script-Diff/blob/806f1085c4f350b96ea2adfb314d16738f634659/scripts/4_world/classes/useractionscomponent/actions/continuous/medical/actioncpr.c#L46-L62) gives 5 shock. [Terje CPR](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionCPR.c#L1-L59) checks the rescuer’s registered med.brnlife. Knockout corrections below LOW add 1 health and/or 10 blood and skip normal finish for that cycle. Disabled knockout CPR skips that finish too. [Defibrillator discharge](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Entities/Defibrillator.c#L1-L37) raises deficient reserves to LOW and gives 100 shock only on the handled branch. Otherwise the original pulse toggle and shock reset run. Critical entry uses lower CRITICAL thresholds. See [coma and knockout](hud-notifiers.md#medical-coma-and-knockout-presentation-and-revival) and [blood recovery](blood-transfusion.md).
- **Survival.** Core replaces hunger and thirst ticks but retains the reserve and movement formula. Skills scales both using energconsmod and movement-specific perks. Heat buffer stage feeds sleep and early influenza recovery. The positive-buffer influenza branch requires a value strictly below 1.25 before perk adjustment. Warming up does not guarantee recovery. See [condition rules](conditions-symptoms.md) and [skill formulas](skill-modifier-formulas.md). Radiation has separate area and sickness calculations. A roof can exclude rain exposure while other sources remain.

## Evidence and compatibility

[DayZ Script Diff 806f1085c4f350b96ea2adfb314d16738f634659](https://github.com/BohemiaInteractive/DayZ-Script-Diff/tree/806f1085c4f350b96ea2adfb314d16738f634659) follows W05. [TerjeMods e924a028ac68bd433786c4394ee5ec4759998984](https://github.com/TerjeBruoygard/TerjeMods/tree/e924a028ac68bd433786c4394ee5ec4759998984/) follows [source-lock.json](source-lock.json). These are independent snapshots, with no matching retail build, engine, complete vanilla config archive, mission economy, server profile or live session established. No IntenZ claims. Other mods can intercept registration, overwrite configs, or skip super in a later override.

The 63 records include 52 changes traced in source, five retained registrations or inheritance paths and six unresolved comparisons. Verified-source means a traced script branch under the stated conditions. It does not imply in-game testing. For added systems, vanilla evidence identifies the comparison point, not an assertion that all similar mechanics are absent. The symbol field identifies the primary methods. Each evidence key resolves to a path and inclusive lines under its source commit. Items are runtime classes, catalog is the exact subset in the wiki, conditions include injuries, skills use skill.perk or standalone skill IDs. Importance and player impact are editorial. Settings name the controls relevant to the described branch. Optional modules are identified in text. Unchanged refers only to the stated check.

## Reproducing and extending the scan

Run from the wiki root with Node 22+ and clean checkouts. Use separate checkout paths for the two variables.

```powershell
node --test tests/vanilla-differences.test.mjs
$env:TERJE_ROOT = 'C:\src\TerjeMods'
$env:DAYZ_ROOT = 'C:\src\DayZ-Script-Diff'
node --test tests/vanilla-differences.test.mjs
node tools/vanilla-overrides.mjs $env:TERJE_ROOT e924a028ac68bd433786c4394ee5ec4759998984 $env:DAYZ_ROOT 806f1085c4f350b96ea2adfb314d16738f634659 > candidates.local.json
```

[Checked-in leads](vanilla-candidates.json) cover 88 selected Terje files. The 872 rows are 91 modded declarations, 30 other script classes, 247 override declarations, 25 registration calls, 417 config classes and 62 numeric constant candidates. These overlap. The snapshot omits a baseline index. The CLI scans all tracked C, CPP and HPP files and optionally joins a second checkout by declared name. Supply other repository paths and SHAs for another mod. It follows the clean-checkout approach in tools/skills-extract.mjs. W09 recipe links are validated separately.

The scanner masks comments and quoted strings and balances braces. A same-name super call following a branch is only a possible conditional call. A missing call can mean replacement, inheritance through another helper or a parser miss. It does not expand macros, evaluate #ifdef, resolve all signatures, load PBOs or prove reachability. Last matching baseline declaration wins. Config names include additions and patches. Numeric changes require comparable declarations. ConstructionHelmet is not building logic. A compatibility class under SATORU_SAVE_LOOT_ON_DEATH_MOD is not a general loot rule. Review base callers, child classes, settings and registration manually before promoting a lead.

## Remaining comparisons in priority order

1. **P0** Match the running build and vanilla item configs. Test hook ranks 0/1, bypass and disabled registration with identical inputs. Verify two result health values and one XP event. Check arrow registration elsewhere and normal bait attachment. Reconcile W13 IDs.
2. **P1** Validate sibling drills, clothing yields, splint quantities, repair target configs, cooking vessels and alternate tool paths. Replay knockout, adrenaline, sepsis and overdose boundaries on a dedicated server.
3. **P2** Compare wetness transfer and heat buffer generation, construction, dismantling, loot economy and stash visibility with complete configs and mission files. Expand the snapshot to a full checkout scan. Keep unfinished TerjeElectronics outside released gameplay per [W07](module-inventory.md).
