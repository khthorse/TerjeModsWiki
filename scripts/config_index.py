"""Persistent local projection of resolved CfgVehicles records; no config re-resolution."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import zlib

from scripts import enforce_index as idx
from scripts.item_research import iter_config_classes

VERSION = 1
SCHEMA = """
CREATE TABLE IF NOT EXISTS config_snapshots(
 name TEXT PRIMARY KEY, version INTEGER NOT NULL, fingerprint TEXT NOT NULL,
 records INTEGER NOT NULL, root_records INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS config_records(
 snapshot TEXT NOT NULL, path TEXT NOT NULL, item TEXT NOT NULL,
 root_record INTEGER NOT NULL, payload BLOB NOT NULL,
 PRIMARY KEY(snapshot,path)
);
CREATE INDEX IF NOT EXISTS config_item ON config_records(snapshot,item);
CREATE INDEX IF NOT EXISTS config_root ON config_records(snapshot,root_record,item);
"""


def checked_path(path):
    path = Path(path).resolve()
    if path.is_relative_to(idx.ROOT) or path.suffix.lower() not in (".sqlite",".sqlite3",".db"):
        raise ValueError("Keep the private config database outside the wiki checkout")
    return path


def connect(path, read_only=False):
    path = checked_path(path)
    if read_only:
        db = sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)
    else:
        path.parent.mkdir(parents=True,exist_ok=True)
        db = sqlite3.connect(path)
        db.executescript(SCHEMA)
    db.row_factory=sqlite3.Row
    return db


def fingerprint(path):
    with open(path,"rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def import_snapshot(db,name,path):
    """Replace a named snapshot atomically. Source must stay unchanged during import."""
    path=Path(path).resolve()
    initial=path.stat()
    digest=fingerprint(path)
    before=db.execute("SELECT * FROM config_snapshots WHERE name=?",(name,)).fetchone()
    if before and before["version"]==VERSION and before["fingerprint"]==digest:
        return {"snapshot":name,"records":before["records"],"root_records":before["root_records"],
                "reused":True}
    total=roots=0
    with db:
        db.execute("DELETE FROM config_records WHERE snapshot=?",(name,))
        batch=[]
        for key,row in iter_config_classes(path):
            parts=key.split("/")
            root=int(len(parts)==2)
            if not isinstance(row.get("properties"),dict) or not isinstance(row.get("chain"),list):
                raise ValueError("Invalid resolved record: "+key)
            payload=zlib.compress(json.dumps(row,ensure_ascii=False,separators=(",",":")).encode("utf8"),3)
            batch.append((name,key,parts[1],root,payload))
            total+=1
            roots+=root
            if len(batch)>=500:
                db.executemany("INSERT INTO config_records VALUES(?,?,?,?,?)",batch)
                batch.clear()
        db.executemany("INSERT INTO config_records VALUES(?,?,?,?,?)",batch)
        final=path.stat()
        if (initial.st_size,initial.st_mtime_ns)!=(final.st_size,final.st_mtime_ns) or fingerprint(path)!=digest:
            raise ValueError("Config export changed during import; previous snapshot preserved")
        if not roots:
            raise ValueError("No CfgVehicles root records in export")
        db.execute("INSERT OR REPLACE INTO config_snapshots VALUES(?,?,?,?,?)",
                   (name,VERSION,digest,total,roots))
    return {"snapshot":name,"records":total,"root_records":roots,"reused":False}


def info(db,name):
    row=db.execute("SELECT name,version,records,root_records FROM config_snapshots WHERE name=?",(name,)).fetchone()
    if not row:
        raise ValueError("Unknown config snapshot: "+name)
    if row["version"]!=VERSION:
        raise ValueError("Config projection version changed; reimport the snapshot")
    return dict(row)


def read_records(path,name,items):
    db=connect(path,read_only=True)
    try:
        info(db,name)
        records={}
        for item in dict.fromkeys(items):
            for row in db.execute("SELECT path,payload FROM config_records WHERE snapshot=? AND item=? ORDER BY path",(name,item)):
                records[row["path"]]=json.loads(zlib.decompress(row["payload"]).decode("utf8"))
        return records
    finally:
        db.close()


def search(db,name,query,limit=50):
    info(db,name)
    # Literal substring, not a LIKE wildcard or SQL expression. Keep class case.
    return [dict(row) for row in db.execute(
        "SELECT item,path FROM config_records WHERE snapshot=? AND root_record=1 "
        "AND instr(lower(item),lower(?))>0 ORDER BY item,path LIMIT ?",
        (name,query,max(1,min(limit,500))))]


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--db",required=True,type=Path)
    commands=cli.add_subparsers(dest="command",required=True)
    p=commands.add_parser("import")
    p.add_argument("--snapshot",default="local")
    p.add_argument("--config",required=True,type=Path)
    p=commands.add_parser("summary")
    p.add_argument("--snapshot",default="local")
    p=commands.add_parser("search")
    p.add_argument("--snapshot",default="local")
    p.add_argument("query")
    p.add_argument("--limit",type=int,default=50)
    args=cli.parse_args()
    db=connect(args.db,read_only=args.command!="import")
    try:
        if args.command=="import":
            result=import_snapshot(db,args.snapshot,args.config)
        elif args.command=="summary":
            result=info(db,args.snapshot)
        else:
            result={"snapshot":args.snapshot,"matches":search(db,args.snapshot,args.query,args.limit)}
        print(json.dumps(result,ensure_ascii=False,indent=2))
    finally:
        db.close()


if __name__=="__main__":
    main()
