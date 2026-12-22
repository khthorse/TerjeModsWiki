"""Synthetic regression and optional local replay of PR #15's pinned sample."""
import json
import os
from pathlib import Path
import tempfile
import unittest

from scripts.dayz_config.engine import resolve
from scripts.dayz_config.items import item


EFFECTS = {
    "TerjeDrinkMadBull": (8, 1),
    "TerjeDrinkGang": (6, 1),
    "TerjeDrinkYaguar": (10, 1),
    "TerjeDrinkPrayboy": (4, 1),
    "TerjeDrink6Energy": (8, 0.8),
}

# Deliberately minimal stand-ins for the reported inheritance and override cases.
BASE = """
class CfgVehicles {
    class All {};
    class Static: All {};
    class Inventory_Base: Static {};
    class Edible_Base: Inventory_Base {varQuantityInit=1; varQuantityMax=2;};
    class SodaCan_ColorBase: Edible_Base {
        varQuantityInit=330;
        varQuantityMax=330;
        varQuantityMin=0;
        class Nutrition {
            water=90; energy=50; fullnessIndex=1; nutritionalIndex=1; toxicity=0;
        };
    };
    class SodaCan_Pipsi: SodaCan_ColorBase {};
};
"""

MOD = """
class CfgVehicles {
    class SodaCan_ColorBase;
    class TerjeEnergyDrink: SodaCan_ColorBase {
        scope=0; medSleepingIncrementTimeSec=1;
    };
    class TerjeDrinkMadBull: TerjeEnergyDrink {scope=2; medSleepingIncrementValue=8;};
    class TerjeDrinkGang: TerjeEnergyDrink {scope=2; medSleepingIncrementValue=6;};
    class TerjeDrinkYaguar: TerjeEnergyDrink {scope=2; medSleepingIncrementValue=10;};
    class TerjeDrinkPrayboy: TerjeEnergyDrink {scope=2; medSleepingIncrementValue=4;};
    class TerjeDrink6Energy: TerjeEnergyDrink {
        scope=2; medSleepingIncrementValue=8; medSleepingIncrementTimeSec=0.8;
    };
    class TerjePillsAnalgin {medPainkillerTimeSec=500;};
    class TerjeBookAthletic1 {terjeSkillExpGain=300;};
    class TerjeFirstAidKitAdvance_Black {itemsCargoSize[]={8,4};};
};
"""


class ExtractionTests(unittest.TestCase):
    def test_synthetic_sample(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for label, source in (("base", BASE), ("mod", MOD)):
                (root / label).mkdir()
                (root / label / "config.cpp").write_text(source, encoding="utf-8")
            snapshot = resolve({"sample": root})
        self.assertEqual(snapshot["diagnostics"], [])
        self.check_items(snapshot)

    @unittest.skipUnless(os.environ.get("DAYZ_SAMPLE"), "requires private DayZ extraction")
    def test_pinned_sample(self):
        from scripts.dayz_config.manifest import resolve_manifest

        sample = Path(os.environ["DAYZ_SAMPLE"])
        reference = Path(__file__).resolve().parents[1] / "research/config-sample.json"
        expected = json.loads(reference.read_text(encoding="utf-8"))
        supplied = json.loads(sample.read_text(encoding="utf-8-sig"))
        for manifest in (expected, supplied):
            for source in manifest["sources"]:
                del source["root"]
        self.assertTrue(supplied == expected, "Only sample source roots may change")
        snapshot = resolve_manifest(sample)
        self.check_items(snapshot)
        vehicles = self.vehicles(snapshot)
        self.assertEqual(len(vehicles), 591)
        # Compare declarations directly, independent of precedence and diagnostic text.
        conflicts = {name for name, record in vehicles.items()
                     if len({d["parent"] for d in record["declarations"] if d["parent"]}) > 1}
        self.assertEqual(conflicts, {"Man"})

    @staticmethod
    def vehicles(snapshot):
        return {path.split("/")[1]: record for path, record in snapshot["classes"].items()
                if path.startswith("CfgVehicles/") and path.count("/") == 1}

    def check_items(self, snapshot):
        vehicles = self.vehicles(snapshot)
        drinks = {name for name, record in vehicles.items()
                  if record["parent"] == "TerjeEnergyDrink"}
        self.assertEqual(drinks, set(EFFECTS))
        for name, effects in EFFECTS.items():
            with self.subTest(drink=name):
                drink = item(snapshot, name)
                self.assertTrue(drink["complete"])
                self.assertEqual(drink["chain"], ["CfgVehicles/" + ancestor for ancestor in (
                    name, "TerjeEnergyDrink", "SodaCan_ColorBase", "Edible_Base",
                    "Inventory_Base", "Static", "All")])
                props = drink["properties"]
                self.assertEqual(props["scope"]["value"], 2)
                self.assertEqual((props["medSleepingIncrementValue"]["value"],
                                  props["medSleepingIncrementTimeSec"]["value"]), effects)
                for key in ("varQuantityInit", "varQuantityMax"):
                    self.assertEqual(props[key]["value"], 330)
                    self.assertEqual(props[key]["history"][-1]["path"],
                                     "CfgVehicles/SodaCan_ColorBase")
                self.assertEqual(props["varQuantityMin"]["value"], 0)
                self.assertNotIn("liquidcontainertype", {k.lower() for k in props})
                self.assertIn("liquidContainerType", drink["unavailable"])
                nutrition = drink["nested"]["Nutrition"]["properties"]
                self.assertEqual({k: v["value"] for k, v in nutrition.items()},
                                 dict(energy=50, water=90, fullnessIndex=1,
                                      nutritionalIndex=1, toxicity=0))

        for name, key, value in (
            ("TerjePillsAnalgin", "medPainkillerTimeSec", 500),
            ("TerjeBookAthletic1", "terjeSkillExpGain", 300),
            ("TerjeFirstAidKitAdvance_Black", "itemsCargoSize", [8, 4]),
            ("SodaCan_Pipsi", "varQuantityMax", 330),
        ):
            with self.subTest(item=name):
                self.assertEqual(vehicles[name]["properties"][key]["value"], value)
