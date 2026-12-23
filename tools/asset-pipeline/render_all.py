"""Batch-generate review candidates for custom TerjeMedicine item appearances.

Reads the pinned upstream revision and wiki catalog. It never stages, commits,
or publishes generated assets. Failed jobs are recorded and do not stop the batch.
"""
import html
import json
import os
import re
import shutil
import subprocess
from pathlib import Path


def tokens(source):
    source = re.sub(r"(?m)^\s*#.*$", "", source)
    result = []
    i = 0
    punctuation = set("{};:=[],")
    while i < len(source):
        if source[i].isspace():
            i += 1
            continue
        if source.startswith("//", i):
            end = source.find("\n", i)
            i = len(source) if end < 0 else end + 1
            continue
        if source.startswith("/*", i):
            end = source.find("*/", i + 2)
            if end < 0:
                raise ValueError("Unterminated config comment")
            i = end + 2
            continue
        if source[i] == '"':
            start = i
            i += 1
            escaped = False
            while i < len(source):
                ch = source[i]
                i += 1
                if escaped:
                    escaped = False
                elif ch == "\\":
                    escaped = True
                elif ch == '"':
                    break
            raw = source[start:i]
            try:
                value = json.loads(raw)
            except json.JSONDecodeError:
                value = raw[1:-1].replace(r'\"', '"').replace(r'\\', '\\')
            result.append(("STRING", value))
            continue
        if source[i] in punctuation:
            result.append(("PUNCT", source[i]))
            i += 1
            continue
        start = i
        while i < len(source) and not source[i].isspace() and source[i] not in punctuation and source[i] != '"':
            if source.startswith("//", i) or source.startswith("/*", i):
                break
            i += 1
        if i == start:
            i += 1
        else:
            result.append(("WORD", source[start:i]))
    return result


def parse_config(source):
    stream = tokens(source)
    roots = []

    def parse_block(index, name, parent):
        node = {"name": name, "parent": parent, "props": {}, "children": []}
        while index < len(stream):
            kind, value = stream[index]
            if value == "}":
                return node, index + 1
            if kind == "WORD" and value == "class":
                index += 1
                if index >= len(stream):
                    break
                child_name = stream[index][1]
                index += 1
                child_parent = None
                if index < len(stream) and stream[index][1] == ":":
                    index += 1
                    child_parent = stream[index][1]
                    index += 1
                if index < len(stream) and stream[index][1] == ";":
                    index += 1
                    continue
                if index < len(stream) and stream[index][1] == "{":
                    child, index = parse_block(index + 1, child_name, child_parent)
                    node["children"].append(child)
                    continue
                continue

            key_tokens = []
            while index < len(stream) and stream[index][1] not in ("=", ";", "}", "{"):
                key_tokens.append(stream[index])
                index += 1

            if index < len(stream) and stream[index][1] == "=":
                index += 1
                if index < len(stream) and stream[index][1] == "{":
                    depth = 1
                    index += 1
                    values = []
                    while index < len(stream) and depth:
                        token_kind, token_value = stream[index]
                        if token_value == "{":
                            depth += 1
                        elif token_value == "}":
                            depth -= 1
                        elif depth and token_kind == "STRING":
                            values.append(token_value)
                        index += 1
                    value = values
                elif index < len(stream):
                    value = stream[index][1]
                    index += 1
                else:
                    value = None

                while index < len(stream) and stream[index][1] not in (";", "}"):
                    index += 1
                if index < len(stream) and stream[index][1] == ";":
                    index += 1
                key = next((v for k, v in key_tokens if k == "WORD"), None)
                if key:
                    node["props"][key] = value
            else:
                if index < len(stream) and stream[index][1] == ";":
                    index += 1
                elif index < len(stream):
                    index += 1
        return node, index

    index = 0
    while index < len(stream):
        kind, value = stream[index]
        if kind == "WORD" and value == "class":
            index += 1
            if index >= len(stream):
                break
            name = stream[index][1]
            index += 1
            parent = None
            if index < len(stream) and stream[index][1] == ":":
                index += 1
                parent = stream[index][1]
                index += 1
            if index < len(stream) and stream[index][1] == ";":
                index += 1
                continue
            if index < len(stream) and stream[index][1] == "{":
                node, index = parse_block(index + 1, name, parent)
                roots.append(node)
        else:
            index += 1

    flattened = []

    def walk(node):
        flattened.append(node)
        for child in node["children"]:
            walk(child)

    for root in roots:
        walk(root)
    return flattened


def normalize_game_path(value):
    value = str(value or "").strip().replace("\\", "/")
    value = re.sub(r"^[A-Za-z]:/?", "", value).lstrip("/")
    lower = value.lower()
    marker = "terjemedicine/"
    if marker in lower:
        value = value[lower.index(marker):]
    return re.sub(r"^(?:\./)+", "", value)


def vanilla_dependency(raw, relative_to=None, directories=None):
    """Resolve explicit DZ paths only; never guess by basename across sources."""
    root = Path(os.environ.get("VANILLA_ROOT", "/work/vanilla")).resolve()
    candidate = normalize_game_path(raw)
    if not candidate.lower().startswith("dz/"):
        parent = normalize_game_path(relative_to or "")
        if not parent.lower().startswith("dz/"):
            return None
        candidate = (Path(parent).parent / candidate).as_posix()
    current = root
    for part in candidate.split("/"):
        if part in ("", ".", ".."):
            return None
        if not current.is_dir():
            return None
        if directories is None:
            directories = {}
        if current not in directories:
            names = {}
            for path in current.iterdir():
                names.setdefault(path.name.casefold(), []).append(path)
            directories[current] = names
        matches = directories[current].get(part.casefold(), [])
        if len(matches) != 1:
            return None
        current = matches[0]
    resolved = current.resolve()
    return resolved if resolved.is_relative_to(root) and resolved.is_file() else None


def missing_dependencies(jobs):
    """Preflight explicit DZ references. Embedded maps still require Blender."""
    directories = {}
    gaps = []
    for job in jobs:
        if not job.get("selectors"):
            continue
        for raw in dict.fromkeys([job["model_path"], *job["textures"], *job["materials"]]):
            path = normalize_game_path(raw)
            if path.casefold().startswith("dz/") and not vanilla_dependency(path, directories=directories):
                gaps.append({"id": job["id"], "parent": "missing dependency " + path})
    return gaps


def as_list(value):
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def safe_slug(value):
    slug = re.sub(r"[^A-Za-z0-9._-]+", "-", str(value)).strip("-").lower()
    return slug or "asset"


def git_output(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def crafting_classes(queue):
    """Keep recipe selectors searchable but resolve each runtime class separately."""
    classes = {}
    for batch in queue["batches"]:
        for group in batch:
            for selector in group:
                for ident in queue.get("variants", {}).get(selector) or [selector]:
                    classes.setdefault(ident, []).append(selector)
    return classes


def verified_pair(job, wiki):
    """Only a verified inventory pair or an explicitly named variant can match."""
    assets = (wiki / "assets").resolve()
    for alias in job.get("aliases", []):
        presentation = alias.get("presentation") or {}
        variants = presentation.get("appearances", [])
        for appearance in [*variants, presentation]:
            ident = appearance.get("id") or appearance.get("primary_appearance")
            if not ident and appearance is presentation and not variants:
                ident = alias["id"]
            if ident != job["id"]:
                continue
            records = [appearance.get(kind) or {} for kind in ("thumbnail", "model")]
            if not all(r.get("status") == "verified" and r.get("path") for r in records):
                continue
            paths = [(wiki / r["path"]).resolve() for r in records]
            if all(path.is_relative_to(assets) and path.is_file() for path in paths):
                return paths[0], paths[1], records[1].get("camera_orbit")


def discover_jobs(revision, upstream, wiki, include_vanilla=False):
    all_paths = git_output(upstream, "ls-tree", "-r", "--name-only", revision).decode().splitlines()
    path_by_lower = {p.lower(): p for p in all_paths}
    config_paths = [
        p for p in all_paths
        if p.lower().startswith("terjemedicine/") and p.lower().endswith("/config.cpp")
        or p.lower() in {"terjemedicine/config.cpp", "terjecore/config.cpp", "terjeskills/books/config.cpp"}
    ]
    definitions = []
    vanilla_definitions = {}
    if include_vanilla:
        root = Path(os.environ.get("VANILLA_ROOT", "/vanilla"))
        dz = next((p for p in root.iterdir() if p.is_dir() and p.name.casefold()=="dz"), None) if root.is_dir() else None
        if dz is None:
            raise ValueError("Vanilla source must contain DZ")
        cache = Path(os.environ.get("VANILLA_CONFIG_INDEX", "/work/vanilla-config-index.json"))
        if cache.is_file():
            index = json.loads(cache.read_text(encoding="utf-8"))
            if index.get("schema") not in (1, 2):
                raise ValueError("Unsupported vanilla config index; refresh it on the host")
            vanilla_definitions = index["classes"]
            configs = index["text_configs"]
            print("Using host vanilla configuration index:", len(configs), "files", flush=True)
        else:
            print("No host vanilla configuration index. Run vanilla_config_index.py on the host first.", flush=True)
            configs = []
        definitions.extend(vanilla_definitions.values())
        print("Vanilla text configs:", len(configs), "| CfgVehicles classes:", len(vanilla_definitions), flush=True)
        if not vanilla_definitions:
            print("WARNING: No readable vanilla config.cpp CfgVehicles definitions. Export/decompile configs to text before inherited model discovery.", flush=True)
    for path in config_paths:
        raw = git_output(upstream, "show", f"{revision}:{path}").decode("utf-8", errors="replace")
        for node in parse_config(raw):
            if node["name"] == "CfgVehicles":
                definitions.extend(node["children"])

    by_name = {}
    canonical = {k.casefold(): k for k in ("model", "scope", "hiddenSelections",
                 "hiddenSelectionsTextures", "hiddenSelectionsMaterials")}
    for definition in definitions:
        name = definition["name"]
        if name not in by_name:
            by_name[name] = {"parent": definition["parent"], "props": {}, "clothing_types": {}}
        if definition["parent"]:
            by_name[name]["parent"] = definition["parent"]
        # DayZ config properties are case insensitive across inheritance levels.
        for key, value in definition["props"].items():
            by_name[name]["props"][canonical.get(key.casefold(), key)] = value
        by_name[name]["clothing_types"].update(definition.get("clothing_types", {}))
        for child in definition.get("children", []):
            if child["name"].casefold() == "clothingtypes":
                by_name[name]["clothing_types"].update(child["props"])

    def resolve(name, seen=None):
        seen = set() if seen is None else seen
        if not name or name in seen or name not in by_name:
            return {}
        seen.add(name)
        definition = by_name[name]
        result = resolve(definition["parent"], seen)
        result.update(definition["props"])
        return result

    def clothing_types(name, seen=None):
        seen = set() if seen is None else seen
        if not name or name in seen or name not in by_name:
            return {}
        seen.add(name)
        definition = by_name[name]
        result = clothing_types(definition["parent"], seen)
        result.update(definition["clothing_types"])
        return result

    catalog = json.loads((wiki / "data/item-catalog.raw.json").read_text(encoding="utf-8"))
    grouped = {}
    used_models = set()
    skipped_vanilla = 0
    missing_models = []
    vanilla_references = []
    unresolved_model_classes = []

    entries = [e for e in catalog.get("entries", []) if include_vanilla or not e.get("vanilla_class")]
    for family in ("Bandana_ColorBase", "SurgicalGloves_ColorBase"):
        base = next((e for e in entries if e["id"] == family), None)
        if not base: continue
        def descends(name):
            seen = set()
            while name in vanilla_definitions and name not in seen:
                seen.add(name)
                name = vanilla_definitions[name]["parent"]
                if name == family: return True
            return False
        children = [name for name in vanilla_definitions if descends(name) and str(resolve(name).get("scope", "0")) == "2"]
        if children:
            entries.remove(base)
            for name in sorted(children):
                entries.append({**base, "id":name, "appearance_alias":family,
                                "appearance_label":name.rsplit("_",1)[-1],
                                "vanilla_config_source":vanilla_definitions[name]["source"]})
    queue_path = wiki / "data/crafting-assets.json"
    if include_vanilla and queue_path.is_file():
        queue = json.loads(queue_path.read_text(encoding="utf-8"))
        known = {e["id"]: e for e in entries}
        gaps = {name: "unresolved recipe selector" for name in queue["unresolved"] if name not in known}
        for name, selectors in crafting_classes(queue).items():
            if name not in vanilla_definitions or str(resolve(name).get("scope")) != "2":
                gaps[name] = "no public CfgVehicles class"
                continue
            if name not in known:
                known[name] = {"id": name, "category": "Crafting"}
                entries.append(known[name])
            known[name]["selectors"] = selectors
        unresolved_model_classes.extend({"id": name, "parent": reason} for name, reason in gaps.items())
    for entry in entries:
        if entry.get("vanilla_class") and str(resolve(entry["id"]).get("scope")) != "2":
            continue
        props = resolve(entry.get("id"))
        model_value = props.get("model")
        if not model_value and include_vanilla and entry["id"] == "PainkillerTablets":
            model_value = "DZ/gear/medical/painkillers2.p3d"
        model = normalize_game_path(model_value)
        if model_value and not model.lower().startswith("terjemedicine/"):
            skipped_vanilla += 1
            vanilla_references.append({
                "id": entry.get("id"), "name": entry.get("name"),
                "model": model, "parent": entry.get("parent"),
                "selections": as_list(props.get("hiddenSelections")),
                "textures": as_list(props.get("hiddenSelectionsTextures")),
                "materials": as_list(props.get("hiddenSelectionsMaterials")),
            })
            if not include_vanilla or not model.lower().startswith("dz/"):
                continue
        if not model.lower().startswith(("terjemedicine/", "dz/")) or not model.lower().endswith(".p3d"):
            unresolved_model_classes.append({"id": entry.get("id"), "parent": entry.get("parent"),
                                             "source": entry.get("source")})
            continue
        scope = props.get("scope", "2")
        try:
            if int(scope) <= 0:
                continue
        except (TypeError, ValueError):
            pass
        actual_model = model if model.lower().startswith("dz/") else path_by_lower.get(model.lower())
        if not actual_model:
            missing_models.append({"item_id": entry.get("id"), "model": model})
            continue
        selections = [str(x) for x in as_list(props.get("hiddenSelections"))]
        textures = [str(x) for x in as_list(props.get("hiddenSelectionsTextures"))]
        materials = [str(x) for x in as_list(props.get("hiddenSelectionsMaterials"))]
        key = json.dumps([
            actual_model.lower(),
            [x.lower() for x in selections],
            [normalize_game_path(x).casefold() for x in textures],
            [normalize_game_path(x).casefold() for x in materials],
            entry.get("appearance_alias") and entry["id"],
        ], separators=(",", ":"))
        used_models.add(actual_model.lower())
        item = {
            "id": entry.get("id"),
            "display_name": entry.get("display_name") or entry.get("name") or entry.get("id"),
            "category": entry.get("category") or "Item",
            "presentation": entry.get("presentation") or {},
        }
        if key not in grouped:
            grouped[key] = {
                "kind": "items",
                "id": item["id"],
                "display_name": item["display_name"],
                "appearance_label": entry.get("appearance_label"),
                "vanilla_config_source": entry.get("vanilla_config_source") or vanilla_definitions.get(entry["id"],{}).get("source"),
                "category": item["category"],
                "model_path": actual_model,
                "selections": selections,
                "textures": textures,
                "materials": materials,
                "aliases": [{**item,"id":entry.get("appearance_alias",item["id"])}],
            }
        else:
            grouped[key]["aliases"].append({**item,"id":entry.get("appearance_alias",item["id"])})

        job = grouped[key]
        for tag in entry.get("asset_categories", ["Crafting"] if entry.get("selectors") else []):
            if tag not in job.setdefault("categories", []):
                job["categories"].append(tag)
        for selector in entry.get("selectors", []):
            if selector not in job.setdefault("selectors", []):
                job["selectors"].append(selector)

    jobs = list(grouped.values())
    # Inventory job IDs stay stable. Worn representations are separate local
    # jobs with their original configuration and independent approval hashes.
    # Only catalog-linked clothing is expanded, not the entire game index.
    for base in list(jobs):
        if not base["model_path"].lower().startswith("dz/"):
            continue
        if not {a["id"] for a in base["aliases"]}.intersection({"Bandana_ColorBase", "SurgicalGloves_ColorBase"}):
            continue
        props = resolve(base["id"])
        representations = clothing_types(base["id"])
        for field in ("male", "female", "maleModel", "femaleModel"):
            if props.get(field):
                representations.setdefault(field, props[field])
        by_path = {}
        for field, value in sorted(representations.items()):
            path = normalize_game_path(value)
            if not path.lower().startswith("dz/") or not path.lower().endswith(".p3d") or path.casefold() == base["model_path"].casefold():
                continue
            by_path.setdefault(path.casefold(), {"path":path,"roles":[]})["roles"].append(field)
        for rep in by_path.values():
            role = "/".join(rep["roles"])
            suffix = safe_slug("-".join(rep["roles"]))
            jobs.append({**base, "id":base["id"]+"--wear-"+suffix,
                         "base_id":base["id"], "representation":"wearable",
                         "representation_roles":rep["roles"],
                         "display_name":base["display_name"]+" — "+role,
                         "appearance_label":(base.get("appearance_label") or base["display_name"])+" / "+role,
                         "model_path":rep["path"]})
    model_paths = [
        p for p in all_paths
        if p.lower().startswith("terjemedicine/") and p.lower().endswith(".p3d")
    ]
    for model in model_paths:
        if model.lower() in used_models:
            continue
        jobs.append({
            "kind": "unmapped",
            "id": "model-" + safe_slug(Path(model).stem),
            "display_name": Path(model).stem.replace("_", " ").title(),
            "category": "Unmapped model",
            "model_path": model,
            "selections": [],
            "textures": [],
            "materials": [],
            "aliases": [],
        })

    jobs.sort(key=lambda job: (job["kind"], job["id"].lower()))
    return jobs, all_paths, {
        "config_files": len(config_paths),
        "catalog_entries": len(catalog.get("entries", [])),
        "custom_item_appearances": sum(j["model_path"].lower().startswith("terjemedicine/") for j in grouped.values()),
        "vanilla_item_appearances": sum(j["model_path"].lower().startswith("dz/") for j in grouped.values()),
        "custom_model_files": len(model_paths),
        "unmapped_model_files": sum(p.lower() not in used_models for p in model_paths),
        "skipped_vanilla_references": skipped_vanilla,
        "missing_model_references": missing_models,
        "vanilla_references": vanilla_references,
        "unresolved_model_classes": unresolved_model_classes,
    }


def make_index(output_root, jobs):
    cards = []
    for job in jobs:
        rel = job.get("output_rel", "")
        image = Path(rel) / "thumbnail.png"
        report = job.get("result", {})
        status = report.get("status", job.get("status", "pending"))
        aliases = ", ".join(x.get("id", "") for x in job.get("aliases", []))
        preview = (
            f'<img loading="lazy" src="{html.escape(image.as_posix())}" alt="{html.escape(job["display_name"])}">'
            if (output_root / image).is_file()
            else '<div class="no-image">No render</div>'
        )
        cards.append(
            '<article class="card">'
            + preview
            + f'<div class="meta"><span class="status">{html.escape(status)}</span>'
            + f'<h2>{html.escape(job["display_name"])}</h2>'
            + f'<p>{html.escape(job["id"])}</p>'
            + f'<p class="small">{html.escape(job["model_path"])}</p>'
            + f'<p class="small">{html.escape(aliases)}</p></div></article>'
        )
    document = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>TerjeMods asset render review</title>
<style>
:root{color-scheme:dark}body{margin:0;padding:24px;background:#151a1b;color:#e8e5dc;font:14px system-ui,sans-serif}
h1{margin:0 0 8px}.intro{color:#aeb6b1;margin:0 0 22px}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:16px}
.card{background:#202829;border:1px solid #354140;border-radius:10px;overflow:hidden}.card img{display:block;width:100%;aspect-ratio:1;background:#111819;object-fit:contain}
.no-image{display:grid;place-items:center;aspect-ratio:1;background:#111819;color:#b7a98a}
.meta{padding:12px}.meta h2{font-size:15px;margin:7px 0}.meta p{margin:4px 0;overflow-wrap:anywhere}.small{font-size:11px;color:#aeb6b1}
.status{font-size:10px;text-transform:uppercase;letter-spacing:.08em;color:#c4a66a}
</style></head><body><h1>TerjeMods asset render review</h1>
<p class="intro">Local review candidates only. Nothing in this folder has been published or approved.</p>
<div class="grid">""" + "\n".join(cards) + "</div></body></html>\n"
    (output_root / "index.html").write_text(document, encoding="utf-8")


def run(revision, upstream, wiki, work, dry_run=False, force=False, limit=None, samples=128, resolution=1024, item=None, include_vanilla=False, selected=None, category=None):
    upstream, wiki, work = Path(upstream), Path(wiki), Path(work)
    output_root = work / "output" / "models" / revision
    review_path = output_root / "thumbnail-review.json"
    review = json.loads(review_path.read_text(encoding="utf-8")) if review_path.is_file() else {}
    jobs, all_paths, stats = discover_jobs(revision, upstream, wiki, include_vanilla=include_vanilla)
    state_path = output_root / "appearance-states.json"
    states = json.loads(state_path.read_text(encoding="utf-8")) if state_path.is_file() else {}
    if not item:
        base_jobs = {j["id"]: j for j in jobs}
        for ident, state in sorted(states.items()):
            base = base_jobs.get(state["base_id"])
            if not base:
                continue
            jobs.append({**base, "id": ident, "kind": "states",
                         "display_name": base["display_name"] + " — " + state["label"],
                         "base_id": base["id"], "state_label": state["label"],
                         "hidden_components": state["hidden_components"],
                         "state_orientation": state.get("orientation")})
    if category:
        jobs = [j for j in jobs if category.casefold() in {c.casefold() for c in [j["category"], *j.get("categories", [])]}]
        if not jobs:
            raise ValueError("No render jobs in category " + category)
    if item:
        wanted = item.casefold()
        jobs = [j for j in jobs if j["id"].casefold() == wanted or any(
            a["id"].casefold() == wanted for a in j.get("aliases", []))]
        if not jobs:
            raise ValueError(f"No render job matches item {item}")
        # Isolate single-item tests: do not overwrite the full batch manifest or outputs.
        output_root = work / "output" / "tests" / revision / safe_slug(item)
    if selected is not None:
        if item or limit:
            raise ValueError('Explicit batch selection cannot be combined with --item or --limit')
        wanted = set(selected)
        missing = wanted - {j['id'] for j in jobs}
        if missing:
            raise ValueError('Selected jobs not available: ' + ', '.join(sorted(missing)))
        jobs = [j for j in jobs if j['id'] in wanted]
    if limit:
        jobs = jobs[:limit]

    input_root = work / "inputs" / revision
    input_root.mkdir(parents=True, exist_ok=True)
    paths_file = input_root / "repo-paths.json"
    write_json(paths_file, all_paths)

    print("Pinned upstream revision:", revision)
    print("Config files:", stats["config_files"])
    print("Custom item appearances:", stats["custom_item_appearances"])
    print("Custom P3D model files:", stats["custom_model_files"])
    print("Unmapped model-only previews:", stats["unmapped_model_files"])
    print("Vanilla model references skipped:", stats["skipped_vanilla_references"])
    print("Jobs selected:", len(jobs))
    print("Resolution:", f"{resolution}x{resolution}", "| Cycles samples:", samples)
    if stats["unresolved_model_classes"]:
        print("Unresolved model classes:", json.dumps(stats["unresolved_model_classes"]))
    if stats["missing_model_references"]:
        print("WARNING: missing model references:", json.dumps(stats["missing_model_references"]))
    if dry_run:
        for job in jobs:
            print(f'{job["id"]}: {job["model_path"]} | texture overrides: {len(job["textures"])}')
        print("DRY RUN ONLY — no Blender jobs started.")
        return

    output_root.mkdir(parents=True, exist_ok=True)
    previous_manifest = output_root / "manifest.json"
    previous_rows = json.loads(previous_manifest.read_text(encoding="utf-8")).get("results", []) if previous_manifest.is_file() else []
    selected_ids = {j["id"] for j in jobs}
    retained = [j for j in previous_rows if j["id"] not in selected_ids]
    def merged_results():
        completed = {j['id'] for j in results}
        return retained + [j for j in previous_rows if j['id'] in selected_ids and j['id'] not in completed] + results
    results = []
    for index, job in enumerate(jobs, 1):
        slug = safe_slug(job["id"])
        output_dir = output_root / job["kind"] / slug
        output_dir.mkdir(parents=True, exist_ok=True)
        job["output_rel"] = (Path(job["kind"]) / slug).as_posix()
        report_path = output_dir / "render-report.json"
        png_path = output_dir / "thumbnail.png"
        glb_path = output_dir / "model.glb"

        decision = review.get(job["id"], {})
        orientation = decision.get("orientation") or job.get("state_orientation")
        import hashlib
        queued = decision.get("decision") == "rerender" and png_path.is_file() and hashlib.sha256(png_path.read_bytes()).hexdigest() == decision.get("fingerprint")
        model_queued = decision.get("model_decision") == "rerender" and glb_path.is_file() and hashlib.sha256(glb_path.read_bytes()).hexdigest() == decision.get("model_fingerprint")
        alpha_queued = (not item and selected is not None and decision.get("alpha_queue")
                        and glb_path.is_file()
                        and hashlib.sha256(glb_path.read_bytes()).hexdigest() == decision["alpha_queue"])
        queued = queued or model_queued or alpha_queued
        if job["kind"] == "states" and report_path.is_file():
            try:
                old_state = json.loads(report_path.read_text(encoding="utf-8"))
                queued = queued or old_state.get("hidden_components") != sorted(job["hidden_components"]) or old_state.get("thumbnail_orientation") != orientation
            except (OSError, ValueError):
                queued = True
        if not force and not queued and report_path.is_file() and png_path.is_file() and glb_path.is_file():
            try:
                previous = json.loads(report_path.read_text(encoding="utf-8"))
                if previous.get("status") in ("rendered", "needs-review", "reused-approved"):
                    job["result"] = previous
                    job["status"] = previous["status"]
                    results.append(job)
                    print(f'[{index}/{len(jobs)}] RESUME SKIP {job["id"]}')
                    continue
            except (OSError, json.JSONDecodeError):
                pass

        reused = False
        pair = verified_pair(job, wiki) if not (force or queued or selected) else None
        if pair and any(p.exists() for p in (png_path, glb_path, report_path)):
            print(f'[{index}/{len(jobs)}] PRESERVE partial local files {job["id"]}; select explicitly to regenerate')
            continue
        if pair:
            source_png, source_glb, orbit = pair
            shutil.copy2(source_png, png_path)
            shutil.copy2(source_glb, glb_path)
            report = {
                "status": "reused-approved",
                "item_id": job["id"],
                "aliases": [x["id"] for x in job["aliases"]],
                "model_path": job["model_path"],
                "viewer_camera_orbit": orbit,
                "note": "Existing verified wiki asset copied for review; not rerendered.",
            }
            write_json(report_path, report)
            job["result"] = report
            job["status"] = report["status"]
            reused = True
            print(f'[{index}/{len(jobs)}] REUSE APPROVED {job["id"]}')
        if not reused:
            job_payload = {
                **job,
                "revision": revision,
                "upstream": str(upstream),
                "repo_paths_file": str(paths_file),
                "output": str(output_dir),
                "samples": samples,
                "resolution": resolution,
                "thumbnail_orientation": orientation,
            }
            job_file = output_dir / "job.json"
            if alpha_queued:
                # Preserve the exact prior pair and review metadata before replacement.
                import tempfile
                history = output_dir / "history"
                history.mkdir(exist_ok=True)
                backup = Path(tempfile.mkdtemp(prefix="alpha-", dir=history))
                for previous_file in (job_file, report_path, png_path, glb_path):
                    if previous_file.is_file():
                        shutil.copy2(previous_file, backup)
                write_json(backup / "review.json", decision)
            write_json(job_file, job_payload)
            command = [
                os.environ.get("BLENDER_BIN", "blender"),
                "-b", "--factory-startup",
                "-t", os.environ.get("RENDER_THREADS", "4"),
                "--python-exit-code", "1",
                "--python", "/opt/pipeline/render_model.py",
                "--", "--job", str(job_file),
            ]
            print(f'[{index}/{len(jobs)}] RENDER {job["id"]} <- {job["model_path"]}', flush=True)
            try:
                subprocess.run(command, check=True)
                report = json.loads(report_path.read_text(encoding="utf-8"))
                job["result"] = report
                job["status"] = report.get("status", "unknown")
            except Exception as exc:
                report = {
                    "status": "failed",
                    "item_id": job["id"],
                    "model_path": job["model_path"],
                    "error": str(exc),
                }
                write_json(report_path, report)
                job["result"] = report
                job["status"] = "failed"
                print(f'FAILED {job["id"]}: {exc}', flush=True)

        results.append(job)
        write_json(output_root / "manifest.json", {
            "revision": revision,
            "stats": stats,
            "selected_jobs": len(jobs),
            "completed_jobs": len(results),
            "results": merged_results(),
        })
        make_index(output_root, merged_results())

    summary = {
        "revision": revision,
        "stats": stats,
        "selected_jobs": len(jobs),
        "rendered": sum(1 for x in results if x.get("status") == "rendered"),
        "needs_review": sum(1 for x in results if x.get("status") == "needs-review"),
        "reused_approved": sum(1 for x in results if x.get("status") == "reused-approved"),
        "failed": sum(1 for x in results if x.get("status") == "failed"),
        "index": str(output_root / "index.html"),
    }
    write_json(output_root / "summary.json", summary)
    write_json(output_root / "manifest.json", {
        "revision": revision,
        "stats": stats,
        "summary": summary,
        "selected_jobs": len(jobs),
        "completed_jobs": len(results),
        "results": merged_results(),
    })
    make_index(output_root, merged_results())
    print("BATCH COMPLETE:", json.dumps(summary, ensure_ascii=False))
    print("Review page:", output_root / "index.html")
