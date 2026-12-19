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

Generates codeine.png, codeine.glb, render-candidate.blend and render-report.json under work/output/codeine/<revision>/. Uses the tablets hidden selection, source base-color textures and approximate procedural colors. No RVMAT matching yet. Review the image and model before publication. This mode is specific to the first Codeine test and has not yet been executed.

## Stage the reviewed Codeine preview

Run from this directory on the host after approving the thumbnail and GLB:

    python3 stage_codeine.py --approve
    cd ../..
    python3 scripts/build_site.py
    git status --short

Use `--image codeine-other-side.png` if that is the reviewed view. The script stores the selected assets, provenance, and pinned model-viewer bundle in the repository and updates the class entry. No push is performed. Commit only reviewed assets and catalog changes; never commit work/. The generated model is a preview with approximate materials, not a game screenshot.
