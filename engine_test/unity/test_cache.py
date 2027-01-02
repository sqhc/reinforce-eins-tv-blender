"""Offline preflight tests. The stub never launches Unity or reads real credentials."""
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

import receipt


class TestCache(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name)
        self.cache = self.home / "Library/Unity/licenses/UnityEntitlementLicense.xml"
        self.cache.parent.mkdir(parents=True)
        for name in ("run.sh", "receipt.py"):
            shutil.copy(receipt.HERE / name, self.home)
        self.stub = self.home / "editor_stub"
        self.stub.write_text("#!/bin/sh\ntouch launched\nexit 198\n")
        self.stub.chmod(0o700)
        (self.home / "results.json").write_text("previous")

    def invoke(self):
        return subprocess.run(["sh", "run.sh"], cwd=self.home,
                              env=dict(os.environ, HOME=str(self.home), UNITY=str(self.stub)),
                              capture_output=True, text=True)

    def test_block(self):
        for xml in (None, "<broken", "<root/>", "<UpdateDate>invalid</UpdateDate>",
                    "<UpdateDate>2000-01-01T00:00:00Z</UpdateDate>",
                    '<root UpdateDate="2000-01-01"><UpdateDate>2099-12-31</UpdateDate></root>'):
            with self.subTest(xml=xml):
                if xml is not None:
                    self.cache.write_text(xml)
                result = self.invoke()
                self.assertEqual(result.returncode, 2)
                self.assertIn("未检测到有效缓存", result.stderr)
                self.assertIn(str(self.cache), result.stderr)
                self.assertFalse((self.home / "launched").exists())
                self.assertEqual((self.home / "results.json").read_text(), "previous")

    def test_forward_198(self):
        value = "2099-12-31T23:59:59.123Z"
        self.cache.write_text(f'<root xmlns="urn:test"><UpdateDate Value="{value}"/><Private>secret</Private></root>')
        result = self.invoke()
        self.assertEqual(result.returncode, 198)
        self.assertIn(value, result.stderr)
        self.assertIn(str(self.cache), result.stderr)
        self.assertNotIn("secret", result.stderr)
        self.assertTrue((self.home / "launched").exists())
        self.assertEqual((self.home / "Logs/previous-results.json").read_text(), "previous")

    def test_offset(self):
        from datetime import datetime, timezone
        now = datetime(2026, 1, 2, 12, tzinfo=timezone.utc)
        self.assertTrue(receipt.current("2026-01-02T20:00:00+08:00", now))
        self.assertFalse(receipt.current("2026-01-02T19:59:59+08:00", now))


if __name__ == "__main__":
    unittest.main()
