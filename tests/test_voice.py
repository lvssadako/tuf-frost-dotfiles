"""Comprueba el paquete de voz sin abrir el micrófono ni conectarse a PipeWire."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]

class Voice(unittest.TestCase):
    def test_bypass(self):
        read = runpy.run_path(str(ROOT / "scripts/install-voice.py"))["bypass"]
        for value, expected in [("1", True), ("2", False), ("0", False), ("?", None)]:
            def fake(op):
                self.assertEqual(op, "get_global_bypass")
                return value + "\n"
            read.__globals__["ipc"] = fake
            self.assertIs(read(), expected)

    def test_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "Voz.zip"
            subprocess.run([sys.executable, ROOT / "scripts/package-voice.py", dest], check=True)
            with zipfile.ZipFile(dest) as z:
                self.assertIsNone(z.testzip())
                self.assertEqual(len(z.namelist()), 7)
                for name in ("__main__.py", "frost.py"):
                    compile(z.read(name), name, "exec")
                for label, count in (("Voz A16", 4), ("Mic directo", 0)):
                    profile = json.loads(z.read("TUF Frost - " + label + ".json"))
                    self.assertEqual(set(profile), {"input"})
                    self.assertEqual(len(profile["input"]["plugins_order"]), count)
                    for key in profile["input"]["plugins_order"]:
                        self.assertIn(key, profile["input"])

if __name__ == "__main__":
    unittest.main()
