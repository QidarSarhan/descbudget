"""Behavior tests for the local, read-only skill scanner."""
from contextlib import redirect_stdout, redirect_stderr
from fractions import Fraction
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "descbudget" / "scripts"))
import skill_lint as lint


class Requirements(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def add(self, folder, fields, ending="---\n"):
        directory = self.root / folder
        directory.mkdir(exist_ok=True)
        (directory / "SKILL.md").write_text("---\n" + fields + "\n" + ending, encoding="utf-8")
        return directory

    def findings(self, fields, folder="example", ending="---\n"):
        return [rule for rule, _ in lint.lint_skill(self.add(folder, fields, ending))[1]]

    def invoke(self, *flags):
        output = io.StringIO()
        with redirect_stdout(output):
            code = lint.main([str(self.root), "--json", *flags])
        return code, output.getvalue()

    def symlink(self, target, link):
        try:
            os.symlink(target, link, target_is_directory=target.is_dir())
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"symlinks unavailable: {exc}")

    def test_name_grammar_length_and_folder_match(self):
        for name in ("", "Upper", "-edge", "edge-", "two--parts", "two_parts", "é", "a" * 65):
            with self.subTest(name=name):
                self.assertIn("name", self.findings(f'name: "{name}"\ndescription: test'))
        for name in ("a", "one-2", "a" * 64):
            with self.subTest(name=name):
                self.assertEqual(self.findings(f"name: {name}\ndescription: test", name), [])
        self.assertEqual(self.findings("name: other\ndescription: test"), ["folder"])

    def test_description_length_and_type(self):
        for value in ("", '""', '"  "', "null", "true", "123", '"' + "ض" * 1025 + '"'):
            with self.subTest(value=value[:12]):
                self.assertEqual(self.findings("name: example\ndescription: " + value), ["description"])
        self.assertEqual(self.findings("name: example"), ["description"])
        for value in ("x", "ض" * 1024):
            self.assertEqual(self.findings("name: example\ndescription: " + value), [])

    def test_missing_relative_link_is_flagged(self):
        directory = self.add("example", "name: example\ndescription: test",
                             "---\nsee [guide](references/missing.md)\n")
        skill, issues = lint.lint_skill(directory)
        self.assertIsNone(skill)
        self.assertIn(("LINT-004", "relative link not found: references/missing.md"), issues)

    def test_existing_and_non_file_links_are_not_flagged(self):
        directory = self.add(
            "example", "name: example\ndescription: test",
            "---\n[guide](references/guide.md#start) [site](https://example.com) "
            "[top](#top) [mail](mailto:someone)\n")
        (directory / "references").mkdir()
        (directory / "references" / "guide.md").write_text("guide", encoding="utf-8")
        self.assertEqual(lint.lint_skill(directory)[1], [])

    def test_wrong_case_link_is_flagged(self):
        directory = self.add(
            "example", "name: example\ndescription: test",
            "---\n[file](references/Guide.md) [directory](References/guide.md)\n",
        )
        (directory / "references").mkdir()
        (directory / "references" / "guide.md").write_text("guide", encoding="utf-8")
        self.assertEqual(lint.lint_skill(directory), (None, [
            ("LINT-004", "relative link not found: references/Guide.md"),
            ("LINT-004", "relative link not found: References/guide.md"),
        ]))

    def test_yaml_plain_scalar_regressions(self):
        for value in ("before deploy: indexes", "before deploy:\tindexes", "before deploy:", "use #tag"):
            with self.subTest(value=value):
                self.assertEqual(self.findings("name: example\ndescription: " + value), ["frontmatter"])
        for value in ('"before deploy: indexes"', "'before deploy:'", '"use #tag"', "https://example.org/#tag"):
            self.assertEqual(self.findings("name: example\ndescription: " + value), [])

    def test_yaml_structural_errors(self):
        for fields in (
            "name: example\ndescription: 'unterminated",
            'name: example\ndescription: "bad" junk',
            "name: example\ndescription: [a, b]",
            "name: example\ndescription: &x hello",
            "name: example\n description: text",
            "name: example\ndescription: first\ndescription: second",
            "name: example\ndescription: ok\nmetadata:\n  a: x\n   b: y",
            "name: example\ndescription: ok\nmetadata:\n  a: x\n  a: y",
            "name: example\ndescription: ok\x00",
        ):
            with self.subTest(fields=fields):
                self.assertEqual(self.findings(fields), ["frontmatter"])
        self.assertEqual(self.findings("name: example\ndescription: text", ending="---junk"), ["frontmatter"])
        self.assertEqual(self.findings("name: example\ndescription: text", ending="---"), [])

    def test_yaml_decoding_and_body_boundary(self):
        fields = lint.parse_frontmatter(
            "---\r\nname: example\r\ndescription: >-\r\n  before deploy: indexes\r\n"
            "  when needed\r\n\r\n  second paragraph\r\nmetadata:\r\n  version: '1.0'\r\n---\r\nmalformed: body:"
        )
        self.assertEqual(fields["description"], "before deploy: indexes when needed\nsecond paragraph")
        self.assertEqual(fields["metadata"], {"version": "1.0"})
        self.assertEqual(lint.parse_frontmatter("---\ndescription: |\n  one\n  two\n---")["description"], "one\ntwo\n")
        self.assertEqual(lint.scalar("'it''s fine' # comment"), "it's fine")
        self.assertEqual(lint.scalar(r'"hello\u0020world"'), "hello world")

    def test_tab_indented_metadata(self):
        for entry in ("\ta: x", " \ta: x", "\t# comment"):
            with self.subTest(entry=entry):
                directory = self.add("example", f"name: example\ndescription: test\nmetadata:\n{entry}")
                self.assertEqual(lint.lint_skill(directory),
                                 (None, [("frontmatter", "tab indentation in metadata")]))

    def test_missing_file_and_invalid_utf8(self):
        directory = self.root / "missing"
        directory.mkdir()
        self.assertEqual(lint.lint_skill(directory)[1][0][0], "file")
        (directory / "SKILL.md").write_bytes(b"\xff")
        self.assertEqual(lint.lint_skill(directory)[1][0][0], "frontmatter")

    def test_wrong_case_skill_filename_is_rejected(self):
        directory = self.root / "example"
        directory.mkdir()
        (directory / "skill.md").write_text(
            "---\nname: example\ndescription: test\n---\n", encoding="utf-8",
        )
        self.assertEqual(lint.lint_skill(directory),
                         (None, [("file", "expected a regular SKILL.md file")]))

    def test_simulation(self):
        skills = [lint.Skill("a", "1234"), lint.Skill("b", "1234"), lint.Skill("c", "12")]
        result = lint.simulate(skills, 15, None)
        self.assertEqual(result["total_chars"], 15)
        self.assertEqual(result["requested_chars"], 28)
        self.assertEqual(result["counts"], {"included": 0, "truncated": 2, "dropped": 1})
        self.assertEqual([r["status"] for r in result["skills"]], ["truncated", "truncated", "dropped"])
        self.assertEqual([r["listed_chars"] for r in result["skills"]], [7, 8, 0])
        self.assertEqual(lint.simulate(skills, 100, None)["total_chars"], 28)
        self.assertEqual(lint.simulate(skills, 0, None)["total_chars"], 0)
        self.assertEqual(lint.simulate(skills, 100, 0)["total_chars"], 18)
        self.assertEqual(lint.simulate([], 100, None)["skills"], [])

    def test_claude_description_cap(self):
        cap = json.loads(lint.RULES_PATH.read_text(encoding="utf-8"))["claude-code"]["entry_cap_chars"]
        skills = [lint.Skill("a" * 60, "x" * 1476), lint.Skill("b", "x" * 1600)]
        result = lint.simulate(skills, 4000, cap)
        self.assertEqual(result["skills"], [
            {"name": "a" * 60, "status": "included", "full_chars": 1541, "listed_chars": 1541},
            {"name": "b", "status": "truncated", "full_chars": 1606, "listed_chars": 1542},
        ])
        self.assertEqual(result["counts"], {"included": 1, "truncated": 1, "dropped": 0})
        self.assertEqual(result["total_chars"], 3083)
        self.assertEqual(result["requested_chars"], 3147)
        limited = lint.simulate(skills, 65, cap)
        self.assertEqual([row["status"] for row in limited["skills"]], ["truncated", "dropped"])
        self.assertEqual(limited["counts"], {"included": 0, "truncated": 1, "dropped": 1})

    def test_symlinked_child_directory_skipped(self):
        target = self.add("example", "name: example\ndescription: test")
        self.symlink(target, self.root / "alias")
        code, output = self.invoke("--agent", "codex")
        self.assertEqual(code, 0)
        report = json.loads(output)
        self.assertEqual(report["issues"], [])
        rows = report["agents"]["codex"]["simulation"]["skills"]
        self.assertEqual([row["name"] for row in rows], ["example"])

    def test_symlinked_skill_file_rejected(self):
        directory = self.root / "example"
        directory.mkdir()
        target = self.root / "target.md"
        target.write_text("---\nname: example\ndescription: test\n---\n", encoding="utf-8")
        self.symlink(target, directory / "SKILL.md")
        code, output = self.invoke("--agent", "codex")
        self.assertEqual(code, 1)
        report = json.loads(output)
        self.assertEqual([(issue["skill"], issue["rule"]) for issue in report["issues"]],
                         [("example", "file")])
        self.assertEqual(report["agents"]["codex"]["simulation"]["skills"], [])

    def test_budget_profiles_and_overrides(self):
        self.add("example", "name: example\ndescription: report diffs")
        code, output = self.invoke("--context-tokens", "128000")
        self.assertEqual(code, 0)
        profiles = json.loads(output)["agents"]
        self.assertEqual(profiles["claude-code"]["budget_chars"], 5120)
        self.assertEqual(profiles["claude-code"]["entry_cap_chars"], 1536)
        self.assertEqual(profiles["codex"]["budget_chars"], 10240)
        self.assertTrue(all(profile["rule"]["evidence"] == "PARTIAL" for profile in profiles.values()))
        profiles = json.loads(self.invoke()[1])["agents"]
        self.assertIsNone(profiles["claude-code"]["simulation"])
        self.assertEqual(profiles["codex"]["budget_chars"], 8000)
        profiles = json.loads(self.invoke("--context-tokens", "1000", "--chars-per-token", "3",
                                          "--claude-code-budget-chars", "20",
                                          "--claude-entry-cap-chars", "7")[1])["agents"]
        self.assertEqual(profiles["claude-code"]["budget_chars"], 20)
        self.assertEqual(profiles["claude-code"]["simulation"]["total_chars"], 19)
        self.assertTrue(profiles["claude-code"]["entry_cap_overridden"])
        self.assertEqual(profiles["codex"]["budget_chars"], 60)
        profiles = json.loads(self.invoke("--agent", "codex", "--codex-budget-chars", "0")[1])["agents"]
        self.assertEqual(list(profiles), ["codex"])
        self.assertEqual(profiles["codex"]["simulation"]["total_chars"], 0)

    def test_codex_default_counts_location_and_keeps_description_checks(self):
        self.add("a", "name: a\ndescription: " + "x" * 1024)
        size = len("- a (file: ~/.agents/skills/a/SKILL.md)\n")
        flags = ("--agent", "codex", "--codex-budget-chars", str(size), "--strict")
        code, output = self.invoke(*flags)
        self.assertEqual(code, 0)
        profile = json.loads(output)["agents"]["codex"]
        self.assertFalse(profile["descriptions_listed"])
        self.assertTrue(profile["location_prefix_assumed"])
        self.assertEqual(profile["location_prefix"], "~/.agents/skills")
        self.assertEqual(profile["simulation"]["skills"], [
            {"name": "a", "status": "included", "full_chars": size, "listed_chars": size,
             "location": "~/.agents/skills/a/SKILL.md"}])
        self.assertEqual(profile["simulation"]["requested_chars"], size)
        with redirect_stdout(io.StringIO()) as stdout:
            self.assertEqual(lint.main([str(self.root), *flags]), 0)
        self.assertIn("descriptions are not listed by default", stdout.getvalue().lower())
        self.assertIn("assumed", stdout.getvalue().lower())
        self.add("a", "name: a")
        self.assertEqual(self.invoke(*flags)[0], 1)

    def test_codex_prefix_and_description_mode_leave_claude_unchanged(self):
        self.add("example", "name: example\ndescription: review")
        flags = ("--context-tokens", "128000")
        baseline = json.loads(self.invoke(*flags)[1])["agents"]
        for prefix, path in (("/opt/مهارات/", "/opt/مهارات/example/SKILL.md"),
                             ("D:\\skills\\", "D:\\skills\\example\\SKILL.md"),
                             ("/", "/example/SKILL.md")):
            with self.subTest(prefix=prefix):
                agents = json.loads(self.invoke(*flags, "--codex-location-prefix", prefix,
                                                "--codex-descriptions")[1])["agents"]
                self.assertEqual(agents["claude-code"], baseline["claude-code"])
                self.assertEqual(agents["claude-code"]["simulation"]["total_chars"], 18)
                profile = agents["codex"]
                self.assertTrue(profile["descriptions_listed"])
                self.assertFalse(profile["location_prefix_assumed"])
                self.assertEqual(profile["simulation"]["skills"][0]["location"], path)
                self.assertEqual(profile["simulation"]["total_chars"],
                                 len(f"- example: review (file: {path})\n"))

    def test_codex_shortens_before_omitting_and_warns(self):
        for name in ("a", "b"):
            self.add(name, f"name: {name}\ndescription: review")
        header = len("- a (file: /skills/a/SKILL.md)\n")
        flags = ("--agent", "codex", "--codex-location-prefix", "/skills", "--strict")
        for extra, truncated, dropped in ((16, 0, 0), (8, 2, 0), (0, 2, 0), (-1, 0, 1)):
            with self.subTest(extra=extra):
                code, output = self.invoke(*flags, "--codex-descriptions",
                                           "--codex-budget-chars", str(2 * header + extra))
                profile = json.loads(output)["agents"]["codex"]
                self.assertEqual(code, int(bool(truncated or dropped)))
                sim = profile["simulation"]
                self.assertEqual(sim["counts"]["truncated"], truncated)
                self.assertEqual(sim["counts"]["dropped"], dropped)
                self.assertEqual(bool(profile.get("warning")), bool(dropped))
                self.assertLessEqual(sim["total_chars"], 2 * header + extra)
        with redirect_stdout(io.StringIO()) as stdout:
            self.assertEqual(lint.main([str(self.root), *flags, "--codex-budget-chars",
                                        str(header - 1)]), 1)
        self.assertIn("warning", stdout.getvalue().lower())
        self.assertIn("0 truncated, 2 dropped", stdout.getvalue())

    def test_codex_omits_separator_when_no_description_text_fits(self):
        self.add("x", "name: x\ndescription: abc")
        header = len("- x (file: ~/.agents/skills/x/SKILL.md)\n")
        for extra, listed in ((1, 0), (2, 0), (3, 3), (5, 5)):
            with self.subTest(extra=extra):
                _, output = self.invoke("--codex-descriptions", "--codex-budget-chars", str(header + extra))
                sim = json.loads(output)["agents"]["codex"]["simulation"]
                self.assertEqual(sim["requested_chars"], header + 5)
                self.assertEqual(sim["total_chars"], header + listed)

    def test_codex_custom_token_budget(self):
        for tokens, expected in ((1, 3), (10000, 30000), (10001, 30000)):
            profiles = json.loads(self.invoke("--codex-max-context-tokens", str(tokens),
                                              "--context-tokens", "1000", "--chars-per-token", "3")[1])["agents"]
            self.assertEqual(profiles["codex"]["budget_chars"], expected)
            self.assertEqual(profiles["claude-code"]["budget_chars"], 30)
        for flags in (("--codex-max-context-tokens", "0"), ("--codex-max-context-tokens", "-2"),
                      ("--codex-max-context-tokens", "10", "--codex-budget-chars", "40"),
                      ("--codex-location-prefix", " ")):
            with self.subTest(flags=flags), redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as caught:
                    self.invoke(*flags)
                self.assertEqual(caught.exception.code, 2)

    def test_overlap_threshold(self):
        skills = [lint.Skill("a", "Deploy INDEXES indexes"), lint.Skill("b", "deploy indexes safely"),
                  lint.Skill("c", "!!!!"), lint.Skill("d", "")]
        matches = lint.overlaps(skills, Fraction(2, 3))
        self.assertEqual(matches, [{"skills": ["a", "b"], "score": 2 / 3, "shared_tokens": ["deploy", "indexes"]}])
        self.assertEqual(lint.overlaps(skills, Fraction(7, 10)), [])
        self.assertEqual(lint.overlaps(skills[2:], Fraction(0)), [])

    def test_cli_is_read_only_deterministic_and_advisory(self):
        for name in ("zeta", "alpha"):
            self.add(name, f"name: {name}\ndescription: check deploy indexes")
        script = self.root / "alpha" / "run.py"
        script.write_text("raise RuntimeError('must remain inert')", encoding="utf-8")
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        code, output = self.invoke("--agent", "codex", "--codex-budget-chars", "12")
        self.assertEqual(code, 0)
        result = json.loads(output)
        self.assertEqual(result["overlaps"][0]["skills"], ["alpha", "zeta"])
        self.assertEqual([row["status"] for row in result["agents"]["codex"]["simulation"]["skills"]],
                         ["dropped", "dropped"])
        self.assertEqual(self.invoke("--agent", "codex", "--codex-budget-chars", "12"), (code, output))
        self.assertEqual({p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}, before)

    def test_exit_codes_and_invalid_skills_excluded(self):
        self.add("example", "name: example\ndescription: before deploy: indexes")
        code, output = self.invoke("--codex-budget-chars", "10")
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(output)["agents"]["codex"]["simulation"]["skills"], [])
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(lint.main([str(self.root / "absent"), "--json"]), 2)
        self.assertIn("error", json.loads(output.getvalue()))
        for flag, value in (("--context-tokens", "-1"), ("--chars-per-token", "0"),
                            ("--overlap-threshold", "1.1"), ("--overlap-threshold", "NaN")):
            with self.subTest(flag=flag, value=value), redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as caught:
                    lint.main([str(self.root), flag, value])
                self.assertEqual(caught.exception.code, 2)
