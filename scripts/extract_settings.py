"""Rebuild the two disjoint parts of the pinned TerjeSettings catalog."""
import argparse
import io
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
CALL = re.compile(r'RegisterSetting(Bool|Int|Float|String)\("([^"]+)", "([^"]+)", "(.*)", (.+), (true|false)\)')
FUNCTION = re.compile(r'^\s*(?:(?:override|static|private|protected|proto|ref)\s+)*\w+[<>\w, ]*?\s+(\w+)\s*\(')


def registrations(line, skills):
    symbol = re.match(r'\s*(\w+)(?:\s*=|\.Set\()', line)
    if not symbol:
        raise ValueError(line)
    dynamic = '.GetId()' in line
    for skill in skills if dynamic else [None]:
        for perk in skill["perks"] if 'perk.GetId()' in line else [None]:
            if (skill and not skill["enabled"]) or (perk and not perk["enabled"]):
                continue
            expanded = line
            for token, item in [(r'skill_\d', skill), ('perk', perk)]:
                if item:
                    expanded = re.sub(r'" \+ ' + token + r'\.GetId\(\)(?: \+ "|(?=,))',
                                      lambda m: item["id"] + ('"' if m[0].endswith(')') else ''), expanded)
            match = CALL.search(expanded)
            if not match:
                raise ValueError(expanded)
            kind, key, category, description, value, flag = match.groups()
            row = dict(id=key, symbol=symbol[1], type=kind, default=json.loads(value),
                       description=description, registration_flag=flag == 'true', category=category)
            if skill:
                row.update(skill=skill["id"], provider=skill["category"])
            if perk:
                row["perk"] = perk["id"]
            yield row


def extract(files, skills):
    entries = {}
    uses = defaultdict(list)
    for path, source in files:
        function = None
        lines = source.splitlines() + [""]
        for number, raw in enumerate(lines[:-1], 1):
            line = raw.strip()
            if line.startswith('//'):
                continue
            match = FUNCTION.match(line)
            if match and lines[number].strip() == "{" and not line.startswith(('return ', 'else ', 'if ')):
                function = match[1]
            location = dict(path=path, line=number, function=function)
            if re.search(r'RegisterSetting\w+\(', line) and not line.startswith('protected int '):
                for row in registrations(line, skills):
                    if row["id"] in entries:
                        raise ValueError("Duplicate " + row["id"])
                    row.update(module=path.split('/')[0], file=row["category"] + ".cfg",
                               evidence=dict(status="raw_config", **location))
                    entries[row["id"]] = row
            for symbol in re.findall(r'TerjeSettingsCollection\.(\w+)', line.split('//')[0]):
                uses[symbol].append(location)
    for row in entries.values():
        row["references"] = uses[row["symbol"]]
    return entries


def changes(old, new):
    for key in sorted(old.keys() | new.keys()):
        if key not in old or key not in new:
            yield key, "added" if key in new else "removed"
        elif old[key] != new[key]:
            yield key, sorted(k for k in old[key].keys() | new[key].keys()
                              if old[key].get(k) != new[key].get(k))


def committed_scripts(checkout, commit):
    """Read the locked tree in Git order, independent of index flags and worktree filters."""
    git = ['git', '-C', checkout]
    tree = subprocess.check_output([*git, 'ls-tree', '-rz', commit])
    scripts = []
    for entry in tree.split(b'\0'):
        if entry.endswith(b'.c'):
            metadata, path = entry.split(b'\t', 1)
            scripts.append((metadata.split()[-1], path.decode()))

    # Batch the blobs so regeneration needs only one cat-file process.
    request = b''.join(oid + b'\n' for oid, _ in scripts)
    blobs = io.BytesIO(subprocess.check_output([*git, 'cat-file', '--batch'], input=request))
    for oid, path in scripts:
        actual, kind, size = blobs.readline().split()
        if actual != oid or kind != b'blob':
            raise ValueError(f'Unexpected Git object for {path}')
        source = blobs.read(int(size))
        if blobs.read(1) != b'\n':
            raise ValueError(f'Incomplete Git object for {path}')
        yield path, source.decode('utf-8-sig')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    lock = json.loads((ROOT / 'research/source-lock.json').read_text())
    skills = json.loads((DATA / 'skills.raw.json').read_text())

    def git(*args):
        return subprocess.check_output(['git', '-C', checkout, *args]).decode().strip()

    checkout = args.checkout.resolve()
    if git('rev-parse', 'HEAD') != lock['commit'] or skills['commit'] != lock['commit']:
        parser.error('Revision mismatch')
    if git('status', '--porcelain', '--', '*.c'):
        parser.error('Dirty script tree')
    rows = extract(committed_scripts(checkout, lock['commit']), skills['skills'])
    stale = False
    for medicine, name in enumerate(['server', 'medicine']):
        target = DATA / f'{name}-settings.raw.json'
        subset = {k: v for k, v in rows.items() if (v['module'] == 'TerjeMedicine') == medicine}
        doc = dict(source={k: lock[k] for k in ('repository', 'commit')},
                   scope='Raw registrations. registration_flag means serverSideOnly. References are lexical candidates.',
                   entries=list(subset.values()))
        content = json.dumps(doc, indent=2, ensure_ascii=False) + '\n'
        print(name, len(subset))
        if not target.exists() or target.read_text() != content:
            stale = True
            old = json.loads(target.read_text())['entries'] if target.exists() else []
            for change in changes({v['id']: v for v in old}, subset):
                print(*change)
            if not args.check:
                target.write_text(content)
    return int(stale and args.check)


if __name__ == '__main__':
    raise SystemExit(main())
