"""Tests for agy_agents.py. Standard library only.

    python -m unittest discover tests
"""

import contextlib
import importlib.util
import io
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AGENTS = ROOT / "plugins" / "academic-writing" / "agents"

spec = importlib.util.spec_from_file_location("agy_agents", ROOT / "agy_agents.py")
agy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(agy)


def run(argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        code = agy.main(argv)
    return code, out.getvalue()


class TestMapping(unittest.TestCase):
    def test_reviewer_tools(self):
        self.assertEqual(agy.agy_tools(["Read", "Grep", "Glob", "Write"]),
                         ["read_file", "run_command", "write_file", "edit_file"])

    def test_supervisor_tools(self):
        self.assertEqual(agy.agy_tools(["Read", "Grep", "Glob", "Write", "Skill"]),
                         ["read_file", "run_command", "write_file", "edit_file"])

    def test_agy_names_pass_through(self):
        self.assertEqual(agy.agy_tools(["read_file", "write_file"]), ["read_file", "write_file"])

    def test_unknown_tool_refused(self):
        with self.assertRaises(ValueError):
            agy.agy_tools(["Read", "WebFetch"])

    def test_both_list_forms_parse(self):
        self.assertEqual(agy.parse_tools("Read, Grep"), ["Read", "Grep"])
        self.assertEqual(agy.parse_tools("[Read, Grep]"), ["Read", "Grep"])


class TestFolder(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        for agent in AGENTS.glob("*.md"):
            shutil.copy(agent, self.tmp / agent.name)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_rewrites_every_shipped_agent_and_only_the_tools_line(self):
        before = {p.name: p.read_text(encoding="utf-8").replace("\r\n", "\n") for p in self.tmp.glob("*.md")}
        code, out = run(["--dir", str(self.tmp)])
        self.assertEqual(code, 0)
        for name, text in before.items():
            after = (self.tmp / name).read_text(encoding="utf-8")
            self.assertIn("tools: [read_file, run_command, write_file, edit_file]", after)
            changed = [(a, b) for a, b in zip(text.splitlines(), after.splitlines()) if a != b]
            self.assertEqual(len(changed), 1, name)
            self.assertTrue(changed[0][0].startswith("tools:"), name)

    def test_check_reports_then_passes_after_rewrite(self):
        code, _ = run(["--dir", str(self.tmp), "--check"])
        self.assertEqual(code, 1)
        run(["--dir", str(self.tmp)])
        code, out = run(["--dir", str(self.tmp), "--check"])
        self.assertEqual(code, 0)
        self.assertIn("already", out)

    def test_second_run_changes_nothing(self):
        run(["--dir", str(self.tmp)])
        snapshot = {p.name: p.read_bytes() for p in self.tmp.glob("*.md")}
        run(["--dir", str(self.tmp)])
        self.assertEqual(snapshot, {p.name: p.read_bytes() for p in self.tmp.glob("*.md")})

    def test_missing_folder(self):
        code, _ = run(["--dir", str(self.tmp / "absent")])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
