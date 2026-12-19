import unittest
from scripts.enrich_medical import enrich


class EnrichmentTests(unittest.TestCase):
    def test_localized_name_and_links(self):
        entries = [
            {"id": "One", "display_name_key": "STR_ONE", "raw_config": {"medAntisepsisTimeSec": 30}},
            {"id": "Two", "display_name_key": None, "raw_config": {"medAntibioticLevel": 3}},
        ]
        conditions = [{"treatment": {"config_property": "medAntisepsisTimeSec"}}]
        enrich(entries, conditions, {"STR_ONE": "First"})
        self.assertEqual(entries[0]["display_name"], "First")
        self.assertEqual(entries[0]["name_status"], "upstream_localized")
        self.assertEqual(entries[1]["name_status"], "unknown")
        self.assertEqual(conditions[0]["treatment"]["matching_item_ids"], ["One"])

    def test_alias_is_not_verified(self):
        entries = [{"id": "Morphine", "raw_config": {}}]
        enrich(entries, [], {})
        self.assertEqual(entries[0]["name_status"], "provisional_alias")


if __name__ == "__main__":
    unittest.main()
