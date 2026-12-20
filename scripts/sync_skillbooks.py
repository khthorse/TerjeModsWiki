"""Project skillbook records into the shared item catalog, preserving reviewed appearances."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def load(name):
    return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))

def sync(catalog, training, visuals):
    if catalog["source"]["commit"] != training["commit"] or visuals["commit"] != training["commit"]:
        raise ValueError("Skillbook revision mismatch")
    existing = {entry["id"]: entry for entry in catalog["entries"]}
    seen = set()
    for ident, skill, minimum, maximum, xp, file, line in training["books"]:
        book = visuals["books"][ident]
        if ident in seen or book["skill"] != skill or book["config"] != training["files"][str(file)]:
            raise ValueError("Skillbook source mismatch: " + ident)
        seen.add(ident)
        row = {
            "id": ident, "parent": "TerjeBookBase", "category": "Skillbooks",
            "wiki_section": "skillbooks", "wiki_category": "Skillbook",
            "name": book["displayName"], "name_status": "upstream_localized",
            "description": "Skill training book. Reading requirements and rewards are listed in the skillbook guide.",
            "description_status": "editorial", "scope": 2,
            "quantity": {"initial": None, "min": None, "max": None, "destroy_on_min": None},
            "size": None, "cargo": None, "weight_g": None,
            "raw_config": {"terjeSkillId": skill, "terjeSkillMinLevel": minimum,
                           "terjeSkillMaxLevel": maximum, "terjeSkillExpGain": xp},
            "source": {"path": book["config"], "line": line},
            "limitations": "Physical properties inherit from DayZ ItemBook; game build and economy availability not verified.",
            "inheritance": ["TerjeBookBase", "ItemBook", "Book_Base"], "can_split": None,
            "pharmacology": {"route": None, "channels": [], "contraindications": None},
        }
        if ident in existing:
            old = existing[ident]
            if old.get("category") != "Skillbooks":
                raise ValueError("Existing non-book class: " + ident)
            # Keep reviewed appearance and editorial extensions.
            old.update(row)
        else:
            catalog["entries"].append(row)
    if seen != set(visuals["books"]):
        raise ValueError("Training and visual book coverage differs")
    stale = {e["id"] for e in catalog["entries"] if e.get("category") == "Skillbooks"} - seen
    if stale:
        raise ValueError("Removed books require review: " + ", ".join(sorted(stale)))

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    catalog = load("item-catalog.raw.json")
    before = json.dumps(catalog, sort_keys=True)
    sync(catalog, load("skill-training.json"), load("skill-visuals.json"))
    if args.check:
        if before != json.dumps(catalog, sort_keys=True):
            raise SystemExit("Skillbook catalog drift; run sync_skillbooks.py")
    else:
        (ROOT / "data/item-catalog.raw.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Skillbook catalog synchronized")

if __name__ == "__main__":
    main()
