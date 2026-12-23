"""Validate pinned wiki data and assemble only the public website files."""
import json
import hashlib
import math
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASETS = (
    "server-settings.raw.json",
    "item-catalog.raw.json",
    "medical-items.raw.json",
    "medical-conditions.json",
    "medical-injuries.json",
    "surgery-tools.raw.json",
    "medical-icons.raw.json",
    "medicine-settings.raw.json",
)
PUBLIC_DATA = (
    "crafting.json",
    "survival-tools.json",
    "medicine-settings.raw.json",
    "server-settings.raw.json",
    "beginner-guides.json",
    "skill-training.json",
    "skill-formulas.json",
    "medical-skill-interactions.json",
    "skill-visuals.json",
    "skills.raw.json",
    "skill-mechanics.json",
    "skill-sources.json",
    "appearance-groups.json",
    "item-catalog.raw.json",
    "medical-conditions.json",
    "medical-injuries.json",
    "surgery-tools.raw.json",
    "medical-icons.raw.json",
)
PUBLIC_FILES = (
    "research/crafting-reviewed.json",
    "tools/crafting.mjs",
    "website/crafting-pages.mjs",
    "website/fishing-reference.mjs",
    "index.html",
    ".nojekyll",
    "website/index.html",
    "website/styles.css",
    "website/app.mjs",
    "website/surgery-calculator.mjs",
    "website/calculator-tiles.mjs",
    "website/calculator-counter.mjs",
    "website/surgery-skills.mjs",
    "website/surgery-plan.mjs",
    "website/model.mjs",
    "website/site-edition.mjs",
    "website/treatment.mjs",
    "website/server-settings.mjs",
    "website/skills.mjs",
    "website/skill-pages.mjs",
    "LICENSE.md",
    "CREDITS.md",
    "assets/branding/General.png",
    "assets/branding/TerjeMedicine.jpg",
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

    require(docs["medicine-settings.raw.json"].keys().isdisjoint(docs["server-settings.raw.json"]), "Duplicate setting")
    skill_data = load(root / "data/skills.raw.json")
    mechanics = load(root / "data/skill-mechanics.json")
    routes = load(root / "data/skill-sources.json")
    extra = [load(root / "data" / name) for name in ("skill-training.json", "skill-formulas.json", "medical-skill-interactions.json", "skill-visuals.json")]
    for doc in (skill_data, mechanics, routes, *extra):
        require(doc["commit"] == lock["commit"], "Skill dataset revision mismatch")
    guides = load(root / "data/beginner-guides.json")
    require(guides["source"]["commit"] == lock["commit"], "Guide revision mismatch")
    levels = skill_data["levels"]
    require(len(levels) == 50 and levels == sorted(set(levels)) and levels[0] > 0, "Invalid XP thresholds")
    ids = [s["id"] for s in skill_data["skills"]]
    require(len(ids) == len(set(ids)) == 10, "Invalid skill IDs")
    for skill in skill_data["skills"]:
        perks = skill["perks"]
        require(len({p["id"] for p in perks}) == len(perks), "Duplicate perk IDs")
        for perk in perks:
            n = perk["stagesCount"]
            require(n > 0 and all(len(perk[k]) == n for k in ("values", "requiredSkillLevels", "requiredPerkPoints")), "Invalid tier arrays")
            require(all(0 <= v <= len(levels) for v in perk["requiredSkillLevels"]) and perk["requiredSkillLevels"] == sorted(perk["requiredSkillLevels"]), "Invalid tier levels")
            require(all(isinstance(v, int) and v >= 0 for v in perk["requiredPerkPoints"]), "Invalid tier costs")
    for key, refs in routes["routes"].items():
        require(all(0 <= f < len(routes["files"]) and l > 0 for f,l in refs), f"Invalid skill source: {key}")
    families = load(root / "data/appearance-groups.json")
    require(families["source"] == {"commit":lock["commit"],"repository":lock["repository"]}, "Appearance group source mismatch")
    items = docs["item-catalog.raw.json"]
    members = [m["id"] for g in families["groups"] for m in g["members"]]
    require(len(members) == len(set(members)) and set(members) <= set(items), "Invalid appearance group members")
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
        require(set(entry.get("related_item_ids", [])) <= set(items), f"{entry['id']}: missing related item")
        if entry.get("wiki_icon"):
            require(entry["wiki_icon"]["kind"] == "editorial" and entry["wiki_icon"]["symbol"] == "condition" and not entry.get("icon_id"), f"{entry['id']}: editorial symbol must not claim a native HUD icon")
        if entry.get("related_perk"):
            ref = entry["related_perk"]
            require(any(s["id"] == ref["skill"] and any(p["id"] == ref["perk"] for p in s["perks"]) for s in skill_data["skills"]), f"{entry['id']}: missing related perk")
        for row in entry.get("settings_defaults", []):
            require(row["id"] in docs["medicine-settings.raw.json"] and row["value"] == docs["medicine-settings.raw.json"][row["id"]]["default"], f"{entry['id']}: setting default mismatch")


    for tool_id, tool in docs["surgery-tools.raw.json"].items():
        require(tool_id in items, f"{tool_id}: equipment missing from catalog")
        require(set(tool["procedures"]) == {"internal", "bullet", "stab"}, f"{tool_id}: invalid procedures")
        for row in tool["procedures"].values():
            p, seconds = row["base_success"], row["base_seconds"]
            require(math.isfinite(p) and 0 <= p <= 1, f"{tool_id}: invalid probability")
            require(math.isfinite(seconds) and seconds > 0, f"{tool_id}: invalid duration")
    for path in PUBLIC_FILES:
        require((root / path).is_file(), f"Missing website asset: {path}")


def asset_paths(root):
    paths = set()
    need_viewer = False
    for name in ("medical-icons.raw.json", "item-catalog.raw.json"):
        for row in load(root / "data" / name)["entries"]:
            presentation = row.get("presentation") or {}
            candidates = [(row.get("visual") or {}, False), (presentation.get("thumbnail") or {}, True), (presentation.get("model") or {}, True)]
            candidates.extend((variant, False) for variant in row.get("visual_variants", []))
            for appearance in presentation.get("appearances", []):
                candidates.extend((appearance.get(kind) or {}, True) for kind in ("thumbnail", "model"))
            for candidate, requires_approval in candidates:
                rel = candidate.get("path")
                if not rel or (requires_approval and candidate.get("status") != "verified"):
                    continue
                p = Path(rel)
                require(rel.startswith("assets/") and ".." not in p.parts and p.suffix.lower() in {".png", ".webp", ".glb"}, f"Invalid asset: {rel}")
                require((root / p).is_file() and (root / p).resolve().is_relative_to((root / "assets").resolve()), f"Missing asset: {rel}")
                with (root / p).open("rb") as stream:
                    header = stream.read(12)
                if p.suffix == ".png":
                    require(header.startswith(b"\x89PNG\r\n\x1a\n"), f"Invalid PNG: {rel}")
                if p.suffix == ".webp":
                    require(header[:4] == b"RIFF" and header[8:12] == b"WEBP", f"Invalid WebP: {rel}")
                if p.suffix == ".glb":
                    require(header[:8] == b"glTF\x02\x00\x00\x00", f"Invalid GLB: {rel}")
                    need_viewer = True
                paths.add(rel)
    visuals = load(root / "data/skill-visuals.json")
    publication = visuals.get("publication")
    if publication:
        require(publication["revision"] == visuals["commit"], "Skill sprite publication revision mismatch")
        expected = {s["icon"] for s in visuals["skills"].values()}
        expected.update(p[k] for s in visuals["skills"].values() for p in s["perks"].values() for k in ("enabled", "disabled"))
        for atlas in ("TerjePerkLevels_icon", "TerjeSkillBorders_icon"):
            expected.update(atlas + "/" + key for key in visuals["sets"][atlas]["sprites"])
        require(set(publication["sprites"]) == expected, "Incomplete or unexpected published skill sprites")
        for ref, record in publication["sprites"].items():
            atlas, sprite = ref.split("/")
            audited = visuals["sets"][atlas]["sprites"][sprite]
            rel = record["path"]
            require(rel == "assets/icons/skills/" + ref + ".png", "Unexpected sprite path")
            p = root / rel
            require(p.is_file() and p.resolve().is_relative_to((root / "assets").resolve()), "Missing skill sprite: " + rel)
            data = p.read_bytes()
            require(data.startswith(b"\x89PNG\r\n\x1a\n") and hashlib.sha256(data).hexdigest() == record["sha256"], "Skill sprite hash mismatch: " + rel)
            require(record["rgbaSha256"] == audited["rgbaSha256"] and [record["width"], record["height"]] == audited["rect"][2:], "Skill sprite audit mismatch: " + rel)
            paths.add(rel)
    if need_viewer:
        for rel in ("assets/vendor/model-viewer.min.js", "assets/vendor/model-viewer.LICENSE.txt"):
            require((root / rel).is_file(), f"Missing viewer asset: {rel}")
            paths.add(rel)
    return sorted(paths)


def build(root):
    validate(root)
    assets = asset_paths(root)
    output = root / "dist"
    if output.exists():
        shutil.rmtree(output)
    for rel in (*PUBLIC_FILES, *(f"data/{name}" for name in PUBLIC_DATA), *assets):
        target = output / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / rel, target)
    print(f"Validated site assembled in {output}")


if __name__ == "__main__":
    build(ROOT)
