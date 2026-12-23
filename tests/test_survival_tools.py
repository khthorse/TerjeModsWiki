import unittest

from scripts.extract_survival_tools import project


class SurvivalTools(unittest.TestCase):
    def test_incomplete_parent_and_ambiguous_values_are_not_promoted(self):
        path = "CfgVehicles/Tool"
        props = {
            "weight": dict(status="explicit", declaring=path, value=100),
            "heatIsolation": dict(status="explicit", declaring="CfgVehicles/Base", value=1),
            "absorbency": dict(status="ambiguous", declaring=path, value=3),
            "itemInfo": dict(status="explicit", declaring=path, value=["Knife"]),
        }
        self.assertEqual(project({path: dict(complete=False, properties=props)}, ["Tool"]),
                         {"Tool": {"weight": 100, "knifeTag": True}})
