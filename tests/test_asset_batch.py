import json
import os
import sys
import tempfile
from unittest.mock import patch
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

    def test_crafting_aliases_variants_and_unresolved_selectors(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "DZ").mkdir()
            (root / "data").mkdir()
            def save(name, obj):
                (root / name).write_text(json.dumps(obj), encoding="utf-8")
            props = {
                "Family": {"scope": "0", "model": "DZ/test.p3d", "hiddenSelections": ["color"],
                           "hiddenSelectionsTextures": ["DZ/red.paa"]},
                "A": {"scope": "2"}, "B": {"scope": "2", "hiddenselectionstextures": ["dz/RED.paa"]},
                "C": {"scope": "2", "hiddenSelectionsTextures": ["DZ/blue.paa"]},
                "D": {"scope": "2", "hiddenSelectionsMaterials": ["DZ/new.rvmat"]},
            }
            classes = {k: dict(name=k, parent=None if k == "Family" else "Family", props=v)
                       for k, v in props.items()}
            save("index", dict(schema=2, text_configs=["config.cpp"], classes=classes))
            save("data/item-catalog.raw.json", {"entries": [{"id": "A", "category": "Original"}]})
            save("data/crafting-assets.json", {"batches": [[["Family"], ["A", "B"], ["Unknown"]]],
                 "variants": {"Family": ["B", "C", "D"]}, "unresolved": ["Prefix_"]})
            with patch.dict(os.environ, VANILLA_ROOT=folder, VANILLA_CONFIG_INDEX=str(root / "index")), \
                    patch.object(render_all, "git_output", return_value=b""):
                jobs, _, stats = render_all.discover_jobs("pin", root, root, True)
            self.assertEqual([j["id"] for j in jobs], ["A", "C", "D"])
            self.assertEqual([a["id"] for a in jobs[0]["aliases"]], ["A", "B"])
            self.assertEqual(jobs[0]["category"], "Original")
            self.assertIn("Crafting", jobs[0]["categories"])
            self.assertEqual(jobs[1]["textures"], ["DZ/blue.paa"])
            self.assertEqual(jobs[2]["materials"], ["DZ/new.rvmat"])
            self.assertEqual({x["id"] for x in stats["unresolved_model_classes"]}, {"Unknown", "Prefix_"})

    def test_preflight_keeps_explicit_missing_overrides(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, VANILLA_ROOT=folder):
            dz = Path(folder) / "DZ"
            dz.mkdir()
            (dz / "Test.p3d").touch()
            (dz / "normal.rvmat").touch()
            job = dict(id="Test", selectors=["Test"], model_path="dz/test.p3d",
                       textures=[r"\DZ\missing.paa"], materials=["dz/,normal.rvmat"])
            self.assertEqual(len(render_all.missing_dependencies([job])), 2)
            self.assertIsNone(render_all.vanilla_dependency("DZ/../Test.p3d"))

    def test_only_reuse_exact_verified_pair_in_fresh_workspace(self):
        with tempfile.TemporaryDirectory() as folder:
            wiki = Path(folder)
            (wiki / "assets").mkdir()
            variant = {"id": "Red"}
            for kind in ("thumbnail", "model"):
                path = "assets/" + kind
                (wiki / path).write_bytes(kind.encode())
                variant[kind] = dict(path=path, status="verified")
            job = dict(id="Red", aliases=[dict(id="Family", presentation={
                "appearances": [variant], "primary_appearance": "Red",
                "thumbnail": variant["thumbnail"], "model": variant["model"]})])
            self.assertTrue(render_all.verified_pair(job, wiki))
            for other in ("Family", "Blue", "Red--wear-male", "Red--state-open"):
                self.assertIsNone(render_all.verified_pair(dict(job, id=other), wiki))
            variant["model"]["status"] = "pending"
            self.assertIsNone(render_all.verified_pair(job, wiki))

    def test_selected_batch_preserves_edits_states_and_other_manifest_rows(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            batch = root / "output/models/pin"
            item = batch / "items/rope"
            item.mkdir(parents=True)
            previous = {"id": "Other", "output_rel": "items/other", "display_name": "Other",
                        "status": "rendered", "model_path": "DZ/other.p3d", "aliases": [], "result": {}}
            render_all.write_json(batch / "manifest.json", {"results": [previous]})
            render_all.write_json(batch / "thumbnail-review.json", {"Other": {"decision": "rerender",
                                  "orientation": {"roll": 20}}})
            render_all.write_json(batch / "appearance-states.json", {"Other--open": {"base_id": "Other"}})
            render_all.write_json(item / "render-report.json", {"status": "rendered"})
            (item / "thumbnail.png").write_bytes(b"edited")
            (item / "model.glb").write_bytes(b"existing")
            before = {f: f.read_bytes() for f in batch.rglob("*") if f.is_file() and f.name != "manifest.json"}
            job = dict(previous, id="Rope", kind="items", display_name="Rope")
            stats = dict(config_files=0, custom_item_appearances=0, custom_model_files=0, unmapped_model_files=0,
                         skipped_vanilla_references=0, unresolved_model_classes=[], missing_model_references=[])
            with patch.object(render_all, "discover_jobs", return_value=([job], [], stats)), \
                    patch.object(render_all.subprocess, "run") as blender:
                render_all.run("pin", root, root, root, selected=["Rope"])
                blender.assert_not_called()
            for f, original in before.items():
                self.assertEqual(f.read_bytes(), original)
            self.assertIn(previous, json.loads((batch / "manifest.json").read_text())["results"])

    def test_blender_worker_is_valid_python_without_importing_blender(self):
        worker = ASSET_PIPELINE / "render_model.py"
        compile(worker.read_text(encoding="utf-8"), str(worker), "exec")


if __name__ == "__main__":
    unittest.main()
