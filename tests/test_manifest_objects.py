"""Exercise the validator with small local marketplace fixtures."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class ManifestObjectsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        script = Path("scripts/validate.py")
        (self.root / "scripts").mkdir()
        self.script = shutil.copy(Path(__file__).resolve().parents[1] / script, self.root / script)
        self.manifest = self.root / "plugins/demo/.zcode-plugin/plugin.json"
        self.manifest.parent.mkdir(parents=True)
        entry = {
            "name": "demo", "version": "1.0.0", "source": "./plugins/demo",
            "description": "Demo", "description_i18n": {"en": "Demo", "zh-CN": "演示"},
            "category": "utilities",
        }
        self.market = {"name": "example", "owner": {}, "plugins": [entry],
                       "description": "Demo", "description_i18n": entry["description_i18n"]}
        self.manifest.write_text(json.dumps(entry), encoding="utf-8")

    def validate(self):
        (self.root / "marketplace.json").write_text(json.dumps(self.market), encoding="utf-8")
        result = subprocess.run([sys.executable, str(self.script)], cwd=self.root,
                                capture_output=True, text=True)
        self.assertNotIn("Traceback", result.stderr)
        return result

    def test_non_object_marketplace(self):
        self.market = []
        result = self.validate()
        self.assertEqual(result.returncode, 1)
        self.assertIn("marketplace.json", result.stdout)
        self.assertIn("object", result.stdout)

    def test_non_object_manifest(self):
        self.assertEqual(self.validate().returncode, 0)
        for value in (None, [], "demo", 1):
            with self.subTest(value=value):
                self.manifest.write_text(json.dumps(value), encoding="utf-8")
                result = self.validate()
                self.assertEqual(result.returncode, 1)
                self.assertIn("plugin.json", result.stdout)
                self.assertIn("object", result.stdout)

    def test_bad_entry_does_not_hide_later_diagnostics(self):
        self.market["plugins"] += [None, {}]
        result = self.validate()
        self.assertEqual(result.returncode, 1)
        self.assertIn("plugins[1]", result.stdout)
        self.assertIn("plugins[2]", result.stdout)
