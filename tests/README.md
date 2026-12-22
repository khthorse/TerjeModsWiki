# Verification

Use the [deployment workflow](../.github/workflows/deploy.yml) for the current required checks. The [project audit](../research/project-backlog.md#validation-record) records baseline results, source revisions and extra checks.

Set both `TERJE_ROOT` and `DAYZ_ROOT` to clean checkouts at the TerjeMods and comparison pins to include the optional source replay in Node discovery. After UI changes, build the site and run `python tests/smoke_treatment.py` with Playwright and Chromium. Record live game and visual checks separately.
