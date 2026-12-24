"""Test lexical extraction, cache reuse and source comparisons on small public fixtures."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from scripts import enforce_index as idx


SOURCE = '''
// class Ghost { void NotARealMethod() {} }
class Parent { void Do() {} }
modded class PrepareFish extends Parent
{
    const int LIMIT = 3;
    override void Do(ItemBase ingredients[],
        PlayerBase player, array<ItemBase> results)
    {
        string text = "not a brace } or fake()";
        /* if (anything) { ignored(); } */
        m_IngredientAddHealth [1] = -4;
        if (player.GetTerjeSkills().IsPerkRegistered("fish", "masterf"))
        {
            super.Do(ingredients, player, results);
            GetTerjeSettingFloat(TerjeSettingsCollection.SKILLS_FISHING_OVERRIDE_FILLET_MIN_QUANTITY);
            player.GetTerjeSkills().AddSkillExperience("fish", 25);
            GetTerjeGameConfig().ConfigGetFloat("CfgVehicles " + fish.GetType() + " value");
        }
    }
    proto native map<string,int> Lookup(string key);
    class Nested { void F() {} }
};
enum Mode { ON, OFF };
void RegisterThings() { RegisterRecipe(new PrepareFish); }
'''


class ParserTests(unittest.TestCase):
    def test_multiline_methods_and_references(self):
        parsed = idx.parse(SOURCE)
        symbols = parsed["symbols"]
        self.assertFalse(parsed["diagnostics"], parsed["diagnostics"])
        self.assertNotIn("Ghost", [r["name"] for r in symbols])
        fish = next(r for r in symbols if r["name"] == "PrepareFish")
        self.assertEqual(fish["parent"], "Parent")
        self.assertTrue(fish["modded"])
        self.assertGreater(fish["end_line"], fish["line"])
        method = next(r for r in symbols if r["owner"] == "PrepareFish" and r["name"] == "Do")
        self.assertTrue(method["override"])
        self.assertIn("array<ItemBase>", method["parameters"])
        n = symbols.index(method)
        refs = [r for r in parsed["refs"] if r["symbol"] == n]
        self.assertTrue(any(r["kind"] == "call" and r["receiver"] == "super" and
                            r["dispatch"] == "super_candidate" for r in refs))
        self.assertTrue(any(r["kind"] == "assignment" and r["lhs"] == "m_IngredientAddHealth[1]"
                            and json.loads(r["rhs_key"]) == ["-", "4"] for r in refs))
        self.assertTrue(any(r["kind"] == "perk_or_modifier" and r["target"] == "fish:masterf" for r in refs))
        self.assertTrue(any(r["kind"] == "xp" and r["target"] == "fish" for r in refs))
        self.assertTrue(any(r["kind"] == "setting" and r["target"].endswith("MIN_QUANTITY") for r in refs))
        self.assertTrue(any(r["kind"] == "config" and r["target"] == "ConfigGetFloat" for r in refs))
        self.assertFalse(any(r["target"] in ("ignored", "fake") for r in refs))
        self.assertTrue(any(r["owner"] == "PrepareFish.Nested" and r["name"] == "F" for r in symbols))
        self.assertTrue(any(r["name"] == "Lookup" and r["declaration_only"] for r in symbols))
        self.assertTrue(any(r["kind"] == "registration" and r["target"] == "RegisterRecipe" for r in parsed["refs"]))

    def test_declaration_attributes_and_typename_return(self):
        result = idx.parse('''
[EditorAttribute("box", "Scripted")]
class Annotated {
    [Attribute("0", "slider", "value")]
    int Value;
    [Obsolete("Use Other instead")]
    [MenuBindAttribute()]
    protected typename GetTypeName() { return Type(); }
    static typename StaticGetType(typename t) { return t; }
    [Obsolete("old")]
    enum State { A, B };
};
''')
        self.assertFalse(result["diagnostics"], result["diagnostics"])
        symbols = {r["name"]:r for r in result["symbols"]}
        self.assertEqual(set(symbols), {"Annotated","Value","GetTypeName","StaticGetType","State"})
        self.assertEqual(symbols["Annotated"]["attributes"], ['[EditorAttribute("box", "Scripted")]'])
        self.assertEqual(symbols["Value"]["kind"], "field")
        self.assertEqual(len(symbols["GetTypeName"]["attributes"]), 2)
        self.assertEqual(symbols["GetTypeName"]["owner"], "Annotated")
        self.assertTrue(symbols["StaticGetType"]["static"])
        self.assertEqual(symbols["State"]["kind"], "enum")
        self.assertTrue(any(r["target"]=="Type" for r in result["refs"]))

    def test_legacy_encoding_only_in_comments(self):
        data = b'class World { // MangoBrand\x99\n void F() {} }'
        result = idx.parse_bytes(data)
        self.assertEqual([s["name"] for s in result["symbols"]], ["World", "F"])
        self.assertEqual(result["diagnostics"], [
            {"line":1,"reason":"legacy comment encoding recovered","encoding":"cp1252","bytes_recovered":1}
        ])
        self.assertEqual(idx.diagnostic_kind(result["diagnostics"][0]["reason"]), "encoding_recovery")
        for invalid in (b'class W\x99 {}',
                        b'class W { void F() { Print("bad\x99"); } }',
                        b'#define BAD "\x99"\nclass W {}',
                        b'class W { /* \x81 */ }'):
            result = idx.parse_bytes(invalid)
            self.assertFalse(result["symbols"])
            self.assertEqual(result["diagnostics"][0]["reason"], "unsupported source encoding")
        # Body excerpts begin at the first non-comment token. Put the mixed
        # encoding comment between statements to test preserved interior text.
        mixed = idx.parse_bytes('class W { void F() { int x = 0; /* blå'.encode("utf8") +
                                b'\x99 */ Print("ok"); } }')
        self.assertIn("blå™", mixed["symbols"][1]["body"])
        self.assertEqual(mixed["diagnostics"], [
            {"line":1,"reason":"legacy comment encoding recovered","encoding":"cp1252","bytes_recovered":1}
        ])

    def test_unbalanced_and_conditional_input(self):
        for source in ("class Broken { void F() {", 'class C { string s = "broken; }'):
            data = idx.parse(source)
            self.assertFalse(data["symbols"])
            self.assertTrue(data["diagnostics"])
        data = idx.parse("#ifdef SERVER\nclass A { void F() {} }\n#endif\n")
        self.assertTrue(data["diagnostics"])
        self.assertTrue(all(r["preprocessor_unresolved"] for r in data["symbols"]))

    def test_comments_and_spacing_do_not_change_method_hash(self):
        def hash_of(s):
            return next(r["hash"] for r in idx.parse(s)["symbols"] if r["kind"] == "method")
        self.assertEqual(hash_of("class C { void F(){ x=2; } }"),
                         hash_of("class C { void F() { /* comment */ x = 2; } }"))
        self.assertNotEqual(hash_of("class C { void F(){ x=2; } }"),
                            hash_of("class C { void F(){ x=3; } }"))


@unittest.skipUnless(shutil.which("git"), "Git required for integration fixture")
class SnapshotTests(unittest.TestCase):
    def test_snapshot_cache_check_queries_and_diff(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            repo = base / "src"
            repo.mkdir()
            def git(*args):
                return subprocess.check_output(["git", "-C", str(repo), *args]).decode().strip()
            git("init", "-q")
            git("config", "user.name", "Test")
            git("config", "user.email", "test@example.invalid")
            (repo / "a.c").write_text(SOURCE, encoding="utf-8")
            (repo / "b.c").write_text("class Child extends PrepareFish { void G() { Do(); } }",
                                      encoding="utf-8")
            git("add", ".")
            git("commit", "-qm", "baseline")
            old = git("rev-parse", "HEAD")
            db = idx.open_db(base / "index.sqlite")
            try:
                first = idx.build(db, "old", [("mod", repo, old)])
                self.assertEqual(first["parsed_unique_blobs"], 2)
                self.assertEqual(idx.build(db, "old", [("mod", repo, old)], check=True)["check"], "matched")
                again = idx.build(db, "copy", [("mod", repo, old)])
                self.assertEqual(again["parsed_unique_blobs"], 0)
                self.assertEqual(again["reused_file_entries"], 2)
                self.assertEqual(idx.records(db, "copy"), idx.records(db, "old"))
                chain = idx.ancestry(db, "old", "Child")
                self.assertEqual({r["name"] for r in chain["declarations"]}, {"Child", "PrepareFish", "Parent"})
                self.assertTrue(idx.references(db, "old", "xp", "fish"))
                self.assertTrue(idx.references(db, "old", "call", "Do"))
                (repo / "a.c").write_text(SOURCE.replace("25);", "50);"), encoding="utf-8")
                with self.assertRaises(ValueError):
                    idx.build(db, "dirty", [("mod", repo, old)])
                git("add", ".")
                git("commit", "-qm", "change")
                new = git("rev-parse", "HEAD")
                later = idx.build(db, "new", [("mod", repo, new)])
                self.assertEqual(later["parsed_unique_blobs"], 1)
                self.assertEqual(later["reused_file_entries"], 1)
                with self.assertRaises(ValueError):
                    idx.build(db, "old", [("mod", repo, new)], check=True)
                diff = idx.compare(db, "old", "new")
                self.assertEqual([(r["owner"], r["name"], r["change"]) for r in diff["changes"]],
                                 [("PrepareFish", "Do", "changed")])
                self.assertIn("Child", diff["affected_class_candidates"])
                self.assertTrue(any(r["owner"] == "Child" for r in diff["possible_callers"]))
            finally:
                db.close()

    def test_coverage_distinguishes_directives_failures_and_empty_files(self):
        with tempfile.TemporaryDirectory() as temp:
            db = idx.open_db(Path(temp) / "index.db")
            try:
                fixtures = [
                    ("mod", "conditional.c", b"#ifdef SERVER\nclass A {}\n#endif\n"),
                    ("mod", "broken.c", b"class Broken {"),
                    ("dayz", "empty.c", b"// no declarations"),
                    ("dayz", "valid.c", b"class Good {}"),
                ]
                with db:
                    for source in ("mod", "dayz"):
                        db.execute("INSERT INTO sources VALUES(?,?,?,?)",
                                   ("test", source, "rev", idx.VERSION))
                    for n, (source, path, data) in enumerate(fixtures):
                        oid = str(n)
                        idx.cache_blob(db, oid, data)
                        db.execute("INSERT INTO files VALUES(?,?,?,?)", ("test", source, path, oid))
                report = idx.snapshot_info(db, "test")
                self.assertEqual(report["files"], 4)
                self.assertEqual(report["symbol_counts"], {"class": 2})
                self.assertEqual(report["diagnostics_by_kind"],
                                 {"file_parse_failure": 1, "preprocessor": 2})
                mod = report["coverage_by_source"]["mod"]
                self.assertEqual(mod["files_with_symbols"], 1)
                self.assertEqual(mod["files_with_preprocessor_directives"], 1)
                self.assertEqual(mod["files_with_parse_failure"], 1)
                dayz = report["coverage_by_source"]["dayz"]
                self.assertEqual(dayz["files_without_symbols"], 1)
                self.assertEqual(dayz["files_with_parse_failure"], 0)
            finally:
                db.close()

    def test_ambiguous_declarations_not_resolved_as_runtime_order(self):
        with tempfile.TemporaryDirectory() as temp:
            db = idx.open_db(Path(temp) / "index.db")
            try:
                data = b"class C extends A {} modded class C {} modded class C {}"
                with db:
                    idx.cache_blob(db, "fixture", data)
                    db.execute("INSERT INTO sources VALUES(?,?,?,?)", ("test", "mod", "rev", idx.VERSION))
                    db.execute("INSERT INTO files VALUES(?,?,?,?)", ("test", "mod", "x.c", "fixture"))
                chain = idx.ancestry(db, "test", "C")
                self.assertTrue(any("load order" in g["reason"] for g in chain["gaps"]))
                self.assertTrue(any(g["class"] == "A" for g in chain["gaps"]))
            finally:
                db.close()


if __name__ == "__main__":
    unittest.main()
