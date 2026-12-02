from pathlib import Path
import sys
import tempfile
import unittest
import re
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import install_design_skills as s


class DesignSkillsTests(unittest.TestCase):
    def test_standard_layout(self):
        for name in s.NAMES:
            folder = s.ROOT / "skills" / name
            content = (folder / "SKILL.md").read_text(encoding="utf-8")
            self.assertRegex(name, r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
            self.assertTrue(content.startswith(f"---\nname: {name}\n"))
            self.assertTrue((folder / "references/workflow.md").is_file())
            self.assertLess(len(re.search(r"^description: (.*)$", content, re.M).group(1)), 1025)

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
