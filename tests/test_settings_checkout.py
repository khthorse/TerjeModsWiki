import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class SettingsCheckout(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for directory in ('scripts', 'data', 'research', 'TerjeCore'):
            (self.root / directory).mkdir()
        script = Path('scripts/extract_settings.py')
        shutil.copy(Path(__file__).resolve().parents[1] / script, self.root / script)
        self.source = self.root / 'TerjeCore/test.c'
        self.source.write_text('X = RegisterSettingInt("Core.X", "Core", "Example", 1, true);')
        self.git('init', '-q')
        self.git('add', 'TerjeCore/test.c')
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                 '-c', 'commit.gpgsign=false', 'commit', '-qm', 'fixture')
        commit = self.git('rev-parse', 'HEAD').strip()
        (self.root / 'research/source-lock.json').write_text(
            json.dumps(dict(repository='fixture', commit=commit)))
        (self.root / 'data/skills.raw.json').write_text(json.dumps(dict(commit=commit, skills=[])))

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.root, text=True)

    def cli(self, *args, expected=0):
        result = subprocess.run([sys.executable, 'scripts/extract_settings.py', '.', *args],
                                cwd=self.root, text=True, capture_output=True)
        self.assertEqual(result.returncode, expected, result.stderr + result.stdout)
        return result.stderr + result.stdout

    def test_committed_blob_and_read_only_check(self):
        self.source.write_text('local edit')
        self.assertIn('Dirty script tree', self.cli(expected=2))
        self.git('update-index', '--assume-unchanged', 'TerjeCore/test.c')
        self.assertIn('Core.X added', self.cli())
        target = self.root / 'data/server-settings.raw.json'
        self.assertEqual(json.loads(target.read_text())['entries'][0]['default'], 1)
        self.cli('--check')
        for name in ('server', 'medicine'):
            with self.subTest(name=name):
                target = self.root / f'data/{name}-settings.raw.json'
                original = target.read_bytes()
                target.write_text('{"entries":[]}')
                self.cli('--check', expected=1)
                self.assertEqual(target.read_text(), '{"entries":[]}')
                target.write_bytes(original)

    def test_revision_mismatches(self):
        for name in ('research/source-lock.json', 'data/skills.raw.json'):
            with self.subTest(name=name):
                target = self.root / name
                original = target.read_bytes()
                target.write_text('{"commit":"wrong"}')
                self.assertIn('Revision mismatch', self.cli(expected=2))
                target.write_bytes(original)
