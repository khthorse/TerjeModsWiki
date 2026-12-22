# Website preview

For calculator changes, follow the [calculator design standard](../docs/calculator-design.md) and the surgery reference implementation.

Static HTML/CSS/JavaScript, no dependencies. From repository root run:

    python -m http.server 8000

Open http://localhost:8000/ (do not open index.html as a file). The site reads the versioned JSON datasets relative to the JavaScript module directly and refuses mismatched source revisions.

Implemented: global multi-word search across medical item names/class IDs, mapped effects, condition names and symptoms; item detail views, condition pages, raw source links, HUD identifier inventory, and reusable surgery calculator on equipment pages and Tools hub.

The catalog is preliminary. Item quantity is not necessarily number of uses; only verified or explicitly inferred surgical attempts are shown as such. Raw description strings may be generic. No visual icon assets or full skill database, server selection, full symptom checker, offline packaging, yet. GitHub Pages publication requires the repository owner to enable Pages.

Run model tests with Node: node --test tests/website-model.test.mjs.

## GitHub Pages (GitHub Actions)

In repository Settings → Pages choose GitHub Actions as the publishing source. No suggested template is needed; the repository provides .github/workflows/deploy.yml. If the initial push ran before Pages was enabled, open Actions → Validate and deploy wiki → Run workflow, select main, and run it.

The workflow tests Node models and Python enrichment, checks data revision consistency, IDs, treatment/icon links and surgery configuration, then builds a curated dist/ directory. Only main-branch runs publish; pull requests validate without deploying. A failed build prevents deployment.

For local build verification:

    node --check website/app.mjs
    node --test tests/website-model.test.mjs
    python -m unittest discover -s tests
    python scripts/build_site.py
    python -m http.server 8000 --directory dist

Expected site: https://khthorse.github.io/TerjeModsWiki/ (publication pending verification). The public repo itself remains publicly accessible; never commit private configs, credentials or player saves. New public assets/datasets must be added to the explicit build allowlist. Source monitoring and semantic upstream update automation are separate future workflows.



## Catalogue display modes

The Items and Conditions & Injuries catalogues support Grid and List layouts. Grid is the default for first-time visitors; each preference is saved locally in the browser and remembered separately for the two catalogues. Grid cards are deliberately more compact, while List retains the detailed item cards and condition severity table.


The Items catalogue List mode is a detail-oriented table. It includes item descriptions, all grouped appearances, usage guidance, effect mechanics, harmful/immediate effects, and inventory properties. Verified 3D models are shown as compact lazy-loaded previews; variants without verified visual assets are labelled as pending rather than being represented by an unverified image.


Condition detail pages use clickable in-game severity badges and medicine selection tiles. All linked candidates remain visible with their item-page links; medicines that do not meet the selected level are visibly marked unavailable. The calculator currently reports configured strength, duration and overdose increment, with more complete dose-count and recovery-time modelling planned separately.


Catalogue appearance previews are image-only. Hover over an item with a mouse to preview the next verified appearance; tap the image on touch devices to cycle through available renders. Unverified appearances are not labelled in the catalogue and are not shown as placeholder images.

Condition and injury treatment candidates are selectable across the full tile. The medicine name remains a direct link to its item page. Levelled HUD conditions show their actual I–III severity choices; non-levelled and counter-based HUD indicators are shown as such rather than being given invented severity levels. Sepsis character modifiers, including the assumed internal-immunity value, remain in a separate panel below the treatment results.
