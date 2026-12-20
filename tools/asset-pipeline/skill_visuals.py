"""Audit W12 against the private pipeline Git cache. No staging or publishing."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
from functools import cache

ROOT = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--upstream", default=Path(__file__).parent / "work/upstream")
parser.add_argument("--write", action="store_true")
args = parser.parse_args()


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def digest(data):
    return hashlib.sha256(data).hexdigest()


lock = read("research/source-lock.json")
rev = lock["commit"]
raw = read("data/skills.raw.json")
for db in (raw, read("data/skill-sources.json"), read("data/skill-mechanics.json")):
    if db["commit"] != rev:
        raise ValueError("Mixed source revisions")


@cache
def blob(path):
    return subprocess.check_output(["git", "-C", args.upstream, "show", f"{rev}:{path}"])


def source(path):
    return blob(path).decode("utf-8-sig")


def append_block(out, block, limit):
    """Decode one linked LZ4 block for pixel checks without the Docker runtime."""
    i = 0

    def length(value):
        nonlocal i
        if value == 15:
            while True:
                extra = block[i]
                i += 1
                value += extra
                if extra != 255:
                    break
        return value

    while i < len(block):
        token = block[i]
        i += 1
        n = length(token >> 4)
        if i+n > len(block) or len(out)+n > limit:
            raise ValueError("Invalid literal")
        out.extend(block[i:i+n])
        i += n
        if i == len(block):
            break
        distance = struct.unpack_from("<H", block, i)[0]
        i += 2
        n = 4 + length(token & 15)
        if not 0 < distance <= len(out) or len(out)+n > limit:
            raise ValueError("Invalid match")
        start = len(out)-distance
        pattern = out[start:start+min(distance, n)]
        out.extend((pattern*((n+distance-1)//distance))[:n])


def pixels(data, w, h):
    # ENF1 stores the largest mip last. Restrict this audit to the observed BGRA masks.
    if (data[:4] != b"DDS " or data[36:40] != b"ENF1" or
            struct.unpack_from("<II", data, 12) != (h, w) or
            struct.unpack_from("<5I", data, 88) != (32, 0xff0000, 0xff00, 255, 0xff000000)):
        raise ValueError("Unexpected EDDS header")
    count = struct.unpack_from("<I", data, 28)[0]
    chunks = [struct.unpack_from("<4sI", data, 128 + 8*i) for i in range(count)]
    if 128 + count*8 + sum(size for _, size in chunks) != len(data):
        raise ValueError("Unexpected mip sizes")
    codec, size = chunks[-1]
    buf = data[-size:]
    if codec == b"LZ4 ":
        total = struct.unpack_from("<I", buf)[0]
        offset = 4
        decoded = bytearray()
        while offset < len(buf):
            length = struct.unpack_from("<I", buf, offset)[0] & 0x7fffffff
            offset += 4
            append_block(decoded, buf[offset:offset+length], w*h*4)
            offset += length
        if offset != len(buf) or total != len(decoded):
            raise ValueError((texture,offset,len(buf),total,len(decoded),length))
        buf = decoded
    elif codec != b"COPY":
        raise ValueError(codec)
    if len(buf) != w*h*4:
        raise ValueError("Incomplete mip")
    rgba = bytearray(buf)
    rgba[0::4], rgba[2::4] = buf[2::4], buf[0::4]
    return rgba


sets = {}
registry = "TerjeSkills/config.cpp"
for path in re.findall(r'"([^"]+\.imageset)"', source(registry)):
    text = source(path)
    name = re.search(r'Name "(\w+)"', text)[1]
    texture = re.search(r'path "\{[^}]+\}([^"]+)"', text)[1]
    w, h = map(int, re.search(r"RefSize (\d+) (\d+)", text).groups())
    rgba = pixels(blob(texture), w, h)
    sprites = {}
    duplicates = {}
    for key, x, y, a, b in re.findall(r'Name "(\w+)"\s+Pos (\d+) (\d+)\s+Size (\d+) (\d+)', text):
        x, y, a, b = map(int, (x, y, a, b))
        if not (0 < a <= w-x and 0 < b <= h-y):
            raise ValueError(key)
        crop = b"".join(rgba[i:i+4*a] for i in range(4*(y*w+x), 4*((y+b)*w+x), 4*w))
        alpha = crop[3::4]
        record = dict(rect=[x, y, a, b], alpha=[min(alpha), max(alpha), len(set(alpha))],
                            rgbaSha256=digest(crop))
        if key in sprites:
            duplicates.setdefault(key, [sprites[key]]).append(record)
        else:
            sprites[key] = record
    for key in duplicates:
        del sprites[key]
    if len(sprites) + sum(map(len, duplicates.values())) != text.count("ImageSetDefClass") or name in sets:
        raise ValueError(path)
    sets[name] = dict(imageset=path, texture=texture, size=[w, h], sprites=sprites, ambiguous=duplicates)


def reference(item, field, path):
    ref = item[field]
    block = re.search(r'\bid\s*=\s*"' + re.escape(item["id"]) + r'";([^}]*)', source(path))
    if not block or not re.search(r'\b' + field + r'\s*=\s*"' + re.escape(ref) + '"', block[1]):
        raise ValueError((path, item["id"], ref))
    atlas, sprite = re.fullmatch(r"set:(\w+) image:(\w+)", ref).groups()
    if sprite not in sets[atlas]["sprites"]:
        raise ValueError(ref)
    return atlas + "/" + sprite


skills = {}
for skill in raw["skills"]:
    path = skill["path"]
    perks = {}
    for perk in skill["perks"]:
        config = perk.get("path", path)
        pair = {k: reference(perk, k+"Icon", config) for k in ("enabled", "disabled")}
        if config != path:
            pair.update(config=config, requires=perk["requires"])
        perks[perk["id"]] = pair
        if pair["enabled"].split("/")[1] != pair["disabled"].split("/")[1]:
            raise ValueError(pair)
    skills[skill["id"]] = dict(config=path, icon=reference(skill, "icon", path), perks=perks)

books = {}
core = "TerjeCore/config.cpp"
materials = list(dict.fromkeys(re.findall(r'"(DZ\\gear\\books\\Data\\[^"]+\.rvmat)"', source(core))))
for module in ("TerjeSkills", "TerjeMedicine"):
    folder = module + "/Books/"
    names = {r[0]: r[2] for r in csv.reader(source(folder+"stringtable.csv").splitlines()) if len(r) >= 3}
    config = folder+"config.cpp"
    for cls, body in re.findall(r"class (\w+): TerjeBookBase\s*\{(.*?)\n\s*\};", source(config), re.S):
        key = re.search(r'displayName="#(\w+)"', body)[1]
        skill = re.search(r'terjeSkillId="(\w+)"', body)[1]
        cover = re.search(r'hiddenSelectionsTextures\[\]=\{"([^"]+)"\}', body)[1].replace("\\", "/")
        if skill not in skills or cls in books or re.search(r"hiddenSelectionsMaterials|\bmodel\s*=", body):
            raise ValueError(cls)
        books[cls] = dict(skill=skill, displayName=names[key], config=config, cover=cover,
                          sha256=digest(blob(cover)))

if (len(sets), len(skills), sum(len(s["perks"]) for s in skills.values()), len(books)) != (5, 10, 121, 45):
    raise ValueError("Recheck coverage")
states = dict(
    icon={"active > 0": "enabled", "otherwise": "disabled", "tooltip": "enabled"},
    badge=dict(atlas="TerjePerkLevels_icon", zero="L_NONE", purchasedMax="L_MAX",
               other="L{min(purchased,10)}"),
    border=dict(atlas="TerjeSkillBorders_icon", prefix="ts_ui_perk_border",
                fullyActive="active == purchased and purchased > 0",
                index="2 * fullyActive + canUpgrade", reset="ts_ui_skill_reset"),
    highlight="canUpgrade",
    tooltipColors=dict(unpurchased="#a0a0a0", active="#61d77c", reducedOrInactive="#c63b40",
                       upgrade="#ffd700", requirements="#0094ff"))
paths = [core, registry] + [v[k] for v in sets.values() for k in ("imageset", "texture")]
paths += [s["config"] for s in skills.values()] + ["TerjeRadiation/config.cpp"]
paths += [m+"/Books/"+f for m in ("TerjeSkills", "TerjeMedicine") for f in ("config.cpp", "stringtable.csv")]
paths += ["TerjeSkills/Scripts/5_Mission/"+n+".c" for n in
          ("RightArea", "ItemManager", "TerjeSkillsContainer", "TerjeSkillWidget", "TerjeSkillTooltip", "TerjePerkTooltip")]
paths += ["TerjeSkills/Layouts/"+n+".layout" for n in
          ("TerjeBlankLayout", "TerjePerkLayout", "TerjeSkillLayout", "TerjeSkillTooltip", "TerjePerkTooltip")]
for atlas, keys in {
    "TerjePerkLevels_icon": ["L_NONE", "L_MAX"] + [f"L{i}" for i in range(1, 11)],
    "TerjeSkillBorders_icon": ["ts_ui_skill_reset"] + [f"ts_ui_perk_border{i}" for i in range(4)]
}.items():
    if set(keys) != sets[atlas]["sprites"].keys():
        raise ValueError(atlas)

result = dict(schema=1, commit=rev, repository=lock["repository"],
              sourceSha256={p: digest(blob(p)) for p in sorted(set(paths))},
              review="pending", publicationEligible=False, extraction="RGBA audit only, PNG pending",
              textureFormat="EDDS ENF1 BGRA8", sets=sets, skills=skills, states=states,
              bookBase=dict(chain=["TerjeBookBase", "ItemBook", "Book_Base"],
                            vanillaEvidence="local vanilla-config-index.json, build unpinned",
                            model="DZ/gear/books/Book_kniga.p3d", selection="camoGround",
                            damageMaterials=materials, materialOverride=None, extraction="cover hash only"),
              books=books)
target = ROOT/"data/skill-visuals.json"
if args.write:
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8", newline="\n")
elif result != read(target):
    raise SystemExit("Visual inventory drift")
print("Audited", len(skills), "skills and", len(books), "books at", rev)
