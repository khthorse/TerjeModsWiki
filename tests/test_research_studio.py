from contextlib import closing
import http.client
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from scripts import config_index as ci
from scripts import enforce_index as idx
from scripts import item_research as items
from scripts import research_studio as rs


class StudioTests(unittest.TestCase):
    def test_indexed_evidence_and_read_only_http(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            script_path=root/"scripts.sqlite"
            config_path=root/"config.sqlite"
            export=root/"config.json"
            with closing(idx.open_db(script_path)) as db:
                with db:
                    idx.cache_blob(db,"fixture",b'''
class ActionDig {}
class Tool { void SetActions() { AddAction(ActionDig); } }
class Knife extends Tool { override void SetActions() { super.SetActions(); } }
''')
                    db.execute("INSERT INTO sources VALUES(?,?,?,?)",("test","mod","rev",idx.VERSION))
                    db.execute("INSERT INTO files VALUES(?,?,?,?)",("test","mod","test.c","fixture"))
            export.write_text(json.dumps({"classes":{"CfgVehicles/Knife":{
                "chain":["CfgVehicles/Knife"],"complete":True,"properties":{}}}},
                indent=2,sort_keys=True),encoding="utf8")
            with closing(ci.connect(config_path)) as db:
                ci.import_snapshot(db,"test",export)
            data={"compatible":{},"recipes":{},"skills":{},"settings":[],"survival":{},
                  "catalogue":{"Knife":{"name":"Test knife"}}}
            with patch.object(items,"datasets",return_value=data):
                studio=rs.Studio(script_path,config_path,"test","test")
            self.assertEqual(studio.info()["config"]["root_records"],1)
            self.assertEqual(studio.search("knife")["matches"][0]["name"],"Test knife")
            packet=studio.item("Knife")
            self.assertEqual(packet["summary"]["inherited_action_candidates"],["ActionDig"])
            self.assertEqual(packet["summary"]["config"]["status"],"resolved_record")
            self.assertEqual(studio.script_class("Knife")["declarations"][0]["parent"],"Tool")
            self.assertIn("super.SetActions",studio.method("Knife","SetActions")["declarations"][0]["body"])
            with self.assertRaises(LookupError):
                studio.item("Missing")
            with self.assertRaises(ValueError):
                studio.item("../secret")
            with ThreadingHTTPServer(("127.0.0.1",0),rs.handler_for(studio)) as server:
                thread=threading.Thread(target=server.serve_forever,daemon=True)
                thread.start()
                try:
                    port=server.server_address[1]
                    def request(path,method="GET",headers=None):
                        with closing(http.client.HTTPConnection("127.0.0.1",port,timeout=5)) as conn:
                            conn.request(method,path,headers=headers or {})
                            res=conn.getresponse()
                            return res.status,dict(res.getheaders()),res.read()
                    status,headers,body=request("/")
                    self.assertEqual(status,200)
                    self.assertIn(b"Research Studio",body)
                    self.assertIn("default-src 'none'",headers["Content-Security-Policy"])
                    self.assertEqual(request("/studio.js")[0],200)
                    self.assertEqual(request("/api/item?id=Knife")[0],200)
                    self.assertEqual(request("/api/item?id=Missing")[0],404)
                    self.assertEqual(request("/api/item?id=Knife&id=Tool")[0],400)
                    self.assertEqual(request("/api/info",headers={"Host":"example.com"})[0],403)
                    self.assertEqual(request("/api/info",headers={"Sec-Fetch-Site":"cross-site"})[0],403)
                    self.assertEqual(request("/../config.json")[0],404)
                    self.assertEqual(request("/api/item?id=Knife",method="POST")[0],501)
                finally:
                    server.shutdown()
                    thread.join(timeout=5)
            with closing(studio.script_db()) as db:
                import sqlite3
                with self.assertRaises(sqlite3.OperationalError):
                    db.execute("DELETE FROM files")


if __name__=="__main__":
    unittest.main()
