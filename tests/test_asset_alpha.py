import hashlib
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/asset-pipeline"))
import render_all
from audit_alpha import candidates
from material_alpha import classify, glb_materials, paa_header, rvmat_info


class MaterialTests(unittest.TestCase):
    def test_cutout_and_translucent(self):
        header = paa_header(struct.pack("<H8sII", 0xff01, b"GGATGALF", 4, 2))
        self.assertEqual(header, dict(format="DXT1", flags=2))
        texture = dict(header, alpha=dict(zero=3, opaque=13, fractional=0))
        self.assertEqual(classify(texture, 1, {})[0], "MASK")
        self.assertEqual(classify(texture, .27, {})[0], "BLEND")
        info = rvmat_info('PixelShaderID="SuperHair"; // renderFlags[]={"AlphaTest"};\n'
                          'VertexShaderID="Super"; renderFlags[] = {"AlphaBlend"};')
        self.assertEqual(info["pixel_shader"], "SuperHair")
        self.assertEqual(info["render_flags"], ["AlphaBlend"])
        self.assertEqual(classify(texture, 1, info)[0], "BLEND")
        texture["alpha"]["fractional"] = 1
        self.assertEqual(classify(texture, 1, {})[0], "BLEND")
        self.assertEqual(classify({}, .27, {})[0], "BLEND")
        self.assertEqual(classify(dict(header, alpha=dict(zero=0, opaque=16)), 1, {})[0], "OPAQUE")

    def test_legacy_scan_uses_base_colour_and_ignores_unused_override(self):
        doc = dict(images=[dict(name="unused"), dict(name="base")], textures=[dict(source=1)],
                   materials=[dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=0)))])
        raw = json.dumps(doc).encode()
        materials = glb_materials(bytes(12) + struct.pack("<I", len(raw)) + b"JSON" + raw)
        report = dict(texture_diagnostics=[dict(colorspace="sRGB", resolved="/vanilla/"+name+".paa",
                                               sha256=name) for name in ("base", "unused")])
        cache = dict(base=dict(zero=1), unused=dict(zero=2))
        hits = candidates(report, materials, cache, [], "pin")
        self.assertEqual([h["sha256"] for h in hits], ["base"])
        materials[0]["mode"] = "MASK"
        self.assertFalse(candidates(report, materials, cache, [], "pin"))

    def test_alpha_queue_preserves_review_and_history_and_expires_on_change(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            batch = root / "output/models/pin"
            item = batch / "items/test"
            item.mkdir(parents=True)
            digest = hashlib.sha256(b"original").hexdigest()
            review = dict(model_decision="approved", model_fingerprint=digest,
                          orientation=dict(roll=12), alpha_queue=digest)
            render_all.write_json(batch / "thumbnail-review.json", {"Test": review})
            render_all.write_json(item / "render-report.json", {"status": "rendered"})
            (item / "thumbnail.png").write_bytes(b"png")
            (item / "model.glb").write_bytes(b"original")
            job = dict(id="Test", kind="items", display_name="Test", model_path="test.p3d",
                       aliases=[], textures=[])
            stats = dict(config_files=0, custom_item_appearances=0, custom_model_files=0,
                         unmapped_model_files=0, skipped_vanilla_references=0,
                         unresolved_model_classes=[], missing_model_references=[])
            with patch.object(render_all, "discover_jobs", return_value=([job], [], stats)), \
                    patch.object(render_all.subprocess, "run") as blender:
                render_all.run("pin", root, root, root, selected=["Test"])
                blender.assert_called_once()
                backup, = (item / "history").iterdir()
                self.assertEqual((backup / "model.glb").read_bytes(), b"original")
                self.assertEqual(json.loads((backup / "review.json").read_text()), review)
                self.assertEqual(json.loads((item / "job.json").read_text())["thumbnail_orientation"],
                                 review["orientation"])
                (item / "model.glb").write_bytes(b"changed")
                render_all.run("pin", root, root, root, selected=["Test"])
                blender.assert_called_once()
                self.assertEqual(json.loads((batch / "thumbnail-review.json").read_text())["Test"], review)
