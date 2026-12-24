# Extraction and validation

`enrich_medical.py` resolves medicine names and refreshes condition-to-item links from the existing raw inventory, using a clean local upstream checkout at the locked revision. Run `python scripts/enrich_medical.py /path/to/TerjeMods` or append `--check` for a non-writing consistency check. Run tests with `python -m unittest discover -s tests`.

The original raw inventory was generated in the research session. See [configuration extraction and comparison](../research/config-resolution.md) for the separate read-only research workflow. This enrichment script does not refresh raw configuration values or advance the source lock.

## Crafting

From the wiki root with Node 22+ and clean TerjeMods and BohemiaInteractive/DayZ-Script-Diff checkouts at the [documented revisions](../research/crafting.md)

```sh
node tools/crafting-extract.mjs /path/to/TerjeMods /path/to/DayZ-Script-Diff --check
node tools/crafting-extract.mjs /path/to/TerjeMods /path/to/DayZ-Script-Diff --compare TERJE_SHA DAYZ_SHA
node --test tests/crafting.test.mjs
python -m unittest discover -s tests -p test_crafting_xml.py
python scripts/crafting_xml.py /path/to/Recipes.xml private-profile-revision
```

Check is the default and exits nonzero on drift. Compare reports added, removed and changed runtime classes without writing. Both print diagnostics. Use --write only at pinned revisions to replace data/crafting.json. Review issue changes and shared helpers separately. Keep research/crafting-reviewed.json under manual review. The XML inspector prints local profile JSON to stdout. Keep server-specific output private.

## Enforce Script evidence index (issue #55)

See [source index guide](../research/enforce-index.md) for the local SQLite cache,
locked public-source scan, focused class/method queries, fishing pilot and
revision comparisons. This complements the existing configuration resolver and
specialist extractors; it does not replace their reviewed datasets.

The [unified item research query](../research/enforce-index.md#unified-item-research-first-integration) (`python -m scripts.item_research`) joins the index with existing crafting, skill, settings, catalogue and optional private resolved-config evidence.

The [local Research Studio](../research/enforce-index.md#indexed-configuration-validation-and-local-research-studio) (`python -m scripts.research_studio`) provides read-only browser research against the two private SQLite indexes.
