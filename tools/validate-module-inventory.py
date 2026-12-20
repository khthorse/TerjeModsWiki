"""Check W07 against a local upstream Git object database."""
import json
import re
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
db = json.loads((root / "data/module-inventory.json").read_text(encoding="utf8"))
rev = json.loads((root / "research/source-lock.json").read_text(encoding="utf8"))["commit"]


def git(*args):
    return subprocess.check_output(["git", "-C", sys.argv[1], *args]).decode("utf8")


def check(ok, label):
    if not ok:
        raise SystemExit(f"Inventory mismatch: {label}")


check(db["revision"] == rev, "source lock")
files = set(git("ls-tree", "-r", "--name-only", rev).splitlines())
modules = {m["path"]: m for m in db["modules"]}
rows = db["systems"]
check(set(modules) == {p.split("/")[0] for p in files if p.startswith("Terje")}, "modules")
check(set(modules) == {r["module"] for r in rows}, "coverage")
check(len(rows) == len({r["id"] for r in rows}), "duplicate IDs")
for name, module in modules.items():
    paths = {p for p in files if p.startswith(name + "/")}
    check(sum(p.endswith(".c") for p in paths) == module["scriptCount"], name)
    check(set(module["configuration"]) <= paths, name)
    patches = module["patches"]
    check({x["source"] for x in patches} == {p for p in paths if p.endswith("/config.cpp")}, name)
    for patch in patches:
        src = git("show", rev + ":" + patch["source"])
        symbol = re.search(r"CfgPatches\s*\{\s*class\s+(\w+)", src, re.I)
        addons = re.search(r"requiredAddons\s*\[\]\s*=\s*\{([^}]+)", src, re.I)
        check(symbol and symbol[1] == patch["patch"], patch["source"])
        check(addons and re.findall(r'"([^"]+)"', addons[1]) == patch["requires"], patch["source"])
for row in rows:
    check(row["sources"] and set(row["sources"]) <= files, row["id"])
    check(not row["coverage"] or (root / row["coverage"]).is_file(), row["id"])
for hook in db["selectedHooks"]:
    check(hook["source"] in files, hook["source"])
print(f"{len(modules)} modules, {len(rows)} assignments checked at {rev}")
