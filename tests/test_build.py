"""Synthetic modules exercise cross-module behavior without adding subscriptions."""

import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import build


class CollectionTests(unittest.TestCase):
    def test_merge(self):
        a = r"""#!name=Example A
[Rule]
DOMAIN,ads.example.com,REJECT
[URL Rewrite]
^https://a\.example/splash - reject-dict
[Script]
a = type=http-response,pattern=^https://a/\d{1,3}$,script-path=sample.js
[MITM]
hostname = %APPEND% A.example.com,shared.example.com
"""
        b = r"""#!name=Example B
[rule]
DOMAIN, ADS.example.com, REJECT
DOMAIN-SUFFIX,example.org,DIRECT
[URL Rewrite]
^https://a\.example/splash - reject-dict
^https://b\.example/banner - reject
[Header Rewrite]
http-request ^https://b/ header-replace X-Test value
[Body Rewrite]
http-response-jq ^https://b/ 'del(.banner)'
[Script]
alias = pattern=^https://a/\d{1,3}$,type=http-response,script-path=sample.js
b = type=http-request,pattern=^https://b/,script-path=b.js
[MITM]
hostname=%APPEND% shared.example.com,b.example.com,*.cdn.example.com
"""
        result = build.merge([("A", a), ("B", b)], pin=lambda url: url)
        self.assertEqual(re.findall(r"^\[(.*)\]$", result, re.M), list(build.SECTIONS))
        self.assertEqual(result.count("#!name="), 1)
        self.assertEqual(result.count("DOMAIN,"), 1)
        self.assertEqual(result.count("splash"), 1)
        self.assertLess(result.index("splash"), result.index("banner"))
        self.assertEqual(result.count("script-path="), 2)
        self.assertIn(r"\d{1,3}$", result)
        self.assertIn("'del(.banner)'", result)
        self.assertEqual(result.splitlines()[-1],
                         "hostname = %APPEND% a.example.com,shared.example.com,b.example.com,*.cdn.example.com")

    def test_conflicts_name_both_sources(self):
        script = "a = type=http-response,pattern=^https://a/,script-path=a.js"
        for section, left, right in [
            ("Rule", "DOMAIN,x.test,REJECT", "DOMAIN,X.test,DIRECT"),
            ("URL Rewrite", "^https://a/ - reject", "^https://a/ - reject-dict"),
            ("Header Rewrite", "http-request ^a header-replace X-Test a", "http-request ^a header-replace x-test b"),
            ("Body Rewrite", "http-response-jq ^a 'del(.a)'", "http-response-jq ^a 'del(.b)'"),
            ("Script", script, script.replace("a/", "b/")),
            ("Script", script, script.replace("a =", "b =").replace("a.js", "b.js")),
        ]:
            with self.subTest(section=section, right=right):
                sources = [("A", f"[{section}]\n{left}"), ("B", f"[{section}]\n{right}")]
                with self.assertRaisesRegex(ValueError, "A:2.*B:2"):
                    build.merge(sources, pin=lambda url: url)

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            build.merge([])
        for text in ("# empty", "[Unsupported]\nbad", "rule before section",
                     "[Rule]\nDOMAIN,x.test", "[Script]\na = type=http-response",
                     "[MITM]\nhostname = x.test", "[MITM]\nhostname = %APPEND% *",
                     "[MITM]\nca-p12 = secret", "[URL Rewrite]\nmissing-action"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                build.merge([("invalid", text)])
        for url in ("https://example.org/untrusted.js", build.RAW + "main/js/missing.js",
                    build.RAW + "main/js/../secret.js"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                build.pin_script(url)

    def test_actual_bundle(self):
        result = build.build()
        self.assertEqual(result, build.build())
        self.assertEqual(result.count("[MITM]"), 1)
        for module in (build.ROOT / "modules").glob("*.sgmodule"):
            self.assertIn(module.stem, result)
        self.assertIn("DOMAIN-SUFFIX,zhihu.xmcimg.com,REJECT", result)
        hosts = set(result.split("hostname = %APPEND% ")[1].strip().split(","))
        self.assertTrue({"app.bilibili.com", "upos-sz-static.bilivideo.com", "i0.hdslb.com",
                         "newclient.map.baidu.com", "dss0.bdstatic.com"} <= hosts)
        self.assertIn("DOMAIN,afd.baidu.com,REJECT", result)
        self.assertNotIn(build.RAW + "main/js/", result)
        self.assertRegex(result, re.escape(build.RAW) + r"[0-9a-f]{40}/js/zhihu\.js")
        for path in ("README.md", "modules/README.md"):
            self.assertIn(build.RAW + "main/all.sgmodule", (build.ROOT / path).read_text(encoding="utf-8"))

    def test_check_never_writes(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "all.sgmodule"
            output.write_bytes(b"old")
            with patch.object(build, "OUTPUT", output), patch("sys.argv", ["build.py", "--check"]), \
                    patch("sys.stderr"), self.assertRaises(SystemExit) as error:
                build.main()
            self.assertEqual(error.exception.code, 2)
            self.assertEqual(output.read_bytes(), b"old")
