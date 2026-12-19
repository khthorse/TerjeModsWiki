"""Validate pinned wiki data and assemble only the public website files."""
import json
import math
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASETS = (
    "item-catalog.raw.json",
    "medical-items.raw.json",
    "medical-conditions.json",
    "medical-injuries.json",
    "surgery-tools.raw.json",
    "medical-icons.raw.json",
    "medicine-settings.raw.json",
)
PUBLIC_DATA = (
    "item-catalog.raw.json",
    "medical-conditions.json",
    "medical-injuries.json",
    "surgery-tools.raw.json",
    "medical-icons.raw.json",
)
PUBLIC_FILES = (
    "index.html",
    ".nojekyll",
    "website/index.html",
    "website/styles.css",
    "website/app.mjs",
    "website/model.mjs",
    "LICENSE.md",
    "CREDITS.md",
)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(root):
    lock = load(root / "research/source-lock.json")
    docs = {}
    for name in DATASETS:
        doc = load(root / "data" / name)
        require(doc["source"]["commit"] == lock["commit"], f"{name}: revision mismatch")
        require(doc["source"]["repository"] == lock["repository"], f"{name}: repository mismatch")
        rows = doc["entries"]
        require(isinstance(rows, list) and rows, f"{name}: empty or invalid entries")
        ids = [row["id"] for row in rows]
        require(all(isinstance(i, str) and i.strip() for i in ids), f"{name}: invalid ID")
        require(len(ids) == len(set(ids)), f"{name}: duplicate IDs")
        docs[name] = {row["id"]: row for row in rows}
        print(f"{name}: {len(ids)} entries")

    items = docs["item-catalog.raw.json"]
    icons = docs["medical-icons.raw.json"]
    require(set(docs["medical-items.raw.json"]) <= set(items), "Missing medical items in catalog")
    conditions = docs["medical-conditions.json"]
    injuries = docs["medical-injuries.json"]
    require(not (set(conditions) & set(injuries)), "Duplicate condition IDs")
    for entry in [*conditions.values(), *injuries.values()]:
        if entry.get("icon_id"):
            require(entry["icon_id"] in icons, f"{entry['id']}: missing icon")
        links = (entry.get("treatment") or {}).get("matching_item_ids", [])
        links += (entry.get("medicine_links") or {}).get("item_ids", [])
        require(set(links) <= set(items), f"{entry['id']}: missing item link")

    for tool_id, tool in docs["surgery-tools.raw.json"].items():
        require(tool_id in items, f"{tool_id}: equipment missing from catalog")
        require(set(tool["procedures"]) == {"internal", "bullet", "stab"}, f"{tool_id}: invalid procedures")
        for row in tool["procedures"].values():
            p, seconds = row["base_success"], row["base_seconds"]
            require(math.isfinite(p) and 0 <= p <= 1, f"{tool_id}: invalid probability")
            require(math.isfinite(seconds) and seconds > 0, f"{tool_id}: invalid duration")
    for path in PUBLIC_FILES:
        require((root / path).is_file(), f"Missing website asset: {path}")


def build(root):
    validate(root)
    output = root / "dist"
    if output.exists():
        shutil.rmtree(output)
    for rel in (*PUBLIC_FILES, *(f"data/{name}" for name in PUBLIC_DATA)):
        target = output / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / rel, target)
    print(f"Validated site assembled in {output}")


if __name__ == "__main__":
    build(ROOT)
