"""Extract exact original medicine atlas sprites inside the asset container."""
import subprocess
import re
import json
from pathlib import Path

def extract(rev, upstream):
    work = Path("/work/output/hud") / rev
    work.mkdir(parents=True, exist_ok=True)
    for name in ("icon_medicine.edds", "icon_medicine.imageset"):
        data = subprocess.check_output(["git","-C",str(upstream),"show",f"{rev}:TerjeMedicine/Textures/{name}"])
        (work / name).write_bytes(data)
    out = work / "sprites"
    subprocess.run(["imageset-packer","unpack",str(work/"icon_medicine.imageset"),str(work/"icon_medicine.edds"),"--output-dir",str(out),"--force"],check=True)
    catalog=json.loads(Path("/wiki/data/medical-icons.raw.json").read_text())
    names=[re.search(r"image:(\w+)$",i["asset"]).group(1) for i in catalog["entries"]]
    missing=[n for n in names if not (out/(n+".png")).is_file()]
    if missing: raise RuntimeError("Missing sprites: "+", ".join(missing))
    print("Extracted",len(list(out.glob("*.png"))),"sprites to",out)
    print("Review the PNGs before staging.")
