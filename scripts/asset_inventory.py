"""Inspect pinned upstream model formats without modifying either repository."""
import argparse
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--upstream", type=Path, required=True)
    parser.add_argument("--fetch", action="store_true", help="Fetch the pinned revision from the upstream origin")
    args = parser.parse_args()
    lock = json.loads((ROOT / "research/source-lock.json").read_text())
    rev = lock["commit"]
    if args.fetch:
        subprocess.run(["git", "-C", str(args.upstream), "fetch", "--depth=1", lock["repository"] + ".git", rev], check=True)
    git(args.upstream, "cat-file", "-e", rev + "^{commit}")
    paths = git(args.upstream, "ls-tree", "-r", "--name-only", rev).decode().splitlines()
    print("Revision:", rev)
    models = [p for p in paths if p.startswith("TerjeMedicine/") and p.lower().endswith(".p3d")]
    for path in models:
        data = git(args.upstream, "show", f"{rev}:{path}")
        print(f"{path}: {data[:4]!r}, {len(data)} bytes")
    print(f"{len(models)} medical models; no conversions attempted.")
    for path in paths:
        if path.startswith("TerjeMedicine/Textures/") and path.lower().endswith((".edds", ".imageset")):
            print("HUD:", path)


if __name__ == "__main__":
    main()
