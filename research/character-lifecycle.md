# Character lifecycle audit · W23

[Player guide](character-guide.md) · [Rules](../data/character-lifecycle.json) · [Source and settings index](../data/start-screen.raw.json) · [Pinned source](https://github.com/TerjeBruoygard/TerjeMods/tree/e924a028ac68bd433786c4394ee5ec4759998984)

Static trace for C02–03 and T01–06. All StartScreen file stems below resolve to full paths and method lines in the index. Rebuild with `python scripts/index_character.py /path/to/TerjeMods`. The script reads the locked Git objects. It inventories 56 scripts and 91 other files including configs, layouts, icons, localization, passport assets, external economy XML and templates. It extracts option identifiers without treating Terje's bare ampersands as standard XML. Settings entries give registration lines, constants and typed defaults. Registration alone establishes no live server values.

## Entry, identity and completion

[Vanilla missionserver.c](https://github.com/BohemiaInteractive/DayZ-Script-Diff/blob/806f1085c4f350b96ea2adfb314d16738f634659/scripts/5_mission/mission/missionserver.c#L569-L605) uses a preset branch when PlayerSpawnHandler is initialized. The StartScreen override reports false and returns no preset. MissionServer.OnGameplayDataHandlerLoad and MissionGameplay.GetRespawnModeClient force random mode. OnClientNewEvent temporarily supplies the profile class to DayZGame.CreateRandomPlayer around the vanilla call. This comparison covers script dispatch, not engine placement or a particular server build.

TerjeStartScreen/config.cpp requires TerjeCore and loads the Game, World and Mission scripts including both compatibility directories. PluginManager registers the server StartScreen plugin and shared respawn-object plugin. PluginTerjeStartScreen.OnInit reads General.xml, ServerRules.md, Faces.xml, Loadouts.xml and Respawns.xml under `$profile:TerjeSettings/StartScreen`. Missing files use packaged templates. Existing edits take precedence. A parse failure is different from a missing file. Do not assume a valid replacement. Keep StartScreen.cfg scalar settings separate from these files and Core game config overrides.

Core PlayerBase.OnScheduledTick (383–402) distinguishes respawn from loaded body. StartScreen PlayerBase:18–72 builds contexts on respawn with identity and profile. A loaded survivor gets ready directly. TerjeStartScreenParams.Build:40–106 captures position, orientation and vitals, then registers enabled pages in order. TerjeStartScreenPagesFactory creates their tabs. MissionGameplay opens the menu until ready. TerjeStartScreenMenu.CanBeClosed returns false. Next sends the current context. PluginTerjeStartScreen:983–1043 resolves the sender's actual context, deserializes, applies and advances it or completes. This is incremental, with no general rollback. If no page exists the ready path skips OnServerDone.

| Page | Gate and action |
|---|---|
| Rules | Unaccepted or ShowAlways. PageRules checks elapsed time strictly above timeout and scroll end if needed. ContextRules.Apply records acceptance. |
| Name | Both fields empty. PageName:136–174 checks each required UTF-8 length, uppercases for General.NamePageFilter and lowercases subsequent letters. Server verify:844–855 checks the full name against a hex-encoded filename under the mission names_index when uniqueness is enabled. ContextName:82–88 writes names and requests indexing. Separate check and write give no atomic uniqueness guarantee. PlayerBase:104–126 falls back to the inherited name. Cursor display modes −1/0/1/2/3 mean off, always, dead, face visible, dead with face visible. |
| Face | Empty profile classname. BuildFacesForPlayer:136–231 filters by classname, icon and conditions. The 31 template entries include SurvivorF and SurvivorM models. Gender follows the class. Optional beardLevels form a 0–3 mask. The UI restricts choices, Apply clamps the selected/default level to 0–3 and the maximum. PluginLifespan:109–140 enforces the selected cap or locks it if shaving is disabled. An empty face list has no demonstrated automatic skip. |
| Skills | Requires Skills and profile flag 1. See below. |
| Overview | Displays name and enabled souls. Next hidden at zero. Optional hold deletion sends overview.del. Server:857–871 drops protection, kills in maintenance mode and deletes the profile. Avoid zero souls with deletion disabled and no recovery route. |
| Loadout, Map | Eligible every enabled spawn. Both page refresh handlers advance with zero valid entries. |

Face.Apply:51–103 applies condition effects, stores class and beard, drops context and immunity, enables maintenance and sets health to zero. MissionGameplay:32–65 requests GameRespawn(true) for the dead, unready player. The next body uses the saved class. Core EEKilled skips the normal death event under maintenance. Name checks, rule timers, face masks, overview controls and skill budget have UI or preliminary checks. The final context handlers do not establish independent server revalidation of every choice.

PlayerBase:242–292 switches configurable god mode, indestructibility, damage ignoring, invisibility, collision, targeting, freeze, simulation and temperature controls. God mode defaults off. OnServerTick:108–127 optionally parks at (0,1000,0), tops up health, blood, shock, energy and water and zeros heat values. Completion removes immunity, restores position/orientation and applies captured or overridden values while alive, saves the profile and handles passports. Progress is cleared and the living client receives close. No timed protection after close was found.

Only successful map selection calls SetPlayerStats from Options/PlayerStats. Health, blood, shock, energy and water must be positive for final writes. Heat comfort and buffer write unconditionally. TerjeMedicine/Scripts/4_World/Classes/StartScreen/TerjeStartScreenParams.c:7–62 captures sleep and mind, rewrites them during ticks and checks positive values at completion. Zero is therefore not a reliable request to spawn empty. The Chernarus admin example sets 100 health, 5000 blood, 100 shock, 5000 energy and water, 14000 sleep and 100 mind. No global starting numbers follow from this example.

## Allocation and equipment

TerjePlayerProfile:46–76 initializes tp.ssf to 1 only with the page enabled on creation. Existing flag 0 is not promoted here. PageSkills:90–104 charges one per level within the skill maximum and remaining budget. ContextSkills.Apply visits registered IDs, defaults omissions to zero, calls SetSkillLevel without notification and stores flag 2. No aggregate budget check appears in Apply. No starting perk picker or direct perk purchase occurs.

TerjeSkills/Scripts/4_World/Entities/PlayerBase.c:40–75 adds positive `Skills.InitialExpSkill_<id>` (default 0) without modifiers or notices on first creation and after the reset-on-respawn branch. Classes/TerjePlayerSkillsAccessor.c:46–166 clamps requested levels and targets the absolute threshold. Above current XP it adds the difference. Equal or below clears XP, high level, points and purchased perks for that skill before re-adding target XP. This can replace initial XP. Positive additions outside the map are rejected. Check staging coordinates in runtime tests. A level increase beyond the stored high awards (new level − previous current level) × perkPointsPerLevel. See [progression](skills-progression.md), [training](skill-training.md) and [active modifiers](skill-modifier-formulas.md).

Loadouts.xml examples include survivor (body, legs, shoes, random items and BandageDressing), multiselect (20 points), hunter (hunt ≥25 and active exphunter ≥1) and admin. PluginTerjeStartScreen:232–313,508–739 requires id/displayName, evaluates eligibility and restores visible choices. SINGLE uses a remembered index or random fallback. MULTIPLE uses pointsCount or TerjeCustomPointsHandler.GetPoints then GetPointsEx on negative result. Only nonnegative output supplies a budget. Invalid handlers warn. TerjeLoadoutSelectorHandler can hide, mark invalid, explain and apply a choice. Other types including RANDOM select a random child without a visible selector. Avoid empty lists, where random indexing has no reliable fallback.

Equip:873–982 matches the active loadout ID and recursively compares node names, child counts and server-defined classname, type, cost and $points. Mismatch disconnects. This comparison does not cover every attribute. Preview clears inventory and hands, queues creation and signals ready. Equip:1249–1394 processes Item, recursive Group and top-level Selector. Single takes the first selected child. Budgeted multiple subtracts nonnegative costs in document order, missing cost zero. An overspend leaves a negative balance, blocking subsequent items. Negative costs are skipped. Without points all selected children pass the cost step. ContextLoadout.Apply records choices and triggers condition and selector effects.

TerjeCore/Scripts/4_World/Classes/TerjeEntitySpawner.c:95–132,157–188,308–315,365–415 uses inventory or weapon attachments, supports nested items, @InHands, @Cargo, @Attachment and explicit positions. Health and normalized quantity clamp to [0,1]. Absolute count follows quantity. Ranges such as ammoCount="4:8" vary. Occupied hands or lack of space can fail without refund or guaranteed ground placement.

## Conditions and timers

Under TerjeCore/Scripts/4_World/Classes/TerjeConditions, TerjePlayerConditions.c:20–105 registers and dispatches by exact XML name. The generated conditions table links each tag to its registration and implementation. Each suffix below maps to `TerjePlayerCondition<suffix>.c`, except SkillLevel → Skill, SkillPerk → Perk, SpecificPlayers → Guids and CustomCondition → Custom. PluginTerjeStartScreen:809–843 treats absent Conditions as valid. Sibling objects must all pass. Failure marks invalid or removes the owner with hideOwnerWhenFalse="1". Unknown tags fail. successText and failText can override explanations. Validation builds choices. Applying the selected context dispatches side effects separately.

```xml
<Conditions>
  <All>
    <SkillLevel skillId="hunt" requiredLevel="25"/>
    <SkillPerk skillId="hunt" perkId="exphunter" requiredLevel="1"/>
  </All>
  <Timeout id="hunter" minutes="30"/>
</Conditions>
```

* All applies all children. Any needs at least one and applies each passing child. One needs exactly one and applies the first passing child. Fail always fails. Skill checks use ≥, missing attributes fail and unknown accessor results of zero can meet a nonpositive threshold.
* SpecificPlayers compares SpecificPlayer steamGUID against either identity form. CustomCondition needs a valid handler classname. No player records belong in the wiki.
* Equal, NotEqual, LessThen, GreaterThen, LessOrEqual and GreaterOrEqual compare integer variable name against value. Set, Sum, Subtract, Multiply and Divide apply changes. Arithmetic supports min/max and zero division skips the write. persist="1" targets profile instead of body. Values accept integers, %bodyVariable, &amp;profileVariable and $lifetime. Unknown system aliases resolve to zero. No built-in wallet or soul payment predicate was found. Custom handlers may implement other requirements.
* Timeout:3–44 requires nonempty id. Missing stamp passes, stored expiry must be strictly earlier than server time. Apply stores server time plus parsed duration under profile key @id. Reused IDs share cooldowns. This differs from soul gain throttling.

## Storage and death

| Boundary | What the code preserves or resets |
|---|---|
| Login, logout and restart | TerjeCore/Scripts/5_Mission/MissionServer.c:49–59 and 4_World/Plugins/PluginTerjeDatabase.c:14–177 preload, copy or load a profile from `$mission:terje_storage/profiles`. Missing files initialize new records. Failed loads can delete unreadable files. Core.DatabaseAutosaveInterval defaults to 300 seconds with queued saves. Disconnect saves and evicts. Restart recovery depends on the last successful disk writes. |
| Same body | Core PlayerBase:239–275 stores TerjePlayerStats in body serialization. Classes/TerjePlayerRecordsBase.c:725–750 writes all records, separate from synchronization flags. StartScreen stats:10–11 hold setup progress and survival counter. Medicine TerjePlayerStats:106–116 starts sleep and mind at module maxima. Radiation TerjePlayerStats:13–18 initializes sickness, accumulated exposure and antirad records to zero. These follow body saves and initialize anew on a new body. |
| Interrupted setup | StartScreen MissionServer:3–32 clears inventory and maintenance-kills on active disconnect or stale in-progress reconnect without parameters. Ordinary Core PlayerBase.OnDisconnect:313–328 can kill unconscious or restrained players by default (Core.FixKillOnDisconnect). Test combined callback ordering on a server. |
| Ordinary death | Core PlayerBase:301–345 calls the killed event outside maintenance then drops body references. Optional Core.PersistBloodType saves blood type and restores it on load/respawn (:44–76). Blood quantity is separate. StartScreen PlayerBase:128–162 records death position and beard state. Surviving profiles keep accepted rules, names, class, beard choice, allocation flag, loadout selections, respawn bindings, cooldowns and passport marker. |
| Profile deletion | StartScreen PluginTerjeDatabase.DeletePlayerProfile resets respawn ownership and requests name-index cleanup when uniqueness checks are enabled. Core removes cache entries and the file. A subsequent new profile initializes fresh progression and flags. Neither this nor ordinary death edits the browser planner. |

### Skill loss in event order

TerjeSkills/Scripts/4_World/Entities/PlayerBase.c:180–209 selects one branch per death. These describe retained profiles. A soul deletion supersedes any intermediate XP result.

1. Skills.ResetAllOnDeath (false) invokes ResetAll. Classes/TerjePlayerSkillsAccessor.c:182–209 clears XP, high levels, points, purchased perks and known books. Respawn repeats reset and initial XP when the initial map exists. No write to tp.ssf here.
2. Otherwise positive Skills.ExperienceLosePercentage (default −1) passes −XP × clamp(p,0,1) to the integer delta parameter with modifiers disabled. A value of 1 removes all XP but does not call ResetAll.
3. Otherwise, including zero, use the skill's expLoseOnDeath (−100 upstream). For negative deltas truncate after multiplying by Skills.ExperienceLoseModifier (1 by default). Zero modifier suppresses this loss only. A custom positive delta goes through area or gain modifiers instead.

Classes/TerjePlayerProfile.c:72–102 floors stored XP at zero. Core Classes/Skills/TerjeSkillsRegistry.c:135–161 counts thresholds ≤ XP. The last threshold caps level, not stored XP. Loss alone leaves paid stages, points, high levels and books intact. GetPerkLevel:372–417 searches down from the stored stage capped at stage count to the first satisfied requirement. No match means inactive. Recovery can restore effects without another purchase. Fractional percentage tests model truncation toward zero at the implicit integer boundary. Confirm conversion and float precision in Enforce.

## Souls

TerjePlayerProfile:46–76,129–148 seeds three, repairs legacy −1 on existing load and clamps to [0,max(1,configured maximum)], normally seven. TerjePlayerSoulsAccessor:22–84 writes on dedicated server when enabled. OnTerjePlayerKilledEvent deducts one and checks the resulting balance, including already zero. With SoulsAutoDelete and a resolvable identity or cached ID it deletes at zero. No additional XP discount or optional soul purchase was found. Direct admin changes use rounded SetCount (TerjeAdmintoolSupport:34), outside this death check.

| Source | Default count and chance | Selection |
|---|---|---|
| PlayerBase.EEKilled:196–232 | +1, player 100%, AI 25% | Victim identity present vs absent |
| ZombieBase and AnimalBase.EEKilled | +1, infected 1%, animal 5% | CfgVehicles terjeOnKillSoulsCount and terjeOnKillSoulsChance override as a pair. Zero count falls back to category settings. |
| PlayerBase:74–97 | +1, 100% | Core TerjePlayerModifierLifetime.c:11 increments body lifetime and calls the callback |

Kill credit needs a living player directly or at the killer entity's hierarchy root. Reward requires positive count and RandomFloat01() strictly below chance. Survival requires power ≥1 and slice >0. At lifetime ≥ slice + int((slice × counter)^power), increment the counter **before** rolling. Defaults 14400 and 1.5 give 14400 then 1742400 seconds of the same life. A failed roll, cap or throttle can consume that opportunity.

Positive AddCount outside maintenance with stats checks SoulsGainTimeout (−1 disabled). For T > 0 it stores now + T under $tss.sg and next rejects now < stamp + T. With unchanged T the interval is 2T, equality allowed. Stamp updates precede clamping even when full. Core TerjePlayerRecordsBase:834–853 stores the instant timestamp directly. Deductions bypass this gate. Notifications report the changed total. Overview displays souls, IngameHud registers a counter and MissionGameplay:15–24 gates it behind SoulsDisplayBadge (off).

## Spawn selection

PluginTerjeStartScreen:1186–1248 seeds Respawns.xml by world name, falling back to chernarusplus if no matching template exists. Included examples cover banov, chernarusplus, chiemsee, deerisle, enoch, namalsk, pripyat and sakhal. See templateExamples for IDs. These are initial file choices, never evidence of active locations.

BuildRespawnsForPlayer:314–465 validates id, displayName and location definition, annotates conditions and tries a remembered ID then the first valid choice. GetLastRespawnId has a reader but no call to SetLastRespawnId was found. PageMap:122–190 supports list and interactive MapRender markers. DeathPoint can require a matching dead body within the 2.5 search radius at list construction. Missing death/object locations generate Fail conditions.

ActionTerjeSetRespawnPoint and PluginTerjeRespawnObjects:151–305 reject carried objects and packed tents, match configured classes and allow custom handlers. Binding replaces the old entry for that ID. Profile records class, metadata, object position and spawn transform. singleBind checks item ownership. ItemBase:52–75 stores ownership with a valid position (TerjeRespawnObjectData requires distance <0.1). Lookup searches radius 0.1, checks type and validates again.

ContextMap.Apply:49–117 resolves the server ID, uses Points first, otherwise recorded DeathPoint or revalidated Objects. It does not repeat every list check. Missing ID or unresolved source returns early. SelectRespawnPoint:119–250 randomly samples children with replacement up to MapPageAttempts (8). SafeRadius rejects living zombie, animal, player or other entities strictly inside the corresponding radius. The last draw accepts a Point even if unsafe. Angle clamps to 0–360 or randomizes. Empty lists, nonpositive attempts or malformed draws can fail, leaving the captured position. Condition effects can still run after a failed selection. Supply Options because the implementation dereferences it. No terrain guarantee follows from the radius test.

## Passport and optional integrations

External/Types/Types.xml:3–12 supplies nominal zero and lifetime 28800 for optional economy import. This does not schedule reissuance. Passport/config.cpp defines public Inventory_Base subclass TerjePassport, absent from the current item-catalog.raw.json. Use that exact upstream class for future item joins. TerjeStartScreenParams:208–224 requires a living completion and PassportSpawn (off). PassportSpawnOnce requires a marker seeded on new profiles. The code saves the profile before clearing the marker and attempting inventory creation, with no success check. A later save must persist consumption. Otherwise every completion attempts issue. No loss-triggered replacement was found.

TerjePassport:15–82,95–177 fills a blank item on location change to a living identified player or their inventory tree and serializes a snapshot with the item. ActionTerjePassportOpen requires a nonruined item. A 15-second notification uses captured name, face icon or Unknown, optional gender and number. PassportUniqNumber true displays RandomInt(1000000,9999999), otherwise the sign-adjusted cached-ID hash. Neither guarantees uniqueness. Transfer does not rewrite filled data. Destruction removes that copy. No profile-deletion sweep of existing copies, spawn gate or proof-of-ownership check appeared.

| Guard and indexed compatibility script | Terje-side effect when compiled |
|---|---|
| EXPANSIONMODSPAWNSELECTION · TerjeToExpansionCompatibility | StartSpawnSelection logs and suppresses Expansion even if the map page is off. |
| A6_SecureContainers · TerjeToA6Compatibility | Blocks retrieval during setup, queues missing container retrieval on completion. Profile deletion releases matching owners and drops attached containers at (0,5000,0). |
| WRDG_DOGTAGS plus SERVER · TerjeToDogTagsCompatibility | Exempts Dogtag_Base from loadout deletion and updates nickname on completion and deferred connect. |
| SATORU_SAVE_LOOT_ON_DEATH_MOD · TerjeToSaveLootOnDeathCompatibility | Suppresses SL_EquipCharacter and calls SavePlayerLoot.Load after completion. |

Absent guards contribute no such overrides. External versions, ordering, unavailable completion callbacks, item conflicts, crash recovery and engine-level spawn success need runtime tests. No external mod internals or live server settings were assumed.

## Integration contract

For W15/W26 resolve settings by exact key with provenance per [server profile](server-profiles.md). Keep templates and game config inputs separate. W16 can resolve item classes through inheritance. W20 can consume post-spawn body values. A creation calculator takes enabled registry IDs, initial XP, profile flag, level map, budget and ordered selectors. Return remaining points, threshold targets and eligible choices. Represent unknown handlers or placement as unknown. A death calculator takes a snapshot of XP, purchased stages, books, high levels, balances, flags and effective settings. Return branch, remaining profile or deletion, XP, active stages and respawn initialization separately. Use existing skills.raw.json, skill-mechanics.json and skill-formulas.json with the [modifier rules](skill-modifier-formulas.md). Never write to My character. Run `python -m unittest discover -s tests -p test_character_lifecycle.py` for offline examples.
