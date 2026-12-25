import json
import subprocess
import sys
import unittest
from pathlib import Path
from bridge import Sourcemap, resolve_message, format_record

ROOT = Path(__file__).resolve().parents[1]

class ResolverTests(unittest.TestCase):
    def setUp(self):
        self.mapping = Sourcemap.from_file(ROOT / "examples/sourcemap.json")

    def test_error(self):
        r = resolve_message("ReplicatedFirst.runtime:27: broken", self.mapping)
        self.assertEqual((r["status"], r["file"], r["line"]), ("mapped", "src/runtime/init.client.luau", 27))

    def test_stack(self):
        r = resolve_message("Script 'ServerScriptService.Mining', Line 9", self.mapping)
        self.assertEqual((r["file"], r["line"]), ("src/mining.server.luau", 9))

    def test_unknown(self):
        self.assertEqual(resolve_message("Somewhere.runtime:7: oops", self.mapping)["status"], "unmapped")

    def test_no_guess(self):
        self.assertEqual(resolve_message("runtime:4: oops", self.mapping)["status"], "unmapped")

    def test_multiple_files_ambiguous(self):
        m = Sourcemap({"name":"Demo","children":[{"name":"X","filePaths":["x.lua","y.lua"]}]})
        self.assertEqual(m.resolve("X")["status"], "ambiguous")

    def test_paths_cannot_escape_project(self):
        m = Sourcemap({"name":"Demo","children":[{"name":"A","filePaths":["../private.lua","/tmp/private.lua","C:/private.lua"]}]})
        self.assertEqual(m.resolve("A")["status"], "unmapped")

    def test_terminal_escape_neutralized(self):
        r = resolve_message("bad\x1b[31m\nnext", self.mapping)
        display = format_record(r)
        self.assertNotIn("\x1b", display)
        self.assertNotIn("\n", display)
        self.assertIn(r"\u001b", display)

    def test_duplicate_instance_paths_are_ambiguous(self):
        m = Sourcemap({"name":"Demo","children":[{"name":"A","filePaths":["one.lua"]},{"name":"A","filePaths":["two.lua"]}]})
        self.assertEqual(m.resolve("A")["status"], "ambiguous")

    def test_cli(self):
        output = subprocess.check_output([sys.executable,str(ROOT/"bridge.py"),"--sourcemap",str(ROOT/"examples/sourcemap.json"),"--json"],input=b"ReplicatedFirst.runtime:27: broken\n")
        self.assertEqual(json.loads(output)["line"], 27)

if __name__ == "__main__":
    unittest.main()
