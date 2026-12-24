# Enforce Script evidence index (issue #55, foundation)

**Scripts extract; AI interprets; tests verify.** The index complements the
existing [configuration resolver](config-resolution.md), crafting and skills
extractors. It does not change the source lock, reviewed knowledge or public site.

## Build and check on the gaming PC

From the wiki checkout, use clean TerjeMods and DayZ Script Diff checkouts at the
existing pinned commits. Python 3.12 and Git are sufficient; no Codex, Docker,
GPU, external Python package or private DayZ extract is needed for this step.

```powershell
$db = "C:\workspace\terje-private\enforce-index.sqlite"
$mod = "C:\workspace\TerjeMods"
$dayz = "C:\workspace\DayZ-Script-Diff"
py -3.12 -X utf8 scripts/enforce_index.py --db $db build --mod $mod --dayz $dayz
py -3.12 -X utf8 scripts/enforce_index.py --db $db summary --limit 10
py -3.12 -X utf8 scripts/enforce_index.py --db $db check --mod $mod --dayz $dayz
py -3.12 -X utf8 scripts/enforce_index.py --db $db fishing --summary-only
```

A second build of the same snapshot should report zero newly parsed blobs.
If Git reports a dirty checkout or wrong revision, inspect it; do not reset or
discard changes blindly. The database is local and must remain outside the
wiki checkout. Use one writer at a time. Keep detailed evidence packets
private, particularly once later phases integrate private config extracts.
The initial index contains committed public script files only.

## Focused research

```powershell
py -3.12 -X utf8 scripts/enforce_index.py --db $db class PrepareFish
py -3.12 -X utf8 scripts/enforce_index.py --db $db trace PrepareFish Do --body
py -3.12 -X utf8 scripts/enforce_index.py --db $db method TrySpawnCatch --owner ActionFishingNew --body
py -3.12 -X utf8 scripts/enforce_index.py --db $db reference perk_or_modifier fish:masterf
py -3.12 -X utf8 scripts/enforce_index.py --db $db reference setting SKILLS_FISHING_OVERRIDE_KNIFE_DAMAGE
py -3.12 -X utf8 scripts/enforce_index.py --db $db reference assignment m_IngredientAddHealth
py -3.12 -X utf8 scripts/enforce_index.py --db $db fishing > C:\workspace\terje-private\fishing-evidence.json
```

The default snapshot label is `locked`; query commands accept
`--snapshot NAME`. Class queries include possible ancestry and conflicting
declarations. Trace includes possible implementations across that ancestry and
outgoing lexical references. Reference queries find possible callers,
registrations, settings, XP awards, config reads, literal perk identifiers and
assignments. They are exact identifier lookups, not type-checked call graphs.
Methods omit source bodies unless explicitly requested.

The fishing pilot combines method bodies, reference spans and existing
crafting, skill, settings and durability fixtures with their revisions.
Its summary checks nine source anchors (e.g. vanilla PrepareFish -4 HP
declaration, modded wear call, super call and Sushi Master quantity call).
Passing anchors establish extraction coverage, **not** independently verified
runtime mechanics or numerical formula correctness. The full packet is for
subsequent interpretation and comparison against
[food research](spawn-food.md) and [resource costs](survival-resources.md).
It does not change any reviewed data.

## Incremental comparisons

Use separate clean source checkouts for any proposed new revisions. Build a
separately named snapshot with explicit full SHAs; the command rejects a
checkout not at the requested revision.

```powershell
py -3.12 -X utf8 scripts/enforce_index.py --db $db build --snapshot candidate --mod $candidateMod --dayz $candidateDayz --mod-rev $candidateModSha --dayz-rev $candidateDayzSha
py -3.12 -X utf8 scripts/enforce_index.py --db $db diff locked candidate --limit 100
```

Identical Git blobs are reused even when paths or revisions change. The
comparison tracks file changes and declaration/method fingerprints
(token sequence, ignoring whitespace and comments), candidate descendants and
callers. File changes also expose cases where preprocessor changes did not
alter a declaration fingerprint. Moved declarations appear removed/added.
Candidate affected facts require review; the script does not certify which
mechanics change. Configuration values are compared separately using
`scripts.dayz_config --diff`. Neither tool advances the source lock.

## Architecture and limitations

- Git tree and batch blob reads use exact committed inputs. SHA-256 content
  fingerprints are recorded alongside Git object identifiers. A versioned
  SQLite cache stores lexical symbols and references, with searchable indexes
  for identifier, owner and reference target. Named snapshots map source,
  revision and relative file path to cached blob. Changing the parser requires
  incrementing VERSION. Building a named snapshot replaces its mapping in a
  transaction without deleting reusable blobs.
- Tokenization distinguishes quoted literals, comments and balanced braces,
  brackets and parentheses. Preprocessor branches are not evaluated; records
  from files containing directives are marked accordingly. Unbalanced files
  receive diagnostics rather than guessed method boundaries. Simple fields,
  constants, enums, nested classes, forward declarations, methods and global
  functions are indexed. Exotic declarations and syntax not covered by the
  parser may be omitted. Diagnostic counts are not a completeness guarantee.
- Overload matching, receiver types, engine native behavior, runtime dispatch,
  full macro expansion, module load order and conditional execution are not
  solved. Reference arguments may contain unevaluated expressions; literals
  are candidates, and long arguments are truncated. A static call-name match
  does not prove execution. Enum bodies are retained rather than evaluated.
- The current pilot reuses reviewed numeric settings and config facts; it
  does not extract their effective values directly from scripts. It has no
  access to private game data. Integrating the full config projection and
  renderer index, improving syntax coverage, recording dependency links
  from reviewed facts, validating live behavior and expanding to other
  gameplay systems remain follow-up work under #55.
- Tests use synthetic source and Git snapshots. The full locked-source scan
  and pilot must still be run on the actual checkouts before reporting coverage
  or accepting the broader extraction assignment.

## First locked-source run (maintainer, 2026-12-24)

At main 85ec912, the maintainer indexed 3,627 script-file entries from the two
pinned checkouts. The initial run parsed 3,618 unique blobs and reused 9 file
entries. It indexed 7,599 class declarations, 35,780 methods, 398 global
functions, 12,229 fields, 4,136 constants and 442 enums. These are lexical
declaration counts, not unique runtime types or proof of complete coverage.

The fishing summary matched all fixture revisions and all nine source anchors,
with 37 selected method declarations, 11 existing setting records and no
reported class ancestry gaps in the selected pilot. This does not independently
verify the numeric formulas or runtime behavior.

The run reported 5,511 diagnostics. Use the new per-source coverage and
diagnostic categories to distinguish preprocessor notices from file parse
failures and other parser diagnostics before interpreting this total. Files
without symbols may be empty, macro-only or unsupported; do not automatically
count them as failures. Category file counts may overlap. No extraction
rebuild is required for the reporting change.

```powershell
py -3.12 -X utf8 scripts/enforce_index.py --db $db summary --diagnostic-kind file_parse_failure --limit 10
```

The warm-cache build and full snapshot check remain to be recorded.

## Warm-cache validation and parser version 2

The maintainer subsequently confirmed the version 1 warm build parsed zero
new blobs and reused all 3,627 file entries. The diagnostic report classified
5,242 preprocessor notices, 267 unrecognized block headers, one unrecognized
trailing declaration and one unsupported source encoding.

The exact local Git blob of `scripts/3_game/global/world.c` contains byte
0x99 (Windows-1252 trademark sign) at offset 4073, line 127, in a comment.
Version 2 permits a narrow recovery of Windows-1252 bytes in comments only,
records an encoding-recovery notice, preserves valid UTF-8 elsewhere and
continues to reject undecodable code, string literals and directives. The
original byte fingerprint is unchanged.

Examples of unsupported headers from the report were bracketed
EditorAttribute, Attribute, Obsolete and MenuBindAttribute annotations and
methods returning typename. Version 2 recognizes leading balanced attributes,
preserves their text and source position on the declaration, and accepts
typename as a return type. It does not evaluate attributes or preprocessor
conditions. The trailing declaration in vanilla envisual.c is an array
member lacking a semicolon; it remains a diagnostic rather than silently
assuming valid syntax. Other unsupported syntax may remain.

Parser version changes require one new extraction pass. Keep the existing
database; old version 1 cache entries are retained. To compare coverage before
replacing the default snapshot, build a separate version 2 snapshot:

```powershell
py -3.12 -X utf8 scripts/enforce_index.py --db $db build --snapshot locked-v2 --mod $mod --dayz $dayz
py -3.12 -X utf8 scripts/enforce_index.py --db $db summary --snapshot locked-v2 --diagnostic-kind other_parser_diagnostic --limit 10
py -3.12 -X utf8 scripts/enforce_index.py --db $db fishing --snapshot locked-v2 --summary-only
```

Compare the coverage summaries rather than interpreting cross-parser symbol
differences as upstream gameplay changes. After validation, rebuilding the
default locked snapshot should reuse version 2 cached blobs. Actual version 2
coverage is pending a maintainer run.

## Version 2 validation (maintainer)

After PR #61 merged, the maintainer built `locked-v2` at main bd1188c.
All 3,627 file entries were indexed with zero reported file-level parse
failures. The 267 unrecognized block-header notices disappeared. The
remaining diagnostics were 5,242 preprocessor notices, one recovered
legacy comment encoding and one trailing declaration in envisual.c.

| Lexical declarations | v1 | v2 |
| --- | ---: | ---: |
| Classes | 7,599 | 7,637 |
| Methods | 35,780 | 36,244 |
| Fields | 12,229 | 12,296 |
| Constants | 4,136 | 4,140 |
| Enums | 442 | 445 |
| Global functions | 398 | 398 |

The fishing pilot still passed all nine implementation anchors with matching
fixture pins, 37 method declarations, 11 existing settings records and no
reported class ancestry gaps. Thirty-five files had no indexed declarations;
these are not automatically failures. These counts demonstrate improved
lexical coverage, not complete runtime or preprocessor semantics.

## Unified item research (first integration)

Use the existing resolver and script index together, without rescanning game
source or creating a competing catalogue:

```powershell
py -3.12 -X utf8 -m scripts.item_research --db $db --snapshot locked-v2 --summary-only HuntingKnife WoodenHook
```

To include private configuration evidence, pass the existing full
`dayz_config` JSON snapshot (not a selected-items export or the lighter asset
index). Its actual path may differ:

```powershell
$config = "C:\workspace\terje-private\l01-full.json"
py -3.12 -X utf8 -m scripts.item_research --db $db --snapshot locked-v2 --config $config --summary-only HuntingKnife WoodenHook
```

The tool reads the resolver's sorted, two-space-indented full export in one
pass for all requested exact item IDs, selecting only their records and nested
blocks. It does not load the full JSON into memory. It does not rerun the
config resolver; the user is responsible for selecting the appropriate
snapshot and its matching local build and provenance. A case-variant
CfgVehicles root is accepted, but competing records are reported as ambiguous,
not merged. Pass several item IDs in one query to avoid repeated scans.
A future persistent config projection can improve repeated interactive lookup.

Outputs keep configuration and script ancestry distinct. An exact script
class name is a candidate link; if absent, the nearest declared configuration
ancestor is a candidate link, not a proven engine mapping. Recipe matches
distinguish exact ingredient/tool/output references from ancestor ingredient
or tool candidates. Parent outputs do not establish a specific child result.
AddAction and RemoveAction call sites are collected from the linked script
ancestry, with source locations and candidate action declarations. Neither
registration nor inheritance alone proves effective action availability.
Related lexical references and existing datasets supply candidate settings,
perks, modifiers and XP/config references. Indirect call chains remain
unresolved. The item catalogue and reviewed durability values remain separate
evidence; incompatible dataset revisions are omitted and flagged. Matching
catalogue mod SHA does not establish matching vanilla private game build.

The compact summary includes selected numeric configuration properties with
status and declaration evidence, candidate action/recipe identifiers and
existing fixture data. Omit `--summary-only` for a local detailed packet,
including selected config records, declarations and references. Keep full
packets containing private configuration evidence outside Git. The SQLite
index is opened read-only. No reviewed data or publication changes occur.

This initial join is intentionally not a runtime action resolver or an
automatic mechanics verifier. Actual local config integration, coverage of
additional source paths and a persistent interactive config projection still
need validation and development.

## First private-config join and persistent projection

The maintainer ran the unified query using the existing private L01 full
resolver export. Both HuntingKnife and WoodenHook resolved complete
configuration ancestry: item → Inventory_Base → Static → All. Their script
ancestries are separate and both report multiple ItemBase declarations with
unresolved effective load order. The selected numeric configuration values
match the existing survival fixtures (130 and 4.5 HP, weight 200 and 10,
repair kit/cost arrays, and the HuntingKnife skinning XP modifier of 2).
Item sizes are 1×3 and 1×1. No independent runtime observation or game-build
match was established.

Including config ancestry expanded the knife's 54 exact recipe references
to 64 candidates and the hook's one exact reference to 14 candidates.
Generic parent matches do not prove applicability: repair-kit gates,
ingredient conditions and overrides still matter. Similarly, inherited
ItemBase action registrations are not verified actions for every item.
The dynamic argument `actionName` was previously shown as an action ID.
The item query now requires an indexed class declaration for a concrete
action-name candidate; other arguments remain unresolved. A class-name
match itself is not type or dispatch proof. Direct linked-class and
inherited registration candidates are reported separately; removal
candidates remain explicit. Script ancestry includes child/parent edges
and lists candidate owners in traversal order rather than alphabetically.

Import the existing resolver snapshot into a separate private SQLite
database. This is a projection, not a replacement resolver:

```powershell
$configDb = "C:\workspace\terje-private\config-index.sqlite"
$config = "C:\workspace\terje-private\l01-full.json"
py -3.12 -X utf8 -m scripts.config_index --db $configDb import --config $config
py -3.12 -X utf8 -m scripts.config_index --db $configDb search knife --limit 20
py -3.12 -X utf8 -m scripts.item_research --db $db --snapshot locked-v2 --config-db $configDb --summary-only HuntingKnife WoodenHook
```

The importer streams the existing pretty-printed full resolver export once
to construct the projection of CfgVehicles root and nested records. Payloads
retain complete resolved-record histories and are compressed in SQLite.
Named snapshots, exact class lookups and literal substring class search are
supported. The original export is not changed. Imports check a content hash
and projection version; unchanged inputs reuse the existing snapshot.
Hashing still reads the input file when explicitly importing; ordinary
queries do not reread it. The input must remain stable during import.
Failed replacements roll back. Use one writer at a time and keep both
databases and all private reports outside the repository. Fingerprints
remain private. The default config snapshot label is `local`; it is not
a claim of compatibility with a particular live game build or script pin.
Use `--snapshot NAME` on config_index and `--config-snapshot NAME` on
item_research for alternative config snapshots.

A full database import and lookup parity on the actual large export remain
to be validated by the maintainer. The new search interface and explicit
inheritance edges form a foundation for a future local Research Studio.
No private assets or configuration are published.

## Indexed configuration validation and local Research Studio

The maintainer validated the persistent configuration projection after PR #63:
257,943 CfgVehicles root/nested records, including 7,111 root class records.
These are not counts of distinct spawnable items. The indexed HuntingKnife
and WoodenHook queries reproduced the previously inspected configuration
values and complete chains. The five fixture revision checks passed. Knife:
10 direct and 18 inherited named action candidates; hook: zero direct and
18 inherited. Both preserve two unresolved `actionName` call occurrences.
The script edges follow the candidate inheritance hierarchy. The 64 and 14
recipe candidates (54 and one exact respectively) remain unchanged. This
validates two local examples, not the entire configuration projection.

Launch the first read-only browser interface from the wiki checkout:

```powershell
$db = "C:\workspace\terje-private\enforce-index.sqlite"
$configDb = "C:\workspace\terje-private\config-index.sqlite"
py -3.12 -X utf8 -m scripts.research_studio --db $db --config-db $configDb --port 8770
```

On the laptop, in a separate local terminal:

```powershell
ssh -N -o ExitOnForwardFailure=yes -L 8770:127.0.0.1:8770 gaming
```

Open `http://127.0.0.1:8770` on the laptop. Keep the server and tunnel
running. Stop the server with Ctrl+C; restart it after changing either
snapshot or the reviewed datasets. Default snapshots are `locked-v2`
and `local`; use `--snapshot` and `--config-snapshot` to select others.

The interface reuses the existing read-only database queries. It searches
configuration class identifiers, including base classes, shows resolved
properties and histories, separates config and script inheritance,
allows expandable script ancestry with class and method inspection,
separates exact and ancestor-only recipe references and direct/inherited
action registrations, displays candidate skill and setting evidence,
and exports the selected evidence packet locally. Names and catalogue
entries come from compatible existing datasets. No new gameplay facts
are inferred. The server binds only to IPv4 loopback, checks the exact
Host header, rejects cross-origin browser requests, restricts static files
and accepts no write API. Do not expose this private research service via
a public reverse proxy. Exported JSON may contain private configuration
records; keep it outside Git. No original private game assets are served.

This is the first functional UI, not the public wiki or a runtime resolver.
Asset thumbnails, eligibility evaluation, editable research annotations,
whole-database auditing and upstream impact reports remain follow-ups.
Automated fixture/HTTP tests are included; actual local browser interaction
and performance on the full private snapshots remain unverified.
