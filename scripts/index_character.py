"""Rebuild the W23 source index from committed blobs, ignoring local edits."""
import json
import re
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
lock = json.loads((root / "research/source-lock.json").read_text())
revision = lock["commit"]


def git(*args):
    return subprocess.check_output(["git", "-C", sys.argv[1], *args]).decode("utf-8-sig")


files = git("ls-tree", "-r", "--name-only", revision, "TerjeStartScreen").splitlines()
scripts = {}
settings = {}
examples = {}
for path in files:
    if path.endswith(".c"):
        lines = git("show", revision + ":" + path).splitlines()
        symbols = {}
        for number, line in enumerate(lines, 1):
            method = re.match(r"^\t(?:\w+ )+([\w]+)\(", line)
            if method:
                symbols.setdefault(method[1], []).append(number)
            setting = re.search(r'(STARTSCREEN_\w+) = RegisterSetting\w+\("(StartScreen\.\w+)".*, (.*), (?:true|false)\);', line)
            if setting:
                settings[setting[2]] = dict(default=json.loads(setting[3]), symbol=setting[1], line=number)
        scripts[path] = symbols
    elif "/Templates/" in path and path.endswith(".xml"):
        # Terje templates allow bare ampersands in labels. Read only option IDs.
        xml = re.sub(r"<!--.*?-->", "", git("show", revision + ":" + path), flags=re.S)
        ids = re.findall(r'<(?:Face|Loadout|Respawn)\s+(?:id|classname)="([^"]+)"', xml)
        if ids:
            examples[path] = ids

registry = "TerjeCore/Scripts/4_World/Classes/TerjeConditions/TerjePlayerConditions.c"
conditions = {}
for number, line in enumerate(git("show", revision + ":" + registry).splitlines(), 1):
    match = re.search(r'RegisterCondition\("(\w+)",\s+(\w+)\)', line)
    if match:
        conditions[match[1]] = dict(symbol=match[2], line=number,
                                    path=str(Path(registry).with_name(match[2] + ".c")))

index = dict(conditionRegistry=registry, conditions=conditions, commit=revision, status="verified source inventory", scripts=scripts,
             settingsPath=next(p for p in scripts if p.endswith("/TerjeSettingsCollection.c")),
             settings=settings, templateExamples=examples,
             resources=[p for p in files if p not in scripts])
(root / "data/start-screen.raw.json").write_text(json.dumps(index, indent=2) + "\n")
