# Docker asset pipeline

Compatibility stage. Blender 4.5.12 LTS and DayZ Object Builder 5.1.2, Linux x86-64. CPU only, four CPUs and 6 GiB memory limit. Wiki checkout read-only; no ports or GitHub credentials. Outputs and cached upstream Git objects stay under ignored work/.

From this directory:

    mkdir -p work
    docker compose build
    docker compose run --rm assets doctor
    docker compose run --rm assets probe

Doctor checks Blender/add-on registration. Probe fetches the wiki's pinned upstream revision, imports Codeine geometry and decodes its texture separately, then saves diagnostics under work/output/codeine/<revision>/. The scan command inventories medical P3D files. This is not yet a textured render or GLB exporter. No automatic publishing. Verify model/texture compatibility before implementing batch rendering, icon extraction and reviewed uploads.

If the host user does not have UID/GID 1000, set PUID and PGID to id -u and id -g in a local .env file. Build has not been executed yet.

## First textured render candidate

    docker compose run --rm assets render

Generates separate codeine-hq.png and codeine-other-side-hq.png candidates under work/output/codeine/<revision>/. Uses the source _co textures and the normal/specular-gloss maps referenced by capsule/circle/oval RVMAT Stage1 and Stage5. The PNG render is 1024×1024, 128 Cycles samples, denoised, and framed from the projected object bounds so the complete item remains visible with a small margin. This PNG-only framing does not change the GLB. The web 3D viewer starts at 100% of its automatic fit distance so the complete model is visible on entry, and the user can zoom in manually. DayZ Super shader, environment reflections and blister refraction remain approximations. An existing approved codeine.glb is preserved rather than overwritten. Review both PNGs before publication.

## Stage the reviewed Codeine preview

Run from this directory on the host after approving the thumbnail and GLB:

    python3 stage_codeine.py --approve
    cd ../..
    python3 scripts/build_site.py
    git status --short

Use `--image codeine-other-side-hq.png` if that is the reviewed view. The script stores the selected 1024px asset, existing GLB, provenance, and pinned model-viewer bundle in the repository and updates the class entry. No push is performed. Commit only reviewed assets and catalog changes; never commit work/. The generated model is a preview with approximate materials, not a game screenshot.

## Private vanilla asset source

Use official DayZ Tools > Extract Game Data on an owned installation. See https://community.bistudio.com/wiki/DayZ:Modding_Basics. Copy only the relevant files into the ignored work/vanilla directory. The candidate Codeine model is dz/gear/medical/painkillers2.p3d; related files include data/painkiller2_co.paa and data/painkiller2.rvmat. Confirm against the installed version.

    mkdir -p work/vanilla
    docker compose run --rm assets vanilla-scan

The inventory command records paths, hashes and model headers locally. It never publishes or converts vanilla files. The public staging command remains restricted to TerjeMods Codeine. Bohemia's Game Content Usage Rules (https://www.bohemia.net/en/community/game-content-usage-rules) prohibit redistribution of extracted game files; publishing converted vanilla meshes needs explicit clearance. For the wiki, use permitted original in-game screenshots for vanilla item thumbnails unless permission for other formats is established. Do not commit work/ or extracted vanilla files.

## Original HUD atlas

    docker compose build
    docker compose run --rm assets icons

Review work/output/hud/<revision>/sprites. Then on the host run `python3 stage_hud.py --approve` to register and copy exact sprites. Retain documentation originals, validate site and commit. Converter is pinned imageset-packer v0.1.3 with SHA256 verification. No automatic publication.


**Transparency note:** The render preserves the alpha value of imported `COLOR` material slots through the Principled BSDF Alpha input. This is required for the clear blister shell; do not force alpha to 1.0. The high-quality pass must be visually checked for the pills visible through the blister before staging.


The selected PNG view also determines the initial interactive viewer orientation. The staging script converts the approved Blender Z-up camera vector into the glTF Y-up spherical camera orbit and stores it in `presentation.model.camera_orbit`. The web viewer uses that value on first load. The thumbnail poster is enlarged slightly on desktop only; mobile sizing is unchanged.


## Batch-render all custom item appearances

The batch renderer reads the pinned upstream config files, resolves item inheritance, and applies each item's hidden-selection texture/material overrides. It generates a transparent 1024×1024 PNG and a textured GLB for each distinct custom appearance. Duplicate appearances share one output. It also renders custom P3D files not currently mapped to a catalog item into an unmapped review section.

At the pinned revision, the inventory contains 59 visible catalog classes using custom models, grouped into 56 distinct appearances, plus five additional custom P3D files not mapped to a visible catalog class. The already-approved Codeine render is reused by default. Vanilla DayZ models (including the ampoule vial and injector models) are intentionally skipped for a later, separate vanilla-asset pass.

From this directory:

    git pull
    docker compose build
    docker compose run --rm assets render-all --dry-run
    docker compose run --rm assets render-all

For an unattended background run:

    nohup docker compose run --rm assets render-all > work/render-all.log 2>&1 < /dev/null &
    echo $!

Monitor it with:

    tail -f work/render-all.log

The batch resumes completed jobs if restarted. Use --force to rerender all outputs, --limit 1 for a one-item test, or --samples 64 for a quicker preview. Default quality is 1024×1024 and 128 Cycles samples, matching the approved Codeine render.

Review the gallery at work/output/models/<pinned-revision>/index.html. Each result has thumbnail.png, model.glb, and render-report.json. Warnings and missing textures are marked for review; failures do not stop the remaining jobs. Nothing is copied into the website or published automatically. Only stage assets after visually reviewing them.


## Optional Windows GPU worker and private game data mount

The default compose file still uses the iMac CPU settings. On the Windows gaming PC, use Docker Desktop with its WSL2 backend and an NVIDIA driver. From this directory in PowerShell:

    docker compose -f compose.yaml -f compose.gpu.yaml build
    docker compose -f compose.yaml -f compose.gpu.yaml run --rm assets gpu-doctor
    docker compose -f compose.yaml -f compose.gpu.yaml run --rm assets render-all --item TerjePillsPainkillerTablets --force

The GPU doctor performs a real small Cycles render. AUTO tries OptiX then CUDA at device selection; GPU initialization/render errors are not silently converted into CPU work. If an OptiX render fails, set `$env:RENDER_DEVICE = "CUDA"` and repeat. Batch reports record the backend, GPU names and actual thumbnail render time. Use `--item` with `--force` to benchmark a named custom appearance in a separate local test folder, under work/output/tests/<revision>/<item-slug>/. The specialized legacy `render` command remains CPU-only.

When DayZ Tools finishes extraction, run `subst` in PowerShell to check whether P: is a substituted drive. Use the real backing directory, not necessarily P:, to avoid Docker Desktop virtual drive mapping issues. Set VANILLA_SOURCE to the directory that contains DZ (e.g. C:/DayZProject):

    $env:VANILLA_SOURCE = "C:/DayZProject"
    docker compose -f compose.yaml -f compose.vanilla.yaml run --rm assets vanilla-scan

The mount is read-only; the scan writes only a local inventory under work/. It reports the P3D header (MLOD or ODOL when recognized). The GPU and vanilla overrides can be combined, but this is not yet a vanilla renderer. Do not copy the entire extracted tree to GitHub; do not publish derived vanilla assets without appropriate permission. Future work: dependency manifest, selective private sync to iMac, vanilla importer compatibility, cross-revision content hashing, review and publication gates.

## Private vanilla import compatibility probe

    docker compose -f compose.yaml -f compose.vanilla.yaml run --rm assets vanilla-probe

Tests the actual extracted Codeine ODOL model and PAA decoding with the pinned DayZ Object Builder. Its importer source at v5.1.2 supports lossy ODOL import (DZObjectBuilder/io/import_p3d.py, read_file). The probe collects first-LOD material references and recursively follows quoted asset paths in text RVMATs with case-insensitive path resolution. Output is a local work/vanilla-probe.json with file hashes, missing references and geometry statistics. This is not a complete dependency collector (proxy recursion and configuration overrides remain outstanding), does not export or publish assets, and never writes to the vanilla source.

## Private vanilla Codeine render

After the vanilla probe succeeds, on the GPU worker:

    docker compose -f compose.yaml -f compose.gpu.yaml -f compose.vanilla.yaml run --rm assets vanilla-render

Runs a fresh ODOL probe, deduplicates paths case-insensitively (including Windows bind mounts), verifies dependency hashes, and renders the vanilla PainkillerTablets appearance using the same material and camera pipeline as custom items. No upstream fetch is required for this standalone test. Private outputs are isolated under work/output/private-vanilla/painkillertablets/. The output includes thumbnail.png, model.glb, render-report.json and dependency-paths.json. Never stage these outputs for publication without permission. This is a first-LOD preview, not a full vanilla configuration resolver; proxies and visual overrides remain outstanding. The render is a candidate requiring visual review.

## Inventory the private vanilla dependencies across the medical catalog

    docker compose -f compose.yaml -f compose.vanilla.yaml run --rm assets vanilla-plan
    docker compose -f compose.yaml -f compose.vanilla.yaml run --rm assets vanilla-dependencies

The first command lists explicit vanilla model references and unresolved inheritance separately. The second imports one first LOD per unique referenced vanilla model and combines discovered file hashes into work/vanilla-dependencies/<revision>/manifest.json. A single verified Codeine mapping is included. No vanilla model is rendered by this command; no assets are copied or published. Config overrides are recorded in plan.json but their files are not yet resolved, and proxies and inherited vanilla config still require work. A failed probe does not stop the rest of the inventory. Use --limit to test a subset; a limited run produces a partial manifest. Do not use it as a complete cache or sync list until the unresolved categories are handled.

## Local Asset Studio: thumbnail and 3D review

After completing the custom batch render, launch on the host (not inside Docker):

    python review_thumbnails.py

On Linux use python3 if necessary. The application opens http://127.0.0.1:8766 and binds only to loopback. No additional Python packages are required. The local model-viewer 4.1.0 bundle must exist at assets/vendor/model-viewer.min.js in the wiki checkout. Use --port for an alternate port or --root for an alternate compatible batch manifest directory.

Search and filter the gallery, click a thumbnail to enlarge, then approve, reject or queue a rerender.

The independent wiki visibility selector offers **All wiki states**, **Hide already on wiki**, and **Only already on wiki**. A row matches only when its current PNG and GLB together have the same SHA-256 fingerprints as a verified appearance referenced by this checkout's catalog. Changed or partially staged pairs remain visible; explicitly queued rerenders are also retained when hiding wiki matches. This is local wiki usage, not confirmation that the live release contains the files. Local PNG/GLB approval decisions remain independent. A fresh default workspace can open with an empty render manifest. Verified PNG/GLB pairs already present in the local wiki checkout appear automatically as read-only gallery references, with identical pairs grouped by hash. Open them to inspect the thumbnail and orbit the 3D model. They do not create new render jobs or local approval decisions; bulk approval and rerender operations exclude these references. A real local render with the same pair takes precedence. Changed local renders remain visible separately. The reviewer does not fetch from the live website. Run a pinned render-all dry run to populate the upstream cache before discovery. A/R/F and arrow keys work in the thumbnail preview; Escape closes it. Bulk approval applies only to visible unreviewed clean PNGs, not GLBs.

Open Adjust orientation in 3D to inspect the original GLB materials and review the model independently. The optional Solid preview suppresses transparency for inspection only; turn it off before approving a GLB. Material alpha modes are listed for troubleshooting. PNG and GLB decisions are independently associated with SHA-256 hashes so changed files require fresh review.

Camera controls:
- Drag to orbit or enter azimuth, polar angle (0.1–179.9 degrees), and roll (−180–180 degrees) numerically; Apply numbers updates the preview.
- Roll rotates geometry about the viewing axis without rotating the viewport. Roll ±90 buttons provide quick corrections. The Blender renderer uses the corresponding camera roll rather than altering exported geometry.
- Copy/paste angles within the review session, or queue the same orientation for all appearances sharing the model path. The latter replaces their thumbnail review decisions; check the confirmation count.
- Save view & queue rerender records the angles and queues that thumbnail. Reset view restores the last rendered camera settings.

Decisions and camera settings are stored in work/output/models/<revision>/thumbnail-review.json; keep this local file backed up. Use **Render queued items** in the reviewer to apply queued corrections. Select GPU or CPU; the top bar shows queued-job progress, and **Render log** opens the detailed output in a popup. Review decisions are locked during rendering and the gallery refreshes on completion. The reviewer uses the existing Docker image, so rebuild after renderer code changes, not for every render. **Open output folder** in the item detail opens its actual PNG/GLB/report directory on the host. Close the reviewer before running external rendering commands. On Windows with the GPU worker, the equivalent manual commands are:

    docker compose -f compose.yaml -f compose.gpu.yaml build
    docker compose -f compose.yaml -f compose.gpu.yaml run --rm assets render-all

On the CPU worker use the default compose file. Completed unqueued jobs are reused. A queued PNG or GLB currently regenerates both files; changed hashes invalidate their respective approvals. Reopen the app to inspect the results. Do not use --force unless intentionally rerendering all selected jobs.

The browser preview uses approximate lighting and perspective; final PNG uses Blender orthographic framing. Matching roll visually against Blender remains a maintainer test requirement. Public catalog integration of approved batch assets and matching initial 3D roll, geometry/state editing, full vanilla-model batch rendering and automatic publication remain outstanding. The app does not stage or publish assets. Private vanilla assets must remain private pending clearance.

### Mixed-source textures and local test cleanup

Custom models can resolve explicit DZ texture/material dependencies from the private extracted vanilla source. Set VANILLA_SOURCE before starting the reviewer (PowerShell: `$env:VANILLA_SOURCE = "C:/DayZProject"`, replacing the example with the real extracted root containing DZ). The reviewer automatically adds compose.vanilla.yaml for both CPU and GPU rendering when that directory exists. Its header reports the source status. The mount is read-only. Restart the reviewer after changing the environment variable. An invalid configured path blocks rendering rather than silently omitting the mount.

The TerjeBandageHemostatic mixed-source test resolved fad.rvmat, fad_co.paa and fad_no.paa and was visually confirmed by the maintainer. Queue the normal gallery item and render with the configured vanilla mount to update the canonical batch. Renders containing vanilla dependencies display PRIVATE in the reviewer; approval is local visual approval only, not redistribution clearance. The private flag is based on the render report.

Isolated render-all --item tests are stored under work/output/tests/<revision>/<item-slug>/, separate from the canonical work/output/models/<revision>/ gallery. These test directories can be removed after verifying or reproducing their results in the main gallery, provided no unique test outputs are needed. Do not remove the canonical gallery or its thumbnail-review.json when clearing tests.

Named geometry face inventories and optional geometry exclusion are implemented in the renderer but the interactive state editor and alternate-state job management remain unfinished.

## Skill and perk sprites (W12)

Run on the host from tools/asset-pipeline with the existing pinned Git cache in work/upstream:

    python skill_visuals.py --extract

Open work/output/skill-icons/<revision>/index.html and inspect the original 128px skill and 80px perk sprites, enabled and disabled states, borders and tier overlays. The extraction re-audits the pinned source and compares exact RGBA hashes to W12; it excludes ambiguous/unreferenced atlas entries. If the cache is missing, use the existing Docker icons command to populate it. After visual approval:

    python skill_visuals.py --approve

This stages only exact reviewed PNGs under assets/icons/skills and updates data/skill-visuals.json with a separate revision/hash publication registry. The audit can be rerun without losing valid approvals. No automatic commit/push. Wiki cards and character tools use published sprites only; unknown character states remain labeled unknown.

## Skillbook thumbnails and models

All 45 books are in the shared catalog from W09 and W12. Run python scripts/sync_skillbooks.py from the wiki root to refresh book records after reviewed research updates; approved appearances are preserved. CI runs the check mode. The model is inherited from vanilla ItemBook and book covers come from the original TerjeSkills or TerjeMedicine config. Requires the existing host vanilla config index and extracted DZ directory; do not publish raw game files.

Windows PowerShell from tools/asset-pipeline (VANILLA_SOURCE must point to the real extracted game-data directory containing DZ):

    docker compose -f compose.yaml -f compose.gpu.yaml -f compose.vanilla.yaml build
    docker compose -f compose.yaml -f compose.gpu.yaml -f compose.vanilla.yaml run --rm assets render-all --include-vanilla --category Skillbooks --dry-run
    docker compose -f compose.yaml -f compose.gpu.yaml -f compose.vanilla.yaml run --rm assets render-all --include-vanilla --category Skillbooks

Expected discovery: 45 book jobs; stop and inspect if missing. Category selection preserves unrelated batch manifest results. Review and approve PNG and GLB independently in the existing Asset Studio (python review_thumbnails.py), then Release approved. Skillbook catalogue and linked item pages consume the same approved asset references. Actual rendering and visual approval remain pending.


### Asset Studio 3D framing

The local review viewer uses model-viewer 4.1.0's default 30° aspect-aware framing, with an initial orbit distance of 90% of its computed fit. The previous 1° FOV conflicted with its default 12° minimum FOV. Use +/− Zoom, scroll/pinch or Fit model. Editing azimuth/polar angle preserves the current preview distance; Reset view restores render angles and default framing. These controls are preview-only and do not change render framing, exported assets, publication camera settings or saved review decisions. Restart the local Python reviewer after pulling changes.

## Crafting and vanilla catalogue expansion

From the repository root, refresh the inventory with the existing private index and a new private queue path outside the checkout.

    node scripts/crafting_assets.mjs tools/asset-pipeline/work/vanilla-config-index.json ../private/queue.json

This updates the public selector groups, shared item catalogue and comparison links. Review the diff. Recipe classes are the join keys. Names and search tags are editorial. The index supplies inherited scope and concrete colour variants. Keep class IDs stable when extending coverage. Add new bounded selectors to the generator and test that each concrete ID links back to the original recipe. Generic selectors stay unresolved until reviewed.

After changing the worker, rebuild with `docker compose build assets` from this directory and restart `review_thumbnails.py`. Open missing-model discovery. Filter by Crafting, First hour, Fishing, Cutting tools, Storage, Materials or Cooking. Review the dependency gaps, select individual jobs and use Render selected. An empty selection starts nothing. Include verified wiki pairs for regeneration only when intentionally replacing a missing local copy. For an existing local render use the normal rerender queue. CLI selection with `--select` requests rendering instead of copying a verified pair. Completed local results still resume unless queued or forced.

    docker compose -f compose.yaml -f compose.gpu.yaml -f compose.vanilla.yaml run --rm assets render-all --include-vanilla --category Crafting --dry-run

Studio checks explicit DZ paths using the same resolver as Blender. Only importing a model reveals embedded dependencies. Attachment triangles are recorded in `omitted_proxy_markers` and excluded from both previews. Review each result independently. See [validation and unresolved dependencies](../../research/crafting-appearances.md).

## Inspect missing cutouts in an existing batch

From this directory, with the usual local work directory, pinned upstream cache and VANILLA_SOURCE configured, close Studio and run

```powershell
docker compose build assets
docker compose -f compose.yaml -f compose.vanilla.yaml run --rm --entrypoint blender assets -b --factory-startup --python-exit-code 1 -P /wiki/tools/asset-pipeline/audit_alpha.py
py -3.12 review_thumbnails.py
```

The audit writes only a private alpha-audit.json index next to the current manifest. Check its gaps. It matches hash-verified first-mip DXT1 FLAG 2 sources with transparent selectors to opaque GLB base colours by image stem. It excludes normal/specular maps and unused overrides where the names differ. Duplicate stems and unused UV regions can cause false positives. Renamed images, missing reports, swizzles, unflagged sources and other formats can escape this targeted scan.

In Studio choose **Alpha candidates** and inspect the PNG and model with **Solid preview** off. Use **Queue alpha repair** on individual appearances, or narrow the search and use **Queue visible alpha repairs**. Check **Alpha queued** before **Render queued items**, which also runs any unrelated existing queues. The ordinary rerender buttons retain their original approval-reset behavior. The alpha queue is separate and tied to the current GLB hash. It leaves the approval fingerprints intact. Replacement archives the prior job, report, pair and review metadata under the appearance's history directory. Each changed file needs independent review. An unchanged GLB may remain queued until manually unqueued. Rescan after batch changes.

For a synthetic transparent/opaque black pixel test without game assets, run

```powershell
docker compose run --rm --entrypoint blender assets -b --factory-startup --python-exit-code 1 -P /wiki/tools/asset-pipeline/smoke_alpha.py
```

See [material evidence and limitations](../../research/asset-alpha.md).
