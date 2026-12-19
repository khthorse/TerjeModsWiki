import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSET_PIPELINE = ROOT / "tools" / "asset-pipeline"
sys.path.insert(0, str(ASSET_PIPELINE))

import render_all


class AssetBatchParserTests(unittest.TestCase):
    def test_config_parser_reads_model_and_hidden_selection_inheritance(self):
        config = r'''
        class CfgVehicles
        {
            class TerjePillBase
            {
                model = "TerjeMedicine\\Pills\\capsule.p3d";
                hiddenSelections[] = {"tablets"};
            };

            class TerjePillExample: TerjePillBase
            {
                scope = 2;
                hiddenSelectionsTextures[] = {
                    "TerjeMedicine\\Pills\\data\\capsule_2_co.paa"
                };
            };
        };
        '''
        definitions = render_all.parse_config(config)
        by_name = {item["name"]: item for item in definitions}
        self.assertIn("TerjePillBase", by_name)
        self.assertIn("TerjePillExample", by_name)
        self.assertEqual(by_name["TerjePillExample"]["parent"], "TerjePillBase")
        self.assertEqual(
            by_name["TerjePillBase"]["props"]["model"],
            r"TerjeMedicine\Pills\capsule.p3d",
        )
        self.assertEqual(
            by_name["TerjePillExample"]["props"]["hiddenSelectionsTextures"],
            [r"TerjeMedicine\Pills\data\capsule_2_co.paa"],
        )

    def test_game_paths_are_normalized(self):
        self.assertEqual(
            render_all.normalize_game_path(r"TerjeMedicine\Pills\capsule.p3d"),
            "TerjeMedicine/Pills/capsule.p3d",
        )

    def test_blender_worker_is_valid_python_without_importing_blender(self):
        worker = ASSET_PIPELINE / "render_model.py"
        compile(worker.read_text(encoding="utf-8"), str(worker), "exec")


if __name__ == "__main__":
    unittest.main()
