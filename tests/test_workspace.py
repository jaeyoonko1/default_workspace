"""Self-contained safety tests; create Git repos only inside temporary folders."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import sys


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import workspace  # noqa: E402


def cmd(*args: str, cwd: Path) -> None:
    subprocess.run(args, cwd=cwd, capture_output=True, check=True, text=True)


class WorkspaceTests(unittest.TestCase):
    def test_task_id_rejects_path_traversal(self) -> None:
        for value in ("../../escape", "bad/x", "a", ".hidden", "", "key space"):
            with self.assertRaises(workspace.WorkspaceError):
                workspace.valid_task_id(value)

    def test_worktree_and_handoff_without_main_mutation(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            repo = base / "apprepo"
            repo.mkdir()
            cmd("git", "init", "-b", "main", cwd=repo)
            cmd("git", "config", "user.name", "Fixture User", cwd=repo)
            cmd("git", "config", "user.email", "fixture@example.invalid", cwd=repo)
            (repo / "README.md").write_text("fixture\n", encoding="utf-8")
            cmd("git", "add", "README.md", cwd=repo)
            cmd("git", "commit", "-m", "initial", cwd=repo)
            root = base / "operator"
            (root / "config").mkdir(parents=True)
            (root / "templates").mkdir()
            shutil.copy2(Path(__file__).resolve().parents[1] / "templates" / "UX_EXPERIMENT.md",
                         root / "templates" / "UX_EXPERIMENT.md")
            (root / "config" / "projects.json").write_text(
                json.dumps({"projects": {"fixture": {"path": str(repo)}}}), encoding="utf-8"
            )
            with patch.object(workspace, "ROOT", root):
                args = argparse.Namespace(project="fixture", task_id="V-012", agent="claude", dry_run=False, ux=True)
                workspace.command_start(args)
                target = workspace.worktree_path("fixture", "V-012", "claude")
                self.assertTrue((target / "README.md").exists())
                self.assertTrue((root / "runs" / "fixture" / "V-012-claude.md").exists())
                ux_plan = root / "runs" / "fixture" / "V-012-claude-UX.md"
                self.assertTrue(ux_plan.exists())
                self.assertIn("fixture / V-012", ux_plan.read_text(encoding="utf-8"))
                single_prompt = root / "runs" / "fixture" / "V-012-claude-PROMPT.md"
                self.assertTrue(single_prompt.exists())
                prompt_text = single_prompt.read_text(encoding="utf-8")
                self.assertIn("UX_DISCOVERY.md", prompt_text)
                self.assertNotIn("IMPLEMENT.md", prompt_text)
                self.assertEqual(workspace.git("status", "--porcelain", repo=repo).stdout.strip(), "")
                self.assertEqual(workspace.git("branch", "--show-current", repo=repo).stdout.strip(), "main")
                self.assertEqual(workspace.main(["start", "fixture", "V-012", "claude"]), 2)
                (target / "README.md").write_text("fixture changed\n", encoding="utf-8")
                with self.assertRaises(workspace.WorkspaceError):
                    workspace.command_review(argparse.Namespace(
                        project="fixture", task_id="V-012", reviewer="codex",
                        implementer="claude", dry_run=False,
                    ))
                cmd("git", "add", "README.md", cwd=target)
                cmd("git", "commit", "-m", "feature", cwd=target)
                workspace.command_review(argparse.Namespace(
                    project="fixture", task_id="V-012", reviewer="codex",
                    implementer="claude", dry_run=False,
                ))
                review_dir = root / "worktrees" / "fixture" / "codex-review-V-012"
                self.assertEqual((review_dir / "README.md").read_text(), "fixture changed\n")
                self.assertEqual(workspace.git("rev-parse", "HEAD", repo=review_dir).stdout,
                                 workspace.git("rev-parse", "HEAD", repo=target).stdout)
                self.assertEqual(workspace.git("branch", "--show-current", repo=review_dir).stdout.strip(), "")
                self.assertEqual(workspace.git("branch", "--show-current", repo=repo).stdout.strip(), "main")
                handoff = argparse.Namespace(
                    project="fixture", task_id="V-012", agent="claude",
                    summary="검증용 샘플", tests="미실행", next="리뷰", blocker="없음",
                )
                workspace.command_handoff(handoff)
                saved = (root / "handoffs" / "fixture" / "V-012-claude.md").read_text(encoding="utf-8")
                self.assertIn("이 명령은 테스트를 실행하지 않음", saved)
                self.assertIn("agent/claude/V-012", saved)


if __name__ == "__main__":
    unittest.main()

