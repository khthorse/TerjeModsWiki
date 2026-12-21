import unittest
from scripts.extract_settings import changes, extract


class Settings(unittest.TestCase):
    line = 'FOO = RegisterSettingFloat("Test.Key", "Test", "one, two", -0.1, true);'

    def test_registration(self):
        files = [('Mod/test.c', 'void OnInit()\n{\n' + self.line +
                  '\nGetTerjeSettingFloat(TerjeSettingsCollection.FOO);\n}')]
        rows = extract(files, [])
        row = rows['Test.Key']
        self.assertEqual(row['default'], -0.1)
        self.assertEqual(row['evidence']['line'], 3)
        self.assertEqual(row['references'][0]['line'], 4)
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            extract(files * 2, [])
        with self.assertRaises(ValueError):
            extract([('x.c', self.line.replace('Float', 'Vector'))], [])

    def test_dynamic(self):
        line = ('MAP.Set(skill_1.GetId(), RegisterSettingInt("Skills.X_" + skill_1.GetId(), '
                '"Skills", "For " + skill_1.GetId() + ".", 0, true));')
        rows = extract([('x.c', line)], [dict(id='med', enabled=1, category='TerjeMedicine')])
        self.assertEqual(rows['Skills.X_med']['description'], 'For med.')

    def test_diff(self):
        old = dict(a={}, b=dict(default=1, type='Int', description='old'))
        new = dict(b=dict(default=2, type='Float', description='new'), c={})
        self.assertEqual(list(changes(old, new)), [
            ('a', 'removed'), ('b', ['default', 'description', 'type']), ('c', 'added')])
