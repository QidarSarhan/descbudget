from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from test_requirements import lint


SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "descbudget" / "scripts" / "skill_lint.py"


class CollisionTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.project = root / "project"
        self.user = root / "user"
        self.project.mkdir()
        self.user.mkdir()
        self.add_skill(self.project, "example")

    def add_skill(self, root, name):
        directory = root / name
        directory.mkdir()
        (directory / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: Example description\n---\n", encoding="utf-8"
        )

    def invoke(self, *flags, output="--json"):
        args = [sys.executable, str(SCRIPT), str(self.project), *flags]
        if output:
            args.append(output)
        completed = subprocess.run(args, capture_output=True, text=True, check=False)
        self.assertEqual(completed.stderr, "")
        return completed.returncode, json.loads(completed.stdout) if output else completed.stdout

    def test_prototype_outcomes_and_evidence(self):
        self.add_skill(self.user, "example")
        self.add_skill(self.user, "user-only")
        code, report = self.invoke("--user-root", str(self.user))
        self.assertEqual(code, 0)
        self.assertEqual({(row["skill"], row["rule"]) for row in report["collisions"]},
                         {("example", "LINT-005")})
        self.assertEqual(len(report["collisions"]), 8)
        self.assertEqual({row["agent"]: (row["collision"], row["evidence"], row["prototype_evidence"])
                          for row in report["collisions"]}, {
            "claude-code": ("user-wins", "official", "official"),
            "codex": ("both-listed", "official", "official"),
            "copilot-cli": ("project-wins", "derived", "single-agent"),
            "gemini-cli": ("project-wins", "derived", "single-agent"),
            "hermes": ("project-wins", "derived", "single-agent"),
            "antigravity": ("project-wins", "derived", "single-agent"),
            "cursor": ("undefined", "unknown", "none"),
            "opencode": ("undefined", "unknown", "none"),
        })

    def test_strict_collision_and_text_report(self):
        self.add_skill(self.user, "example")
        code, output = self.invoke("--user-root", str(self.user), "--strict", output=None)
        self.assertEqual(code, 1)
        self.assertIn("LINT-005 example: codex: both-listed", output)
        self.assertIn("8 collision finding(s)", output)

    def test_no_collision_for_folder_without_skill_file(self):
        (self.user / "example").mkdir()
        code, report = self.invoke("--user-root", str(self.user), "--strict")
        self.assertEqual(code, 0)
        self.assertEqual(report["collisions"], [])

    def test_invalid_frontmatter_and_mismatched_names_do_not_collide(self):
        self.add_skill(self.user, "example")
        for root in (self.project, self.user):
            path = root / "example" / "SKILL.md"
            original = path.read_text(encoding="utf-8")
            for contents in ("missing frontmatter", original.replace("name: example", "name: other")):
                with self.subTest(root=root, contents=contents):
                    path.write_text(contents, encoding="utf-8")
                    self.assertEqual(lint.collisions(self.project, self.user), [])
            path.write_text(original, encoding="utf-8")

    def test_folder_case_follows_filesystem_and_uses_validated_name(self):
        directory = self.user / "Example"
        directory.mkdir()
        contents = "---\nname: example\ndescription: Example description\n---\n"
        (directory / "SKILL.md").write_text(contents, encoding="utf-8")
        insensitive = (self.user / "example").exists()
        skill, issues = lint.lint_skill(directory)
        rows = lint.collisions(self.project, self.user)
        if insensitive:
            self.assertEqual(issues, [])
            self.assertEqual(skill.name, "example")
            self.assertEqual(len(rows), 8)
            self.assertEqual({row["skill"] for row in rows}, {"example"})
        else:
            self.assertIsNone(skill)
            self.assertEqual([rule for rule, _ in issues], ["folder"])
            self.assertEqual(rows, [])

    def test_unreadable_entries_do_not_hide_other_collisions(self):
        self.add_skill(self.user, "example")
        self.add_skill(self.project, "denied-directory")
        self.add_skill(self.project, "denied-file")
        blocked = {self.project / "denied-directory", self.project / "denied-file" / "SKILL.md"}
        original_lstat = Path.lstat

        def lstat(path):
            if path in blocked:
                raise PermissionError("access denied")
            return original_lstat(path)

        with patch.object(Path, "lstat", lstat):
            self.assertEqual([path.name for path in lint.skill_directories(self.project)],
                             ["denied-file", "example"])
            self.assertIsNone(lint.lint_skill(self.project / "denied-file")[0])
            rows = lint.collisions(self.project, self.user)
            self.assertEqual(len(rows), 8)
            self.assertEqual({row["skill"] for row in rows}, {"example"})

    def test_missing_collision_rules_get_a_clear_cli_error(self):
        missing = self.project / "missing-collision-rules.json"
        message = f"missing collision rules file: {missing}"
        args = [str(self.project), "--user-root", str(self.user)]
        with patch.object(lint, "COLLISION_RULES_PATH", missing):
            with self.assertRaisesRegex(ValueError, "missing collision rules file"):
                lint.collisions(self.project, self.user)
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr:
                self.assertEqual(lint.main(args + ["--json"]), 2)
                self.assertEqual(json.loads(stdout.getvalue()), {"error": message})
                self.assertEqual(stderr.getvalue(), "")
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr:
                self.assertEqual(lint.main(args), 2)
                self.assertEqual(stdout.getvalue(), "")
                self.assertEqual(stderr.getvalue(), f"descbudget: {message}\n")


    def test_invalid_user_root_returns_input_error(self):
        regular_file = self.user / "file"
        regular_file.touch()
        for root in (self.user / "missing", regular_file):
            for flags in ((), ("--strict",)):
                with self.subTest(root=root.name, flags=flags):
                    code, result = self.invoke("--user-root", str(root), *flags)
                    self.assertEqual(code, 2)
                    self.assertEqual(set(result), {"error"})
                    self.assertIn(root.name, result["error"])

    def test_collision_reporting_is_opt_in(self):
        self.add_skill(self.user, "example")
        code, report = self.invoke("--strict")
        self.assertEqual(code, 0)
        self.assertNotIn("collisions", report)

    def test_strict_fails_on_truncated_or_dropped_skills(self):
        header = len("- example (file: ~/.agents/skills/example/SKILL.md)\n")
        for budget, status in ((str(header + 3), "truncated"), ("0", "dropped")):
            with self.subTest(status=status):
                flags = ("--agent", "codex", "--codex-descriptions", "--codex-budget-chars", budget)
                code, report = self.invoke(*flags)
                self.assertEqual(code, 0)
                self.assertEqual(report["agents"]["codex"]["simulation"]["counts"][status], 1)
                self.assertEqual(self.invoke(*flags, "--strict"), (1, report))


    def test_hidden_directories_do_not_collide(self):
        for root in (self.project, self.user):
            self.add_skill(root, ".hid")
        code, report = self.invoke("--user-root", str(self.user), "--strict")
        self.assertEqual(code, 0)
        self.assertEqual(report["issues"], [])
        self.assertEqual(report["collisions"], [])

    def test_symlinked_skill_directories_and_files_do_not_collide(self):
        self.add_skill(self.project, "linked-directory")
        self.add_skill(self.project, "linked-file")
        user_directory = self.user / "linked-file"
        user_directory.mkdir()
        try:
            (self.user / "linked-directory").symlink_to(
                self.project / "linked-directory", target_is_directory=True
            )
            (user_directory / "SKILL.md").symlink_to(self.project / "linked-file" / "SKILL.md")
        except (NotImplementedError, OSError) as exc:
            self.skipTest(f"cannot create symlinks: {exc}")
        code, report = self.invoke("--user-root", str(self.user), "--strict")
        self.assertEqual(code, 0)
        self.assertEqual(report["collisions"], [])

        self.add_skill(self.user, "example")
        project_file = self.project / "example" / "SKILL.md"
        project_file.unlink()
        project_file.symlink_to(self.user / "example" / "SKILL.md")
        code, report = self.invoke("--user-root", str(self.user))
        self.assertEqual(code, 1)
        self.assertEqual(report["collisions"], [])
        self.assertEqual([issue["rule"] for issue in report["issues"]], ["file"])

    def test_only_link_reparse_tags_are_skipped(self):
        self.add_skill(self.user, "example")
        project_skill = self.project / "example"
        original_lstat = Path.lstat
        tags = (
            (0xA0000003, False),
            (0xA000000C, False),
            (0x9000001A, True),  # IO_REPARSE_TAG_CLOUD
            (None, True),
        )
        for tag, included in tags:
            with self.subTest(tag=tag):
                info = SimpleNamespace(st_mode=stat.S_IFDIR,
                                       st_file_attributes=0x0400)  # FILE_ATTRIBUTE_REPARSE_POINT
                if tag is not None:
                    info.st_reparse_tag = tag

                def lstat(path):
                    return info if path == project_skill else original_lstat(path)

                with patch.object(Path, "lstat", lstat):
                    self.assertEqual(list(lint.skill_directories(self.project)),
                                     [project_skill] if included else [])
                    self.assertEqual(len(lint.collisions(self.project, self.user)),
                                     8 if included else 0)

    def test_extra_budget_profile_without_cli_override(self):
        rules = json.loads(lint.RULES_PATH.read_text(encoding="utf-8"))
        rules["extra-agent"] = dict(rules["codex"], unknown_context_chars=None)
        rules_path = self.user / "agent_rules.json"
        rules_path.write_text(json.dumps(rules), encoding="utf-8")
        with patch.object(lint, "RULES_PATH", rules_path):
            for flags, code in (([], 0), (["--user-root", str(self.user / "missing")], 2)):
                with self.subTest(flags=flags), redirect_stdout(io.StringIO()) as stdout:
                    with redirect_stderr(io.StringIO()) as stderr:
                        self.assertEqual(lint.main([str(self.project), "--json", *flags]), code)
                    self.assertEqual(stderr.getvalue(), "")
                    result = json.loads(stdout.getvalue())
                    if code == 0:
                        estimate = result["agents"]["extra-agent"]
                        self.assertEqual(estimate["budget_basis"], "context required")
                        self.assertIsNone(estimate["budget_chars"])
                        self.assertIsNone(estimate["simulation"])
                    else:
                        self.assertEqual(set(result), {"error"})

    def test_library_print_report_escapes_text_for_cp1252(self):
        result = {"issues": [{"skill": "example", "rule": "file", "message": "\u0645"}],
                  "agents": {}, "overlaps": []}
        with io.TextIOWrapper(io.BytesIO(), encoding="cp1252") as stdout:
            with io.TextIOWrapper(io.BytesIO(), encoding="cp1252") as stderr:
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    lint.print_report(result)
                self.assertEqual(stderr.errors, "backslashreplace")
            stdout.flush()
            self.assertIn(b"example: file: \\u0645", stdout.buffer.getvalue())
