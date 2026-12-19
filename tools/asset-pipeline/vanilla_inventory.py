"""Inventory local vanilla source files; no conversion, copying, or publication."""
import hashlib
import json
from pathlib import Path

ROOT = Path("/work/vanilla")
TARGETS = {
    "model": "painkillers2.p3d",
    "color_texture": "painkiller2_co.paa",
    "material": "painkiller2.rvmat",
}

def inspect():
    if not ROOT.is_dir():
        raise SystemExit("Private input missing: create work/vanilla and copy the relevant officially extracted medical files there.")
    records = []
    for role, name in TARGETS.items():
        matches = [p for p in ROOT.rglob("*") if p.is_file() and p.name.casefold() == name and p.resolve().is_relative_to(ROOT.resolve())]
        if len(matches) != 1:
            print(f"{role}: expected one {name}; found {len(matches)}")
            continue
        p = matches[0]
        data = p.read_bytes()
        row = {"role":role,"path":str(p.relative_to(ROOT)),"size":len(data),"header":data[:4].hex(),"sha256":hashlib.sha256(data).hexdigest()}
        records.append(row)
        print(f"{role}: {row['path']} ({len(data)} bytes), header {data[:4]!r}")
    report = {"class":"PainkillerTablets","origin":"private vanilla DayZ installation","publication":"not cleared","files":records}
    output = Path("/work/vanilla-inventory.json")
    output.write_text(json.dumps(report, indent=2)+"\n")
    if len(records) != len(TARGETS):
        raise SystemExit("Missing or ambiguous inputs; see inventory above.")
    print("VANILLA INVENTORY OK; local source files are not approved for redistribution.")
