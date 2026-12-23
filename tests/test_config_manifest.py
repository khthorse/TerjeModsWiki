import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.dayz_config.manifest import resolve_manifest
from scripts.dayz_config.parser import FingerprintError


class ManifestTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / 'manifest.json'
        self.source = dict(id='sample', root='.', files=['config.cpp'], sha256={})
        for name, content in [('config.cpp', b'#include "base.hpp"\n'),
                              ('base.hpp', b'class Example { value = 1; };\n')]:
            (self.root / name).write_bytes(content.replace(b'\n', b'\r\n'))
            self.source['sha256'][name] = hashlib.sha256(content).hexdigest()

    def resolve(self, *extra):
        self.path.write_text(json.dumps(dict(sources=[self.source, *extra])))
        return resolve_manifest(self.path)

    def test_normalized_inputs_and_priority(self):
        (self.root / 'patch.cpp').write_text('class Example { value = 2; };')
        result = self.resolve(dict(id='patch', root='.', files=['patch.cpp'], priority=1))
        prop = result['classes']['Example']['properties']['value']
        self.assertEqual(prop['value'], 2)
        self.assertEqual(len(prop['history']), 2)
        self.assertFalse(result['diagnostics'])

    def test_changed_inputs(self):
        for name in self.source['sha256']:
            with self.subTest(name=name):
                path = self.root / name
                original = path.read_bytes()
                path.write_bytes(original + b' ')
                with self.assertRaisesRegex(ValueError, 'fingerprint mismatch'):
                    self.resolve()
                path.write_bytes(original)

    def test_missing_and_malformed_pins(self):
        hashes = self.source['sha256']
        del hashes['base.hpp']
        with self.assertRaisesRegex(FingerprintError, 'missing fingerprint'):
            self.resolve()
        hashes['base.hpp'] = 'invalid'
        with self.assertRaisesRegex(ValueError, 'invalid fingerprint'):
            self.resolve()
        del hashes['config.cpp']
        hashes['base.hpp'] = hashlib.sha256(b'class Example { value = 1; };\n').hexdigest()
        with self.assertRaisesRegex(ValueError, 'missing fingerprint'):
            self.resolve()

    def test_unsafe_paths_and_duplicates(self):
        for names in [['../config.cpp'], ['/config.cpp'], ['config.cpp'] * 2]:
            self.source['files'] = names
            with self.assertRaises(ValueError):
                self.resolve()
