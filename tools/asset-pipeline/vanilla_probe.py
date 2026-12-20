"""Private ODOL import and first-LOD material dependency probe. No export or publication."""
import argparse
import sys
import hashlib
import json
import os
import re
from pathlib import Path, PurePosixPath

import addon_utils
import bpy

ROOT = Path(os.environ.get("VANILLA_ROOT", "/work/vanilla")).resolve()
MODEL = "DZ/gear/medical/painkillers2.p3d"
OUTPUT = Path("/work/vanilla-probe.json")
records = {}
missing = []
notes = []


def resolve(raw, parent=None):
    raw = raw.strip().replace("\\", "/").lstrip("/")
    parts = PurePosixPath(raw).parts
    if not parts or any(p in ("..", ".") or ":" in p for p in parts):
        return None
    roots = [ROOT]
    if parent and parts[0].casefold() != "dz":
        roots.insert(0, parent)
    for start in roots:
        current = start
        for part in parts:
            if not current.is_dir():
                break
            # Always enumerate the actual spelling, even on a case-insensitive host.
            matches = [x for x in current.iterdir() if x.name.casefold() == part.casefold()]
            if len(matches) != 1:
                break
            current = matches[0]
        else:
            if current.is_file() and current.resolve().is_relative_to(ROOT):
                return current
    return None


def visit(raw, parent=None):
    if not raw or raw.startswith("#"):
        return None
    path = resolve(raw, parent)
    if path is None:
        missing.append(raw)
        return None
    rel = path.relative_to(ROOT).as_posix()
    key = rel.casefold()
    if key in records:
        return path
    data = path.read_bytes()
    records[key] = {"path": rel, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
    print("DEPENDENCY", rel, len(data), flush=True)
    if path.suffix.casefold() == ".rvmat":
        if b"\x00" in data:
            notes.append("Binary material not inspected: " + rel)
        else:
            text = re.sub(r"/\*.*?\*/|//[^\r\n]*", "", data.decode("utf-8", errors="replace"), flags=re.S)
            for ref in re.findall(r'"([^"\r\n]+\.(?:paa|rvmat|p3d))"', text, re.I):
                if not ref.startswith("#"):
                    visit(ref, path.parent)
    return path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    model = visit(args.model)
    if model is None:
        raise RuntimeError("Vanilla model not found under " + str(ROOT) + ": " + args.model)
    with model.open("rb") as stream:
        header = stream.read(4).decode("ascii", errors="replace")
    module = addon_utils.enable("DZObjectBuilder", default_set=True, persistent=False)
    if module is None:
        raise RuntimeError("DayZ Object Builder could not be enabled")
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    result = bpy.ops.dzob.import_p3d(filepath=str(model), first_lod_only=True, absolute_paths=False)
    if "FINISHED" not in result:
        raise RuntimeError("Vanilla P3D import failed: " + str(result))
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and len(o.data.polygons)]
    if not meshes:
        raise RuntimeError("Vanilla P3D import produced no faces")
    mesh_report = []
    for obj in meshes:
        row = {"name": obj.name, "vertices": len(obj.data.vertices),
               "faces": len(obj.data.polygons), "uv_layers": len(obj.data.uv_layers),
               "selections": [g.name for g in obj.vertex_groups], "materials": []}
        for material in obj.data.materials:
            if material is None:
                continue
            props = getattr(material, "a3ob_properties_material", None)
            if props is None:
                notes.append("Missing imported material properties: " + material.name)
                continue
            tex = getattr(props, "texture_path", "")
            mat = getattr(props, "material_path", "")
            row["materials"].append({"texture": tex, "material": mat, "type": props.texture_type})
            if props.texture_type == "TEX":
                visit(tex, model.parent)
            visit(mat, model.parent)
        mesh_report.append(row)
        print("MESH", json.dumps(row), flush=True)
    codeine = args.model.replace("\\", "/").casefold().lstrip("/") == MODEL.casefold()
    texture_dimensions = None
    if codeine:
        color = visit("DZ/gear/medical/data/painkiller2_co.paa")
        if color is None:
            raise RuntimeError("Expected vanilla Codeine color texture missing")
        before = set(bpy.data.images)
        result = bpy.ops.dzob.import_paa(filepath=str(color))
        images = [i for i in bpy.data.images if i not in before and i.size[0] > 0 and i.size[1] > 0]
        if "FINISHED" not in result or len(images) != 1:
            raise RuntimeError("Vanilla PAA decode failed: " + str(result))
        texture_dimensions = list(images[0].size)
    report = {"class": "PainkillerTablets" if codeine else None,
              "model": model.relative_to(ROOT).as_posix(), "model_header": header,
              "meshes": mesh_report, "texture_dimensions": texture_dimensions,
              "dependencies": list(records.values()), "missing": sorted(set(missing)),
              "notes": sorted(set(notes)), "scope": "First imported LOD and text material references only; excludes proxy recursion and config overrides.",
              "publication": "private; not cleared for redistribution"}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("VANILLA PROBE OK:", json.dumps({"header": header, "meshes": len(meshes),
          "faces": sum(x["faces"] for x in mesh_report), "texture_dimensions": report["texture_dimensions"],
          "dependencies": len(records), "missing": report["missing"], "notes": report["notes"]}), flush=True)


if __name__ == "__main__":
    main()
