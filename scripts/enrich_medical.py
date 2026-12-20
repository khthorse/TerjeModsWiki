#!/usr/bin/env python3
"""Refresh English names and condition links against a pinned local upstream checkout.

This is a deliberately limited enrichment pass, not a config parser.
Run from the wiki root: python scripts/enrich_medical.py /path/to/TerjeMods
"""
import argparse
import csv
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALIASES = {
    "CharcoalTablets": "Charcoal Tablets",
    "ChelatingTablets": "Chelating Tablets",
    "PainkillerTablets": "Painkiller Tablets",
    "TetracyclineAntibiotics": "Tetracycline",
    "TerjePillsCharcoalTablets": "Charcoal Tablets",
    "TerjePillsPainkillerTablets": "Painkiller Tablets",
    "TerjePillsTetracyclineAntibiotics": "Tetracycline",
    "Epinephrine": "Epinephrine",
    "Morphine": "Morphine",
    "AntiChemInjector": "Anti-Chem Injector",
}
NAME_PATH = "TerjeMedicine/stringtable.csv"


def enrich(items, conditions, translations, catalog_items=None):
    for entry in items:
        name = translations.get((entry.get("display_name_key") or "").upper())
        entry["display_name"] = name or ALIASES.get(entry["id"])
        entry["name_status"] = (
            "upstream_localized" if name else
            "provisional_alias" if entry["display_name"] else "unknown"
        )
        entry["name_source"] = NAME_PATH if name else None
    for condition in conditions:
        if "treatment" not in condition:
            continue
        field = condition["treatment"]["config_property"]
        link_items = items
        if condition["treatment"].get("link_source") == "item-catalog":
            if catalog_items is None:
                raise ValueError("Shared item catalogue required for " + condition["id"])
            link_items = catalog_items
        condition["treatment"]["matching_item_ids"] = [
            item["id"] for item in link_items if item["raw_config"].get(field, 0) > 0
        ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path)
    parser.add_argument("--check", action="store_true", help="Fail if enrichment would change records")
    args = parser.parse_args()
    lock = json.loads((ROOT / "research/source-lock.json").read_text(encoding="utf-8"))
    actual = subprocess.check_output(
        ["git", "-C", str(args.upstream), "rev-parse", "HEAD"], text=True
    ).strip()
    if actual != lock["commit"]:
        parser.error("Upstream checkout must match research/source-lock.json")
    if subprocess.check_output(
        ["git", "-C", str(args.upstream), "status", "--porcelain"], text=True
    ).strip():
        parser.error("Upstream checkout must be clean")
    item_path = ROOT / "data/medical-items.raw.json"
    condition_path = ROOT / "data/medical-conditions.json"
    items = json.loads(item_path.read_text(encoding="utf-8"))
    conditions = json.loads(condition_path.read_text(encoding="utf-8"))
    catalog = json.loads((ROOT / "data/item-catalog.raw.json").read_text(encoding="utf-8"))
    for document in (items, conditions, catalog):
        if document["source"]["commit"] != actual:
            parser.error("Dataset source revision mismatch")
    with (args.upstream / NAME_PATH).open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        translations = {
            row["Language"].upper(): row["english"]
            for row in reader if row.get("Language") and row.get("english")
        }
    before = json.dumps([items, conditions], sort_keys=True)
    enrich(items["entries"], conditions["entries"], translations, catalog["entries"])
    if args.check:
        if before != json.dumps([items, conditions], sort_keys=True):
            raise SystemExit("Enrichment differs; run without --check")
    else:
        for path, document in ((item_path, items), (condition_path, conditions)):
            path.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Localized:", sum(x["name_status"] == "upstream_localized" for x in items["entries"]))
    print("Condition links:", sum(len(x["treatment"]["matching_item_ids"]) for x in conditions["entries"] if "treatment" in x))


if __name__ == "__main__":
    main()
