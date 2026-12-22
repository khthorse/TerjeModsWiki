import json
import tempfile
import unittest
from pathlib import Path

from scripts.dayz_config.engine import resolve
from scripts.dayz_config.items import compare, item

FIX = Path(__file__).parent / 'fixtures/config'


class ConfigTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def scan(self, body, **kwargs):
        (self.root / 'config.cpp').write_text('class CfgVehicles {' + body + '};')
        return resolve({'test': self.root}, **kwargs)

    def test_dependency_overrides(self):
        roots = {'z': FIX/'base', 'a': FIX/'addon'}
        snapshot = resolve(roots)
        self.assertEqual(snapshot, resolve(dict(reversed(list(roots.items())))))
        self.assertFalse(snapshot['diagnostics'])
        self.assertEqual(snapshot['forwards'][0]['path'], 'CfgVehicles/A')
        c = item(snapshot, 'C')
        self.assertEqual(c['properties']['slots']['value'], ['a', 'c'])
        weight = c['properties']['weight']
        self.assertEqual(weight['status'], 'overridden')
        self.assertTrue(weight['inherited'])
        self.assertEqual([e['value'] for e in weight['history']], [8, 9])
        self.assertEqual(weight['history'][0]['source'], 'z/items.hpp:4')
        self.assertEqual(c['nested']['Nutrition']['properties']['energy']['value'], 15)

    def test_unknown_and_cycle(self):
        r = self.scan('class A:B {}; class B:A {}; class M:X { slots[] += {1}; };')
        self.assertFalse(item(r, 'A')['complete'])
        self.assertIsNone(item(r, 'M')['properties']['slots']['value'])
        self.assertIn('missing parent', str(r['diagnostics']))
        self.assertIn('cycle', str(r['diagnostics']))

    def test_nested_override(self):
        r = self.scan('class A { class N { v=1; }; }; class B:A { class N:N { z=2; }; };')
        self.assertEqual(item(r, 'B')['nested']['N']['properties']['v']['value'], 1)

    def test_ambiguous(self):
        self.scan('class A { weight=20; };')
        roots = {'test': self.root, 'base': FIX/'base'}
        self.assertEqual(item(resolve(roots), 'A')['properties']['weight']['status'], 'ambiguous')
        r = resolve(roots, [('test/config.cpp', 'base/config.cpp')])
        self.assertEqual(item(r, 'A')['properties']['weight']['value'], 20)

    def test_reject_whole_unit(self):
        for text in ['delete A;', 'class A { x=FUNC(2); };', 'class A {};\n#ifdef X\n']:
            r = self.scan(text)
            self.assertTrue(r['diagnostics'])
            self.assertFalse(r['classes'])

    def test_preserve_catalogue(self):
        data = json.loads((FIX.parents[2]/'data/item-catalog.raw.json').read_text())
        entry = data['entries'][0]
        entry.update(thumbnail='approved', glb='reviewed', appearance={'state': [1]})
        r = self.scan('class ' + entry['id'] + ' { scope=2; };')
        c = item(r, entry['id'], data, {'weight': 'runtime-modified'})
        self.assertEqual(c['catalogue'], entry)
        c['catalogue']['appearance']['state'].clear()
        self.assertEqual(entry['appearance']['state'], [1])

    def test_semantic_diff(self):
        body = 'class A {displayName="$STR_A";}; class B:A {};'
        old = self.scan(body)
        self.assertFalse(compare(old, self.scan('\n' + body))['changed'])
        diff = compare(old, self.scan(body.replace('$STR_A', '$STR_B') + 'class C {};'))
        self.assertEqual(diff['added'], ['CfgVehicles/C'])
        self.assertEqual(diff['changed']['CfgVehicles/B']['properties']['displayName']['flags'],
                         ['inherited', 'localization'])
        diff = compare(old, self.scan('class B:A {};'))
        self.assertIn('newlyUnavailable', str(diff))
        self.assertEqual(diff['removed'], ['CfgVehicles/A'])

    def test_dependency_cycle_and_missing_provider(self):
        snapshot = resolve({'a': FIX/'addon'})
        self.assertIn('0 providers for Base', str(snapshot['diagnostics']))
        cycle = resolve({'a': FIX/'addon', 'b': FIX/'base'},
                        [('b/config.cpp', 'a/config.cpp')])
        self.assertIn('addon cycle', str(cycle['diagnostics']))
        self.assertIn('providers', compare(snapshot, cycle)['dependencies'])

    def test_strings_and_arrays(self):
        r = self.scan(r'class A { x="a""b"; y="a\"b"; v[]={{-1,2},3}; }; class B:A { v[]={}; };')
        props = item(r, 'A')['properties']
        self.assertEqual(props['x']['value'], 'a"b')
        self.assertEqual(props['y']['value'], 'a"b')
        self.assertEqual(props['v']['value'], [[-1, 2], 3])
        self.assertEqual(item(r, 'B')['properties']['v']['value'], [])
