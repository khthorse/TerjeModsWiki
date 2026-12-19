# Server profiles and upstream changes

Proposed optional server selector: upstream defaults first, then named verified server profiles. A profile is an overlay of settings, item/perk overrides and installed mod versions with evidence, date and coverage. Unknown overrides remain unknown, not silently labeled verified defaults. Partial profiles should show which entries use baseline assumptions. IntenZ is a candidate; no configuration has been obtained.

Map and season are separate context dimensions within a server profile. Support summer, autumn and winter as selectable seasons; verify server-specific schedules and settings before using them. Record environmental evidence per server/map/season and let players select a season manually. Missing context should not silently imply default or winter conditions.

Accept publicly available gameplay settings or sanitized files voluntarily supplied by administrators. Never request or publish credentials, private keys, player identifiers, logs or unrelated server configuration. Record permission and source revision. Extra server mods may alter runtime behavior beyond settings.

Upstream update strategy: compare pinned commit with latest upstream revision; regenerate raw inventories; produce a reviewable semantic diff and flag linked articles, skill recommendations and symptom rules for manual review. Do not automatically publish changed interpretations without validation. Future GitHub Actions can open a review PR. No workflow is installed yet.
