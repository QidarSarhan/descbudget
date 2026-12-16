from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_requirements import ROOT, lint

sys.path.insert(0, str(ROOT / "tools"))
import build


class AuditLimits(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.project = self.base / "project"
        self.user = self.base / "user"
        self.project.mkdir()
        self.user.mkdir()

    def add(self, name, root=None):
        path = (root or self.project) / name / "SKILL.md"
        path.parent.mkdir()
        path.write_bytes(f"---\nname: {name}\ndescription: shared words\n---\n".encode())
        return path

    def invoke(self, expected, *args):
        with redirect_stdout(io.StringIO()) as out:
            code = lint.main([str(self.project), "--json", *args])
        result = json.loads(out.getvalue())
        self.assertEqual(code, expected, result.get("error"))
        if expected == 2:
            self.assertEqual(set(result), {"error"})
        return result

    def test_byte_limit_before_decode_in_both_roots_and_rules(self):
        path = self.add("example")
        data = path.read_bytes().ljust(lint.MAX_FILE_BYTES, b"x")
        path.write_bytes(data)
        self.invoke(0)
        path.write_bytes(data + b"\xff")
        self.assertIn("byte limit", self.invoke(2)["error"])
        with patch.object(lint, "RULES_PATH", path):
            self.assertIn("byte limit", self.invoke(2)["error"])
        path.parent.rename(self.user / "example")
        self.assertIn("byte limit", self.invoke(2, "--user-root", str(self.user))["error"])

    def test_directory_limit_counts_invalid_skills_but_skips_hidden_and_files(self):
        self.add("one")
        (self.project / ".hidden").mkdir()
        (self.project / "ordinary").touch()
        with patch.object(lint, "MAX_SKILLS", 1):
            self.invoke(0)
            (self.project / "missing").mkdir()
            self.assertIn("directory limit", self.invoke(2)["error"])
            (self.project / "missing").rename(self.user / "missing")
            self.add("two", self.user)
            self.assertIn("directory limit", self.invoke(2, "--user-root", str(self.user))["error"])

    def test_dense_overlaps_fail_without_partial_report(self):
        self.add("one")
        self.add("two")
        with patch.object(lint, "MAX_FINDINGS", 1):
            self.assertEqual(len(self.invoke(0)["overlaps"]), 1)
            self.add("three")
            self.assertIn("overlap finding limit", self.invoke(2)["error"])

    def test_lint_and_collision_limits(self):
        path = self.add("one")
        self.add("one", self.user)
        with patch.object(lint, "MAX_FINDINGS", 1):
            self.assertIn("collision finding limit", self.invoke(2, "--user-root", str(self.user))["error"])
            path.write_bytes(path.read_bytes() + b"[x](missing)\n" * 2)
            self.assertIn("lint finding limit", self.invoke(2)["error"])
            path.unlink()
            (self.project / "two").mkdir()
            self.assertIn("lint finding limit", self.invoke(2)["error"])

    def test_long_link_diagnostic_is_bounded(self):
        path = self.add("one")
        path.write_bytes(path.read_bytes() + b"[x](../" + b"x" * 4096 + b")")
        message = self.invoke(1)["issues"][0]["message"]
        self.assertLessEqual(len(message), lint.MAX_MESSAGE_CHARS)
        self.assertTrue(message.endswith("..."))

    def test_project_is_read_once_for_budget_and_collisions(self):
        path = self.add("one")
        self.add("one", self.user)
        with patch.object(lint, "read_input", wraps=lint.read_input) as read:
            result = self.invoke(0, "--user-root", str(self.user))
        self.assertTrue(result["collisions"])
        self.assertEqual(sum(args == (path,) for args, _ in read.call_args_list), 1)

    def test_unreadable_skill_is_a_finding_while_missing_root_is_fatal(self):
        path = self.add("one")
        original = lint.read_input

        def denied(candidate):
            if candidate == path:
                raise PermissionError("denied")
            return original(candidate)

        with patch.object(lint, "read_input", denied):
            self.assertEqual(self.invoke(1)["issues"][0]["rule"], "file")
        self.project = self.base / "missing"
        self.invoke(2)

    def test_file_replaced_between_check_and_open(self):
        path = self.add("one")
        other = self.base / "replacement"
        other.write_bytes(path.read_bytes())
        original = os.open

        def replace_before_open(name, flags):
            if Path(name) == path:
                os.replace(other, path)
            return original(name, flags)

        with patch.object(os, "open", replace_before_open):
            self.assertIn("changed", self.invoke(1)["issues"][0]["message"])

    def test_build_read_limit_and_failed_replace_preserve_file(self):
        target = self.base / "artifact"
        target.write_bytes(b"previous")
        with patch.object(build, "MAX_BUILD_BYTES", 4):
            with self.assertRaisesRegex(build.BuildError, "byte limit"):
                build._read_bytes(target)
        previous = set(self.base.iterdir())
        with patch.object(os, "replace", side_effect=OSError("interrupted")):
            with self.assertRaisesRegex(OSError, "interrupted"):
                build._atomic_write(target, b"next")
        self.assertEqual(target.read_bytes(), b"previous")
        self.assertEqual(set(self.base.iterdir()), previous)
        build._atomic_write(target, b"next")
        self.assertEqual(target.read_bytes(), b"next")

    def test_build_rejects_linked_sources_and_output_parents(self):
        path = self.add("one", self.user)
        link = self.project / "outside"
        try:
            link.symlink_to(path.parent, target_is_directory=True)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(str(exc))
        original = path.read_bytes()
        with self.assertRaises(build.BuildError):
            build._read_bytes(link / "SKILL.md")
        with self.assertRaises(build.BuildError):
            build._atomic_write(link / "SKILL.md", b"changed")
        self.assertEqual(path.read_bytes(), original)
