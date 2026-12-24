"""Read-only local browser interface for the existing research indexes."""
import argparse
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import sqlite3
from urllib.parse import parse_qs, urlsplit

from scripts import config_index as ci
from scripts import enforce_index as idx
from scripts import item_research as items

STATIC = Path(__file__).with_name("research_studio_ui")
QUALIFIED = re.compile(r"^[A-Za-z_][A-Za-z_0-9]*(?:\.[A-Za-z_][A-Za-z_0-9]*)*$")
SCOPE = "Static research candidates only. Game build, live settings, dispatch and availability are not verified."


class Studio:
    def __init__(self, script_db, config_db, snapshot, config_snapshot):
        self.script_path = ci.checked_path(script_db)
        self.config_path = ci.checked_path(config_db)
        self.snapshot = snapshot
        self.config_snapshot = config_snapshot
        with closing(self.script_db()) as db:
            self.pins = dict(db.execute("SELECT source,revision FROM sources WHERE snapshot=?", (snapshot,)))
            if not self.pins:
                raise ValueError("Unknown script snapshot: "+snapshot)
            self.data = items.datasets(self.pins)
            self.registrations = [r for target in ("AddAction","RemoveAction")
                                  for r in idx.references(db,snapshot,"call",target)]
        with closing(ci.connect(self.config_path,read_only=True)) as db:
            self.config_info = ci.info(db,config_snapshot)

    def script_db(self):
        db=sqlite3.connect(self.script_path.as_uri()+"?mode=ro",uri=True)
        db.row_factory=sqlite3.Row
        return db

    def info(self):
        return {"scope":SCOPE,"script_snapshot":self.snapshot,"source_revisions":self.pins,
                "config":self.config_info,"fixture_pin_matches":self.data["compatible"]}

    def search(self,query):
        if not query.strip():
            return {"matches":[]}
        with closing(ci.connect(self.config_path,read_only=True)) as db:
            rows=ci.search(db,self.config_snapshot,query,100)
        for row in rows:
            entry=self.data.get("catalogue",{}).get(row["item"],{})
            row["name"]=entry.get("name")
        return {"matches":rows,"limit":100}

    def item(self,name):
        if not items.IDENT.fullmatch(name):
            raise ValueError("Expected an exact item identifier")
        config=ci.read_records(self.config_path,self.config_snapshot,[name])
        with closing(self.script_db()) as db:
            packet=items.item_packet(db,self.snapshot,name,config,self.data,self.registrations)
        if not config and not packet["catalogue_entry"] and not packet["script_link"]["owners"]:
            raise LookupError("Item not found")
        return {"scope":SCOPE,"source_revisions":self.pins,"config_snapshot":self.config_snapshot,
                "summary":items.summary(packet),"evidence":packet}

    def script_class(self,name):
        if not QUALIFIED.fullmatch(name):
            raise ValueError("Expected a script class identifier")
        with closing(self.script_db()) as db:
            declarations=[r for r in idx.records(db,self.snapshot,"class",name=name.split(".")[-1])
                          if r["qualified"]==name]
            members=idx.records(db,self.snapshot,owner=name)
        if not declarations and not members:
            raise LookupError("Script class not indexed")
        return {"class":name,"declarations":declarations,"members":members}

    def method(self,owner,name):
        if not QUALIFIED.fullmatch(owner) or not items.IDENT.fullmatch(name):
            raise ValueError("Expected class and method identifiers")
        with closing(self.script_db()) as db:
            methods=idx.records(db,self.snapshot,"method",name=name,owner=owner,body=True)
            for m in methods:
                m["references"]=idx.method_refs(db,self.snapshot,m)
        if not methods:
            raise LookupError("Method not indexed")
        return {"owner":owner,"method":name,"declarations":methods}


def handler_for(studio):
    class Handler(BaseHTTPRequestHandler):
        def reply(self,status,body,content_type):
            self.send_response(status)
            self.send_header("Content-Type",content_type)
            self.send_header("Content-Length",str(len(body)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("X-Frame-Options","DENY")
            self.send_header("Referrer-Policy","no-referrer")
            self.send_header("Content-Security-Policy",
                             "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
                             "img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
            self.end_headers()
            self.wfile.write(body)

        def json_reply(self,status,data):
            self.reply(status,json.dumps(data,ensure_ascii=False).encode("utf8"),"application/json; charset=utf-8")

        def do_GET(self):
            # Only the explicit loopback origin is allowed. This also prevents
            # a DNS-rebinding Host from accessing the private evidence API.
            port=self.server.server_address[1]
            if self.headers.get("Host")!=f"127.0.0.1:{port}":
                self.json_reply(403,{"error":"Use the explicit 127.0.0.1 origin"})
                return
            if self.headers.get("Sec-Fetch-Site") in ("cross-site","same-site"):
                self.json_reply(403,{"error":"Cross-origin access denied"})
                return
            try:
                url=urlsplit(self.path)
                if url.scheme or url.netloc:
                    raise ValueError("Expected a relative request")
                static={"/":("index.html","text/html; charset=utf-8"),
                        "/studio.js":("studio.js","text/javascript; charset=utf-8"),
                        "/studio.css":("studio.css","text/css; charset=utf-8")}
                if url.path in static:
                    file,kind=static[url.path]
                    self.reply(200,(STATIC/file).read_bytes(),kind)
                    return
                params=parse_qs(url.query,max_num_fields=4,keep_blank_values=True)
                def param(key,default=None):
                    values=params.get(key,[default])
                    if len(values)!=1 or values[0] is None or len(values[0])>200:
                        raise ValueError("Invalid parameter: "+key)
                    return values[0]
                if url.path=="/api/info":
                    result=studio.info()
                elif url.path=="/api/search":
                    result=studio.search(param("q",""))
                elif url.path=="/api/item":
                    result=studio.item(param("id"))
                elif url.path=="/api/class":
                    result=studio.script_class(param("name"))
                elif url.path=="/api/method":
                    result=studio.method(param("owner"),param("name"))
                else:
                    raise LookupError("Unknown endpoint")
                self.json_reply(200,result)
            except ValueError as exc:
                self.json_reply(400,{"error":str(exc)})
            except LookupError as exc:
                self.json_reply(404,{"error":str(exc)})
            except (OSError,sqlite3.Error):
                self.log_error("Failed to read local research data")
                self.json_reply(500,{"error":"Local research data unavailable; check the terminal."})
    return Handler


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db",required=True,type=Path)
    parser.add_argument("--config-db",required=True,type=Path)
    parser.add_argument("--snapshot",default="locked-v2")
    parser.add_argument("--config-snapshot",default="local")
    parser.add_argument("--port",type=int,default=8770)
    args=parser.parse_args()
    if not 1024<=args.port<=65535:
        parser.error("Port must be between 1024 and 65535")
    studio=Studio(args.db,args.config_db,args.snapshot,args.config_snapshot)
    with ThreadingHTTPServer(("127.0.0.1",args.port),handler_for(studio)) as server:
        print(f"Research Studio: http://127.0.0.1:{args.port}",flush=True)
        print("Private read-only interface. Stop and restart after updating either snapshot.",flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__=="__main__":
    main()
