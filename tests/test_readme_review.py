"""Check reproducible English and Arabic documentation."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ReadmeReview(unittest.TestCase):
    def test_all_declared_limits_render_in_both_languages(self):
        product = json.loads((ROOT / "product.json").read_text(encoding="utf-8"))
        for path, key in (("README.md", "limits"), ("README.ar.md", "limits_ar")):
            text = (ROOT / path).read_text(encoding="utf-8")
            for statement in product[key]:
                self.assertIn("- " + statement, text)
            self.assertIn("--context-tokens", text)
            self.assertIn("3.11–3.14", text)
            self.assertIn("tools/build.py", text)
        arabic = (ROOT / "README.ar.md").read_text(encoding="utf-8")
        self.assertRegex(arabic, r"[\u0621-\u064a]")
