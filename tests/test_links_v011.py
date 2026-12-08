from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from test_requirements import lint


class RelativeLinkTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name) / "example"
        self.directory.mkdir()

    def lint_body(self, body):
        (self.directory / "SKILL.md").write_text(
            "---\nname: example\ndescription: Example description\n---\n" + body,
            encoding="utf-8",
        )
        return lint.lint_skill(self.directory)

    def test_link_with_title(self):
        (self.directory / "file.md").touch()
        for title in ('"double quoted"', "'single quoted'"):
            with self.subTest(title=title):
                skill, issues = self.lint_body(f"[t](file.md {title})\n")
                self.assertIsNotNone(skill)
                self.assertEqual(issues, [])

    def test_links_in_code_are_ignored(self):
        for fence in ("```", "~~~"):
            with self.subTest(fence=fence):
                skill, issues = self.lint_body(
                    f"{fence}markdown\n[t](missing.md)\n{fence}\n"
                    "`[t](also-missing.md)` and ``[t](still-missing.md)``\n"
                    "[t](outside-code.md)\n"
                )
                self.assertIsNone(skill)
                self.assertEqual(issues, [("LINT-004", "relative link not found: outside-code.md")])

    def test_escape_is_reported_without_checking_existence(self):
        with patch.object(Path, "exists") as exists:
            skill, issues = self.lint_body("[t](../outside.md)\n")
        exists.assert_not_called()
        self.assertIsNone(skill)
        self.assertEqual(issues, [("LINT-004", "relative link escapes the skill directory: ../outside.md")])

    def test_percent_encoded_path(self):
        (self.directory / "two words.md").touch()
        skill, issues = self.lint_body("[t](two%20words.md)\n")
        self.assertIsNotNone(skill)
        self.assertEqual(issues, [])
