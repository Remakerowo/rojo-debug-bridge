import json
import subprocess
import sys
import unittest
from pathlib import Path
from bridge import Sourcemap, resolve_message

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

    def test_cli(self):
        output = subprocess.check_output([sys.executable,str(ROOT/"bridge.py"),"--sourcemap",str(ROOT/"examples/sourcemap.json"),"--json"],input=b"ReplicatedFirst.runtime:27: broken\n")
        self.assertEqual(json.loads(output)["line"], 27)

if __name__ == "__main__":
    unittest.main()
