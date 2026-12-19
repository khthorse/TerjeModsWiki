# Gameplay data

Keep factual data separate from the interface. Proposed entity collections: medicines, conditions, symptoms, icons, skills, perks, mechanics and server profiles.

Use stable IDs (upstream class names or scoped skill/perk IDs), English display names, typed values with explicit units, and references by ID rather than duplicating descriptions. Preserve raw values separately from interpreted effects. A missing value is null or explicitly unknown, never zero by assumption.

Each factual claim should have evidence with repository revision, path, symbol and evidence status. Server overrides must specify server and evidence. No speculative treatment rule should be published as confirmed.

Schemas and populated datasets will be introduced after the first source inventory.


## Item physical properties

The item detail page shows inventory size, cargo size, weight and quantity per visible item variant. Cosmetic classes with identical physical properties share a row; technical base classes are excluded. Null values are shown as unresolved, not treated as zero or as proof that the property does not apply. Some vanilla overrides inherit these values from DayZ base-game classes that are not included in the pinned TerjeMods source; populate those only from a verified DayZ config source.
