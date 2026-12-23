"""Exercise the actual Asset Studio index producer with disposable inputs."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from scripts.dayz_config.manifest import resolve_manifest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools' / 'asset-pipeline'))
try:
    import vanilla_config_index
finally:
    sys.path.pop(0)


class AssetIndexTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.index = self.root / 'index.json'

    def resolve(self):
        manifest = self.root / 'manifest.json'
        manifest.write_text(json.dumps(dict(sources=[
            dict(id='dayz', root='.', revision='synthetic', index=self.index.name)
        ])), encoding='utf-8')
        return resolve_manifest(manifest)

    def test_reparse_only_indexed_text_and_report_binary(self):
        dz = self.root / 'DZ'
        dz.mkdir()
        config = dz / 'config.cpp'
        config.write_text('class cfgVehicles { class Can { weight = 3; }; };', encoding='utf-8')
        (dz / 'config.bin').touch()
        vanilla_config_index.build(self.root, self.index)
        self.assertIn("Can", json.loads(self.index.read_text())["classes"])
        # Stale flattened records cannot establish the effective value or its history.
        config.write_text('class CfgVehicles { class Base { weight = 15; }; class Can: Base {}; };',
                          encoding='utf-8')
        (self.root / 'config.cpp').write_text('class CfgVehicles { class Extra {}; };',
                                              encoding='utf-8')
        result = self.resolve()
        weight = result['classes']['CfgVehicles/Can']['properties']['weight']
        self.assertEqual(weight['value'], 15)
        self.assertTrue(weight['inherited'])
        self.assertNotIn('CfgVehicles/Extra', result['classes'])
        self.assertTrue(any('DZ/config.bin' in issue for issue in result['diagnostics']))

    def test_reject_invalid_index(self):
        for changes in [dict(schema=1), dict(text_configs='x.cpp'), dict(binary_configs=None),
                        dict(text_configs=['../outside.cpp']), dict(binary_configs=['/x.bin']),
                        dict(text_configs=['x.bin']), dict(text_configs=['x.cpp', 'x.cpp'])]:
            with self.subTest(changes=changes):
                data = dict(schema=2, text_configs=[], binary_configs=[])
                self.index.write_text(json.dumps({**data, **changes}), encoding='utf-8')
                with self.assertRaises(ValueError):
                    self.resolve()
