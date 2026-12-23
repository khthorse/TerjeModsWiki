# Fresh starts and the #41 planner contract

[Scenario fixtures and player copy](../data/beginner-guides.json) · [Action constraints and candidate IDs](spawn.json) · [Ignition](spawn-fire.md) · [Food and maps](spawn-food.md) · [Detection, starting XP and loss](spawn-risk.md)

The three reviews contain pinned static traces, derived estimates and optional observation protocols. No live observations here. Treat XML, server configuration, loadout, calendar, module order and other mods as unknown outside explicit examples. A possible spawn flare is an inventory assumption. Do not infer an IntenZ preset.

## Reading the data

- Join spawn.examples to the guide entry ID. Each example is an independent hypothetical new profile. Budget counts whole starting levels, purchases lists first tiers by skill, target is skill.perk.tier. Gear lists assumed resources, not a complete inventory. Limited fishing means a usable opportunity with constraints. Null means ask or branch, never assume access. Unavailable excludes fishing plans even on a world with rod yields. Keep map, weather/season, pressure, access and gear independent.
- Use [lifecycle](../data/character-lifecycle.json) allocation gates and absolute XP precedence before applying [skills](../data/skills.raw.json) cumulative thresholds. Reuse skillLevel, skillPlan, canPurchase and perkState in website/skills.mjs. Sum allocated levels against the creation budget. Charge each tier sequentially to its own skill. Preserve high-water level, paid tiers and actual balance for returning players. Show both missing XP and missing points. Reaching the threshold alone may leave an unaffordable perk.
- Join action keys to skill + id in [training](../data/skill-training.json). Resolve awardLines through files, ordinary scaling after local truncation where applicable, plus books separately. Requires lists necessary checks, including reward conditions. Resolve recipe examples through [crafting](../data/crafting.json) registration, ingredients and active perk gates. Actions are selected annotations, not an exhaustive simulation. Resource numbers are positive costs per applicable callback at defaults. HP means health points. Timings are seconds. Missing or null costs are unknown. Use [survival](../data/survival.json) heat.fire, environment.comfort, movement.load and food.processing independently. Never count a successful XP check as guaranteed heat or edible food.
- Priorities are editorial shortlists keyed by need. Resolve skill.perk through the catalogue including module availability, localization, level arrays and point costs. Default first tiers below need level 1 and one local point. Survival Instinct instead needs level 15 and two. Exclude impossible routes first. Compare near-term survival, sustainable access, retained unlocks after a loss, then opportunity cost of replacing naturally earned levels. Report alternatives when evidence cannot separate them. Use player estimates for travel, setup, weather windows, food value, exposure and failure rates. Do not convert conditional rolls into hourly income.
- Keep manual inputs separate from planner saves and My Character. Label effective settings and their provenance. Gate profile and override integration on CHR1/CHR2 and SRV1, runtime conclusions on RUN1/RUN2. Recompute after any override and surface missing prerequisites or no feasible plan. No optimizer or private data in this change.

## When other first levels win

These alternatives supplement the linked traces. Paths relative to TerjeSkills/Scripts/4_World unless marked Medicine (TerjeMedicine at the same script root). See [modifier formulas](skill-modifier-formulas.md) and [training examples](skill-training.md).

| Need | First purchase and verified hook | Tradeoff and natural progression |
| --- | --- | --- |
| Game nearby | Meat Hunter, Classes/Recipes/PrepareAnimal.c:153–185, meat quantity | Choose with cutting tools and reliable prey. Kill and prepare for variable XP. No benefit to a bank-only route. |
| Camp | Rich harvest, Entities/PlantBase.c:96–107, capped quantity | Harvest pays 60 even if quantity is poor. Wait for crops only with a return route. |
| Water scarcity | Saving Water while idle or Hydration Control sprinting, Classes/PlayerModifiers/ThirstMdfr.c:13–30 | Digest food and drink for variable Metabolism XP. Neither perk solves missing water. |
| Repeated injury | Wounds Healing, Medicine Classes/TerjeModifiers/TerjePlayerModifierWounds.c:27, versus Master of Dressing, Medicine Classes/UserActionsComponent/Actions/ActionBandageBase.c:11,45 | Patient recovery versus faster operator bandaging. Immunity grants two points per new level. Recovery awards are conditional. Treat real wounds for bandaging XP (50), never manufacture injuries. |
| Load or distance | Heavyweight, Entities/PlayerBase.c:245–258, reduces effective weight. Marathoner, Classes/StaminaHandler.c:184–203, improves positive running/walking stamina recovery | Drop spare weight first. Wood gathering can pay 10 Strength and each qualifying run 10 Athletics. Prefer an immediate unlock if carrying essentials on a long escape. |

## Ignition handoff (#45)

See [one-flare progression](spawn-fire.md#one-flare-progression-for-41) and
`node scripts/compare_ignition.mjs`. For fresh default scenarios only, pass
the Survival share of the available allocation, ordered tier purchases,
eligible target count, usable seconds, per-target setup, per-attempt handling
and any source attempt cap to [ignitionTraining](../website/ignition-training.mjs).
Resolve eligibility before calling. Only one failed target is reused at a time.
A stack offered whole counts once. Include crafting in setup when done on the
clock. Treat expected successful lights, time spent on actions and handling
(excludes setup), and ideal fuel depletion as separate outputs. The L01 flare
duration is a theoretical input. Actual burnSeconds and attempts remain unknown.
