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

    def test_registration_mutations(self):
        def scan(line):
            source = (line + '\nvoid Tick()\n{\n'
                      '    GetTerjeSettingFloat(TerjeSettingsCollection.FOO);\n}')
            return extract([('Mod/test.c', source)], [])

        before = scan(self.line)
        self.assertEqual(before['Test.Key']['references'], [
            dict(path='Mod/test.c', line=4, function='Tick')])
        updated = scan(self.line.replace('-0.1', '2'))
        self.assertEqual(list(changes(before, updated)), [('Test.Key', ['default'])])
        commented = scan('// ' + self.line)
        self.assertEqual(list(changes(before, commented)), [('Test.Key', 'removed')])
        self.assertEqual(list(changes(commented, before)), [('Test.Key', 'added')])
        with self.assertRaises(ValueError):
            scan(self.line.replace('-0.1', 'Compute()'))

    def test_dynamic(self):
        line = ('MAP.Set(skill_1.GetId(), RegisterSettingInt("Skills.X_" + skill_1.GetId(), '
                '"Skills", "For " + skill_1.GetId() + ".", 0, true));')
        rows = extract([('x.c', line)], [dict(id='med', enabled=1, category='TerjeMedicine')])
        self.assertEqual(rows['Skills.X_med']['description'], 'For med.')

    def test_perk_expansion_requires_enabled_skill_and_perk(self):
        line = ('MAP.Set(skill_3.GetId() + ":" + perk.GetId(), RegisterSettingBool('
                '"Skills.EnablePerk_" + skill_3.GetId() + "_" + perk.GetId(), '
                '"Skills", "Enable " + perk.GetId() + ".", true, false));')
        skill = dict(id='med', enabled=1, category='TerjeMedicine',
                     perks=[dict(id='a', enabled=1), dict(id='b', enabled=0)])
        rows = extract([('TerjeSkills/test.c', line)], [skill, dict(skill, id='off', enabled=0)])
        self.assertEqual(list(rows), ['Skills.EnablePerk_med_a'])
        row = rows['Skills.EnablePerk_med_a']
        self.assertEqual((row['provider'], row['skill'], row['perk']), ('TerjeMedicine', 'med', 'a'))
        self.assertEqual(row['description'], 'Enable a.')

    def test_diff(self):
        old = dict(a={}, b=dict(default=1, type='Int', description='old'))
        new = dict(b=dict(default=2, type='Float', description='new'), c={})
        self.assertEqual(list(changes(old, new)), [
            ('a', 'removed'), ('b', ['default', 'description', 'type']), ('c', 'added')])
