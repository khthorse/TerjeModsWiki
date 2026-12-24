# Working on TerjeModsWiki

- Start a dedicated branch from current origin/main in khthorse/TerjeModsWiki. Review recent merges and open PRs for overlap. Preserve existing research, tests and local edits. Submit a PR and leave merges, branch deletion and closing other PRs to maintainers.
- Use the exact TerjeMods commit in research/source-lock.json. Keep vanilla revisions and private extraction fingerprints separate. Cite paths, symbols, units and thresholds. Follow research/README.md for evidence labels. Record gaps and conflicting evidence.
- Keep generated inventories in data/ and reviews in research/. Change generators and regression fixtures together. Reuse catalogue IDs, skill IDs and runtime recipe classes. See research/integration-w26.md for module ownership.
- Before implementing or modifying a calculator, read and follow [the calculator design standard](docs/calculator-design.md). Surgery is the reference implementation.
- Keep the static hash router in website/app.mjs thin. Use shared models and keep current character and planner storage distinct. Show assumptions, unknowns and module gates. Explain player actions in plain English. Never promise safe doses or a particular server's behavior from defaults.
- Keep private profiles, game extracts and unpublished assets local. Check LICENSE.md and CREDITS.md before adding media. Publish only approved derivatives through scripts/build_site.py.
- Run deployment checks from .github/workflows/deploy.yml including all Node tests, Python discovery, skillbook sync check and site build. Run tests/smoke_treatment.py after UI changes with Playwright and Chromium. Check source-backed changes against clean locked checkouts.

- Workers target main only. Release is maintainer-controlled and automatically publishes after validation. Main artifacts serve a separate iMac development preview. Keep TerjeMods calculators within the wiki; reuse shared data and models for future products. See research/deployment.md.

## Worker efficiency

- Follow [worker operations](docs/worker-operations.md). Use a separate branch/worktree per concurrent assignment; choose local execution for private data and GPU work, cloud or local for public-source work as appropriate.
- Scripts extract, AI interprets, tests verify. Start with existing evidence, shared extractors and focused source queries. Use deterministic scripts for bulk work; avoid duplicate research, unnecessary subagents and full-tree model context. Keep extraction evidence separate from reviewed conclusions.
- Select the least expensive available model and reasoning effort that meets the task; escalate when needed for correctness. Do not bypass approval review or quota limits. Do not launch duplicate benchmarks or paid runs without maintainer approval.
- Report the actual model/effort, source and baseline revisions, scope, validation, gaps, rework and measured usage/timing when available. Use unknown for missing metrics. Never infer token counts from allowance percentages. Review public diffs for private evidence before submitting a PR.
