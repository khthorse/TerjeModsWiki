"""Audit W12 against the private pipeline Git cache. No staging or publishing."""
import argparse
import csv
import hashlib
import html
import zlib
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
mode = parser.add_mutually_exclusive_group()
mode.add_argument("--extract", action="store_true", help="Write private PNG review candidates")
mode.add_argument("--approve", action="store_true", help="Stage exact previously reviewed PNG candidates")
args = parser.parse_args()
if args.write and (args.extract or args.approve):
    parser.error("--write cannot be combined with extraction or approval")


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
            raise ValueError(("Invalid mip block",offset,len(buf),total,len(decoded),length))
        buf = decoded
    elif codec != b"COPY":
        raise ValueError(codec)
    if len(buf) != w*h*4:
        raise ValueError("Incomplete mip")
    rgba = bytearray(buf)
    rgba[0::4], rgba[2::4] = buf[2::4], buf[0::4]
    return rgba


crops = {}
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
        crops[name + "/" + key] = (a, b, crop)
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
# Publication is separate from the audited source inventory, so re-auditing
# cannot discard approvals or silently change verified source records.
def png(w, h, rgba):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    scan = b"".join(b"\x00" + rgba[y*w*4:(y+1)*w*4] for y in range(h))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w,h,8,6,0,0,0)) + chunk(b"IDAT", zlib.compress(scan,9)) + chunk(b"IEND",b"")

existing = read(target)
publication = existing.pop("publication", None)
if args.write:
    if publication and existing == result:
        result["publication"] = publication
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8", newline="\n")
elif result != existing:
    raise SystemExit("Visual inventory drift; review source changes before extracting")

if args.extract or args.approve:
    refs = {s["icon"] for s in skills.values()}
    refs.update(p[k] for s in skills.values() for p in s["perks"].values() for k in ("enabled","disabled"))
    for atlas in ("TerjePerkLevels_icon","TerjeSkillBorders_icon"):
        refs.update(atlas+"/"+key for key in sets[atlas]["sprites"])
    review = Path(__file__).parent / "work/output/skill-icons" / rev
    manifest = {}
    pending = []
    cards = []
    for ref in sorted(refs):
        atlas, sprite = ref.split("/")
        record = sets[atlas]["sprites"][sprite]
        w,h,rgba = crops[ref]
        if digest(rgba) != record["rgbaSha256"]:
            raise ValueError("Crop differs from W12: "+ref)
        data = png(w,h,rgba)
        rel = ref+".png"
        candidate = review / rel
        if args.extract:
            candidate.parent.mkdir(parents=True, exist_ok=True)
            candidate.write_bytes(data)
        else:
            if candidate.read_bytes() != data:
                raise ValueError("Review candidate missing or changed: "+ref)
            dest = "assets/icons/skills/"+rel
            pending.append((ROOT/dest,data))
            manifest[ref] = dict(path=dest,width=w,height=h,sha256=digest(data),rgbaSha256=record["rgbaSha256"])
        cards.append('<figure><img src="'+html.escape(rel)+'" alt=""><figcaption>'+html.escape(ref)+'</figcaption></figure>')
    if args.extract:
        (review/"index.html").write_text('<!doctype html><meta charset="utf-8"><title>Skill icon review</title><style>body{background:#222;color:#eee;font:13px system-ui}main{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:8px}figure{margin:0;padding:8px;border:1px solid #666;text-align:center;overflow-wrap:anywhere}img{width:100px;height:100px;object-fit:contain}</style><h1>Original skill sprites — review before approval</h1><main>'+"".join(cards)+'</main>',encoding="utf-8")
        print("Review",len(refs),"sprites:",review/"index.html")
    else:
        policy = read("tools/asset-pipeline/release-policy.json")
        if not any(r["prefix"].casefold()=="terjeskills/" and r.get("allow_preview") is True for r in policy["sources"]):
            raise ValueError("TerjeSkills preview authorization missing")
        for dest,data in pending:
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(data)
        result["publication"] = dict(revision=rev,review="maintainer approved exact PNG candidates",sprites=manifest)
        target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print("Staged",len(manifest),"sprites; commit reviewed assets and inventory.")

print("Audited", len(skills), "skills and", len(books), "books at", rev)
