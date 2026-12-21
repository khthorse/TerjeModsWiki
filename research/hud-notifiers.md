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

## Medical coma and knockout presentation and revival

At the pinned TerjeMods revision, Medicine IngameHud.c:65–148 and MissionGameplay.c:40–110 register/update no coma or knockout badge or notifier; Textures/icon_medicine.imageset has no dedicated sprite. IngameHud.c:222–232 tracks unconscious state; :249–266 shows centered text only when unconscious, alive, knockout flag true and Medicine.KnockoutShowInfo enabled. Localization: TerjeMedicine/stringtable.csv:317. The wiki reuses its existing heartbeat navigation symbol (editorial, not a native sprite), keeps icon_id null and labels it separately in grid/list/status pages.

- TerjePlayerModifierComa.c:3–30 schedules one-second fixed ticks and requires damage allowed, enabled medical coma, no active start screen and stats. :132–137 critical = health < SL_HEALTH_CRITICAL OR blood < SL_BLOOD_CRITICAL. Vanilla dependency [PlayerConstants](https://github.com/BohemiaInteractive/DayZ-Script-Diff/blob/e3dda95b2b9730bdc0dba931abb35304b484bbfc/scripts/3_game/playerconstants.c#L26) provides 15 health and 3000 blood; LOW thresholds are 30 health and 3500 blood.
- :32–64 cooldown <0 allows enabling the indestructible flag and starting a critical knockout timer at deltaTime, clearing adrenaline/extra-health regeneration and finishers. Critical state forces zero shock. :66–99 positive maximum is tested using strict > before the active critical branch; timer increments by deltaTime and safe period uses >= for finisher count. :101–117 recovery clears timer, resets finishers, starts cooldown, and restores fatal-zone health while preserving global health/blood/shock if indestructible flag was active. With knockout disabled, active adrenaline bypasses the final critical shock check. Stats :1163–1176 derive client indicator from timer >0.
- ActionCPR.c:3–15 checks vanilla action eligibility then requires active med:brnlife (Cardiopulmonary Resuscitation) if registered. :18–58 enabled knockout CPR adds 1 health and/or 10 blood when below LOW thresholds, skipping vanilla completion while either was below target at entry. Disabled knockout CPR returns early on knockout.
- TerjePlayerModifierAdrenalin.c:12–59 requires modded effect enabled, positive timer, and enabled knockout revival for knockout patients. The branch without an existing epinephrine stamina depletion modifier raises knockout health/blood to LOW minima, gives 100 shock and sets stamina to 100. Defibrillator.c:3–35 enabled knockout discharge raises health/blood to LOW minima, gives 100 shock and skips vanilla discharge.
- Settings :653–663: both systems enabled; max 900s, safe 3s, cooldown 3600s, finisher mode 0 and count 3; all three revival routes enabled; text enabled. Adrenaline setting :549 enabled. All values are upstream defaults, not server-specific. Exact damage interception/finisher attribution, vanilla action requirements, and runtime tick ordering remain open. Source paths and settings are machine-readable in the coma condition entry.

### Antidepressant strength and mind depletion (verified follow-up)

Mind HUD I–V is a remaining-reserve indicator, not a minimum treatment tier. TerjePlayerModifierMind.c:37–43 computes the HUD level from the reserve; :51–73 reads antidepressant timer/strength and chooses ordinary 0.005 or medicated 0.02 × (strength+1) points/sec with default settings. Strengths I/II/III therefore restore 0.04/0.06/0.08 points/sec regardless of current reserve. :96 applies the restoration; :98–123 subtract ongoing degradation and update stats. TerjePlayerStats.c:508–519 clamps mind to 0–100; :961–965 clamps antidepressant strength to 0–3. TerjeConsumableEffects.c:108–121 compares incoming strength to existing active antidepressant strength, not HUD severity. Accepted effects extend the timer subject to the cap (Core TerjeConsumableEffects.c:30–33); weaker incoming effects cannot extend stronger ones. The public calculator projects remaining mind from the selected HUD interval during one configured effect without existing antidepressants, perk bonuses, sleep recovery or ongoing loss. This is a continuous-rate estimate, not exact tick timing or a dosing schedule. Example: Adepress I, 150 s, +6 points; Amitriptyline III, 600 s, +48 points. At level V (0–<10), projected ranges are 6–<16 and 48–<58 respectively. Medicine availability is deliberately independent of mind notifier severity.

## Energy drinks and actual sleep reserve (follow-up)

Pinned source e924a028ac68bd433786c4394ee5ec4759998984. All five drinks inherit TerjeEnergyDrink -> SodaCan_ColorBase (TerjeMedicine/Drinks/config.cpp:18–21,54–98). The configuration defines the duration as seconds per ml. The vanilla script reference e3dda95b2b9730bdc0dba931abb35304b484bbfc traces SodaCan_ColorBase -> Edible_Base, ActionDrinkCan, CAContinuousQuantityEdible.c:29–59 (spent quantity passed through PlayerConsumeData), playerbase.c:7743 and edible_base.c:95–100. TerjeCore/Scripts/4_World/Entities/EdibleBase.c:18–27 forwards the consumed amount; ItemBase.c:302–325 dispatches item-class effects if not a liquid container, otherwise liquid-definition effects. [W16 local config evidence](config-resolution.md) establishes 330 ml initial and maximum quantity for all five cans in the fingerprinted extraction. The mask property is absent throughout the chain. The expected zero and item-class routing still need runtime confirmation on the target server. Keep the volume-based estimator for partial cans and other builds.

Medicine TerjeConsumableEffects.c:182–194 passes the configured value and duration × consumed amount to AddSleepingIncrement (or AddSleepingDecrement for a negative value). Pharmacology is not used on this path. TerjePlayerStats.c:595–627 replaces both value and timer if the incoming rate is greater, extends only the timer if equal, and ignores lower rates; no explicit positive duration cap here. Modifier Sleeping.c:62–80 subtracts deltaTime before deciding whether the boost is active, then adds rate × deltaTime and sets the energized marker. :98–105 still subtracts the usual 1 point/sec when damage is allowed. This recovery is before the normal sleep restrictions at :111–176, and Fast Sleep modifies only ordinary/comfortable/unconscious sleep recovery, not the drink rate. Unconscious recovery has priority; illness can take priority over the energized state label, but neither changes the earlier drink addition. Actual sleep's health/blood/mind gains require positive sleeping state and consciousness (:182–218). Stats :577–589 clamps reserve to 0–14,000. Default base tick interval is one second, with actual elapsed time passed (TerjeCore/Scripts/4_World/Classes/TerjePlayerModifierBase.c:5–19). Settings defaults at :417–425 are 1 loss, 10 ordinary, 25 comfortable, 2.5 unconscious gross points/s and separate actual sleep gains.

| Class | Gross points/s | Seconds/ml | Approximate net gain per 100 ml while awake |
| --- | ---: | ---: | ---: |
| TerjeDrinkMadBull | 8 | 1 | 700 |
| TerjeDrinkGang | 6 | 1 | 500 |
| TerjeDrinkYaguar | 10 | 1 | 900 |
| TerjeDrinkPrayboy | 4 | 1 | 300 |
| TerjeDrink6Energy | 8 | 0.8 | 560 |

Continuous approximation: time = consumed ml × seconds/ml; net gain = (rate − awake loss) × time; clamp estimated reserve to 0–14,000. This is not an exact tick simulation: the last timer tick can expire before restoration, drinking occurs in increments, and existing effects, unconsciousness or ongoing fatigue damage can alter recovery. Calculator exposes the observed HUD range, drink volume, time added, potential net restoration, resulting reserve and approximate volume to full. Normal sleep comparison uses net rates 9 and 24 points/sec without Fast Sleep. No assumed can capacity or literal duration inferred from item names. Existing approved drink PNG/GLB assets and class IDs are reused.
