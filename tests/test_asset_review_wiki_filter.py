"""Regression tests for local wiki asset visibility, independent of approvals."""
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/asset-pipeline"))
from review_thumbnails import PAGE, ensure_default_manifest, wiki_asset_entries, wiki_asset_pairs


class WikiFilterTests(unittest.TestCase):
    def test_verified_pairs_and_variants_only(self):
        with tempfile.TemporaryDirectory() as folder:
            wiki = Path(folder)
            (wiki / "data").mkdir()
            (wiki / "assets").mkdir()

            def asset(name, status="verified"):
                (wiki / "assets" / name).write_bytes(name.encode())
                return {"status": status, "path": "assets/" + name}

            first = {"thumbnail": asset("a.png"), "model": asset("a.glb")}
            variant = {"thumbnail": asset("b.png"), "model": asset("b.glb")}
            unverified = {"thumbnail": asset("c.png", "pending"), "model": asset("c.glb")}
            missing = {"thumbnail": {"status": "verified", "path": "assets/missing.png"},
                       "model": first["model"]}
            outside = wiki / "outside.png"
            outside.write_bytes(b"outside")
            escaped = {"thumbnail": {"status": "verified", "path": "outside.png"},
                       "model": first["model"]}
            catalog = {"entries": [{"id": "Example", "presentation": {**first,
                        "appearances": [{**first, "id": "First"}, {**variant, "id": "Variant"}, unverified, missing, escaped]}},
                        {"id": "Alias", "presentation": first}]}
            (wiki / "data/item-catalog.raw.json").write_text(json.dumps(catalog), encoding="utf-8")

            def digest(name):
                return hashlib.sha256(name.encode()).hexdigest()

            entries = wiki_asset_entries(wiki)
            self.assertEqual(entries[(digest('a.png'), digest('a.glb'))]['aliases'], ['Example', 'Alias'])
            self.assertEqual(entries[(digest('b.png'), digest('b.glb'))]['appearance_id'], 'Variant')
            pairs = wiki_asset_pairs(wiki)
            self.assertEqual(pairs, {(digest("a.png"), digest("a.glb")),
                                     (digest("b.png"), digest("b.glb"))})
            self.assertNotIn((digest("a.png"), digest("b.glb")), pairs)
            self.assertNotIn((digest("new.png"), digest("a.glb")), pairs)
            (wiki / "assets/a.png").write_bytes(b"changed")
            self.assertNotIn((digest("a.png"), digest("a.glb")), wiki_asset_pairs(wiki))

    def test_empty_manifest_preserves_existing_work(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "new"
            ensure_default_manifest(root, "pinned")
            path = root / "manifest.json"
            self.assertEqual(json.loads(path.read_text()), {"revision": "pinned", "results": []})
            path.write_text('{"revision":"pinned","results":[{"id":"kept"}]}')
            ensure_default_manifest(root, "other")
            self.assertEqual(json.loads(path.read_text())["results"], [{"id": "kept"}])

    @unittest.skipUnless(shutil.which("node"), "Node.js not available")
    def test_visibility_composes_with_search_and_review_status(self):
        match = re.search(r"^function matches\(r\).*?$", PAGE, re.M)
        self.assertIsNotNone(match)
        script = """
const assert=require('node:assert/strict');
const values={filter:'all',query:'',wikifilter:'all'};
const $=id=>({value:values[id]});
""" + match.group() + """
const row={id:'knife',name:'Knife',aliases:[],decision:'pending',model_decision:'pending'};
const onWiki={...row,on_wiki:true};
assert(matches(onWiki));
values.wikifilter='hide';
assert(!matches(onWiki));
assert(matches({...row,on_wiki:false}));
assert(matches({...onWiki,model_decision:'rerender'}));
values.wikifilter='only';
assert(matches(onWiki));
assert(!matches(row));
values.query='rope';
assert(!matches(onWiki));
values.query='';
values.filter='approved';
assert(!matches(onWiki));
assert(matches({...onWiki,decision:'approved'}));
"""
        result = subprocess.run(["node", "-"], input=script, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
