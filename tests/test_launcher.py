"""Launcher helper tests and optional GUI smoke; no real AI invocation."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import launcher


class LauncherTests(unittest.TestCase):
    def test_discovery_and_alias(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "factory"
            root.mkdir()
            project = root.parent / "Demo"
            project.mkdir()
            (project / ".git").mkdir()
            other = root.parent / "plain"
            other.mkdir()
            self.assertEqual(launcher.discover(root, {}), [("Demo", project.resolve())])
            entries = {"Demo": {"path": str(other)}}
            self.assertEqual(launcher.project_alias(project, entries), ("Demo-2", False))
            self.assertEqual(launcher.project_alias(other, entries), ("Demo", True))

    def test_shell_input_is_not_task(self):
        with patch.object(launcher.shutil, "which", return_value="C:\\Program Files\\Claude\\claude.cmd"):
            args = launcher.terminal_command("Claude Code", windows=True)
            self.assertEqual(args[1:3], ["/d", "/k"])
            self.assertEqual(args[-1], 'call "C:\\Program Files\\Claude\\claude.cmd"')
        with patch.object(launcher.shutil, "which", return_value="C:\\bad%PATH%\\claude.cmd"):
            with self.assertRaises(ValueError):
                launcher.terminal_command("Claude Code", windows=True)
        with self.assertRaises(ValueError):
            launcher.terminal_command("arbitrary", windows=True)

    def test_brief_preserves_sections(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "brief.md"
            p.write_text("## 문제\n[이번 변경이 필요한 현업 문제를 작성]\n"
                         "## 목표\n[완료 후 사용자가 할 수 있어야 하는 일]\n## 검증\n",
                         encoding="utf-8")
            launcher.populate_brief(p, "Fix sample error")
            self.assertIn("Fix sample error", p.read_text(encoding="utf-8"))
            self.assertIn("## 검증", p.read_text(encoding="utf-8"))
            with self.assertRaises(RuntimeError):
                launcher.populate_brief(p, "no overwrite")

    def test_cli_args_and_prompt(self):
        self.assertEqual(launcher.cli_args("register-project", "Demo", "--path", "A & B")[-1], "A & B")
        self.assertIn("AGENTS.md", launcher.direct_prompt("hello"))
        self.assertIn("hello", launcher.direct_prompt("hello"))
        self.assertIn("LEGACY_INVESTIGATION.md", launcher.direct_prompt("x", True))


if __name__ == "__main__":
    unittest.main()
