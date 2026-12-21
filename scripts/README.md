# Extraction and validation

`enrich_medical.py` resolves medicine names and refreshes condition-to-item links from the existing raw inventory, using a clean local upstream checkout at the locked revision. Run `python scripts/enrich_medical.py /path/to/TerjeMods` or append `--check` for a non-writing consistency check. Run tests with `python -m unittest discover -s tests`.

The original raw inventory was generated in the research session. See [configuration extraction and comparison](../research/config-resolution.md) for the separate read-only research workflow. This enrichment script does not refresh raw configuration values or advance the source lock.
