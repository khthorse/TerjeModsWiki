# Item variants and visual asset audit

Pinned revision e924a028ac68bd433786c4394ee5ec4759998984. The optional loot XML explicitly labels TerjePillsCharcoalTablets, TerjePillsPainkillerTablets and TerjePillsTetracyclineAntibiotics as replacements for their vanilla counterparts. Vanilla class overrides remain real gameplay classes. The alternative pills have scope 2, custom model textures, and script classes inheriting the vanilla tablet scripts. Codeine is the upstream wiki name for PainkillerTablets; the alternate uses the same vanilla localization key. Shared medication values do not imply identical quantity, experience gain or other inherited behavior. IntenZ loot selection remains unknown.

Player-facing grouping: explicit replacement families and cosmetic variants of IFAK, AFAK and medical bowls. Preserve every underlying class and direct link. Do not group different routes (e.g. Amoxiclav pill and injector) or packs and single tests merely by matching names. Improvised syringes receive a distinct label.

Evidence: TerjeMedicine/Pills/config.cpp; TerjeMedicine/Scripts/4_World/Entities/VanillaTablets.c; TerjeMedicine/External/Types/Types (Optional items).xml; WIKI/en/Medicine/README.md.

## Visuals

15 HUD definitions now link to pinned upstream documentation PNGs whose meanings are identified in the upstream medicine guide. These are documentation icons, not independently verified atlas crops. The original HUD atlas is TerjeMedicine/Textures/icon_medicine.edds and the imageset defines named sprite coordinates. Binary retrieval through the current repository connector was unavailable. The remaining icons need a verified EDDS-to-PNG conversion and image audit. Do not substitute arbitrary glyphs as exact HUD visuals.

The repository contains item model .p3d files and .paa textures, not a complete set of rendered inventory thumbnails. Texture sheets are not item screenshots. For real item previews, capture consistent in-game inventory images or render actual models with compatible tools; track class ID, source/build, attribution, permission and visual variant. Do not invent item appearances. Missing thumbnails remain pending. External PNGs currently load from the pinned GitHub raw URL; offline packaging and full asset/license review remain future work.

## Player-facing appearance gallery
Codeine remains the primary display name; Painkiller Tablets and both class IDs are search aliases. The maintainer reports that IntenZ uses the TerjeMods model; whether vanilla also spawns is unknown. Both appearances belong in one entry, with separate images and variant-specific quantity fields. The gallery now supports verified local image paths and explicitly marks missing screenshots. Do not publish texture sheets as inventory renders. When images are supplied, add them to the curated deployment build allowlist and credit their sources.
