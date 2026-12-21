"""Build private configuration snapshots from an ordered JSON source manifest."""
import argparse
import hashlib
import json
from collections import defaultdict
from graphlib import TopologicalSorter, CycleError
from pathlib import Path

from dayz_config import inside, parse


def discover(source, issues):
    root = Path(source["root"])
    if "index" in source:
        index = json.loads(Path(source["index"]).read_text(encoding="utf-8-sig"))
        if index["schema"] != 2:
            raise ValueError("expected Asset Studio schema 2")
        for name in index["binary_configs"]:
            issues.add(f"{source['id']}: binary unsupported {name}")
        return sorted(index["text_configs"])
    if "files" in source:
        return sorted(source["files"])
    if not root.is_dir():
        raise ValueError(f"missing source {source['id']}")
    files = []
    for path in sorted(root.rglob("*")):
        if path.name.lower() == "config.bin":
            issues.add(f"{source['id']}: binary unsupported {path.relative_to(root)}")
        elif path.name.lower() == "config.cpp":
            files.append(path.relative_to(root).as_posix())
    return files


def load(sources, issues):
    units, providers, levels = {}, defaultdict(list), {}
    for source in sources:
        root = Path(source["root"]).resolve()
        for name, expected in source.get("sha256", {}).items():
            data = inside(root, name).read_bytes().replace(b"\r\n", b"\n")
            if hashlib.sha256(data).hexdigest() != expected:
                raise ValueError(f"{source['id']}/{name}: revision fingerprint mismatch")
        for name in discover(source, issues):
            uid = source["id"] + "/" + name
            if uid in levels:
                raise ValueError(f"duplicate unit {uid}")
            levels[uid] = source.get("priority", 0)
            try:
                rows = parse(source["root"], name)
            except (ValueError, OSError, OverflowError, RecursionError) as error:
                issues.add(f"{uid}: excluded: {error}")
                continue
            provides, needs = set(), set()
            for path, key, op, value, where in rows:
                if len(path) == 2 and path[0] == "CfgPatches":
                    if op == "class":
                        provides.add(path[1])
                        if value:
                            issues.add(f"{uid}: inherited patch requirements unsupported")
                    if key and key.lower() == "requiredaddons":
                        if op != "=" or not isinstance(value, list) or not all(
                                isinstance(v, str) for v in value):
                            issues.add(f"{uid}: unsupported requiredAddons at {where}")
                        else:
                            needs.update(value)
            for addon in provides:
                providers[addon].append(uid)
            units[uid] = dict(rows=rows, provides=sorted(provides), requires=sorted(needs))
    edges = {u: set() for u in units}
    for addon, owners in providers.items():
        if len(owners) > 1:
            issues.add(f"ambiguous provider {addon}: {sorted(owners)}")
    for u, unit in units.items():
        for addon in unit["requires"]:
            if not providers[addon]:
                issues.add(f"{u}: missing addon {addon}")
            edges[u].update(v for v in providers[addon] if v != u)
        edges[u].update(v for v in units if levels[v] < levels[u])
    try:
        order = list(TopologicalSorter({u: sorted(edges[u]) for u in sorted(edges)}).static_order())
    except CycleError as error:
        issues.add(f"dependency/priority cycle: {error.args[1]}")
        return {}, {}
    for u in order:
        for v in list(edges[u]):
            edges[u].update(edges[v])
    return {u: units[u] for u in order}, edges


def node():
    return dict(parent=None, declarations=[], props=defaultdict(list),
                children=defaultdict(node), conflicts=set())


def check_case(mapping, name, issues, path):
    for existing in mapping:
        if existing != name and existing.casefold() == name.casefold():
            issues.add(f"{path}: case collision {existing} / {name}")


def assemble(units, edges, issues):
    root, forwards = node(), []
    for uid, unit in units.items():
        for path, key, op, value, where in unit.pop("rows"):
            origin = dict(unit=uid, at=where, owner=".".join(path), op=op, value=value)
            if op == "forward":
                forwards.append(origin)
                continue
            current = root
            for segment in path:
                if segment not in current["children"]:
                    check_case(current["children"], segment, issues, where)
                current = current["children"][segment]
            if op == "class":
                if value:
                    if current["parent"] and current["parent"] != value:
                        current["conflicts"].add("conflicting parents")
                    current["parent"] = value
                current["declarations"].append(origin)
            else:
                check_case(current["props"], key, issues, where)
                history = current["props"][key]
                for earlier in history:
                    if earlier["unit"] != uid and earlier["unit"] not in edges[uid]:
                        current["conflicts"].add(f"ambiguous order for {key}")
                history.append(origin)
    return root, forwards


def inherited(base):
    return {k: dict(v, status="inherited" if v["status"] != "unresolved" else "unresolved")
            for k, v in base.items()}


def resolve_group(children, inherited_nodes, prefix, issues):
    result = {k: inherit_tree(v) for k, v in inherited_nodes.items() if k not in children}
    active = set()

    def resolve(name):
        if name in result:
            return result[name]
        path = prefix + name
        if name in active or name not in children:
            message = ("cycle " if name in active else "missing class ") + path
            return dict(properties={}, children={}, unresolved=[message])
        active.add(name)
        current = children[name]
        parent = current["parent"]
        base = {}
        if parent:
            if parent == name and name in inherited_nodes:
                base = inherited_nodes[name]
            else:
                base = resolve(parent)
        problems = set(base.get("unresolved", []))
        problems.update(path + ": " + msg for msg in current["conflicts"])
        props = inherited(base.get("properties", {}))
        for key, ops in current["props"].items():
            check_case(props, key, issues, path)
            previous = props.get(key)
            value = previous["value"] if previous else None
            history = (previous["history"] if previous else []) + ops
            for entry in ops:
                operand = entry["value"]
                if entry["op"] == "=":
                    value = operand
                elif not isinstance(value, list):
                    problems.add(f"{path}.{key}: missing or non-array base")
                    value = None
                elif entry["op"] == "+=":
                    value = value + operand
                else:
                    value = [x for x in value if x not in operand]
            if f"ambiguous order for {key}" in current["conflicts"]:
                value = None
            status = "overridden" if len(history) > 1 else "declared"
            props[key] = dict(value=value, history=history,
                              status=status if value is not None else "unresolved")
        nested = resolve_group(current["children"], base.get("children", {}), path + ".", issues)
        issues.update(problems)
        active.remove(name)
        result[name] = dict(parent=parent, declarations=current["declarations"],
                            properties=props, children=nested, unresolved=sorted(problems))
        return result[name]

    for name in sorted(children):
        resolve(name)
    return result


def inherit_tree(tree):
    return dict(tree, properties=inherited(tree["properties"]),
                children={k: inherit_tree(v) for k, v in tree["children"].items()})


def snapshot(sources, runtime=None):
    issues = set()
    versions = {s["id"]: s["revision"] for s in sources}
    if len(versions) != len(sources):
        raise ValueError("duplicate source ID")
    units, edges = load(sources, issues)
    root, forwards = assemble(units, edges, issues)
    if "CfgVehicles" not in root["children"]:
        issues.add("no CfgVehicles definitions")
    vehicles = root["children"]["CfgVehicles"]["children"]
    classes = resolve_group(vehicles, {}, "", issues)
    for name, fields in (runtime or {}).items():
        if name not in classes:
            issues.add(f"runtime target missing: {name}")
            continue
        for key, evidence in fields.items():
            if not evidence:
                raise ValueError("runtime annotations need evidence")
            classes[name].setdefault("runtimeModified", {})[key] = evidence
    return dict(schema=1, revisions=versions, addons=units, order=list(units),
                forwards=forwards, classes=classes, issues=sorted(issues))


def flatten(tree, prefix=""):
    yield prefix + "@parent", tree["parent"]
    yield prefix + "@unresolved", tree["unresolved"]
    yield prefix + "@runtime", tree.get("runtimeModified", {})
    for k, field in tree["properties"].items():
        yield prefix + k, (field["status"], field["value"],
                           [(h["owner"], h["unit"], h["op"], h["value"])
                            for h in field["history"]])
    for k, child in tree["children"].items():
        yield from flatten(child, prefix + k + ".")


def compare(before, after):
    a, b = before["classes"], after["classes"]
    changes = {}
    for name in sorted(a.keys() & b.keys()):
        old, new = dict(flatten(a[name])), dict(flatten(b[name]))
        for key in sorted(old.keys() | new.keys()):
            if key in old and key in new and old[key] == new[key]:
                continue
            field = new.get(key, old.get(key))
            kind = "metadata" if "@" in key else field[0]
            if isinstance(field, tuple) and key in old:
                prior = old[key]
                if prior and isinstance(prior, tuple):
                    local = lambda f: [h for h in f[2] if h[0].split(".")[1] == name]
                    if local(prior) != local(field):
                        kind = "direct"
                    elif field[0] != "unresolved":
                        kind = "inherited"
            if kind in ("declared", "overridden"):
                kind = "direct"
            changes.setdefault(name, {})[key] = dict(
                kind=kind, before=old.get(key), after=new.get(key),
                effectiveChanged=(old.get(key) or [None, None])[1] != (new.get(key) or [None, None])[1]
                if isinstance(field, tuple) else True)
    return dict(revisionsBefore=before["revisions"], revisionsAfter=after["revisions"],
                addonsBefore=before["addons"], addonsAfter=after["addons"],
                added=sorted(b.keys()-a.keys()), removed=sorted(a.keys()-b.keys()),
                changed=changes, issuesBefore=before["issues"], issuesAfter=after["issues"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--compare", type=Path)
    args = parser.parse_args()
    read = lambda path: json.loads(path.read_text(encoding="utf-8-sig"))
    manifest = read(args.manifest)
    result = snapshot(manifest["sources"], manifest.get("runtime"))
    if args.compare:
        result = compare(read(args.compare), result)
    args.output.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    if result.get("issues") or result.get("issuesAfter") or result.get("issuesBefore"):
        raise SystemExit("Partial result. Review diagnostics in output.")


if __name__ == "__main__":
    main()
