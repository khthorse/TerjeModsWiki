"""Conservative, local-only Enforce Script source index. No game code is executed."""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
import io
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
VERSION = 2
DAYZ_PIN = "806f1085c4f350b96ea2adfb314d16738f634659"
TOKEN = re.compile(
    r'(?P<space>\s+)|(?P<comment>//[^\n]*|/\*[\s\S]*?\*/)|'
    r'(?P<string>"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\')|'
    r'(?P<directive>\#[^\n]*(?:\n|$))|'
    r'(?P<word>[A-Za-z_][A-Za-z_0-9]*)|'
    r'(?P<number>0[xX][0-9a-fA-F]+|\d+(?:\.\d*)?(?:[eE][+-]?\d+)?)|'
    r'(?P<punct>==|!=|<=|>=|&&|\|\||::|\+\+|--|\+=|-=|\*=|/=|.)',
    re.S,
)
IDENT = re.compile(r"^[A-Za-z_][A-Za-z_0-9]*$")
CONTROL = {"if", "else", "while", "for", "foreach", "switch", "return", "case",
           "sizeof", "typeof", "new", "delete", "cast", "typename", "class", "enum"}
MODIFIERS = {"modded", "abstract", "sealed", "private", "protected", "public",
             "static", "override", "proto", "native", "ref", "autoptr", "owned"}


@dataclass(frozen=True)
class Token:
    value: str
    start: int
    end: int
    line: int
    kind: str


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def fingerprint(tokens):
    return hashlib.sha256(canonical([t.value for t in tokens]).encode()).hexdigest()


def parse(source):
    """Index lexical declarations and calls, not a compiler or dispatch resolver."""
    tokens, diagnostics, symbols, refs = [], [], [], []
    pos, line = 0, 1
    while pos < len(source):
        m = TOKEN.match(source, pos)
        if not m:
            diagnostics.append({"line": line, "reason": "unrecognized token"})
            break
        kind, value = m.lastgroup, m.group()
        if kind == "directive":
            diagnostics.append({"line": line, "reason": "preprocessor directive; branches not evaluated",
                                "directive": value.strip()[:160]})
        elif kind not in ("space", "comment"):
            if value in ('"', "'") or source.startswith("/*", pos):
                diagnostics.append({"line": line, "reason": "unterminated literal/comment"})
                return {"symbols": [], "refs": [], "diagnostics": diagnostics}
            tokens.append(Token(value, pos, m.end(), line, kind))
        line += value.count("\n")
        pos = m.end()
    pairs, stack = {}, []
    for i, t in enumerate(tokens):
        if t.kind != "punct":
            continue
        if t.value in ("(", "{", "["):
            stack.append(i)
        elif t.value in (")", "}", "]"):
            if not stack or tokens[stack[-1]].value != {")": "(", "}": "{", "]": "["}[t.value]:
                diagnostics.append({"line": t.line, "reason": "unbalanced delimiters; file not indexed"})
                return {"symbols": [], "refs": [], "diagnostics": diagnostics}
            pairs[stack.pop()] = i
    if stack:
        diagnostics.append({"line": tokens[stack[-1]].line, "reason": "unclosed delimiters; file not indexed"})
        return {"symbols": [], "refs": [], "diagnostics": diagnostics}

    def raw(a, b):
        return source[tokens[a].start:tokens[b-1].end] if a < b else ""

    def add(kind, name, owner, a, b, **extra):
        ordinal = len(symbols)
        symbols.append(dict(kind=kind, name=name, owner=owner, line=tokens[a].line,
                            end_line=tokens[b-1].line + tokens[b-1].value.count("\n"),
                            hash=fingerprint(tokens[a:b]), **extra))
        return ordinal

    def reference(ordinal, kind, target, i, **extra):
        refs.append(dict(symbol=ordinal, kind=kind, target=target, line=tokens[i].line, **extra))

    def body_refs(ordinal, start, stop):
        for i in range(start, stop):
            t = tokens[i]
            if t.kind != "word":
                continue
            name = t.value
            if name == "TerjeSettingsCollection" and i+2 < stop and tokens[i+1].value == ".":
                reference(ordinal, "setting", tokens[i+2].value, i)
            # Direct assignment candidates, including indexed recipe fields.
            # Receiver/type and execution conditions are deliberately unresolved.
            k = i+1
            if k < stop and tokens[k].value == "[":
                k = pairs[k]+1
            if k < stop and tokens[k].value in ("=", "+=", "-=", "*=", "/="):
                finish = k+1
                while finish < stop and tokens[finish].value not in (";", "}", "{", ")"):
                    finish = pairs[finish]+1 if finish in pairs else finish+1
                if finish < stop and tokens[finish].value == ";":
                    reference(ordinal, "assignment", name, i, lhs="".join(v.value for v in tokens[i:k]),
                              operator=tokens[k].value, rhs=raw(k+1,finish)[:1200],
                              rhs_key=canonical([v.value for v in tokens[k+1:finish]]))
            if name in CONTROL or i+1 >= stop or tokens[i+1].value != "(":
                continue
            end = pairs[i+1]
            if end >= stop:
                continue
            receiver = None
            if i >= start+2 and tokens[i-1].value in (".", "::"):
                receiver = tokens[i-2].value
                if not IDENT.fullmatch(receiver):
                    receiver = "<expression>"
            args = raw(i+2, end)
            # Literal arguments are evidence, not evaluated expressions.
            literals = [v.value[1:-1] for v in tokens[i+2:end] if v.kind == "string"]
            reference(ordinal, "call", name, i, receiver=receiver,
                      dispatch="super_candidate" if receiver == "super" else "unresolved",
                      args=args[:1200], truncated=len(args)>1200)
            if name.startswith(("Register", "Unregister")) or name == "AddAction":
                reference(ordinal, "registration", name, i, args=args[:1200])
            if name in ("GetPerkValue", "IsPerkRegistered", "CanDoCraftPerkRequired",
                        "DoCraftPerkRequired", "GetSkillModifierValue") and len(literals) >= 2:
                reference(ordinal, "perk_or_modifier", ":".join(literals[:2]), i, call=name)
            if name == "AddSkillExperience" and literals:
                reference(ordinal, "xp", literals[0], i, args=args[:1200])
            if name.startswith(("ConfigGet", "ConfigIsExisting")):
                reference(ordinal, "config", name, i, args=args[:1200])

    def walk(start, stop, owner=""):
        i = start
        while i < stop:
            if tokens[i].value in (";", "}"):
                i += 1
                continue
            # Leading Enforce attributes belong to the declaration, not its
            # parameter list. Keep their source spans and fingerprint tokens.
            decl = i
            attributes = []
            while decl < stop and tokens[decl].value == "[":
                after = pairs[decl] + 1
                attributes.append(raw(decl,after))
                decl = after
            # Scan only the declaration header at this lexical depth.
            j = decl
            groups = []
            while j < stop and tokens[j].value not in (";", "{", "}"):
                if j in pairs and tokens[j].value in ("(", "["):
                    groups.append(j)
                    j = pairs[j] + 1
                else:
                    j += 1
            if j == stop or tokens[j].value == "}":
                if j > i:
                    diagnostics.append({"line": tokens[i].line, "reason": "unrecognized trailing declaration"})
                return
            header = [t.value for t in tokens[decl:j]]
            block = tokens[j].value == "{"
            end = pairs[j] + 1 if block else j+1
            first = next((k for k, v in enumerate(header) if v not in MODIFIERS), len(header))
            lead = header[first] if first < len(header) else ""
            if lead in ("class", "enum") and first+1 < len(header) and IDENT.fullmatch(header[first+1]):
                name = header[first+1]
                parent = None
                if lead == "class":
                    for sep in ("extends", ":"):
                        if sep in header[first+2:]:
                            p = header.index(sep, first+2)+1
                            if p < len(header) and IDENT.fullmatch(header[p]):
                                parent = header[p]
                            break
                qualified = owner+"."+name if owner else name
                ordinal = add(lead, name, owner, i, j+1 if lead == "class" else end,
                    qualified=qualified, parent=parent, modded="modded" in header[:first],
                    forward=not block, header=raw(i,end) if lead=="enum" else raw(i,j),
                    attributes=attributes)
                symbols[ordinal]["end_line"] = tokens[end-1].line
                if block and lead == "class":
                    walk(j+1, end-1, qualified)
            elif groups and tokens[groups[0]].value == "(":
                p = groups[0]
                name = tokens[p-1].value if p > i else ""
                prefix = [t.value for t in tokens[decl:p-1]]
                # Reject field initializer calls and control statements. Constructors
                # and proto/native declarations have no required return type.
                if (IDENT.fullmatch(name) and name not in CONTROL and (lead not in CONTROL or lead == "typename")
                        and not set(prefix).intersection({"=", ".", "::", "new"})):
                    params = raw(p+1, pairs[p])
                    ordinal = add("method" if owner else "function", name, owner, i, end,
                                  header=raw(i,j), parameters=params, attributes=attributes,
                                  parameter_key=canonical([t.value for t in tokens[p+1:pairs[p]]]),
                                  override="override" in prefix, static="static" in prefix,
                                  declaration_only=not block,
                                  body=raw(j+1,end-1) if block else "")
                    if block:
                        body_refs(ordinal,j+1,end-1)
                elif block:
                    diagnostics.append({"line": tokens[i].line, "reason": "unrecognized block header",
                                        "header": raw(i,j)[:160]})
            elif "const" in header:
                limit = header.index("=") if "=" in header else len(header)
                names = [v for v in header[:limit] if IDENT.fullmatch(v) and v not in MODIFIERS | {"const"}]
                if names:
                    add("constant", names[-1], owner, i, end, header=raw(i,end), attributes=attributes)
            elif block and "=" not in header:
                diagnostics.append({"line": tokens[i].line, "reason": "unrecognized block header",
                                    "header": raw(i,j)[:160]})
            elif owner and header and not groups:
                # Simple fields only. Multiple declarations in one statement
                # retain their original text; do not infer effective values.
                limit = header.index("=") if "=" in header else len(header)
                names = [v for v in header[:limit] if IDENT.fullmatch(v) and v not in MODIFIERS]
                if len(names)>=2:
                    add("field",names[-1],owner,i,end,header=raw(i,end),attributes=attributes)
            i = end

    walk(0,len(tokens))
    if any("preprocessor" in d["reason"] for d in diagnostics):
        for row in symbols:
            row["preprocessor_unresolved"] = True
    return {"symbols": symbols, "refs": refs, "diagnostics": diagnostics}


SCHEMA = """
CREATE TABLE IF NOT EXISTS blobs(version INTEGER, oid TEXT, sha256 TEXT, diagnostics TEXT,
 PRIMARY KEY(version,oid));
CREATE TABLE IF NOT EXISTS symbols(version INTEGER, oid TEXT, ordinal INTEGER,
 kind TEXT, name TEXT, owner TEXT, payload TEXT, PRIMARY KEY(version,oid,ordinal));
CREATE INDEX IF NOT EXISTS symbol_name ON symbols(version,kind,name);
CREATE INDEX IF NOT EXISTS symbol_owner ON symbols(version,owner);
CREATE TABLE IF NOT EXISTS refs(version INTEGER, oid TEXT, ordinal INTEGER,
 kind TEXT, target TEXT, payload TEXT);
CREATE INDEX IF NOT EXISTS reference_target ON refs(version,kind,target);
CREATE TABLE IF NOT EXISTS sources(snapshot TEXT, source TEXT, revision TEXT, version INTEGER,
 PRIMARY KEY(snapshot,source));
CREATE TABLE IF NOT EXISTS files(snapshot TEXT, source TEXT, path TEXT, oid TEXT,
 PRIMARY KEY(snapshot,source,path));
CREATE INDEX IF NOT EXISTS file_blob ON files(oid);
"""


def open_db(path):
    path = Path(path).resolve()
    if path.is_relative_to(ROOT) or path.suffix.lower() not in (".sqlite", ".sqlite3", ".db"):
        raise ValueError("Use a SQLite database outside the wiki checkout")
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    return db


def git(root, *args, input=None):
    return subprocess.check_output(["git","-C",str(root),*args],input=input)


def source_tree(root, revision):
    if git(root,"rev-parse","HEAD").decode().strip() != revision:
        raise ValueError("Source checkout is not at requested exact revision")
    if git(root,"status","--porcelain"):
        raise ValueError("Source checkout is dirty")
    out = {}
    for row in git(root,"ls-tree","-rz",revision).split(b"\0"):
        if not row:
            continue
        meta,path = row.split(b"\t",1)
        mode,kind,oid = meta.decode().split()
        if kind == "blob" and path.lower().endswith(b".c") and mode != "120000":
            out[path.decode()] = oid
    return out


def fetch_blobs(root, oids):
    if not oids:
        return
    stream = io.BytesIO(git(root,"cat-file","--batch",input=("\n".join(oids)+"\n").encode()))
    for oid in oids:
        actual,kind,size = stream.readline().decode().split()
        if actual != oid or kind != "blob":
            raise ValueError("Unexpected Git blob")
        data = stream.read(int(size))
        if len(data) != int(size) or stream.read(1) != b"\n":
            raise ValueError("Incomplete Git blob")
        yield oid,data


def parse_bytes(data):
    """Recover legacy Windows-1252 bytes only inside lexically identified comments.

    Invalid bytes in code, literals or directives remain a file-level failure.
    Preserve valid UTF-8 and original line boundaries; never decode the whole
    file with a permissive fallback or alter the raw content fingerprint.
    """
    try:
        return parse(data.decode("utf-8-sig"))
    except UnicodeDecodeError as exc:
        failure = {"line":data[:exc.start].count(b"\n")+1,
                   "reason":"unsupported source encoding",
                   "byte_offset":exc.start,"invalid_bytes":data[exc.start:exc.end].hex()}
    source = data.decode("utf-8-sig", errors="surrogateescape")
    bad = re.compile(r"[\udc80-\udcff]")
    pieces, notices = [], []
    pos = 0
    line = 1
    for match in TOKEN.finditer(source):
        value = match.group()
        if bad.search(value):
            if match.lastgroup != "comment":
                return dict(symbols=[],refs=[],diagnostics=[failure])
            try:
                repaired = bad.sub(lambda c: bytes([ord(c.group())-0xdc00]).decode("cp1252"),value)
            except UnicodeDecodeError:
                return dict(symbols=[],refs=[],diagnostics=[failure])
            notices.append({"line":line,"reason":"legacy comment encoding recovered",
                            "encoding":"cp1252","bytes_recovered":len(bad.findall(value))})
            pieces.append(source[pos:match.start()])
            pieces.append(repaired)
            pos = match.end()
        line += value.count("\n")
    pieces.append(source[pos:])
    repaired = "".join(pieces)
    if bad.search(repaired) or not notices:
        return dict(symbols=[],refs=[],diagnostics=[failure])
    result = parse(repaired)
    result["diagnostics"] = notices + result["diagnostics"]
    return result


def cache_blob(db, oid, data):
    result = parse_bytes(data)
    db.execute("INSERT INTO blobs VALUES(?,?,?,?)",
               (VERSION,oid,hashlib.sha256(data).hexdigest(),canonical(result["diagnostics"])))
    for n,s in enumerate(result["symbols"]):
        db.execute("INSERT INTO symbols VALUES(?,?,?,?,?,?,?)",
                   (VERSION,oid,n,s["kind"],s["name"],s["owner"],canonical(s)))
    db.executemany("INSERT INTO refs VALUES(?,?,?,?,?,?)",
                   [(VERSION,oid,r["symbol"],r["kind"],r["target"],canonical(r)) for r in result["refs"]])


def build(db, snapshot, inputs, check=False):
    trees = [(label,root,rev,source_tree(root,rev)) for label,root,rev in inputs]
    if check:
        expected = {(label,rev,VERSION) for label,_,rev,_ in trees}
        actual = {tuple(row) for row in db.execute(
            "SELECT source,revision,version FROM sources WHERE snapshot=?", (snapshot,))}
        if actual != expected:
            raise ValueError("Snapshot source revisions or parser version differ")
        for label,_,_,tree in trees:
            actual_tree = dict(db.execute("SELECT path,oid FROM files WHERE snapshot=? AND source=?",(snapshot,label)))
            if actual_tree != tree:
                raise ValueError("Snapshot file inventory differs: "+label)
        return {"snapshot":snapshot,"check":"matched"}
    cached = {r[0] for r in db.execute("SELECT oid FROM blobs WHERE version=?",(VERSION,))}
    parsed = reused = 0
    with db:
        for label,root,rev,tree in trees:
            missing = sorted(set(tree.values())-cached)
            for oid,data in fetch_blobs(root,missing):
                cache_blob(db,oid,data)
                cached.add(oid)
                parsed += 1
            reused += len(tree)-len(missing)
        db.execute("DELETE FROM files WHERE snapshot=?", (snapshot,))
        db.execute("DELETE FROM sources WHERE snapshot=?", (snapshot,))
        for label,_,rev,tree in trees:
            db.execute("INSERT INTO sources VALUES(?,?,?,?)",(snapshot,label,rev,VERSION))
            db.executemany("INSERT INTO files VALUES(?,?,?,?)",
                           [(snapshot,label,path,oid) for path,oid in sorted(tree.items())])
    return {"snapshot":snapshot,"parsed_unique_blobs":parsed,"reused_file_entries":reused,
            "files":sum(len(tree) for _,_,_,tree in trees)}


JOIN = """ FROM files f JOIN sources s ON s.snapshot=f.snapshot AND s.source=f.source
 JOIN symbols y ON y.oid=f.oid AND y.version=s.version """


def provenance(row):
    payload = json.loads(row["payload"])
    path = row["path"]
    layer = next((p for p in path.split("/") if re.fullmatch(r"[1-5]_\w+",p)),None)
    return dict(payload,source=row["source"],revision=row["revision"],path=path,
                module=path.split("/")[0],layer=layer,ordinal=row["ordinal"])


def records(db,snapshot,kind=None,name=None,owner=None,body=False):
    sql = "SELECT f.source,f.path,s.revision,y.ordinal,y.payload"+JOIN+" WHERE f.snapshot=?"
    args = [snapshot]
    for column,value in (("kind",kind),("name",name),("owner",owner)):
        if value is not None:
            sql += " AND y."+column+"=?"
            args.append(value)
    rows = [provenance(r) for r in db.execute(sql+" ORDER BY f.source,f.path,y.ordinal",args)]
    if not body:
        for row in rows:
            row.pop("body",None)
    return rows


def references(db,snapshot,kind,target):
    sql = """SELECT f.source,f.path,s.revision,y.ordinal,y.payload,r.payload AS ref"""+JOIN+"""
     JOIN refs r ON r.oid=y.oid AND r.version=y.version AND r.ordinal=y.ordinal
     WHERE f.snapshot=? AND r.kind=? AND r.target=?
     ORDER BY f.source,f.path,y.ordinal,r.rowid"""
    result = []
    for row in db.execute(sql,(snapshot,kind,target)):
        item = provenance(row)
        ref = json.loads(row["ref"])
        ref.pop("symbol",None)
        result.append(dict(ref, source=item["source"], revision=item["revision"],path=item["path"],
                           owner=item["owner"],method=item["name"]))
    return result


def ancestry(db,snapshot,name):
    pending,seen,rows,gaps = [name],set(),[],[]
    while pending:
        current = pending.pop(0)
        if current in seen:
            continue
        seen.add(current)
        declarations = records(db,snapshot,"class",name=current)
        if not declarations:
            gaps.append({"class":current,"reason":"no declaration indexed"})
            continue
        rows.extend(declarations)
        parents = sorted({r["parent"] for r in declarations if r["parent"]})
        if len(parents)>1:
            gaps.append({"class":current,"reason":"multiple parent candidates","parents":parents})
        if sum(not r["forward"] and not r["modded"] for r in declarations)>1 or sum(r["modded"] for r in declarations)>1:
            gaps.append({"class":current,"reason":"multiple declarations; effective load order unresolved"})
        pending.extend(p for p in parents if p not in seen)
    edges = defaultdict(set)
    for row in rows:
        if row["parent"]:
            edges[row["name"]].add(row["parent"])
    def cycle(node,path):
        if node in path:
            return path[path.index(node):]+[node]
        for parent in sorted(edges[node]):
            found=cycle(parent,path+[node])
            if found:
                return found
        return None
    found=cycle(name,[])
    if found:
        gaps.append({"class":name,"reason":"inheritance cycle candidate","chain":found})
    return {"declarations":rows,"gaps":gaps,"scope":"lexical candidates, not runtime load order"}


def diagnostic_kind(reason):
    if reason.startswith("preprocessor directive"):
        return "preprocessor"
    if reason == "legacy comment encoding recovered":
        return "encoding_recovery"
    if reason in ("unrecognized token", "unterminated literal/comment",
                  "unbalanced delimiters; file not indexed",
                  "unclosed delimiters; file not indexed",
                  "unsupported source encoding"):
        return "file_parse_failure"
    return "other_parser_diagnostic"


def snapshot_info(db,snapshot):
    sources = [dict(r) for r in db.execute(
        "SELECT source,revision,version FROM sources WHERE snapshot=? ORDER BY source",(snapshot,))]
    if not sources:
        raise ValueError("Unknown snapshot: "+snapshot)
    diagnostics = []
    coverage = {}
    kinds, reasons = Counter(), Counter()
    for source in sources:
        coverage[source["source"]] = dict(files=0, files_with_symbols=0,
            files_without_symbols=0, files_with_diagnostics=0,
            files_with_preprocessor_directives=0, files_with_parse_failure=0,
            files_with_other_parser_diagnostics=0, files_with_encoding_recovery=0, diagnostic_counts=Counter(),
            symbol_counts={})
    for r in db.execute("""SELECT f.source,f.path,b.diagnostics,
       EXISTS(SELECT 1 FROM symbols y WHERE y.oid=f.oid AND y.version=s.version) AS has_symbols
       FROM files f
       JOIN sources s ON s.snapshot=f.snapshot AND s.source=f.source
       JOIN blobs b ON b.oid=f.oid AND b.version=s.version
       WHERE f.snapshot=? ORDER BY f.source,f.path""",(snapshot,)):
        row = coverage[r["source"]]
        row["files"] += 1
        row["files_with_symbols" if r["has_symbols"] else "files_without_symbols"] += 1
        entries = json.loads(r["diagnostics"])
        if entries:
            row["files_with_diagnostics"] += 1
        file_kinds = set()
        for entry in entries:
            reason = entry["reason"]
            kind = diagnostic_kind(reason)
            reasons[reason] += 1
            kinds[kind] += 1
            row["diagnostic_counts"][kind] += 1
            file_kinds.add(kind)
            diagnostics.append(dict(entry,source=r["source"],path=r["path"],kind=kind))
        for kind,key in (("preprocessor","files_with_preprocessor_directives"),
                         ("file_parse_failure","files_with_parse_failure"),
                         ("other_parser_diagnostic","files_with_other_parser_diagnostics"),
                         ("encoding_recovery","files_with_encoding_recovery")):
            row[key] += int(kind in file_kinds)
    counts = Counter()
    for r in db.execute("SELECT f.source,y.kind,COUNT(*) AS n"+JOIN+
                        " WHERE f.snapshot=? GROUP BY f.source,y.kind",(snapshot,)):
        counts[r["kind"]] += r["n"]
        coverage[r["source"]]["symbol_counts"][r["kind"]] = r["n"]
    return {"sources":sources,"files":sum(r["files"] for r in coverage.values()),
            "symbol_counts":dict(sorted(counts.items())),
            "coverage_by_source":coverage,
            "diagnostics_count":len(diagnostics),
            "diagnostics_by_kind":dict(sorted(kinds.items())),
            "diagnostics_by_reason":dict(sorted(reasons.items())),
            "diagnostics":diagnostics,
            "coverage_scope":"lexical inventory; files without symbols are not necessarily failures; "
                             "conditional branches and silent omissions remain possible"}



def compare(db,old,new):
    def grouped(snap):
        groups = defaultdict(list)
        for row in records(db,snap):
            key = (row["source"],row["path"],row["kind"],row["owner"],row["name"],row.get("parameter_key",""))
            groups[key].append(row)
        return groups
    a,b = grouped(old),grouped(new)
    changed,classes,methods = [],set(),set()
    for key in sorted(a.keys()|b.keys()):
        if sorted(r["hash"] for r in a.get(key,[])) == sorted(r["hash"] for r in b.get(key,[])):
            continue
        changed.append(dict(source=key[0],path=key[1],kind=key[2],owner=key[3],name=key[4],
                            change="added" if key not in a else "removed" if key not in b else "changed",
                            before=a.get(key,[]),after=b.get(key,[])))
        if key[2]=="class":
            classes.add(key[4])
        elif key[3]:
            classes.add(key[3].split(".")[-1])
        if key[2] in ("method","function"):
            methods.add(key[4])
    descendants = set(classes)
    all_classes = records(db,new,"class")
    while True:
        more = {r["name"] for r in all_classes if r["parent"] in descendants} - descendants
        if not more:
            break
        descendants.update(more)
    callers = []
    for name in sorted(methods):
        callers.extend(references(db,new,"call",name))
    def file_map(snap):
        return {(r["source"],r["path"]):(r["oid"],r["version"]) for r in db.execute(
            "SELECT f.source,f.path,f.oid,s.version FROM files f JOIN sources s "
            "ON s.snapshot=f.snapshot AND s.source=f.source WHERE f.snapshot=?",(snap,))}
    fa,fb=file_map(old),file_map(new)
    file_changes=[dict(source=k[0],path=k[1],change="added" if k not in fa else "removed" if k not in fb else "changed")
                  for k in sorted(fa.keys()|fb.keys()) if fa.get(k)!=fb.get(k)]
    return {"changes":changed,"file_changes":file_changes,"affected_class_candidates":sorted(descendants),
            "possible_callers":callers,"scope":"lexical changes; review required; no dynamic dispatch or config diff",
            "fishing_review_candidate":bool(set(PILOT_CLASSES)&descendants)}


PILOT_CLASSES = ("PrepareFish","PrepareAnimal","ActionFishingNew","CatchingContextFishingRodAction",
                 "ActionDigWorms","CraftWoodenHook","CraftBoneHook","CraftFishingRod","TerjeSkillsCraftingHelper")
PILOT_METHODS = {"PrepareFish":{"Init","Do","GetLengthInSecs","GetTerjeCraftingTimeModifier"},
                 "PrepareAnimal":{"Init","Do","CanDo"},
                 "ActionFishingNew":{"TrySpawnCatch","TerjeProcessingSpawnCatch"},
                 "CatchingContextFishingRodAction":{"TryDamageItems"},
                 "ActionDigWorms":{"OnFinishProgressServer","ActionCondition"},
                 "CraftWoodenHook":{"Init","CanDo","Do","TerjeCanDo","TerjeDo"},
                 "CraftBoneHook":{"Init","CanDo","Do","TerjeCanDo","TerjeDo"},
                 "CraftFishingRod":{"Init","CanDo","Do","TerjeCanDo","TerjeDo"},
                 "TerjeSkillsCraftingHelper":{"CanDoCraftPerkRequired","DoCraftPerkRequired"}}


def method_refs(db,snapshot,method):
    rows = db.execute("""SELECT r.payload FROM files f
      JOIN sources s ON s.snapshot=f.snapshot AND s.source=f.source
      JOIN refs r ON r.oid=f.oid AND r.version=s.version
      WHERE f.snapshot=? AND f.source=? AND f.path=? AND r.ordinal=?
      ORDER BY r.rowid""",
      (snapshot,method["source"],method["path"],method["ordinal"]))
    return [json.loads(r[0]) for r in rows]


def trace(db,snapshot,owner,name,body=False):
    chain=ancestry(db,snapshot,owner)
    owners=sorted({r["qualified"] for r in chain["declarations"]}|{owner})
    rows=[]
    for declaring_owner in owners:
        for m in records(db,snapshot,"method",name,declaring_owner,body):
            m["references"]=method_refs(db,snapshot,m)
            for ref in m["references"]:
                if ref["kind"]!="call":
                    continue
                receiver=ref.get("receiver")
                if receiver=="super" or receiver in ("this",None):
                    candidates=[r for o in owners for r in records(db,snapshot,"method",ref["target"],o)]
                elif receiver and receiver!="<expression>":
                    candidates=[r for r in records(db,snapshot,"method",ref["target"],receiver)
                                if r.get("static")]
                else:
                    candidates=[]
                if candidates:
                    ref["candidate_declarations"]=[{k:r[k] for k in ("owner","name","source","path","line","revision")}
                                                   for r in candidates]
            rows.append(m)
    return {"ancestry":chain,"methods":rows,
            "scope":"candidate method chain and outgoing references; no proven dispatch or load order"}


def fishing_packet(db,snapshot):
    declarations = {name:ancestry(db,snapshot,name) for name in PILOT_CLASSES}
    methods = []
    for name in PILOT_CLASSES:
        methods.extend(r for r in records(db,snapshot,"method",owner=name,body=True)
                       if r["name"] in PILOT_METHODS[name])
    settings = set()
    for m in methods:
        m["references"] = method_refs(db,snapshot,m)
        settings.update(r["target"] for r in m["references"] if r["kind"]=="setting")
    # These are the existing reviewed comparison inputs, not new verified facts.
    def read(name):
        return json.loads((ROOT/"data"/name).read_text(encoding="utf-8"))
    raw_settings = read("server-settings.raw.json")
    skill_data = read("skills.raw.json")
    skill = next(s for s in skill_data["skills"] if s["id"]=="fish")
    crafting = read("crafting.json")
    tools = read("survival-tools.json")
    info = snapshot_info(db,snapshot)
    pins = {r["source"]:r["revision"] for r in info["sources"]}
    expected = {"mod":skill_data["commit"],"dayz":DAYZ_PIN}
    fixture_pins_match = (pins==expected and raw_settings["source"]["commit"]==pins.get("mod")
                         and all(d["revisions"]=={"terje":pins.get("mod"),"dayz":pins.get("dayz")}
                                 for d in (crafting,tools)))
    def has_ref(owner, method, kind, target, source=None, **fields):
        return any(m["owner"]==owner and m["name"]==method
                   and (source is None or m["source"]==source)
                   and any(r["kind"]==kind and r["target"]==target
                           and all(r.get(k)==v for k,v in fields.items()) for r in m["references"])
                   for m in methods)
    checks = {
        "vanilla_preparefish_minus_four_declaration":has_ref("PrepareFish","Init","assignment",
            "m_IngredientAddHealth","dayz",lhs="m_IngredientAddHealth[1]",rhs_key=canonical(["-","4"])),
        "mod_preparefish_wear_call":has_ref("PrepareFish","Do","call","DecreaseHealth","mod"),
        "mod_preparefish_super_call":has_ref("PrepareFish","Do","call","Do","mod",receiver="super"),
        "mod_preparefish_sushi_perk":has_ref("PrepareFish","Do","perk_or_modifier","fish:masterf","mod"),
        "mod_preparefish_quantity_call":has_ref("PrepareFish","Do","call","SetQuantityNormalized","mod"),
        "mod_preparefish_xp_call":has_ref("PrepareFish","Do","xp","fish","mod"),
        "mod_fishing_spawn_super":has_ref("ActionFishingNew","TrySpawnCatch","call","TrySpawnCatch","mod",receiver="super"),
        "mod_fishing_wear_call":has_ref("CatchingContextFishingRodAction","TryDamageItems","call","AddHealth","mod"),
        "mod_wooden_hook_craftsman":has_ref("CraftWoodenHook","TerjeCanDo","perk_or_modifier","fish:craftsman","mod"),
    }
    # These are anchor-presence checks, not automated verification of formulas.
    return {"scope":"candidate implementation evidence with existing comparison fixtures; no runtime claim",
            "anchor_checks":checks,"missing_anchors":[k for k,v in checks.items() if not v],
            "fixture_pin_match":fixture_pins_match,"source_revisions":pins,
            "fixture_revisions":{"skills":skill_data["commit"],"crafting":crafting["revisions"],
                                 "tools":tools["revisions"],"settings":raw_settings["source"]},
            "classes":declarations,"methods":methods,
            "settings_references":{s:references(db,snapshot,"setting",s) for s in sorted(settings)},
            "existing_settings":[r for r in raw_settings["entries"] if r["symbol"] in settings],
            "existing_perks":[p for p in skill["perks"] if p["id"] in ("masterf","strgarms","craftsman","quickclean")],
            "existing_recipes":{n:crafting["recipes"].get(n) for n in ("CraftWoodenHook","CraftBoneHook","CraftFishingRod")},
            "existing_tools":{n:tools["items"].get(n) for n in ("HuntingKnife","StoneKnife","BoneKnife")},
            "review_references":["research/spawn-food.md","research/survival-resources.md"],
            "diagnostics_count":info["diagnostics_count"]}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--db",required=True,type=Path)
    commands = cli.add_subparsers(dest="command",required=True)
    for cmd in ("build","check"):
        p=commands.add_parser(cmd)
        p.add_argument("--snapshot",default="locked")
        p.add_argument("--mod",required=True,type=Path)
        p.add_argument("--dayz",required=True,type=Path)
        p.add_argument("--mod-rev")
        p.add_argument("--dayz-rev")
    for cmd in ("summary","class","method","reference","trace","fishing"):
        p=commands.add_parser(cmd)
        p.add_argument("--snapshot",default="locked")
        if cmd in ("class","method"):
            p.add_argument("name")
        if cmd=="method":
            p.add_argument("--owner")
            p.add_argument("--body",action="store_true")
        if cmd=="trace":
            p.add_argument("owner")
            p.add_argument("method")
            p.add_argument("--body",action="store_true")
        if cmd=="reference":
            p.add_argument("kind",choices=("call","setting","registration","perk_or_modifier","xp","config","assignment"))
            p.add_argument("target")
        if cmd=="summary":
            p.add_argument("--limit",type=int,default=30)
            p.add_argument("--diagnostic-kind",choices=("all","preprocessor","file_parse_failure","other_parser_diagnostic","encoding_recovery"),default="all")
        if cmd=="fishing":
            p.add_argument("--summary-only",action="store_true")
    p=commands.add_parser("diff")
    p.add_argument("old")
    p.add_argument("new")
    p.add_argument("--limit",type=int,default=100)
    args=cli.parse_args()
    db=open_db(args.db)
    try:
        if args.command in ("build","check"):
            pin=json.loads((ROOT/"research/source-lock.json").read_text())["commit"]
            out=build(db,args.snapshot,[("mod",args.mod,args.mod_rev or pin),
                ("dayz",args.dayz,args.dayz_rev or DAYZ_PIN)],check=args.command=="check")
        elif args.command=="diff":
            snapshot_info(db,args.old);snapshot_info(db,args.new)
            out=compare(db,args.old,args.new)
            out["counts"]={k:len(v) for k,v in out.items() if isinstance(v,list)}
            for k in ("changes","file_changes","possible_callers"):
                out[k]=out[k][:max(0,args.limit)]
        else:
            snapshot_info(db,args.snapshot)
            if args.command=="summary":
                out=snapshot_info(db,args.snapshot)
                entries=out["diagnostics"]
                if args.diagnostic_kind!="all":
                    entries=[d for d in entries if d["kind"]==args.diagnostic_kind]
                out["diagnostic_filter"]=args.diagnostic_kind
                out["diagnostics_matching_filter"]=len(entries)
                out["diagnostics"]=entries[:max(0,args.limit)]
            elif args.command=="class":
                out=ancestry(db,args.snapshot,args.name)
            elif args.command=="method":
                out=records(db,args.snapshot,"method",args.name,args.owner,args.body)
                if not args.owner:
                    out+=records(db,args.snapshot,"function",args.name,body=args.body)
            elif args.command=="reference":
                out=references(db,args.snapshot,args.kind,args.target)
            elif args.command=="trace":
                out=trace(db,args.snapshot,args.owner,args.method,args.body)
            else:
                out=fishing_packet(db,args.snapshot)
                if args.summary_only:
                    keys=("scope","fixture_pin_match","source_revisions","anchor_checks","missing_anchors","diagnostics_count")
                    out={**{k:out[k] for k in keys},
                         "methods":len(out["methods"]),"settings":len(out["existing_settings"]),
                         "class_gaps":{k:v["gaps"] for k,v in out["classes"].items() if v["gaps"]}}
        print(json.dumps(out,ensure_ascii=False,indent=2))
    finally:
        db.close()


if __name__=="__main__":
    main()
