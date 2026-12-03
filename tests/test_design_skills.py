from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import re
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import install_design_skills as s


class DesignSkillsTests(unittest.TestCase):
    def test_standard_layout_and_links(self):
        for name in s.NAMES:
            folder = s.ROOT / "skills" / name
            content = (folder / "SKILL.md").read_text(encoding="utf-8")
            self.assertRegex(name, r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
            self.assertTrue(content.startswith(f"---\nname: {name}\n"))
            self.assertLess(len(re.search(r"^description: (.*)$", content, re.M).group(1)), 1025)
            refs = re.findall(r"\]\((references/[^)]+)\)", content)
            self.assertEqual(set(refs), {"references/workflow.md", "references/visual.md"})
            for ref in refs:
                self.assertTrue((folder / ref).is_file())

    def test_shared_workflow_identical(self):
        refs = [(s.ROOT / "skills" / name / "references/workflow.md").read_bytes() for name in s.NAMES]
        self.assertEqual(refs[0], refs[1])

    def test_local_install_and_conflict(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            self.assertEqual(s.install(home, ("claude", "codex")), 0)
            self.assertFalse((home / ".claude").exists())
            self.assertEqual(s.install(home, ("claude", "codex"), True), 0)
            dst = home / ".claude/skills/design-premium/SKILL.md"
            self.assertTrue(dst.is_file())
            self.assertTrue((home / ".agents/skills/design-simple/references/workflow.md").is_file())
            dst.write_text("local changes", encoding="utf-8")
            self.assertEqual(s.install(home, ("claude", "codex"), True), 2)
            self.assertEqual(dst.read_text(encoding="utf-8"), "local changes")

    def test_update_dry_run_backup_and_idempotence(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            self.assertEqual(s.install(home, ("claude", "codex"), True), 0)
            old = home / ".claude/skills/design-premium"
            (old / "SKILL.md").write_text("local changes", encoding="utf-8")
            (old / "extra.md").write_text("custom file", encoding="utf-8")
            backup_root = home / ".claude/design-skill-backups"
            self.assertEqual(s.install(home, ("claude", "codex"), update=True), 0)
            self.assertFalse(backup_root.exists())
            self.assertEqual(s.install(home, ("claude", "codex"), True, update=True), 0)
            backups = list(backup_root.glob("design-premium.backup-*"))
            self.assertEqual(len(backups), 1)
            self.assertEqual((backups[0] / "SKILL.md").read_text(encoding="utf-8"), "local changes")
            self.assertEqual((backups[0] / "extra.md").read_text(encoding="utf-8"), "custom file")
            self.assertEqual(s.files(old), s.files(s.ROOT / "skills/design-premium"))
            self.assertEqual(s.install(home, ("claude", "codex"), True, update=True), 0)
            self.assertEqual(len(list(backup_root.glob("*"))), 1)
            self.assertEqual({p.name for p in old.parent.iterdir()}, set(s.NAMES))

    def test_failed_swap_restores_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            self.assertEqual(s.install(home, ("claude",), True), 0)
            dst = home / ".claude/skills/design-premium"
            (dst / "SKILL.md").write_text("local changes", encoding="utf-8")
            before = s.files(dst)
            real_rename = Path.rename
            def fail_staged(path, target):
                if path.name == "staged":
                    raise OSError("simulated swap failure")
                return real_rename(path, target)
            with patch.object(Path, "rename", fail_staged):
                with self.assertRaises(OSError):
                    s.install(home, ("claude",), True, update=True)
            self.assertEqual(s.files(dst), before)

    def test_unsafe_existing_destination_rejected_before_any_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            bad = home / ".agents/skills/design-simple"
            bad.parent.mkdir(parents=True)
            bad.write_text("not a skill directory", encoding="utf-8")
            with self.assertRaises(ValueError):
                s.install(home, ("claude", "codex"), True, update=True)
            self.assertFalse((home / ".claude").exists())
            self.assertEqual(bad.read_text(encoding="utf-8"), "not a skill directory")


if __name__ == "__main__":
    unittest.main()
