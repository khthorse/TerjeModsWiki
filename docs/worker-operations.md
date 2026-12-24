# Worker operations

This guide implements the workflow in issue #46 and supports the extraction foundation in #55. The mandatory rules remain in [AGENTS.md](../AGENTS.md).

## 1. Choose the execution environment

| Assignment | Preferred environment | Reason |
| --- | --- | --- |
| Private game configuration, local runtime evidence | Local gaming PC | Access to legally extracted private inputs |
| Asset extraction, PNG/GLB rendering and material diagnostics | Local gaming PC | Existing Docker/Blender pipeline and GPU |
| Bulk parsing, regeneration, comparisons | Ordinary deterministic tools, local or CI as inputs permit | No model invocation needed after implementation |
| Public-source research and ordinary wiki development | Local or cloud | Choose by available access, limits, isolation and complexity |
| Independent verification | Separate local worktree or cloud worker | Independent evidence and reduced interference |
| Development preview | iMac preview host | Keep preview hosting separate from development jobs |

Use a separate branch from current origin/main for each assignment. For simultaneous work, use independent Git worktrees, not concurrent branch switches in one directory. Keep the renderer's ignored work directory, decisions and source cache in the established asset workspace; an independent worktree does not automatically inherit ignored files. Never run two writers against the same render manifest or mutable extraction output.

Use clean, separate locked research checkouts. Record public source revisions; keep private paths, full extracted configuration, fingerprints where restricted, server profiles and unapproved media local. Follow the repository's asset rights and release policies.

## 2. Prefer deterministic extraction

1. Read the issue, relevant existing research, source locks and shared data schemas.
2. Identify exactly which claims are missing or affected by a change.
3. Reuse existing generators, configuration resolution and query tools before writing another parser.
4. Extract in bulk with scripts. Store compact evidence with identifiers, declaring class, relevant implementation or override, value/unit and source span. Keep unsupported syntax, ambiguous precedence and runtime dispatch visible.
5. Give AI only the evidence needed to interpret the question and follow unresolved dependencies.
6. Verify interpretations against actual implementation, relevant tests and, where necessary, controlled runtime observations.
7. Update the reviewed knowledge separately from mechanically generated evidence. Regeneration must not discard human decisions or asset approvals.

Existing entry points include `scripts/dayz_config/`, `scripts/extract_settings.py`, `tools/crafting-extract.mjs`, `tools/skills-extract.mjs` and the asset pipeline. See [extraction documentation](../scripts/README.md) and [configuration resolution](../research/config-resolution.md). Issue #55 is the planned shared Enforce Script index; do not assume it is already available.

## 3. Manage model usage

- Use a low reasoning setting for straightforward edits and mechanical tasks, a medium setting for normal implementation, and a higher setting for difficult inheritance, runtime or mathematical questions when available and justified.
- Prefer one focused worker with clear acceptance tests. Use additional independent workers only when parallelism or independent review adds value.
- Do not assume a newer model, a local session, or a smaller reasoning setting necessarily uses fewer credits. Measure comparable work.
- Keep the scope small enough to deliver a coherent, tested result. Stop at a useful checkpoint rather than exhausting the remaining allowance on optional enhancements.
- If available, capture the session's status before and after the task using the client's supported controls. Record the actual selected model, not the intended one. A resumed session may have changed models.
- If usage is exhausted, retain the worktree, changes and existing commits. Continue ordinary extraction, rendering, tests and review using the already implemented tools when appropriate. A separate chat or client is not a guaranteed substitute for an exhausted allowance.
- Respect automatic approval decisions. Investigate a rejected operation and remove inappropriate private data or narrow the operation before requesting approval. Do not disable safeguards or use another client simply to evade a denial.
- Never introduce a paid run, telemetry service, new secret or duplicated benchmark without maintainer approval.

## 4. Assignment template

Copy and adapt the following short template. Link to detailed issue requirements instead of duplicating all project instructions.

~~~text
Worker: [ID]
Issue: #[number]
Read AGENTS.md, docs/worker-operations.md and the issue including comments.
Baseline: current origin/main; separate branch/worktree.
Source inputs: locked upstream repositories and any approved local inputs.
Objective: [one concrete deliverable]
Reuse: [existing data, research and tools]
Acceptance: [specific checks and outputs]
Out of scope: [explicit exclusions]
Use deterministic extraction; interpret only relevant evidence.
Keep private data local. Record uncertainties.
Run required validation and open a PR to main; do not merge or release.
Report actual model/effort, measured usage if available, and blockers.
~~~

## 5. Completion record

Use this lightweight schema in a PR or issue comment. Capture metrics only when genuinely exposed and safe to share. Missing metrics are null, not zero. Do not paste raw logs, credentials or private evidence.

~~~json
{
  "issue": null,
  "worker": null,
  "environment": null,
  "baseline_sha": null,
  "result_sha": null,
  "public_source_revisions": {},
  "model": null,
  "reasoning_effort": null,
  "scope": null,
  "elapsed_seconds": null,
  "elapsed_scope": null,
  "usage": {
    "input_tokens": null,
    "cached_input_tokens": null,
    "output_tokens": null,
    "reasoning_tokens": null,
    "context_start_tokens": null,
    "context_end_tokens": null,
    "allowance_before": null,
    "allowance_after": null,
    "allowance_window_and_reset": null,
    "credits": null,
    "measurement_source": null
  },
  "validation": [],
  "accepted_outputs": [],
  "rework": [],
  "blockers": [],
  "pr": null
}
~~~

Context-window size or growth is not cumulative processed tokens. An allowance percentage is not a token count. Only compare before/after allowance readings from the same window; if the window reset or other sessions ran concurrently, state that the delta cannot be attributed solely to this task. Label elapsed time as entire task or a particular segment. A passing check is not proof that all requested behavior was implemented.

## 6. Matched local/cloud benchmark (not yet run)

Use a small public-source research task: verify the Fishing Sushi Master first-tier food-yield multiplier against the locked config and runtime method, including the no-perk baseline, conditions and source references. This reuses an existing reviewed mechanic, so both results can be evaluated without merging duplicate implementations.

Before dispatch, freeze the public baseline commit, pinned upstream revision, task prompt, relevant files, expected output schema and independent acceptance checks. Give each worker the same starting evidence and access to equivalent source material. Record any cache or setup difference and whether models/effort are actually comparable.

Run the two trials only with explicit maintainer approval and sufficient allowance. Isolated branches or disposable worktrees; do not merge the benchmark results. Record setup time separately from task execution. Use the completion record above for both.

Acceptance checks: correct identifier and tier, accurate baseline and first-tier values with units/interpretation, exact source spans, correct qualifying conditions, no invented runtime guarantees, successful reproducible extraction of the relevant declarations. Evaluate completeness, source correctness, validation, rework, elapsed time and measured usage. If metrics are unavailable, report the quality comparison without claiming a resource-efficiency winner.

A single task cannot establish general model or environment superiority. Repeat with other representative tasks only when justified and explicitly approved.

## 7. Validation and delivery

Run the current deployment workflow checks rather than copying a stale subset:

~~~sh
node --check website/app.mjs
node --check website/skill-pages.mjs
node --test tests/*.test.mjs
python -m unittest discover -s tests
python scripts/sync_skillbooks.py --check
python scripts/build_site.py
~~~

On Windows use the supported Python 3.12 environment and UTF-8 mode where required. Run the relevant locked-source comparison and browser smoke tests for changed functionality. Report any platform skips, unavailable private inputs or tests not run. For asset changes, separately verify PNG and GLB outputs, dependency reports, visual review and approval state. Keep existing rendered outputs and review decisions intact.

Check the staged diff and file list before pushing. Submit to main and leave merging, release and cleanup to the maintainer. See [deployment](../research/deployment.md).
