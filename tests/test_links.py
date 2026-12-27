"""Verify that subscriptions and runtime assets stay within this repository."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = "leon-zhang-web/bluepebble"
RAW = f"https://raw.githubusercontent.com/{REPO}/main/"


class LinkTests(unittest.TestCase):
    def test_module_links(self):
        catalog = (ROOT / "modules/README.md").read_text(encoding="utf-8")
        modules = sorted((ROOT / "modules").glob("*.sgmodule"))
        self.assertTrue(modules)
        for path in modules:
            with self.subTest(module=path.name):
                module = path.read_text(encoding="utf-8")
                self.assertIn(RAW + path.relative_to(ROOT).as_posix(), catalog)
                self.assertIn(f"#!homepage=https://github.com/{REPO}\n", module)
                for url in re.findall(r"script-path=([^,\s]+)", module):
                    self.assertTrue(url.startswith(RAW + "js/"), url)
                    self.assertTrue((ROOT / url[len(RAW):]).is_file(), url)
