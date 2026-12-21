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
