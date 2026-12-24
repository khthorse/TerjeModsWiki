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
