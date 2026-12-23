import json
import unittest
from pathlib import Path
from scripts.extract_spawn_config import select

class SpawnConfigTests(unittest.TestCase):
    def snapshot(self):
        entries = json.loads(Path('data/spawn-config.json').read_text())['entries']
        classes = {}
        for entry in entries:
            path = 'CfgVehicles/' + entry['id']
            classes[path] = {'complete': True, 'chain': entry['chain'], 'properties': {}}
            for field, prop in entry['properties'].items():
                if prop['status'] == 'absent':
                    continue
                suffix, _, key = field.rpartition('/')
                node = path + ('/' + suffix if suffix else '')
                classes.setdefault(node, {'properties': {}})['properties'][key] = prop
        return {'classes': classes}

    def test_rejects_unresolved_or_incomplete(self):
        s = self.snapshot()
        s['classes']['CfgVehicles/SewingKit']['complete'] = False
        with self.assertRaises(ValueError):
            select(s)
        s = self.snapshot()
        s['classes']['CfgVehicles/Matchbox']['properties']['varQuantityMax']['status'] = 'ambiguous'
        with self.assertRaises(ValueError):
            select(s)

    def test_calculation_and_absence(self):
        s = self.snapshot()
        s['classes']['CfgVehicles/SewingKit']['properties']['varQuantityMax']['value'] = 101
        result = select(s)
        self.assertEqual(result['derived']['SewingKit']['attempts_from_configured_maximum'], 3)
        self.assertEqual(result['derived']['Roadflare']['theoretical_burn_seconds'], 1200)
        bowl = next(e for e in result['entries'] if e['id'] == 'TerjeSurgicalTool_White')
        self.assertEqual(bowl['properties']['varQuantityMax']['status'], 'absent')
