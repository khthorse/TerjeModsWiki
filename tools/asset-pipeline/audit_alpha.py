"""Private, read-only legacy render inspection except for one local Studio index."""
import hashlib
import io
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from material_alpha import glb_materials, paa_header


def transparent_pixels(data):
    """Independent BC1 selector count. Share only the PAA container and LZO reader."""
    import numpy as np
    from DZObjectBuilder.io.data_paa import PAA_File, lzo1x_decompress
    tex = PAA_File.read(io.BytesIO(data))
    mip = tex.mips[0]
    if tex.get_tagg("SWIZ") is not None:
        raise ValueError("swizzled BC1")
    blocks = mip.data_raw
    if mip.lzo_compressed:
        _, blocks = lzo1x_decompress(io.BufferedReader(io.BytesIO(blocks)), mip.width*mip.height//2)
    cells = np.frombuffer(blocks, dtype=[("a", "<u2"), ("b", "<u2"), ("bits", "<u4")])
    bits = cells["bits"][cells["a"] <= cells["b"]]
    return sum(int(np.count_nonzero(((bits >> shift) & 3) == 3)) for shift in range(0, 32, 2))


def candidates(report, materials, cache, gaps, revision):
    hits = []
    for t in report.get("texture_diagnostics", []):
        if t["colorspace"] != "sRGB":
            continue
        path = Path(t["resolved"])
        matched = [m for m in materials if m["mode"] == "OPAQUE" and
                   (m.get("image") or "").casefold() == path.stem.casefold()]
        if not matched:
            continue
        key = t["sha256"]
        if key not in cache:
            try:
                if not any(path.resolve().is_relative_to(root) for root in ("/vanilla", "/work/inputs")):
                    raise ValueError("outside texture roots")
                if not path.exists() and path.is_relative_to("/work/inputs", revision):
                    relative = path.relative_to("/work/inputs", revision)
                    data = subprocess.check_output(["git", "-C", "/work/upstream", "show",
                                                    f"{revision}:{relative}"])
                else:
                    data = path.read_bytes()
                if hashlib.sha256(data).hexdigest() != key:
                    raise ValueError("source changed")
                header = paa_header(data)
                cache[key] = None
                if header["format"] == "DXT1" and header["flags"] == 2:
                    count = transparent_pixels(data)
                    if count:
                        cache[key] = dict(header, zero=count)
            except (OSError, ValueError, subprocess.CalledProcessError) as exc:
                gaps.append(f"{path}: {exc}")
                cache[key] = None
        if cache[key]:
            hits.append(dict(cache[key], source=str(path), sha256=key, materials=matched))
    return hits


def audit(root):
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf8"))
    cache, gaps, found = {}, [], {}
    for job in manifest["results"]:
        directory = (root / job["output_rel"]).resolve()
        if not directory.is_relative_to(root):
            raise ValueError("invalid job directory")
        try:
            report = json.loads((directory / "render-report.json").read_text(encoding="utf8"))
            data = (directory / "model.glb").read_bytes()
            if not report.get("texture_diagnostics"):
                gaps.append(job["id"] + ": no texture evidence")
                continue
            hits = candidates(report, glb_materials(data), cache, gaps, root.name)
            if hits:
                found[job["id"]] = dict(model_fingerprint=hashlib.sha256(data).hexdigest(), hits=hits)
        except (OSError, KeyError, ValueError) as exc:
            gaps.append(f"{job['id']}: {exc}")
    index = dict(scanned=len(manifest["results"]), candidates=found, gaps=gaps)
    tmp = root / "alpha-audit.tmp"
    tmp.write_text(json.dumps(index, indent=2), encoding="utf8")
    tmp.replace(root / "alpha-audit.json")
    print("Alpha audit", index["scanned"], "candidates", len(found), "gaps", len(gaps))


if __name__ == "__main__":
    import addon_utils
    addon_utils.enable("DZObjectBuilder", default_set=True)
    revision = json.loads(Path("/wiki/research/source-lock.json").read_text())["commit"]
    audit(Path("/work/output/models") / revision)
