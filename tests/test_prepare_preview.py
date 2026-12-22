import tempfile
import unittest
from pathlib import Path
import json
from shutil import copy2
from scripts.prepare_preview import prepare

ROOT = Path(__file__).resolve().parents[1]

class PreviewTests(unittest.TestCase):
    def test_preview_metadata_and_isolation(self):
        with tempfile.TemporaryDirectory() as folder:
            dist = Path(folder)
            (dist / "website").mkdir()
            copy2(ROOT / "index.html", dist / "index.html")
            copy2(ROOT / "website/site-edition.mjs", dist / "website/site-edition.mjs")
            commit = "a" * 64
            prepare(dist, commit)
            html = (dist / "index.html").read_text()
            self.assertIn("DEVELOPMENT BUILD", html)
            self.assertIn("noindex,nofollow", html)
            self.assertIn(commit[:12], html)
            self.assertIn('edition = "development"', (dist / "website/site-edition.mjs").read_text())
            self.assertEqual(json.loads((dist / "preview-info.json").read_text())["commit"], commit)
            self.assertIn('edition = "release"', (ROOT / "website/site-edition.mjs").read_text())
            with self.assertRaises(ValueError):
                prepare(dist, commit)
