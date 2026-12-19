# Website preview

Static HTML/CSS/JavaScript, no dependencies. From repository root run:

    python -m http.server 8000

Open http://localhost:8000/website/ (do not open index.html as a file). The site reads the versioned JSON datasets in ../data directly and refuses mismatched source revisions.

Implemented: global multi-word search across medical item names/class IDs, mapped effects, condition names and symptoms; item detail views, condition pages, raw source links, HUD identifier inventory, and reusable surgery calculator on equipment pages and Tools hub.

The catalog is preliminary. Item quantity is not necessarily number of uses; only verified or explicitly inferred surgical attempts are shown as such. Raw description strings may be generic. No visual icon assets or full skill database, server selection, full symptom checker, offline packaging, or public deployment yet.

Run model tests with Node: node --test tests/website-model.test.mjs.
