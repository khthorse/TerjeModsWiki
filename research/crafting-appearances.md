# Crafting appearance review

## Evidence and coverage

**verified** against clean TerjeMods `e924a028ac68bd433786c4394ee5ec4759998984` and DayZ Script Diff `806f1085c4f350b96ea2adfb314d16738f634659` checkouts for the locked sources. The private game configuration index is separate. Its 265 text configurations and 6,772 CfgVehicles classes describe the local extract only.

**raw_config**. The [selector inventory](../data/crafting-assets.json) groups 232 references into 226 candidate appearances before class expansion. The generator follows parent definitions, expands bounded colour families and Spear, and keeps scope 2 classes. ItemBook is a generic selector with no single public appearance. The 35 original unresolved selectors remain recorded separately. Some mod references already have catalogue entries.

The shared catalogue gained 278 concrete classes. The worker grouped them into 267 inventory appearances by model, ordered selections, textures and materials. The five ghillie colour sets each share ground geometry across three garment classes. ShelterKit and WatchtowerKit also share an appearance. These matches say nothing about worn geometry. Existing wearable jobs and explicit state IDs stay separate. The host and Docker dry runs agreed on 488 IDs including four saved states.

## Private render validation

**verified** locally with CUDA on an RTX 3090 at 1024 × 1024 pixels and 128 Cycles samples. Each item had three decoded texture records checked against the source SHA-256 digests, a textured binary glTF 2.0 model and a report with no missing files. All six images were inspected. The local gallery retained pending decisions. Studio showed 261 further crafting appearances and 24 other missing jobs.

| CfgVehicles class | Local config.cpp directory | Result |
| --- | --- | --- |
| HuntingKnife | DZ/weapons/melee/blade | Clean |
| LongWoodenStick | DZ/gear/crafting | Clean |
| Rope | DZ/gear/crafting | Clean |
| CourierBag | DZ/characters/backpacks | Review camoMale and camoFemale missing on the inventory mesh. camoGround applied to 386 faces. |
| WoodenHook | DZ/gear/consumables | Clean |
| Carp | DZ/gear/food | Clean |

The initial hook and bag showed white attachment markers. The corrected exports omit three standalone proxy triangles without UV coordinates. Reports retain their names. No recursive proxy loading was attempted.

**unknown**. All 267 ground model paths exist. Explicit overrides reference two absent files, LeatherBelt_Lizard's `leatherbelt_2_co.paa` and Waterskin_Natural's `,waterskin.rvmat` (leading comma in the index). No substitute was inferred. Embedded dependencies of unrendered models remain unchecked. Local review, redistribution clearance and deployment are separate decisions. No approval or media was staged.
