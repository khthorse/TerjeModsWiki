# Radiation reference · W21

[Player guide](radiation-guide.md) · [Data and full file inventory](../data/radiation.json) · [Pure functions](radiation.mjs)

Static audit of [TerjeMods e924a02](https://github.com/TerjeBruoygard/TerjeMods/tree/e924a028ac68bd433786c4394ee5ec4759998984/TerjeRadiation). File stems below resolve through the inventory of 48 scripts and nine configs. TerjeSettingsCollection registers the 36 Radiation.* defaults in the data. PluginTerjeCore registers this submodule with TerjeCore. Medicine supplies additional consumables and Skills supplies optional modifiers. Vanilla comparisons use [DayZ scripts 806f108](https://github.com/BohemiaInteractive/DayZ-Script-Diff/tree/806f1085c4f350b96ea2adfb314d16738f634659/scripts/4_world), with no assumed server or retail version match. All quantities are game values, distances in metres and times in seconds. No physical dose conversion is established.

## R01 · From field to body

1. Areas/config.cpp and TerjeRadioactiveScriptableArea select type rad. Core TerjeScriptableArea.TryCalculateTerjeEffectValue requires an initialized, filter-eligible cylinder, relative height within [−100,100] and horizontal distance d < 150 by default. Power is 1 through 25 m then power × (outer − d)/(outer − inner). The Core PluginTerjeScriptableAreas tree (619–650) takes the highest eligible result. Server Data can override geometry and power. The Core ScriptableAreasSpawner.xml radiation example has Active 0. Placement and spawn chance require server evidence.
2. TerjePlayerModifierRadioactiveScriptableAreas runs on a 2.5 s timeout with actual elapsed t, damage allowed and plugin present. Take the maximum of area, uncovered weather and nearby intensity. PluginTerjeScriptableAreas.GetEnvironmentRainRadioactivity uses max(actual rain, snowfall) × positive RadioactiveRainPower (default off). Roof check uses hierarchy root. No general vehicle shielding appears here.
3. Core PluginTerjeScriptableAreas:417–525 scans 3D neighbours excluding self. For each take buffer × clamp(1 − distance/radius,0,1). Use player head and max(body, hands, direct attachments), zombie origin raised 1.5 m, otherwise item, car or animal origin. Divide the strongest by ZonePowerRadLimit (1000), then multiply by NearestObjectsTransferThreshold (0.25) for players. Nonpositive radius (default 3) or divider disables this path. A 1000-unit object halfway out contributes 0.125 power.
4. Multiply winning power E by AreasPowerMod (1) to get rate r. Positive gain before protection is max(0,min(rt,1000r − buffer)). A weaker field never pulls a player down to its ceiling. PlayerBase.AddTerjeRadiationAdvanced applies protection using E and clamps stored buffer to 0–5000 via TerjePlayerStats. Dedicated server, living player and stats required. Cached absolute custom radiation protection rejects even negative calls and ingestion. Filter use is separate. At E > 0 a non-destroyed MaskBase requests 0.1t quantity even at the ceiling.

### Equipment comparison

Protection/config.cpp, Core ItemBase:221–287, TerjeScriptableProtection.GetBodyProtection and Core PluginTerjeScriptableAreas:468–506 define the following defaults.

| Slot | Weight | Configured element | Value |
|---|---:|---|---:|
| Mask | 2.5 | GasMask / GasMask_Filter / GasMask_Filter_Improvised | .95 / .9 / .7 |
| Body | 1 | NBCJacketBase | .95 |
| Legs | 1 | NBCPantsBase | .95 |
| Headgear | .5 | NBCHoodBase | .95 |
| Feet | .5 | NBCBootsBase | .95 |
| Gloves | .5 | NBCGloves_ColorBase | .95 |
| Armband, Back, Eyewear | 0 | no contribution | 0 |

Destroyed or depleted quantity items fail. Masks require HasValidFilter and select the external filter when present. Never add both. Vanilla entities/itembase/clothing/maskbase.c checks nonruined positive external or internal supply and ConsumeQuantity spends internal first. No gradual damage scaling here. No vest term. W16 should resolve inherited variants.

For nonnegative power take the first strictly higher bare threshold, returning 1/.75/.5/.25/0 at cutoffs .6/.7/.8/.9/1 for head, torso and legs or .8/.85/.9/.95/1 for feet and gloves. Otherwise zero. Mask has no bare curve. Add equipment, clamp each slot to [0,1], weight and divide by max(1,total weight). Custom equipment arrays use the same strict lookup instead of scalar values. The improvised filter array example is commented out. Apply immunity:radres as clamp(p+(1−p)v,0,1). At power 1 all five NBC pieces plus standard external filter give 5.575/6 protection, missing the mask leaves 3.325/6. Apply the remaining fraction to gain.

## R02 and R06 · Transfer and storage

* The player modifier snapshots body after environmental gain. With TransferWithParent it compares each direct attachment, hands and parent (including vehicle) to that same snapshot. In either direction add min(.75t, .25 × donor − receiver) only for a positive gap. Donor retains its value. Within a factor of four neither side gains. Player reception uses donor buffer as protection power. Proximity operates independently, including between players.
* ItemBase.TerjeProcessRadiationVariables uses ProcessVariables elapsed time (DAYZ_1_29 uses m_ElapsedSinceLastUpdate). For items, CarScript, AnimalBase and ZombieBase use area × AreasPowerMod minus ItemLosePerSec (.1). Positive net rates use the same headroom rule with that net rate. Otherwise add net × elapsed. The last three batch after >30 s. Each Do*Accumulate switch defaults on. Constants caps dynamic buffers at 5000. Above 1000 animals lose 1 health/s, zombies only if DamageZombies enabled. Static config overrides can bypass accumulation.
* Item positive additions scale by clamp(1−scalar protection) or are refused for protective gear if ProtectiveClothingAccumulate is off. Item contact uses pre-area snapshot and immediate nonplayer parent only. Multiply rate by child normalized quantity if present and clamp(1−child isolation). Nested hops depend on update order. No direct recursive player contact scan. Dropping breaks that edge, leaving local exposure and decay. Store hooks save rad on the entity. No destruction burst or guaranteed transfer to replacement objects found.
* TerjeContainers gives TerjeCaseRadMilitary and TerjeCaseRadSpecial no accumulation and isolation 1. Same for TerjeDosimetrBase. TerjeToA6Compatibility and TerjeToDogTagsCompatibility apply this to A6_SecureContainer_Base and Dogtag_Base only under A6_SecureContainers and WRDG_DOGTAGS respectively. Refusing additions blocks ordinary relay. Child zone evaluation still runs. Engine enumeration of stored objects needs testing.
* ActionSkinning.CreateOrgan copies the cached body's readable value × 1 to each result through Core TransferTerjeRadiation. No extra skinning perk factor here. Successful Edible_Base.Consume adds item buffer × consumed amount divided by quantity maximum when available (otherwise multiply only), bypassing ordinary protection. This covers drinks taking that route. No independent liquid buffer, guaranteed pour transfer or universal world-water dose established. TerjeConsumableEffects also supports direct disease increment × amount via medRadiationIncrement, with no active config assignment found in the scanned configs.

## R03 · Medical handoff

TerjePlayerModifierRadiation.OnServerFixedTick (1 s timeout) updates antirad time before the damage gate. For positive body buffer subtract .1/s or 1/s × active antirad level instead. Compare the result strictly, highest first.

| Remaining buffer | Disease added/s | Gate before increment |
|---|---:|---|
| >1500 | .05 | unrestricted |
| >500 | .015 | disease <2.5 |
| >100 | .005 | disease <1.5 |

Gates allow overshoot. Then subtract .001/s or .003 × (antirad level − integer disease + 1)/s with medication, multiplied by (1+immunity:resdiseasesmod)(1+immunity:radregen). Weak medication can produce zero or negative decline. TerjePlayerStats clamps disease to 0–5 and integer badge to 0–3. Above 1 vomiting chance .005t, above 2 pain/bleed attempt .004t and damage (disease−2) × 1.5t. Crossing below 1 from integer ≥1 can grant 100 Immunity XP with 900 s cooldown. See skill-formulas.json and medical-skill-interactions.json. TerjeAntiradInjector.OnApply supports self/target, level 3, nominal 600 s, maximum 1800 s in Injectors/config.cpp. Equal or stronger treatment uses consumable duration logic.

MissionGameplay and IngameHud show sickness and antirad levels. Inspectable stats reveal severity at inspection level ≥2. PPE requester, grain/glow and injury animation handle presentation. TerjeAdmintoolSupport exposes separate buffer and sickness controls. Player record keys tm.rad_acc and tm.rad_v start at zero. Living-player reads fall back to Core after death. Verify character restoration, corpse values and respawn overrides on server before assuming carryover.

## R04 · Meters and artifact

Dosimeter/config.cpp and TerjeDosimetrBase.OnWork specify BatteryD (Battery9V), .0006 energy/s and .5 s client updates. Each subclass defines its scale.

| Class | Nearby radius | Scale | Maximum | Output |
|---|---:|---:|---:|---|
| TerjeDosimetrCdv700 | 10 | 1000 | 5000 | normalized needle, classic |
| TerjeDosimetrDpg05 | 1.5 | 100 | 999 | electronic sound only |
| TerjeDosimetrMkc01A | 5 | 1000 | 9999 | four digits, classic |
| TerjeDosimetrPripyat | 3 | 10000 | 9999 | four digits, electronic |

Multiply max(area, nearby before player threshold) by 1−clamped sum of ancestor isolation. At zero transmission skip all readings, otherwise uncovered weather can win unscaled. Exclude meter itself, potentially include carrier. No AreasPowerMod here. Clamp scaled result to [0,max], truncate for display. Below 1 silent, otherwise sound index floor(3 × scaled/max) using clamped float. Client buffer synchronization rounds to tens. Network visibility and weather settings limit comparison with server results.

Tools/config.cpp declares scope 2 TerjeArtifactAntirad. TerjeArtifactFireBall.c implements this class, with client fire/light on ground or in hands via TerjeArtifactBase. No separate FireBall pickup established. Static −10 reads as zero emission. ItemBase applies −10 × TransferThreshold × elapsed × normalized quantity if applicable to parent and separately to a distinct root player, even through a case. Default reduction 2.5/s, independent of ordinary contact toggle. No parent means no cleaning. No disease cure, extra penalty, finite charge or special saved activation found. Config supplies the effect after recreation. Loot availability unverified.

## R05 · Washing and showers

PluginRecipesManagerBase registers TerjeCraftSoapWater (TerjeSoap plus eligible water vessel) and TerjeCraftRadTent (manipulable CarTent plus Pliers). ItemBase adds ActionWashRadioactiveItems alongside drain. Liquids/config.cpp gives SoapyWater 10 and RadDesactivator 50 cleanup/s. Direct washing checks supported target and positive force, excludes people unless ActionDecontaminatePlayers. Quarter-second steps spend 25 × throughput/s using vanilla actionconstants.c DRAIN_LIQUID 100. Cleanup uses elapsed time.

TerjeRadTent requires pitched, intact pump, shower, nonempty canister and car battery. Tent/config.cpp uses .05 energy/s. Each 1 s work call spends 25 liquid before checking force. A full TerjeCanisterChemical (10000) budgets 400 calls subject to power and final liquid state. RadtentEfficiencyMod .5 gives 5 or 25 per call. TerjeRadTentPlacing is placement support. TerjeRadTentStatic uses RadDesactivator force without that resource loop, stopping when the one-second counter exceeds 60.

Both use five shower points at radius 1.8, deduplicating direct hits. RadtentDecontaminatePlayers defaults true. Core PluginTerjeScriptableAreas:279–323 wets successful recipients by 10% of max and recursively visits attachments and cargo only after accepted addition. No explicit hands walk. Rejected containers can stop recursion. Body-only medicine and natural clearance never invoke this traversal.

## Integration and verification

Load data/radiation.json and import [radiation.mjs](radiation.mjs). W15 can replace settings with resolved full keys. Supply finite nonnegative elapsed seconds, distances and buffers, normalized weather and fractions. Call areaPower per eligible zone and pass the maximum as area. Supply objects already filtered for visibility and owner, each with distance and buffer. W16 supplies equipped slot scalars after condition and filter checks. Set mask for a non-destroyed mask and absolute for custom protection. Skip exposure when damage disabled. Its buffer is post-field only. Apply contact per edge with receiver protection and storage clamp separately. Pass timestamped resulting buffer, disease, antirad level/time and skill values to W20 before its next medical tick. Preserve separate clocks. W26 can use meter with resolved client intensity. No website routes changed.

Run node --test tests/radiation.test.mjs. Live checks remain for callback ordering, network visibility, optional mod combinations, liquid exhaustion and server persistence.
