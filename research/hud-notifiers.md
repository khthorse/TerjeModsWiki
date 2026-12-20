# Dynamic HUD notifiers: mind and sleep

## Evidence baseline

- TerjeMods: pinned `e924a028ac68bd433786c4394ee5ec4759998984`.
- Vanilla dependency: [BohemiaInteractive/DayZ-Script-Diff at e3dda95b2b9730bdc0dba931abb35304b484bbfc](https://github.com/BohemiaInteractive/DayZ-Script-Diff/blob/e3dda95b2b9730bdc0dba931abb35304b484bbfc/scripts/5_mission/gui/ingamehud.c#L447), file revision dated 2026-10-16. Static code verified, not tested in a running game; other DayZ builds may differ.

## Runtime chain

1. [Medicine IngameHud.c:65–89](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/5_Mission/IngameHud.c#L65) conditionally registers sleeping and mind notifiers using `tm_sleeping_{ID}` and `tm_mind_{ID}`.
2. [Core IngameHud.c:95–103](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeCore/Scripts/5_Mission/IngameHud.c#L95) loads images 0–4.
3. [Medicine MissionGameplay.c:44–53](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/5_Mission/MissionGameplay.c#L44) passes each stat's severity and tendency to DisplayNotifier. [Medicine IngameHud.c:234–240](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/5_Mission/IngameHud.c#L234) calls super; special handling is for hands, not mind/sleep.
4. Vanilla DisplayNotifier:447–484 dispatches normal notifiers to DisplayTendencyNormal and selects up/down arrows with magnitude clamped to 1–3. Zero tendency hides all arrows.
5. [DisplayTendencyNormal:486–518](https://github.com/BohemiaInteractive/DayZ-Script-Diff/blob/e3dda95b2b9730bdc0dba931abb35304b484bbfc/scripts/5_mission/gui/ingamehud.c#L486) selects sprite clamp(status−1,0,4) and tint. [Update:1149–1177](https://github.com/BohemiaInteractive/DayZ-Script-Diff/blob/e3dda95b2b9730bdc0dba931abb35304b484bbfc/scripts/5_mission/gui/ingamehud.c#L1149) alternates the critical color with RGB 255,255,255 on the blink timer. Alpha follows the widget. This path is distinct from Core.ColorizedHudBadges.

## Severity and exact boundaries

All intervals include their lower endpoint; upper endpoints are excluded except level 1.

| Level | Sprite | Mind (0–100) | Sleep reserve (0–14000 stat units) | RGB | Behavior |
|---|---:|---|---|---|---|
| 1 | 0 | 80–100 | 10000–14000 | 220,220,220 | static |
| 2 | 1 | 50–<80 | 5000–<10000 | 220,220,220 | static |
| 3 | 2 | 20–<50 | 1000–<5000 | 220,220,0 | static |
| 4 | 3 | 10–<20 | 250–<1000 | 220,0,0 | static |
| 5 | 4 | 0–<10 | 0–<250 | 220,0,0 / 255,255,255 | blinking |

Thresholds: [Medicine Constants.c:3–21](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/3_Game/Constants.c#L3); [Mind modifier](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierMind.c#L15); [Sleeping modifier:39–43,232–237](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierSleeping.c#L39). Sleep reserve below 50 forces shock to zero; below 10 critical losses apply subject to runtime conditions. These are separate from displayed severity.

## Mind treatment foundation

The mind modifier replaces the ordinary restoration rate with medicated rate × (antidepressant strength + 1) when strength is positive. Settings defaults: ordinary 0.005 points/sec, medicated 0.02 points/sec ([settings lines 431–433](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Plugins/TerjeSettingsCollection.c#L431)). Iron Mind increases restoration by factor 1+v and reduces degradation by 1-clamp(v,0,1). Brain agents are converted into timed degradation (agent count × 5 duration); ongoing degradation is subtracted per fixed tick, not simply per second. Below 20 laughter can occur; below 5 health damage is configurable (default 0.1/sec) when damage is allowed. Stat getter clamps to 0–100.

Current calculator estimates potential restoration and time to full for the selected interval, assuming uninterrupted medication, no active degradation or perks, default settings. It is not a complete recovery simulation; duration, existing effects, pharmacology, tick boundaries and ongoing exposure must be considered in future work. No dosage recommendation.

## Player-facing copy foundation

Mind and sleep icons represent remaining reserves, not stacks of disease. As the reserve falls the icon changes shape, then turns yellow, red, and finally flashes. Arrows indicate the direction and magnitude of change, not severity. For mind, remove the source of degradation and monitor the trend; antidepressants increase restoration while active. For sleep, low reserves are not equivalent to elapsed hours without sleep; recovery depends on conditions and settings. See the condition pages for thresholds and treatment details.

## Wiki representation and data

Original sprites remain unmodified. Render level 5 as static red with a blinking-in-game label for accessibility. Store inherited rules separately from the Terje badge override (which remains no_override). Machine-readable evidence lives in data/medical-icons.raw.json and condition intervals in data/medical-conditions.json. Do not assert an official coma/knockout sprite without evidence. Browser rendering and runtime game comparison remain outstanding.


## Sleeping bags and rest equipment

The sleeping bag is a deployable TentBase subclass, not a consumable medicine. Both blue and woodland classes are configured in TerjeMedicine/Tools/config.cpp:955–975; retain that source category for extraction and asset jobs, but classify them under Survival / Equipment / Camping & sleep in the wiki.

- [TerjeSleepingBag.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Entities/TerjeSleepingBag.c): pitched state activates UniversalTemperatureSource; full radius 0.5 m, maximum radius 1 m, temperature cap 5, update interval 2.5 s. Packing deactivates it.
- [ActionUseTerjeSleepingBag.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionUseTerjeSleepingBag.c): pitched bag, strict distance <0.65 m, erect/crouch, no vehicle, Medicine.EnableSleepingbagAction enabled, client emote eligibility. End action positions and rotates player on bag and plays lying-down emote. Default action enabled (settings line 307).
- Sleeping modifier (above) has no bag-specific recovery branch. Ordinary sleeping adds 10 reserve points/sec by default, active heat buffer adds 25/sec instead; both multiplied by 1+active immunity:fsleep value. Subtract common depletion of 1/sec if damage allowed. Thus default net rates without perks or other effects are 9 and 24 points/sec respectively. Unconscious recovery has separate priority and default 2.5/sec gross. Temperature, wound and sickness block, energed state and full-reserve settings affect sleep. The bag's warmth can support sleep but does not directly grant a heat buffer or guarantee faster recovery.
- While sleeping state is positive and the player is conscious, configured additions to health, blood and mind apply (defaults 0.25, 1 and 1 points/sec; settings lines 421,423,425). This is general sleeping behavior, not a property of the sleeping bag.
- No respawn registration or bag-specific sleep multiplier found in audited bag class and actions. Actual heat comfort in specific weather, inherited vanilla tent mechanics and persistence remain unverified.

Structured gameplay notes live with the sleeping bag catalog entries; the classification is a separate editorial field, so source paths, class IDs, reviewed appearances and extraction categories remain intact.
