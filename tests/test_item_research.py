import json
from pathlib import Path
import tempfile
import unittest

from scripts import enforce_index as idx
from scripts import item_research as items


def record(path, parent=None, properties=None):
    return {"parent":parent, "chain":[path]+(["CfgVehicles/"+parent] if parent else []),
            "complete":True,"declarations":[],"properties":properties or {}}


class ItemEvidenceTests(unittest.TestCase):
    def test_streaming_config_selection_and_case_collision(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"config.json"
            hp={"value":45,"status":"explicit","inherited":False,
                "declaring":"CfgVehicles/Knife/DamageSystem/GlobalHealth/Health",
                "history":[{"source":"vanilla/test.cpp","line":12,"op":"=","value":45}]}
            classes={
                "CfgVehicles/Knife":record("CfgVehicles/Knife","Tool"),
                "CfgVehicles/Knife/DamageSystem/GlobalHealth/Health":
                    record("CfgVehicles/Knife/DamageSystem/GlobalHealth/Health",properties={"hitpoints":hp}),
                "CfgVehicles/KnifeOther":record("CfgVehicles/KnifeOther"),
                "cfgVehicles/Other":record("cfgVehicles/Other"),
                "CfgVehicles/Other":record("CfgVehicles/Other"),
            }
            path.write_text(json.dumps({"schema":1,"classes":classes},indent=2,sort_keys=True),encoding="utf-8")
            selected=items.read_config_classes(path,["Knife","Other","knife"])
            self.assertNotIn("CfgVehicles/KnifeOther",selected)
            cfg=items.config_evidence(selected,"Knife")
            self.assertEqual(items.cfg_ancestors(cfg),["Tool"])
            props=items.compact_config(cfg)["properties"]
            self.assertEqual(props["DamageSystem/GlobalHealth/Health/hitpoints"]["value"],45)
            self.assertEqual(props["DamageSystem/GlobalHealth/Health/hitpoints"]["last_declaration"]["line"],12)
            self.assertEqual(items.config_evidence(selected,"Other")["status"],"ambiguous")
            self.assertEqual(items.config_evidence(selected,"knife")["status"],"not_found")
            path.write_text('{"classes":{}}',encoding="utf-8")
            with self.assertRaises(ValueError):
                items.read_config_classes(path,["Knife"])

    def test_recipe_role_and_parent_output_exclusion(self):
        recipes={
            "Exact":{"state":"registered","inputs":[["Knife"],["Stick"]],"tools":["Knife"],"outputs":["Hook"]},
            "Parent":{"state":"registered","inputs":[["Tool"]],"tools":["Tool"],"outputs":[]},
            "ParentOutput":{"inputs":[],"outputs":["Tool"]},
            "Output":{"inputs":[],"outputs":["Knife"]},
        }
        matches=items.recipe_candidates(recipes,"Knife",["Tool"])
        self.assertEqual([r["recipe"] for r in matches],["Exact","Output","Parent"])
        self.assertTrue(all(m["relation"]=="exact" for m in matches[0]["matches"]))
        self.assertTrue(all(m["relation"]=="config_ancestor_candidate" for m in matches[-1]["matches"]))
        self.assertEqual(matches[1]["matches"][0]["role"],"outputs")

    def test_packet_keeps_config_and_script_ancestry_separate(self):
        with tempfile.TemporaryDirectory() as temp:
            db=idx.open_db(Path(temp)/"index.sqlite")
            try:
                source=b'''
class ActionBase {}
class ScriptBase { void SetActions() { AddAction(ActionBase); AddAction(actionName); } }
class Tool extends ScriptBase
{
    override void SetActions() { super.SetActions(); AddAction(ActionDig); RemoveAction(ActionBase); }
}
class ActionDig { void Do() { GetTerjeSettingInt(TerjeSettingsCollection.DIG); } }
class CraftHook { void Do() { player.GetTerjeSkills().GetPerkValue("fish","craftsman",x); } }
'''
                with db:
                    idx.cache_blob(db,"fixture",source)
                    db.execute("INSERT INTO sources VALUES(?,?,?,?)",("test","mod","rev",idx.VERSION))
                    db.execute("INSERT INTO files VALUES(?,?,?,?)",("test","mod","test.c","fixture"))
                config={"CfgVehicles/Knife":record("CfgVehicles/Knife","Tool")}
                data={"recipes":{"CraftHook":{"inputs":[["Knife"]],"outputs":["Hook"]}},
                      "skills":{"fish:craftsman":{"id":"craftsman"}},
                      "settings":[{"symbol":"DIG","default":1}],"survival":{}}
                refs=[r for target in ("AddAction","RemoveAction") for r in idx.references(db,"test","call",target)]
                packet=items.item_packet(db,"test","Knife",config,data,refs)
                self.assertEqual(packet["script_link"]["status"],"config_ancestor_candidate")
                self.assertEqual(packet["script_link"]["linked_class"],"Tool")
                self.assertEqual(set(packet["script_link"]["owners"]),{"Tool","ScriptBase"})
                self.assertEqual(items.cfg_ancestors(packet["config"]),["Tool"])
                self.assertEqual(len(packet["actions"]),4)
                self.assertEqual(items.summary(packet)["unresolved_action_arguments"],["actionName"])
                self.assertEqual(items.summary(packet)["direct_action_candidates"],["ActionDig"])
                self.assertEqual(items.summary(packet)["inherited_action_candidates"],["ActionBase"])
                self.assertEqual(packet["script_link"]["inheritance_edges"],[{"child":"Tool","parent":"ScriptBase"}])
                self.assertTrue(any(r["target"]=="RemoveAction" for r in packet["actions"]))
                self.assertEqual(packet["setting_candidates"],[{"symbol":"DIG","default":1}])
                self.assertIn("fish:craftsman",packet["perk_candidates"])
                self.assertEqual(items.summary(packet)["exact_recipe_candidates"],1)
            finally:
                db.close()


if __name__=="__main__":
    unittest.main()
