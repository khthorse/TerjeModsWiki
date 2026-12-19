# Asset generation

## Outputs

- PNG/WebP thumbnails, one per distinct item appearance.
- GLB previews (only where redistribution is permitted).
- PNG HUD sprites.
- Source revision, class ID, model and texture dependency hashes, renderer version and approval status.

Local PNGs are published from the wiki repository. Item records use presentation.thumbnail and presentation.model, each with status ("verified" only after review) and path (under assets/). Model viewer loads only on click. Vendor the pinned model-viewer browser bundle and its license as assets/vendor/model-viewer.min.js and assets/vendor/model-viewer.LICENSE.txt before publishing GLBs. The build validates referenced asset paths and signatures and copies only referenced assets. Never publish private source models or vanilla DayZ meshes/derived images without applicable permission.

## First test on Linux Mint

    mkdir -p ~/TerjeMods
    git -C ~/TerjeMods init
    python3 scripts/asset_inventory.py --upstream ~/TerjeMods --fetch

This fetches the source-lock revision and reports P3D headers; no conversion, rendering or uploads occur. Run from the wiki checkout. If a source checkout already exists, use it without --fetch when the pinned commit is present.

## Rendering proof of concept (pending)

Test the DayZ Object Builder Blender addon (https://github.com/SXDIST/DayZObjectBuilder) with a supported Blender version, actual MLOD/ODOL model and PAA material. Test TerjePillsPainkillerTablets first: capsule.p3d and capsule_2_co.paa. Resolve inheritance, hidden selections, textures, materials, render LOD, and full tablet visibility. Export GLB with embedded textures and render a consistent transparent thumbnail using headless Blender CPU rendering. Validate against the in-game appearance before approving. PAA and EDDS conversion may need separate tools; https://github.com/WoozyMasta/edds is an EDDS library. No rendering toolchain has been tested yet.

## Automation (pending)

Build a dependency graph from model/config/texture hashes per item variant. Regenerate only changed assets, stage output and manifest, run tests, and open a reviewable PR with a repository-scoped credential kept on the local machine. Do not advance source-lock without synchronized data updates. Run periodically using a systemd timer on the iMac after the proof of concept. GitHub Actions publishes approved assets; the public site never depends on the rendering server being online.

Vanilla assets and third-party content require separate rights review. Keep the noncommercial attribution in CREDITS.md.


## Batch custom item rendering

A batch renderer now resolves visible item classes from the pinned config inheritance and creates one candidate per distinct custom model/hidden-selection appearance. It uses the Codeine-tested camera convention (front-facing along the thinnest model axis, with the same 3/4 offset), transparent 1024px PNGs, and GLB exports with embedded textures. The approved Codeine asset is reused unless explicitly forced. Vanilla DayZ models are excluded and remain a separate rights/source task. Batch outputs remain under ignored work/ and require visual review before staging.
