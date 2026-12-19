# Website preview

Static HTML/CSS/JavaScript, no dependencies. From repository root run:

    python -m http.server 8000

Open http://localhost:8000/ (do not open index.html as a file). The site reads the versioned JSON datasets relative to the JavaScript module directly and refuses mismatched source revisions.

Implemented: global multi-word search across medical item names/class IDs, mapped effects, condition names and symptoms; item detail views, condition pages, raw source links, HUD identifier inventory, and reusable surgery calculator on equipment pages and Tools hub.

The catalog is preliminary. Item quantity is not necessarily number of uses; only verified or explicitly inferred surgical attempts are shown as such. Raw description strings may be generic. No visual icon assets or full skill database, server selection, full symptom checker, offline packaging, yet. GitHub Pages publication requires the repository owner to enable Pages.

Run model tests with Node: node --test tests/website-model.test.mjs.

## GitHub Pages

In repository Settings → Pages choose Deploy from a branch, main, /(root), then Save. The root index.html is the entry point; .nojekyll disables Jekyll processing. The existing /website/ URL redirects to the root, preserving the hash. Expected site: https://khthorse.github.io/TerjeModsWiki/ (activation not yet verified).

The whole public repository is the publishing source; do not place private server configs or credentials in it. Future CI may publish a curated artifact after validation instead.
