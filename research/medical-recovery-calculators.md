# Condition and injury recovery calculators

Source lock: e924a028ac68bd433786c4394ee5ec4759998984. Runtime code takes precedence over medicine descriptions. The structured recovery_calculator objects in medical-conditions.json and medical-injuries.json drive the shared recoveryTime/treatmentCoverage functions in website/model.mjs.

The [independent audit and simulation API](treatment-audit.md) updates the timing, eligibility, overdose, drink and remaining-work notes below. The continuous coverage panels and the scheduled simulation have different scopes.

## Model scope

All estimates are for uninterrupted active medicine coverage, full configured effect units, upstream defaults, no existing timers or new exposure, no active perk bonuses and nominal modifier update intervals. The model uses a hidden starting-value interval rather than treating the displayed HUD badge as an exact number. It does not predict survival, exact live-server timing, dose spacing, stacking safety, or the minimum medicine required when natural recovery can finish the job. A medicine that does not clear the upper end of the range is reported as having no finite coverage estimate for that end. The live game has timer ordering and floating point differences; application counts are coverage estimates rounded upward, not an optimized dosing schedule.

## Verified paths

| Condition | Runtime source under TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/ | Rule |
| --- | --- | --- |
| Influenza | TerjePlayerModifierInfluenza.c:113–155 | Heat buffer and value below 1.25: subtract .2 × .005/s. Otherwise grow .001/s above .5, with zero assumed immunity. After that, if medicine strength >= integer load, subtract .005 × (strength − integer load + 1)/s. No vaccination assumed. |
| Food poisoning | TerjePlayerModifierPoison.c:84–105 | Natural .003/s plus .003 × (strength − original integer load + 1)/s if matching. At hidden level zero the comparison can accept zero medicine too; the continuous-medication model uses positive strength. |
| Biohazard | TerjePlayerModifierBiohazard.c:70–99 | Natural .001/s plus .003 × medicine strength/s. Symptom suppression is a separate threshold. |
| Rabies | TerjePlayerModifierRabies.c:69–92 | Above .1 grow .0001/s with zero immunity, no vaccine or perks; matching medicine subtracts .001 × (strength − integer load + 1)/s. |
| Zombie virus | TerjePlayerModifierZVirus.c:5–7,42–63 | Growth .001/s and active antidote .01/s clearance concurrently; nominal .5-second update, no vaccine. |
| Sepsis | TerjePlayerModifierSepsis.c:40–48 | Existing coverage calculation .01 − .001 × clamp(1 − immunity,.2,1)/s. |
| Mind | TerjePlayerModifierMind.c:51–96 | Existing .02 × (strength+1) points/s restoration, plus application coverage to reach full reserve. |
| Bruises | TerjePlayerModifierHematomas.c:29–53 | .003/s natural, .01/s active salve; HUD count ceiling (TerjePlayerStats.c:245–259), max 16 by default (TerjeSettingsCollection.c:560). |
| Concussion | TerjePlayerModifierContusion.c:3–6,29–43 | .002/s natural, ×5 treated; nominal 3-second update; active badge above 1, internal maximum 3 (TerjePlayerStats.c:296–311 and Constants.c). |

Radiation: TerjeRadiation/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierRadiation.c:38–112, SettingsCollection.c:44–57, Constants.c:3 and TerjePlayerStats.c:22–34. After accumulated radiation is zero, active medicine subtracts .003 × (strength − integer disease + 1)/s without perk/skill bonuses. Natural clearance .001/s. A zero factor stalls clearance; a negative factor worsens the value. A nonzero buffer is a separate source of disease progression, so the calculation is explicitly conditional, not an estimate of full decontamination.

Medicine durations and adverse effects are from the existing shared item catalog. For nominal intervals, the coverage count is ceil(estimated seconds / configured effect seconds). The model stops rather than returning a finite time where the value cannot decrease. Level III badges can hide loads above 3: caps from Medicine Constants.c:35–45 and clamped stat getters, radiation cap 5. At the upper edge of a displayed level, growth before the medicine strength check can also move the hidden load beyond the medicine's effective range. No new raw item stats are invented.

## UI and remaining work

Symptoms and progression precede treatment controls. The selected medicine displays duration, overdose load, source-supported other harmful effects, administration details, coverage estimates and assumptions. Wound surgery pages reuse the existing probability/supply calculator with the appropriate procedure selected. Pain relief and hemostasis are symptom/effect coverage, not cures. Remaining research/implementation: accumulated radiation input and decontamination, exact dose-spacing/overdose dynamics and surviving adverse effects, character/server profile inputs, blood regeneration and bleeding balance, sleep, bandage/suture healing schedules, coma revival planning and standalone overdose clearance. Do not infer full treatment requirements without the relevant state.
