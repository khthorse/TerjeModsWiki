"""Stage reviewed original HUD sprites. Run on the host."""
import argparse
import json
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--approve", action="store_true", required=True)
    parser.parse_args()
    path = ROOT / "data/medical-icons.raw.json"
    condition_path = ROOT / "data/medical-conditions.json"
    doc = json.loads(path.read_text())
    conditions = json.loads(condition_path.read_text())
    rev = json.loads((ROOT / "research/source-lock.json").read_text())["commit"]
    if any(d["source"]["commit"] != rev for d in (doc, conditions)):
        raise ValueError("Revision mismatch")
    source = Path(__file__).resolve().parent / "work/output/hud" / rev
    copies = []
    def visual(module, name):
        radiation = module == "TerjeRadiation"
        stem = "icon_radiation" if radiation else "icon_medicine"
        folder = "radiation-sprites" if radiation else "sprites"
        data = (source / folder / (name + ".png")).read_bytes()
        if not data.startswith(b"\x89PNG\r\n\x1a\n") or data[12:16] != b"IHDR":
            raise ValueError(name)
        w, h = struct.unpack_from(">II", data, 16)
        if not w or not h:
            raise ValueError("Invalid dimensions: " + name)
        rel = "assets/icons/hud/" + name + ".png"
        copies.append((ROOT / rel, data))
        return {"kind":"upstream_hud_atlas_sprite", "path":rel,
                "source_path":f"{module}/Textures/{stem}.edds",
                "imageset":f"{module}/Textures/{stem}.imageset",
                "sprite":name, "width":w, "height":h, "source_revision":rev}

    entries = {i["id"]: i for i in doc["entries"]}
    for ident, sprite, widget, line, rule in (
        ("TERJE_BADGE_RADIATION", "tr_rad_sickness", "TerjeRadiation", 9, {"rule":"threshold","warning_max":2,"line":20}),
        ("TERJE_BADGE_ANTIRAD", "tr_antirad", "TerjeAntirad", 10, {"rule":"no_override","line":32}),
    ):
        entries[ident] = {"id":ident,"asset":"set:TerjeRadiation_icon image:"+sprite,
                          "widget":widget,"type":"LEVELED",
                          "evidence":{"status":"raw_config","path":"TerjeRadiation/Scripts/5_Mission/IngameHud.c","line":line},
                          "hud_color":rule}
    for kind, ident, widget in (
        ("mind","TERJE_NOTIFIER_MIND","TerjeMind"),
        ("sleeping","TERJE_NOTIFIER_SLEEPING","TerjeSleeping"),
    ):
        variants = [{"index":n, **visual("TerjeMedicine", f"tm_{kind}_{n}")} for n in range(5)]
        entries[ident] = {"id":ident,"asset":f"set:TerjeMedicine_icon image:tm_{kind}_{{ID}}",
                          "widget":widget,"type":"NOTIFIER",
                          "evidence":{"status":"raw_config","path":"TerjeMedicine/Scripts/5_Mission/IngameHud.c"},
                          "visual":{k:v for k,v in variants[0].items() if k!="index"},
                          "visual_variants":variants,
                          "hud_color":{"rule":"no_override"}}
    for entry in entries.values():
        if entry["type"] == "NOTIFIER":
            continue
        name = re.search(r"image:(\w+)$",entry["asset"]).group(1)
        module = "TerjeRadiation" if entry["asset"].startswith("set:TerjeRadiation_icon") else "TerjeMedicine"
        if entry.get("visual",{}).get("kind") == "upstream_documentation_icon":
            entry["documentation_visual"] = entry["visual"]
        entry["visual"] = visual(module,name)
    doc["entries"] = list(entries.values())
    mapping = {"radiation":"TERJE_BADGE_RADIATION","mind":"TERJE_NOTIFIER_MIND","sleep":"TERJE_NOTIFIER_SLEEPING"}
    for condition in conditions["entries"]:
        if condition["id"] in mapping:
            condition["icon_id"] = mapping[condition["id"]]
    for target,data in copies:
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(data)
    for target,data in ((path,doc),(condition_path,conditions)):
        target.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n")
    print("Staged",len(copies),"reviewed sprites; validate and commit.")

if __name__ == "__main__":
    main()
