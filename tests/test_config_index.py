import json
from pathlib import Path
import tempfile
import unittest

from scripts import config_index as ci
from scripts import item_research as items


class ConfigIndexTests(unittest.TestCase):
    def test_import_reuse_search_and_atomic_replacement(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            path=root/"export.json"
            database=root/"config.sqlite"
            def record(key, hp):
                return {"chain":[key],"complete":True,"properties":{
                    "hitpoints":{"value":hp,"status":"explicit","history":[]}}}
            classes={
                "CfgVehicles/Knife":record("CfgVehicles/Knife",45),
                "CfgVehicles/Knife/DamageSystem/GlobalHealth/Health":
                    record("CfgVehicles/Knife/DamageSystem/GlobalHealth/Health",45),
                "CfgVehicles/KnifeOther":record("CfgVehicles/KnifeOther",10),
                "cfgVehicles/Knife":record("cfgVehicles/Knife",20),
                "CfgWeapons/Test":record("CfgWeapons/Test",10),
            }
            def write():
                path.write_text(json.dumps({"schema":1,"classes":classes},indent=2,sort_keys=True),
                                encoding="utf8")
            write()
            db=ci.connect(database)
            try:
                first=ci.import_snapshot(db,"local",path)
                self.assertEqual(first,{"snapshot":"local","records":4,"root_records":3,"reused":False})
                self.assertTrue(ci.import_snapshot(db,"local",path)["reused"])
                self.assertEqual(len(ci.search(db,"local","KNIFE")),3)
                self.assertEqual(ci.search(db,"local","%"),[])
                direct=items.read_config_classes(path,["Knife"])
                self.assertEqual(ci.read_records(database,"local",["Knife"]),direct)
                self.assertEqual(items.config_evidence(direct,"Knife")["status"],"ambiguous")
                self.assertEqual(ci.read_records(database,"local",["knife"]),{})
                classes.pop("cfgVehicles/Knife")
                write()
                self.assertFalse(ci.import_snapshot(db,"local",path)["reused"])
                selected=ci.read_records(database,"local",["Knife"])
                self.assertEqual(items.config_evidence(selected,"Knife")["status"],"resolved_record")
                self.assertEqual(ci.info(db,"local")["root_records"],2)
                # A corrupt replacement must not destroy the previous snapshot.
                path.write_text('{"bad":true}',encoding="utf8")
                with self.assertRaises(ValueError):
                    ci.import_snapshot(db,"local",path)
                self.assertEqual(ci.read_records(database,"local",["Knife"]),selected)
                with self.assertRaises(ValueError):
                    ci.read_records(database,"missing",["Knife"])
            finally:
                db.close()
