"""Check the actual browser script after Python string escaping."""
import ast
import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class ReviewJavaScriptTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "Node.js is not installed")
    def test_embedded_browser_script(self):
        source = ROOT / "tools/asset-pipeline/review_thumbnails.py"
        tree = ast.parse(source.read_text(encoding="utf-8"))
        page = next(ast.literal_eval(n.value) for n in tree.body
                    if isinstance(n, ast.Assign)
                    and any(isinstance(t, ast.Name) and t.id == "PAGE" for t in n.targets))
        scripts = re.findall(r"<script>(.*?)</script>", page, re.S)
        self.assertTrue(scripts)
        # Keep the native FOV and explicit close-fit controls. The old
        # 1-degree framing conflicted with model-viewer's default 12-degree minimum.
        self.assertIn('field-of-view="auto"', page)
        self.assertNotIn('field-of-view="1deg"', page)
        self.assertIn("const REVIEW_FIT='90%'", page)
        for control in ("zoomout", "fitview", "zoomin"):
            self.assertIn('id="' + control + '"', page)
        for script in scripts:
            result = subprocess.run(["node", "--check", "-"], input=script,
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)

if __name__ == "__main__":
    unittest.main()
