# Injury and surgery investigation

Upstream revision e924a028ac68bd433786c4394ee5ec4759998984. In-game mechanics only. Default settings, not verified IntenZ configuration.

## Wound states

- Heavy bleed/stab wound: bandaging changes one heavy wound to clean bandaged status; it is not fully healed. A successful stab surgery can convert an open or bandaged wound to sutures.
- Retained bullet: separate count, persists after bandaging. Successful bullet surgery decrements it, with conditional suture creation.
- Internal organ injury: persistent boolean state; successful internal surgery clears it and can add sutures.
- Sutures can be bandaged; bleeding removal prioritizes heavy wounds, clean sutures, dirty sutures, then vanilla behavior.
- Clean and dirty states have independent progression and infection checks; disinfection restores one dirty state to clean. Actual completion uses shared timers and strict thresholds, so baseline durations are not guaranteed for multiple wounds.

Sources: [wound runtime](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierWounds.c), [bleeding conversion](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/BleedingSources/BleedingSourcesManagerServer.c), [surgery outcomes](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionBandageBase.c), [suture disinfection](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionDisinfectSuture.c), [bandage disinfection](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionDisinfectBandagedWound.c).

## Baseline single-wound progression

| State | Heal time if kept clean | Clean-to-dirty interval | Dirty healing speed |
|---|---:|---:|---:|
| Bandage | 3400 s | 300 s | 25% |
| Suture | 1800 s | 300 s | 25% |
| Bandaged suture | 900 s | 600 s | 50% |

Wound Healing perk multiplies progress by 1 + perk value. Clean-to-dirty progress and healing timers are separate. Values from [settings](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Plugins/TerjeSettingsCollection.c). Dirty wounds may add sepsis; treating existing sepsis remains separate.

## Surgery

Each completed attempt rolls against item-specific success probability, adjusted by operator skill and server modifier. Before the server modifier: p = base + clamp(1-base, 0, 1) × perk value. A nonpositive base falls back to 0.01. Action time = base duration × clamp(1+Surgeon perk value,0,1) × server modifier, with a one-second action minimum. Failures can cost health, blood and shock; infection checks and tool consumption occur on both success and failure. Surgery animation raises pain to the configured minimum. Source: [ItemBase](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Entities/ItemBase.c), [outcomes](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionBandageBase.c).

Base item values (success / seconds):

| Tool | Internal | Bullet | Stab |
|---|---:|---:|---:|
| Sewing kit | 1% / 300 | 10% / 120 | 30% / 60 |
| Medical bowl with instruments (base class) | 5% / 90 | 20% / 40 | 40% / 30 |
| Field surgical kit | 20% / 40 | 50% / 25 | 70% / 20 |
| IFAK (base class) | 30% / 60 | 60% / 30 | 80% / 15 |
| AFAK (base class) | 30% / 40 | 60% / 30 | 80% / 20 |

IFAK internal and stab times (60 and 15 seconds) differ from the official wiki's 40 and 20; config definitions need cross-module and server override checks before publication.

## Pain, bleeding and recovery

### Pain
Painkillers of matching or greater effective level suppress pain symptoms and pain-related shock effects, not the underlying injury. Concussion can still reduce shock.
Defaults: {"internal_injury_pain_floor":3.2,"open_wound_or_unsplinted_fracture_floor":2.2,"bandage_floor":2.2,"suture_or_splinted_fracture_floor":1.2,"hematoma_count_for_pain":4}.
Sources: [TerjePlayerModifierPain.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierPain.c), [TerjeSettingsCollection.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Plugins/TerjeSettingsCollection.c).

### Bruises / hematomas
Bruises heal naturally; active hematoma treatment substitutes a faster rate. Above critical internal count, health damage scales with excess. Display count uses ceiling.
Defaults: {"natural_rate":0.003,"treated_rate":0.01,"critical_count":3}.
Sources: [TerjePlayerModifierHematomas.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierHematomas.c), [TerjePlayerStats.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjePlayerStats.c), [TerjeSettingsCollection.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Plugins/TerjeSettingsCollection.c).

### Concussion
Natural decay; healing medication multiplies recovery. Above internal value 1 concussion can decrease shock, above 2 it can cause unconsciousness.
Defaults: {"natural_rate":0.002,"treatment_multiplier":5}.
Sources: [TerjePlayerModifierContusion.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierContusion.c), [TerjeSettingsCollection.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Plugins/TerjeSettingsCollection.c).

### Retained bullet wound
Persistent bullet count decreases after successful bullet surgery; bandaging does not remove it. Bullet surgery can create sutures, depending on other wound counts.
Defaults: {"blood_loss_per_second_per_wound":0.5,"health_loss_per_second_per_wound":0.01,"surgery_pain_floor":3.5}.
Sources: [TerjePlayerModifierWounds.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierWounds.c), [ActionBandageBase.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionBandageBase.c), [BleedingSourcesManagerServer.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/BleedingSources/BleedingSourcesManagerServer.c), [TerjeSettingsCollection.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Plugins/TerjeSettingsCollection.c).

### Heavy bleed / stab wound
Bandaging converts a heavy wound to clean bandaged state; successful stab surgery instead consumes an open or bandaged wound and creates sutures.
Defaults: {"blood_loss_per_second_per_wound":12,"health_loss_per_second_per_wound":0.01,"surgery_pain_floor":2.5}.
Sources: [TerjePlayerModifierWounds.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierWounds.c), [ActionBandageBase.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionBandageBase.c), [BleedingSourcesManagerServer.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/BleedingSources/BleedingSourcesManagerServer.c), [TerjeSettingsCollection.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Plugins/TerjeSettingsCollection.c).

### Internal organ injury
Persistent internal injury causes health and blood loss and coughing; successful internal surgery clears the state and may create sutures.
Defaults: {"blood_loss_per_second":5,"health_loss_per_second":0.1,"surgery_pain_floor":4.5}.
Sources: [TerjePlayerModifierWounds.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierWounds.c), [ActionBandageBase.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionBandageBase.c), [TerjeSettingsCollection.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Plugins/TerjeSettingsCollection.c).

### Bandaged wound
Clean bandages eventually become dirty. Dirty bandages can add sepsis and heal more slowly. Rebandage or disinfect to restore clean state.
Defaults: {"clean_heal_seconds":3400,"clean_to_dirty_seconds":300,"dirty_progress_multiplier":0.25}.
Sources: [TerjePlayerModifierWounds.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierWounds.c), [ActionDisinfectBandagedWound.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionDisinfectBandagedWound.c), [ActionBandageBase.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionBandageBase.c), [TerjeSettingsCollection.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Plugins/TerjeSettingsCollection.c).

### Surgical sutures
Sutures heal over time, can become dirty, and can be disinfected or bandaged. Bandaged sutures have a shorter baseline healing timer.
Defaults: {"clean_heal_seconds":1800,"clean_to_dirty_seconds":300,"dirty_progress_multiplier":0.25,"bandaged_heal_seconds":900,"bandaged_clean_to_dirty_seconds":600,"bandaged_dirty_progress_multiplier":0.5}.
Sources: [TerjePlayerModifierWounds.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierWounds.c), [ActionDisinfectSuture.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/UserActionsComponent/Actions/ActionDisinfectSuture.c), [BleedingSourcesManagerServer.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/BleedingSources/BleedingSourcesManagerServer.c), [TerjeSettingsCollection.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Plugins/TerjeSettingsCollection.c).

### Hemostasis
Active strength divides Terje wound blood loss by strength + 1. Does not remove wound or reduce direct wound health loss in this modifier.
Defaults: {}.
Sources: [TerjePlayerModifierWounds.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierWounds.c), [TerjePlayerModifierHemostatic.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierHemostatic.c).

### Blood regeneration
Active strength times server medicine multiplier adds blood per second separately from natural regeneration.
Defaults: {"medicine_multiplier":1}.
Sources: [TerjePlayerModifierBloodRegen.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Classes/TerjeModifiers/TerjePlayerModifierBloodRegen.c), [TerjeSettingsCollection.c](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/Scripts/4_World/Plugins/TerjeSettingsCollection.c).

Pain floor values are internal values applied before natural decay. The Low Pain Threshold perk reduces calculated pain level by 1. The painkiller comparison happens after storing pain level; do not assume the HUD pain icon disappears. Hemostasis strength 1 cuts applicable wound blood loss by 50%, strength 3 by 75%; Thick Blood separately multiplies loss. These are not cures.

## Limitations
Equipment variants and additional configuration overrides are not yet enumerated. This pass does not verify all vanilla bleeding mechanics, damage entry points, full HUD rendering or server-specific values. No live-game testing. All medicine associations are property-based candidates.
