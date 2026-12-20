# W12 · Skill and perk artwork

Verified by static inspection of [TerjeMods e924a028ac68bd433786c4394ee5ec4759998984](https://github.com/TerjeBruoygard/TerjeMods/tree/e924a028ac68bd433786c4394ee5ec4759998984). No game client or server profile tested. [W06](skills-progression.md) owns progression semantics. [Visual inventory](../data/skill-visuals.json) joins skills.raw.json by skill ID, then perk ID. Paths below are relative to the pinned upstream tree unless identified as wiki paths.

## Coverage and exceptions

[TerjeSkills/config.cpp lines 35–39](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/config.cpp#L35-L39) registers all five sets in TerjeSkills/Textures/Icons. The imageset Name is authoritative. Follow its texture path, independently for each set.

| Image set | EDDS width × height | Native pixels | Declared | Use |
|---|---:|---:|---:|---|
| TerjeSkills_icon | 1024 × 1024 | 128 × 128 | 10 | All ten skills |
| TerjePerk_icon | 2048 × 2048 | 80 × 80 | 140 | 120 distinct enabled names |
| TerjePerkBlack_icon | 2048 × 2048 | 80 × 80 | 140 | 120 distinct disabled names |
| TerjeSkillBorders_icon | 512 × 128 | 80 × 80 | 5 | Four frames and reset |
| TerjePerkLevels_icon | 512 × 256 | 80 × 80 | 12 | Numeric badges, none and max |

All 242 perk references resolve. Each pair uses matching names and rectangles in separate textures. All 303 unambiguous sprite records have distinct decoded RGBA hashes. The two perk atlases each have 18 unreferenced unique names plus two declarations of the unused tp_ownershiptools (lines 173 and 569 in both files). Their pixels differ. Keep both in ambiguous and never select by file order. Runtime collision behavior is unknown.

- [Medicine lines 108–109](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeMedicine/medicine.hpp#L108) and [Strength lines 92–93](https://github.com/TerjeBruoygard/TerjeMods/blob/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/strength.hpp#L92) bind med/brnlife and strng/lattkforce to tp_crushingsquall. Preserve that shared pair even though tp_bringinglife exists. Intent unresolved.
- Each perk inherits its skill's config path unless overridden. TerjeRadiation/config.cpp adds immunity/radres and immunity/radregen to the 119 other perks. Gate both on TerjeRadiation. Their art still comes from TerjeSkills. The two TerjeMedicine skill definitions also use TerjeSkills art. Server registration and visibility remain separate.
- Each set/sprite reference joins sets[set].sprites[sprite]. Rectangles use top-left x, y, width, height at mip zero. Alpha records minimum, maximum and number of distinct 8-bit values. All skills span 0–255. Only seven referenced enabled sprites reach zero alpha. Preserve partial opacity, hidden RGB and dark backgrounds. L_NONE is entirely transparent. Hash row-major unpremultiplied RGBA bytes without compositing or resizing. Review and eligibility defaults apply to every record.

## Inventory interface

See [TerjeSkills/Scripts/5_Mission](https://github.com/TerjeBruoygard/TerjeMods/tree/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Scripts/5_Mission) and [layouts](https://github.com/TerjeBruoygard/TerjeMods/tree/e924a028ac68bd433786c4394ee5ec4759998984/TerjeSkills/Layouts).

RightArea mounts a collapsible TerjeSkillsContainer when the registry is ready. InitializeSkills adds TerjeBlankLayout and a TerjeSkillWidget per registered skill. Hidden settings suppress rows, and no visible skills hides the container. Each skill forms its own category. Refresh skips hidden perks when filling the wrapping terje_skill_perks_grid.

TerjeSkillLayout's terje_skill_header_* widgets show icon, level, name and cumulative XP/next threshold or MAX. Positive points appear as green +N, zero as blank. The gray exp bar starts at zero. Only strictly between successive thresholds does it show 100 × (XP − start)/(end − start), clamped to 0–100. Do not infer a full bar from MAX. Reset uses ts_ui_skill_reset when SKILLS_ALLOW_SKILLS_RESET permits it. OnResetMouseUp opens a confirmation with the configured retention percentage. Confirmation calls ResetSkill and sends TRPC_PLAYER_PERKS_RESET.

TerjeSkillWidget.Refresh reads purchased P, active A and upgrade flag U from TerjePlayerSkillsAccessor.GetPerkStatus (TerjeSkills/Scripts/4_World/Classes). For TerjePerkLayout, terje_perk_icon uses enabled iff A > 0. No tier-specific icon swap. terje_perk_level shows L_NONE at zero, L_MAX at the purchased cap, otherwise L plus P capped at 10. Even a reduced perk can show MAX. terje_perk_border uses ts_ui_perk_border plus the suffix below.

| Purchased and fully active (P = A > 0) | U false | U true |
|---|---|---|
| No | 0 | 1 |
| Yes | 2 | 3 |

Only U shows terje_perk_highlight. Hover and press darken with black alpha 60 and 120 of 255, leaving clears it. Mouse-up checks the highlight and player before purchase. Insufficient level and insufficient points share the unavailable presentation. Compare next-stage requirements to explain which is missing.

ItemManager handles hover tooltips. TerjeSkillTooltip.c and TerjePerkTooltip.c populate their matching layouts. Skill details show description, level/cap, XP, points, blue per-level and green total modifiers. The perk tooltip always loads enabled art, shows purchased/cap, nonzero current effect from A, next cost, skill requirement and nonzero next effect from P, plus tier hints or values for multistage perks. Gray means unpurchased, green fully active, red inactive or reduced (partial activation includes the purchased tier's required level), blue requirements and yellow upgrade availability. Exact colors are in states. Layout chrome also references vanilla dayz_gui inv_header_1, inv_header_3 and circle. These external sprites are outside the five sets and remain unverified. Optional TerjeStartScreen/Scripts/5_Mission/TerjeStartScreenItemSkill.c:76 reuses GetIcon with name, description and current level in Layouts/ItemSkill.layout on PageSkills. WIKI/logos/TerjeSkills.jpg is separate branding.

## Skillbook discovery

The books map contains all 45 classes, localized English names from adjacent stringtable.csv files, skill IDs, config and exact PAA paths with 45 distinct SHA-256 values. Join W06 skill-sources.json and subsequent training research by class for reading rules. No XP duplication.

| Config | TerjeBook class stems, each numbered 1–5 | Count |
|---|---|---:|
| TerjeSkills/Books/config.cpp | Athletic, Fishing, Hunting, Metabolism, Stealth, Strength, Survival | 35 |
| TerjeMedicine/Books/config.cpp | Immunity, Medicine | 10 |

No Farming series found. Each successive class has its own cover override and progression band. Distinct files establish a mapping, not legible range markings. Inspect covers before relying on printed numbers. TerjeBookHunting2 localizes to “3. Advanced Hunting Techniques” and Hunting3 to “2. Hunting Fundamentals” despite ascending class ranges. Sort by configuration and retain original titles.

Verified TerjeCore/config.cpp defines TerjeBookBase extending ItemBook and assigns book.rvmat at damage health fractions 1 and 0.7, book_damage.rvmat at 0.5 and 0.3 and book_destruct.rvmat at 0. No per-book material or mesh override. Separate evidence from the local Asset Studio vanilla-config-index.json resolves ItemBook (DZ/gear/books/config.cpp) to Book_Base (DZ/data/config.cpp), inheriting DZ/gear/books/Book_kniga.p3d and camoGround. Vanilla build unpinned. The separate StaticObj_TerjeBook class is not the inheritance source.

For Asset Studio, refresh vanilla_config_index.py against the intended private DayZ extraction, verify that chain and fingerprint the model and material dependencies. Join each class to its existing item job where present. Resolve hiddenSelectionsTextures slot zero to camoGround. Group mesh imports by model hash but key appearances by selection, cover hash and damage material. Probe one example from each module before batch rendering. Check UV alignment, spine, readability and damage states in review_thumbnails.py. Review thumbnail and GLB independently. No book previews generated here.

## Reproduction and publication gates

From the wiki root with Python 3.10+, Git and the pipeline Git cache containing the lock commit, run

```sh
python tools/asset-pipeline/skill_visuals.py
```

Use --upstream PATH for another Git cache. The default compares regenerated data with the checked-in inventory. Use --write only to refresh a reviewed source change, then inspect the diff. Rerun after updating the lock and W06 inputs together. The audit checks matching commits, config bindings, image names, mip dimensions, bounds, paired names, overlay inventory and book links. It records 38 source hashes plus cover hashes. The parser targets these exact config forms and ENF1 BGRA8 headers. Recheck newly added modules, books, layout logic, state rules and local vanilla inheritance manually on repin. State rules are transcribed, not executed.

Validation passed on the pin. An independent in-memory PNG encoding check ran twice over the audit crops in sorted set and sprite order, excluding ambiguous entries. Both passes returned SHA-256 6d4afe7e77988f780872d3bcfb16ccd3dd4698c42350c07d5b2d05031b5df73b over concatenated PNGs (RGBA8, filter zero, one default zlib IDAT, no ancillary chunks). Inflated rows matched every rgbaSha256. Use pixel hashes across encoder versions. No PNGs retained. Docker access was unavailable here, so the existing packer path remains untested.

Proposed extension to wiki tools/asset-pipeline/hud_atlas.py, using the Dockerfile's hash-pinned imageset-packer v0.1.3:

1. For each set read imageset and texture with git show REV:PATH as binary. Verify sourceSha256. Write original basenames into a fresh private work/output/hud/REV/skills/SET directory. Keep sets separate.
2. In a temporary definition copy omit both ambiguous blocks, preserving the texture reference. Run `imageset-packer unpack DEFINITION EDDS --output-dir sprites --force` there. Expect sprites/NAME.png at native size. Compare decoded RGBA to each recorded hash and reject missing, extra or altered crops. Repeat in an empty directory and compare sorted filename and PNG hash manifests. No Blender needed.
3. Record revision, converter, source and output hashes, rights decision and visual approval per sprite. Provide a private contact sheet with both backgrounds and grid overlays. Keep ambiguous records quarantined. Do not use stage_hud.py, which targets medical icons.

Wiki LICENSE.md and CREDITS.md describe CC BY-NC 4.0 and separate third-party review. tools/asset-pipeline/release-policy.json records maintainer authorization for previews under terjemedicine/ and dz/ only, with unknown sources blocked. TerjeSkills/ art, including Radiation perk icons, lacks an explicit prefix. Confirm rights and attribution for each contributor, vanilla dependency and output type before staging. A model preview allowance alone does not authorize raw covers or GUI exports. No reviewed or publishable assets in this inventory.

## Proposed responsive wiki use

- Overview and individual pages should pair icons with searchable names, level, labeled XP progress and local points. Collapse rows on narrow screens. Show books in class order with range text from training data.
- Perk encyclopedia and beginner guides should link by both IDs. Give shared art distinct labels, include text for locked, reduced and maximum states, and make details available by tap and keyboard focus.
- Planner should simulate ordered purchases, requirements, spending, retention and activation from W06. Keep planned changes isolated.
- Active character editor should accept current skill levels and effective tiers directly, including zero and unknown. Flag inconsistent selections without inventing purchases, XP history or unspent points. Keep absent modules distinct. Comparisons should align IDs and show active-tier differences in text. Calculator controls should consume these effective tiers with labeled selectors and optional icon previews.
- Cache only approved revisioned files locally. Keep names and status text usable offline when artwork is absent. Use visible focus, adequate touch targets, decorative alt text for redundant images and text equivalents for colors.

## Implementation and review gate

The existing W12 audit now also emits exact RGBA PNG crops and a private review gallery. Explicit host approval stages identical candidate bytes, records the pinned revision and SHA256, and enables website publication. Ambiguous, unreferenced atlas entries are excluded. The 45 books are projected from W09/W12 into the common catalog; the renderer resolves their inherited vanilla model through the host config index and applies their individual original cover textures. The website uses the shared approval pipeline. No PNG or GLB has been visually approved during this implementation turn. See tools/asset-pipeline/README.md for commands.
