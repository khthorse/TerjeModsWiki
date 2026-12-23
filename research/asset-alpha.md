# Shared material transparency review for issue 56

## Verified locally

The clean TerjeMods checkout matched source-lock.json at e924a028ac68bd433786c4394ee5ec4759998984. The blister control uses TerjeMedicine/Pills/circle.p3d, data/circle.rvmat and the tablets selection with data/circle_9_co.paa. Its procedural colour has scalar opacity 0.27.

Vanilla evidence and extraction fingerprints stay in the private render reports. On the desert wrap the camo selection overrides the base texture on 571 faces using UVSet 0. The selected material declares PixelShaderID SuperHair, VertexShaderID Super and no explicit renderFlags.

In DZObjectBuilder 5.1.2, io/compression.py dxt1_decompress correctly decodes BC1 transparent selector 3 when endpoint 0 <= endpoint 1. A separate selector count in audit_alpha.py using the same container and LZO reader confirmed 3,144,683 zeros and 1,049,621 ones at 2048 x 2048. io/import_paa.py import_file creates an alpha-capable image only for DXT5. The DXT1 image had 24-bit depth. Immediately after import its pixel buffer still contained those zeros. Assigning sRGB in the old render_model.py decode_paa reloaded the packed RGB and left 4,194,304 ones. The resulting GLB had an opaque base material. Both the old PNG and the viewer with Solid preview off showed black cards.

The worker now uses PAA_File, first mip decompression and SWIZ handling directly and packs RGBA after setting colour space. Data maps use independent channels. Base colour uses straight alpha. Hidden selections inherit per source slot, with Stage0 fallback. Material reports connect active slots and face counts to RVMAT declarations and the exported GLB. Base-colour image alpha is measured again from the embedded file. Export mismatches request review.

## Isolated comparison

Blender 4.5.12, Cycles CUDA on RTX 3090, 1024 x 1024 PNG, 128 samples. The five final thumbnail renders took 30.18 seconds in total excluding import, export and startup. Checked old and new PNGs and local model-viewer previews in Chromium with Solid preview off.

| Appearance | Embedded GLB and visual result |
| --- | --- |
| GhillieAtt_Desert | Double-sided MASK, UV 0, 3,144,683 transparent pixels. Cards disappeared in both views. |
| CamoNet | Super shader, 3,160 faces. Double-sided MASK with 1,094,164 transparent pixels. Open netting. |
| GunCase_Black | OPAQUE. Black surfaces retained in both views. |
| TerjePillsAgteminol | BLEND at 0.27 on blister with opaque tablets. |
| BloodBagEmpty | DXT5 FLAG 1. BLEND with 209,729 partial pixels. Straight alpha reduced whitening in Cycles. |

The legacy audit found 53 candidate appearances across 35 texture hashes in 488 manifest entries, with zero recorded read or hash errors. These included all five colours each of GhillieAtt, GhillieBushrag and GhillieHood, plus CamoNet, CamoNetShelter, wire, feathers, other crafting materials and ten custom appearances. The exact per-job evidence stays in the private Studio index. Candidates require visual review. The scan does not determine whether a transparent texel is sampled by a visible face.

## Approximation and unknowns

The 0.5 midpoint for filtered binary coverage is a renderer choice. Blender ROUND maps to glTF MASK with the default cutoff. Fractional alpha and blend evidence keep continuous opacity. Fully opaque textures need no alpha link. Cycles allows 64 transparent bounces for layered cutouts. The renderer keeps double-sided surfaces for the existing two-sided preview, including thin cards. No exact game cutoff, winding policy or server-specific behavior was established. Arbitrary shader stages, flags and procedural masks are not emulated. Lighting, texture filtering and transparency sorting differ between Cycles and the interactive viewer. The original screenshot's exact ID remains unknown.
