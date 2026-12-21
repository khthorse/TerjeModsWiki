"""Synthetic fixtures only. Never redistribute game data."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from config_snapshot import compare, snapshot


BASE = """
class CfgPatches {class Core {requiredAddons[]={};};};
#define SIZE 2
class CfgVehicles {
    class Can {
        scope=0;
        itemSize[]={1,SIZE};
        slots[]={"a","b"};
        weight=1+SIZE*3;
        class Nutrition {water=90; energy=50;};
    };
};
"""
MOD = """
class CfgPatches {class Drinks {requiredAddons[]={"Core"};};};
class CfgVehicles {
    class Can;
    #include "items.hpp"
};
"""
HEADER = r'''
class Drink: Can {
    scope=2;
    displayName="#STR_FAKE";
    descriptionShort="say ""hello"" // test";
    model="\example\can.p3d";
    slots[]-={"b"};
    slots[]+={"c"};
    class Nutrition: Nutrition {energy=(4+2)/2;};
};
class Drink {weight=-1.5e1;};
class Red: Drink {};
'''


class ConfigTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.write("z.cpp", BASE)
        self.write("a.cpp", MOD)
        self.write("items.hpp", HEADER)
        self.src = dict(id="fixture", root=self.root, files=["a.cpp", "z.cpp"], revision="1")

    def write(self, name, body):
        (self.root / name).write_text(body, encoding="utf8")

    def test_addons_and_history(self):
        r = snapshot([self.src], {"Drink": {"weight": "mock callback"}})
        self.assertEqual(r["issues"], [])
        self.assertEqual(r["order"], ["fixture/z.cpp", "fixture/a.cpp"])
        self.assertEqual(r["forwards"][0]["owner"], "CfgVehicles.Can")
        d = r["classes"]["Drink"]
        self.assertEqual(d["runtimeModified"]["weight"], "mock callback")
        p = d["properties"]
        self.assertEqual(p["slots"]["value"], ["a", "c"])
        self.assertEqual(p["slots"]["status"], "overridden")
        self.assertEqual(len(p["slots"]["history"]), 3)
        self.assertEqual(p["weight"]["value"], -15)
        self.assertEqual(p["itemSize"]["value"], [1, 2])
        self.assertEqual(p["displayName"]["value"], "#STR_FAKE")
        self.assertEqual(p["descriptionShort"]["value"], 'say "hello" // test')
        self.assertTrue(p["weight"]["history"][-1]["at"].startswith("items.hpp:"))
        self.assertEqual(r["classes"]["Can"]["properties"]["weight"]["value"], 7)
        n = r["classes"]["Red"]["children"]["Nutrition"]["properties"]
        self.assertEqual(n["energy"]["value"], 3)
        self.assertEqual(n["water"]["status"], "inherited")
        self.assertEqual(n["water"]["value"], 90)

    def test_ambiguity_and_explicit_override(self):
        self.write("patch.cpp", "class CfgVehicles {class Can {weight=9;};};")
        patch = dict(self.src, id="server", files=["patch.cpp"])
        r = snapshot([self.src, patch])
        self.assertIn("ambiguous order", str(r["issues"]))
        self.assertIsNone(r["classes"]["Can"]["properties"]["weight"]["value"])
        patch["priority"] = 1
        r = snapshot([patch, self.src])
        self.assertEqual(r["issues"], [])
        self.assertEqual(r["classes"]["Can"]["properties"]["weight"]["value"], 9)

    def test_revision_delta(self):
        old = json.loads(json.dumps(snapshot([self.src])))
        self.write("z.cpp", BASE.replace("SIZE 2", "SIZE 3"))
        self.write("items.hpp", HEADER.replace("Red", "Blue"))
        new = snapshot([self.src])
        delta = compare(old, new)
        self.assertEqual(delta["added"], ["Blue"])
        self.assertEqual(delta["removed"], ["Red"])
        self.assertEqual(delta["changed"]["Can"]["itemSize"]["kind"], "direct")
        self.assertEqual(delta["changed"]["Drink"]["itemSize"]["kind"], "inherited")
        self.assertFalse(delta["changed"]["Drink"]["weight"]["effectiveChanged"])
        self.assertEqual(compare(old, snapshot([self.src])), delta)
        self.assertFalse(compare(new, new)["changed"])

    def test_unsupported_is_atomic(self):
        for code in ["#if FLAG", "#define F(x) x", "delete Can;", "x=UNDEFINED;",
                     "x=1<<3;", "a[]={1;", 'x="oops;', "/*", "x=1/0;",
                     '#include "a.cpp"', '#include "../escape.hpp"']:
            with self.subTest(code=code):
                self.write("a.cpp", MOD + "\n" + code)
                r = snapshot([self.src])
                self.assertIn("excluded", str(r["issues"]))
                self.assertNotIn("Drink", r["classes"])

    def test_unknown_and_cycle(self):
        self.write("z.cpp", """class CfgVehicles {
            class A:B {}; class B:A {}; class Missing;
            class C:Missing {slots[]+={1};};};""")
        r = snapshot([self.src])
        for issue in ["missing addon Core", "cycle", "missing class Missing", "non-array"]:
            self.assertIn(issue, str(r["issues"]))
        self.assertEqual(r["classes"]["C"]["properties"]["slots"]["status"], "unresolved")

    def test_hash_guard(self):
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            snapshot([dict(self.src, sha256={"z.cpp": "wrong"})])

    def test_patch_cycle(self):
        self.write("z.cpp", BASE.replace("requiredAddons[]={}", 'requiredAddons[]={"Drinks"}'))
        r = snapshot([self.src])
        self.assertIn("cycle", str(r["issues"]))
        self.assertFalse(r["classes"])

    def test_asset_studio_discovery(self):
        index = self.root / "index.json"
        self.write("index.json", json.dumps(dict(schema=2, text_configs=self.src["files"],
                                                 binary_configs=["x.bin"], classes={})))
        r = snapshot([dict(self.src, index=index)])
        self.assertIn("Drink", r["classes"])
        self.assertIn("binary unsupported", str(r["issues"]))


@unittest.skipUnless(os.environ.get("DAYZ_SAMPLE"), "local DayZ extraction required")
class LocalSample(unittest.TestCase):
    def test_pinned_sample(self):
        config = json.loads(Path(os.environ["DAYZ_SAMPLE"]).read_text(encoding="utf-8-sig"))
        r = snapshot(config["sources"], config["runtime"])
        classes = r["classes"]
        self.assertEqual(len(classes), 591)
        self.assertEqual([x for x in r["issues"] if "case collision" not in x],
                         ["Man: conflicting parents"])
        drinks = {k for k, c in classes.items() if c["parent"] == "TerjeEnergyDrink"}
        effects = {"MadBull": (8, 1), "Gang": (6, 1), "Yaguar": (10, 1),
                   "Prayboy": (4, 1), "6Energy": (8, 0.8)}
        self.assertEqual(drinks, {"TerjeDrink" + k for k in effects})
        for suffix, pair in effects.items():
            c = classes["TerjeDrink" + suffix]
            self.assertFalse(c["unresolved"])
            p = c["properties"]
            self.assertNotIn("liquidcontainertype", {key.lower() for key in p})
            self.assertEqual((p["medSleepingIncrementValue"]["value"],
                              p["medSleepingIncrementTimeSec"]["value"]), pair)
            for key in ["varQuantityInit", "varQuantityMax"]:
                self.assertEqual(p[key]["value"], 330)
                self.assertEqual(p[key]["history"][-1]["owner"], "CfgVehicles.SodaCan_ColorBase")
            nutrition = c["children"]["Nutrition"]["properties"]
            self.assertEqual({k: v["value"] for k, v in nutrition.items()},
                             dict(energy=50, water=90, fullnessIndex=1, nutritionalIndex=1, toxicity=0))
        for name, key, value in [
                ("TerjePillsAnalgin", "medPainkillerTimeSec", 500),
                ("TerjeBookAthletic1", "terjeSkillExpGain", 300),
                ("TerjeFirstAidKitAdvance_Black", "itemsCargoSize", [8, 4]),
                ("SodaCan_Pipsi", "varQuantityMax", 330)]:
            self.assertEqual(classes[name]["properties"][key]["value"], value)


if __name__ == "__main__":
    unittest.main()
