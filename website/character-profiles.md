# Future feature — My character

Status: planned, not implemented. GitHub Pages remains our initial hosting platform.

## Goal

Make the wiki personally useful without requiring players to repeatedly enter the same character skills into each calculator. A player should be able to maintain a profile, understand their current capabilities, and compare potential skill investments or equipment choices.

## Proposed profile

- Optional character name and selected server/map.
- Skill levels, purchased perk tiers, available points and optional experience.
- Playstyle and priorities (general survival, winter, solo, group medic, combat).
- Optional manually entered health/status effects and carried medical equipment.

Use stable IDs from the shared data model, schema version, source revision and server-profile identifier. Unknown values remain unknown; profiles do not imply live game synchronization.

## Personalized features

- Prepopulate calculators with the character's relevant perks.
- Recommend next reachable perks, with point cost, unlock requirements and quantified benefit where verified.
- Compare medical tools based on actual surgery probability, capacity, time and hygiene.
- Suggest equipment or treatment candidates using explicitly entered conditions and inventory, with evidence and limitations.
- Compare alternative builds before spending points; support multiple characters and reset/death workflows.
- Explain each recommendation and permit manual overrides.

## Incremental implementation

1. Client-side profiles stored locally in the browser, optional JSON export/import and deletion.
2. Profile-aware calculators and recommendations once the core databases and formulas are validated.
3. Optional authenticated cross-device synchronization or authorized server integration only when justified.

Local storage is per browser/origin and may be cleared; exports provide portability. No personal account, live server credentials or private data are needed in phase one. Never publish character saves in the public repository. Later backend decisions require explicit review of privacy, access and operating costs.

Recommendations must remain advisory in-game guidance, not automated gameplay actions. No access to DayZ servers or character data is established.
