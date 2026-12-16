"""Check reproducible English and Arabic documentation."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ReadmeReview(unittest.TestCase):
    def readmes(self):
        return [(ROOT / name).read_text(encoding="utf-8") for name in ("README.md", "README.ar.md")]

    def test_both_quick_start_modes(self):
        command = "python3 -I skills/descbudget/scripts/skill_lint.py ./skills --context-tokens 128000"
        for page in self.readmes():
            self.assertIn(command + "\n" + command + " --json\n", page)

    def test_development_commands_in_both_languages(self):
        for page in self.readmes():
            self.assertIn("python3 -I tools/build.py\npython3 -I tools/build.py --check\n"
                          "python3 -I -m unittest discover -s tests", page)

    def test_arabic_lint_and_budget_details(self):
        arabic = self.readmes()[1]
        for phrase in ("غياب ملف `SKILL.md`", "تستبعد الأداة المهارات التي فيها أخطاء",
                       "حساب الميزانية ومقارنة الأوصاف", "1,536", "أسماء المهارات والفواصل"):
            self.assertIn(phrase, arabic)

    def test_exit_codes_distinguish_file_and_root_errors(self):
        for page, file_error, root_error in zip(self.readmes(),
                                               ("unreadable", "تعذّر قراءته"),
                                               ("inaccessible scan root", "مجلد الفحص الرئيسي")):
            self.assertRegex(page, r"\| `1` \| [^\n]*" + file_error)
            self.assertRegex(page, r"\| `2` \| [^\n]*" + root_error)
            for limit in ("1 MiB", "512", "4,096"):
                self.assertIn(limit, page)

    def test_launch_kit_uses_public_identity(self):
        kit = (ROOT / "docs" / "launch-kit.md").read_text(encoding="utf-8")
        self.assertIn("QidarSarhan/descbudget", kit)
        self.assertNotIn("Use after the repository is public", kit)
        self.assertNotIn("with the real repository first", kit)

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
