"""Build a local, reusable index of extracted DayZ text configurations."""
import argparse
import json
import os
from pathlib import Path
from render_all import parse_config

HERE = Path(__file__).resolve().parent

def build(root, output):
    root = Path(root).resolve()
    dz = next((p for p in root.iterdir() if p.is_dir() and p.name.casefold()=="dz"), None)
    if dz is None:
        raise ValueError("Source root must contain DZ")
    classes, configs, binaries = {}, [], []
    count = 0
    print("Scanning native filesystem:", dz, flush=True)
    for directory, dirs, files in os.walk(dz):
        dirs.sort()
        count += 1
        if count % 100 == 0:
            print(f"Discovery: {count} directories, {len(configs)} text configs, {len(binaries)} binary configs", flush=True)
        for filename in sorted(files):
            path = Path(directory) / filename
            rel = path.relative_to(root).as_posix()
            if filename.casefold() == "config.bin":
                binaries.append(rel)
            if filename.casefold() != "config.cpp":
                continue
            configs.append(rel)
            print("Parsing:", rel, flush=True)
            for node in parse_config(path.read_text(encoding="utf-8-sig", errors="replace")):
                if node["name"].casefold() != "cfgvehicles":
                    continue
                for child in node["children"]:
                    name = child["name"]
                    record = classes.setdefault(name, {"name":name,"parent":None,"props":{}})
                    if child["parent"]:
                        record["parent"] = child["parent"]
                    record["props"].update(child["props"])
                    for nested in child["children"]:
                        if nested["name"].casefold() == "clothingtypes":
                            record.setdefault("clothing_types", {}).update(nested["props"])
                    record["source"] = rel
    index = {"schema":2,"source_root":str(root),"text_configs":configs,"binary_configs":binaries,"classes":classes}
    output.parent.mkdir(parents=True, exist_ok=True)
    tmp = output.with_suffix(".tmp")
    tmp.write_text(json.dumps(index,ensure_ascii=False),encoding="utf-8")
    tmp.replace(output)
    print(f"Vanilla text configs: {len(configs)} | CfgVehicles classes: {len(classes)} | Binary configs: {len(binaries)}", flush=True)
    if not classes:
        print("No readable vehicle classes; decompile config.bin files before rendering inherited models.", flush=True)
    return index

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", default=os.environ.get("VANILLA_SOURCE"))
    args = parser.parse_args()
    if not args.source:
        parser.error("Set VANILLA_SOURCE or pass --source")
    build(args.source, HERE / "work/vanilla-config-index.json")
