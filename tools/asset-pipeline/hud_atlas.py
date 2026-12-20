"""Extract exact original medicine and radiation atlas sprites."""
import subprocess
from pathlib import Path

EXTRA = {
    "TerjeMedicine": [f"tm_{kind}_{i}" for kind in ("mind", "sleeping") for i in range(5)],
    "TerjeRadiation": ["tr_rad_sickness", "tr_antirad"],
}

def extract(rev, upstream):
    work = Path("/work/output/hud") / rev
    work.mkdir(parents=True, exist_ok=True)
    for module, stem in (("TerjeMedicine", "icon_medicine"), ("TerjeRadiation", "icon_radiation")):
        for suffix in (".edds", ".imageset"):
            name = stem + suffix
            data = subprocess.check_output(["git", "-C", str(upstream), "show", f"{rev}:{module}/Textures/{name}"])
            (work / name).write_bytes(data)
        out = work / ("sprites" if module == "TerjeMedicine" else "radiation-sprites")
        subprocess.run(["imageset-packer", "unpack", str(work/(stem+".imageset")), str(work/(stem+".edds")), "--output-dir", str(out), "--force"], check=True)
        missing = [n for n in EXTRA[module] if not (out/(n+".png")).is_file()]
        if missing:
            raise RuntimeError("Missing sprites: " + ", ".join(missing))
        print("Extracted", len(list(out.glob("*.png"))), "sprites to", out)
    print("Review the PNGs before staging.")
