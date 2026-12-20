"""Offline checks for W03 data and proposed positive-only matching."""
import json
from pathlib import Path
import unittest

from scripts.enrich_medical import enrich

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


DATA = read("data/medical-conditions.json")


def candidates(*observations):
    return {row["id"] for key in observations
            for row in DATA["observations"].get(key, [])}


class Conditions(unittest.TestCase):
    def test_references(self):
        injuries = read("data/medical-injuries.json")["entries"]
        ids = [row["id"] for row in DATA["entries"] + injuries]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(DATA["source"]["commit"], read("research/source-lock.json")["commit"])
        icons = {row["id"] for row in read("data/medical-icons.raw.json")["entries"]}
        for row in DATA["entries"]:
            if row["icon_id"]:
                self.assertIn(row["icon_id"], icons)
            if "hud_key" in row:
                self.assertIn(row["hud_key"], DATA["hud"])
        for rules in DATA["observations"].values():
            for rule in rules:
                self.assertIn(rule["id"], ids)
                self.assertIn(rule["runtime"], DATA["runtime"])
                self.assertTrue(rule["lines"] and min(rule["lines"]) > 0)

    def test_links_survive_refresh(self):
        rows = read("data/medical-conditions.json")["entries"]
        catalog = read("data/item-catalog.raw.json")["entries"]
        enrich(read("data/medical-items.raw.json")["entries"], rows, {}, catalog)
        self.assertEqual(rows, DATA["entries"])
        sleep = next(row for row in rows if row["id"] == "sleep")
        self.assertEqual(len(sleep["treatment"]["matching_item_ids"]), 5)
        self.assertEqual(sleep["treatment"]["matching_item_ids"],
                         [item["id"] for item in catalog
                          if item["raw_config"].get("medSleepingIncrementValue", 0) > 0])

    def test_keep_alternatives(self):
        self.assertEqual(candidates("cough", "vomit"),
                         {"influenza", "biohazard", "internal_injury",
                          "food_poisoning", "radiation", "z_virus"})
        self.assertEqual(candidates("hot", "hand_shiver"), {"rabies", "sepsis"})
        self.assertFalse(candidates("unmapped"))

    def test_test_boundary(self):
        test = DATA["tests"]
        self.assertEqual(test["positive_when"], ">")
        self.assertEqual([v > test["raw_value"] for v in (0, .009, .01, .011)],
                         [False, False, False, True])
