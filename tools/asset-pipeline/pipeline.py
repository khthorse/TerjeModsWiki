"""Compatibility probe only; does not write to the wiki or publish."""
import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

WORK = Path("/work")
WIKI = Path("/wiki")
UPSTREAM = WORK / "upstream"
SOURCE = "https://github.com/TerjeBruoygard/TerjeMods"
MODEL = "TerjeMedicine/Pills/capsule.p3d"
TEXTURE = "TerjeMedicine/Pills/data/capsule_2_co.paa"

def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)

def git(*args, **kwargs):
    return run("git", "-C", str(UPSTREAM), *args, **kwargs)

def prepare():
    lock = json.loads((WIKI / "research/source-lock.json").read_text())
    if lock["repository"] != SOURCE:
        raise ValueError("Unexpected upstream repository")
    rev = lock["commit"]
    UPSTREAM.mkdir(parents=True, exist_ok=True)
    if not (UPSTREAM / ".git").exists():
        git("init", "-q")
    if subprocess.run(["git", "-C", str(UPSTREAM), "cat-file", "-e", rev + "^{commit}"],
                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
        git("fetch", "--depth=1", SOURCE + ".git", rev)
    return rev

def blender(*args):
    run("blender", "-b", "--factory-startup", "-t", os.environ.get("RENDER_THREADS", "4"),
        "--python-exit-code", "1", "--python", "/opt/pipeline/probe.py", "--", *map(str,args))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["doctor", "scan", "probe", "render", "vanilla-scan", "icons", "render-all", "gpu-doctor", "vanilla-probe"])
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--item", help="Render only the named item or appearance alias")
    parser.add_argument("--samples", type=int, default=128)
    parser.add_argument("--resolution", type=int, default=1024)
    args = parser.parse_args()
    (WORK / "home").mkdir(parents=True, exist_ok=True)
    if args.command == "doctor":
        run("blender", "--version")
        run("git", "--version")
        blender("doctor")
        return
    if args.command == "gpu-doctor":
        run("blender", "-b", "--factory-startup", "--python-exit-code", "1",
            "--python", "/opt/pipeline/gpu_support.py")
        return
    if args.command == "vanilla-probe":
        run("blender", "-b", "--factory-startup", "--python-exit-code", "1",
            "--python", "/opt/pipeline/vanilla_probe.py")
        return
    if args.command == "vanilla-scan":
        from vanilla_inventory import inspect
        inspect()
        return
    rev = prepare()
    if args.command == "icons":
        from hud_atlas import extract
        extract(rev, UPSTREAM)
        return
    if args.command == "render-all":
        from render_all import run as render_all
        render_all(rev, UPSTREAM, WIKI, WORK, args.dry_run, args.force, args.limit, args.samples, args.resolution, item=args.item)
        return
    if args.command == "scan":
        run("python3", str(WIKI / "scripts/asset_inventory.py"), "--upstream", str(UPSTREAM))
        return
    output = WORK / "output" / "codeine" / rev
    output.mkdir(parents=True, exist_ok=True)
    inputs = WORK / "inputs" / rev
    records = []
    sources = [MODEL, TEXTURE]
    if args.command == "render":
        sources += [
            "TerjeMedicine/Pills/data/capsule_1_co.paa",
            "TerjeMedicine/Pills/data/circle_1_co.paa",
            "TerjeMedicine/Pills/data/oval_1_co.paa",
            "TerjeMedicine/Pills/data/capsule.rvmat",
            "TerjeMedicine/Pills/data/capsule_nohq.paa",
            "TerjeMedicine/Pills/data/capsule_smdi.paa",
            "TerjeMedicine/Pills/data/circle.rvmat",
            "TerjeMedicine/Pills/data/circle_nohq.paa",
            "TerjeMedicine/Pills/data/circle_smdi.paa",
            "TerjeMedicine/Pills/data/oval.rvmat",
            "TerjeMedicine/Pills/data/oval_nohq.paa",
            "TerjeMedicine/Pills/data/oval_smdi.paa",
        ]
    for rel in sources:
        path = inputs / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        data = git("show", f"{rev}:{rel}", stdout=subprocess.PIPE).stdout
        if data.startswith(b"version https://git-lfs.github.com/spec/"):
            raise ValueError(f"Missing Git LFS object: {rel}")
        path.write_bytes(data)
        records.append({"path":rel,"bytes":len(data),"header":data[:4].hex(),
                        "sha256":hashlib.sha256(data).hexdigest()})
        print(rel, data[:4], len(data))
    (output / "inputs.json").write_text(json.dumps({"revision":rev,"class":"TerjePillsPainkillerTablets","inputs":records},indent=2)+"\n")
    blender(args.command, inputs / MODEL, inputs / TEXTURE, output)

if __name__ == "__main__":
    main()
