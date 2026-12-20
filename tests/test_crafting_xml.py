import unittest
import xml.etree.ElementTree as ET

from scripts.crafting_xml import profile


class CraftingXML(unittest.TestCase):
    def test_disabled_and_defaults(self):
        row = profile(ET.fromstring("<Recipes><Recipe/></Recipes>"), "demo")["TerjeCustomRecipe/demo/0"]
        self.assertFalse(row["enabled"])
        self.assertTrue(row["instant"])
        self.assertEqual(len(row["warnings"]), 2)

    def test_slots_conditions_and_results(self):
        xml = """<Recipes><Recipe time="0" enabled="1">
        <FirstIngredient singleUse="1"><Item>A</Item><Item>B</Item></FirstIngredient>
        <SecondIngredient><Item>C</Item></SecondIngredient>
        <CraftingResults><Result inheritsHealth="-2">D</Result></CraftingResults>
        <Conditions><SkillPerk skillId="surv" perkId="bushcraft" requiredLevel="1"/></Conditions>
        </Recipe></Recipes>"""
        row = next(iter(profile(ET.fromstring(xml), "demo").values()))
        self.assertTrue(row["enabled"])
        self.assertFalse(row["instant"])
        self.assertEqual(row["slots"][0]["items"], ["A", "B"])
        self.assertTrue(row["slots"][0]["fields"]["singleUse"])
        self.assertEqual(row["results"][0]["fields"]["spawnMode"], -2)
        self.assertIn("SkillPerk", row["conditions"])
