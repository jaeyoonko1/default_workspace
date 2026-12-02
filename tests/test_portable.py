"""이식형 규약 도구 테스트: 임시 폴더의 repo만 사용한다."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

REAL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REAL / "scripts"))
import workspace  # noqa: E402


def cmd(*args: str, cwd: Path) -> None:
    subprocess.run(args, cwd=cwd, capture_output=True, check=True, text=True)


def ns(**kw) -> argparse.Namespace:
    return argparse.Namespace(**kw)


class PortableTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.root = self.base / "operator"
        (self.root / "config").mkdir(parents=True)
        shutil.copytree(REAL / "templates", self.root / "templates")
        shutil.copytree(REAL / "rules", self.root / "rules")
        (self.root / "config" / "projects.json").write_text('{"projects": {}}', encoding="utf-8")
        self.patch = patch.object(workspace, "ROOT", self.root)
        self.patch.start()

    def tearDown(self) -> None:
        self.patch.stop()
        self.tmp.cleanup()

    def new(self, name: str, legacy: bool = False) -> Path:
        path = self.base / name
        workspace.command_new_project(ns(name=name, legacy=legacy, path=str(path)))
        return path

    def commits(self, repo: Path) -> str:
        return workspace.git("log", "--oneline", repo=repo, check=False).stdout.strip()

    def test_common_rules_within_40_lines(self) -> None:
        lines = (REAL / "rules" / "common.md").read_text(encoding="utf-8").strip().splitlines()
        self.assertLessEqual(len(lines), 40)

    def test_new_project_installs_template_and_registers(self) -> None:
        repo = self.new("demo")
        for rel in ("AGENTS.md", "CLAUDE.md", "docs/CURRENT.md", "docs/DECISIONS.md",
                    "docs/WORKLOG.md", "docs/AGENT_TASKS.md"):
            self.assertTrue((repo / rel).is_file(), rel)
        self.assertFalse((repo / "docs" / "LEGACY_INVESTIGATION.md").exists())
        agents = (repo / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn(workspace.common_body(), agents)
        self.assertNotIn("{{", agents)
        self.assertEqual(workspace.projects()["demo"]["kind"], "repo")
        self.assertEqual(self.commits(repo), "")  # 커밋하지 않는다
        errors = [f for f in workspace.check_portability(repo) if f.level == "ERROR"]
        self.assertEqual(errors, [])

    def test_new_project_legacy_and_no_overwrite(self) -> None:
        repo = self.new("old", legacy=True)
        text = (repo / "docs" / "LEGACY_INVESTIGATION.md").read_text(encoding="utf-8")
        self.assertIn("초안", text)
        self.assertIn("고치지 않는다", text)
        self.assertEqual(workspace.projects()["old"]["kind"], "legacy")
        with self.assertRaises(workspace.WorkspaceError):
            workspace.command_new_project(ns(name="old", legacy=False, path=str(repo)))
        keep = self.base / "keep"
        keep.mkdir()
        (keep / "AGENTS.md").write_text("MINE\n", encoding="utf-8")
        workspace.command_new_project(ns(name="keep", legacy=False, mode="inplace", source=str(keep),
                                         path=str(keep), yes=True, test_command=""))
        self.assertEqual((keep / "AGENTS.md").read_text(encoding="utf-8"), "MINE\n")

    def test_existing_project_requires_approval_and_read_only_inspection(self) -> None:
        source = self.base / "original"
        source.mkdir()
        (source / "module.py").write_text("print('legacy')\n", encoding="utf-8")
        before = (source / "module.py").read_bytes()
        workspace.inspect_legacy(source)
        self.assertFalse((source / ".git").exists())
        with self.assertRaises(workspace.WorkspaceError):
            workspace.command_new_project(ns(name="adopt", legacy=False, mode="inplace",
                                             source=str(source), path=str(source), yes=False,
                                             test_command=""))
        self.assertFalse((source / ".git").exists())
        self.assertFalse((source / "AGENTS.md").exists())
        self.assertEqual(workspace.projects(), {})
        workspace.command_new_project(ns(name="adopt", legacy=False, mode="inplace",
                                         source=str(source), path=str(source), yes=True,
                                         test_command=""))
        self.assertEqual((source / "module.py").read_bytes(), before)
        self.assertTrue((source / ".git").exists())
        self.assertEqual(Path(workspace.projects()["adopt"]["path"]).resolve(), source.resolve())

    def test_copy_preserves_original_and_does_not_inherit_remote_or_secrets(self) -> None:
        source = self.base / "legacy"
        source.mkdir()
        cmd("git", "init", cwd=source)
        cmd("git", "config", "user.name", "Test", cwd=source)
        cmd("git", "config", "user.email", "a@example.invalid", cwd=source)
        cmd("git", "remote", "add", "origin", "https://git.internal.example.invalid/example/secret.git", cwd=source)
        (source / "app.py").write_text("print('source')\n", encoding="utf-8")
        (source / ".env").write_text("TOKEN=secret\n", encoding="utf-8")
        (source / "raw.tif").write_bytes(b"data")
        nested = source / "nested"
        nested.mkdir()
        (nested / ".git").write_text("gitdir: ../.git/worktrees/another\n", encoding="utf-8")
        cmd("git", "add", "app.py", cwd=source)
        cmd("git", "commit", "-m", "before", cwd=source)
        head = workspace.git("rev-parse", "HEAD", repo=source).stdout
        status = workspace.git("status", "--porcelain", repo=source).stdout
        dest = self.base / "independent"
        workspace.command_new_project(ns(name="independent", legacy=False, mode="copy",
                                         source=str(source), path=str(dest), test_command=""))
        self.assertEqual((dest / "app.py").read_bytes(), (source / "app.py").read_bytes())
        self.assertFalse((dest / ".env").exists())
        self.assertFalse((dest / "raw.tif").exists())
        self.assertFalse((dest / "nested" / ".git").exists())
        self.assertEqual(workspace.git("remote", repo=dest).stdout.strip(), "")
        self.assertNotEqual((source / ".git").resolve(), (dest / ".git").resolve())
        self.assertEqual(workspace.git("rev-parse", "HEAD", repo=source).stdout, head)
        self.assertEqual(workspace.git("status", "--porcelain", repo=source).stdout, status)

    def test_local_registry_only_and_register_existing_without_modifying_repo(self) -> None:
        repo = self.base / "existing"
        repo.mkdir()
        workspace.git("init", repo=repo)
        workspace.command_register_project(ns(name="existing", path=str(repo), test_command="python -m unittest"))
        self.assertEqual(workspace.projects()["existing"]["test_command"], "python -m unittest")
        self.assertTrue((self.root / "config" / "projects.local.json").exists())
        self.assertEqual(json.loads((self.root / "config" / "projects.json").read_text()), {"projects": {}})
        self.assertEqual(list(repo.iterdir()), [repo / ".git"])

    def test_sync_dry_run_then_apply_keeps_outside_bytes(self) -> None:
        repo = self.new("demo")
        path = repo / "AGENTS.md"
        text = path.read_text(encoding="utf-8")
        b = text.index("-->", text.index("<!-- COMMON:BEGIN")) + 3
        e = text.index("<!-- COMMON:END")
        before, after = text[:b], text[e:] + "프로젝트 전용: 건드리지 말 것\n"
        crlf = lambda t: t.replace("\r\n", "\n").replace("\n", "\r\n")
        stale = crlf(before) + "\r\n오래된 공통 규칙\r\n" + crlf(after)
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(stale)
        raw_before = path.read_bytes()
        workspace.command_sync(ns(project="demo", all=False, apply=False))
        self.assertEqual(path.read_bytes(), raw_before)  # dry-run: 불변
        workspace.command_sync(ns(project="demo", all=False, apply=True))
        out = path.read_bytes().decode("utf-8")
        self.assertTrue(out.startswith(crlf(before)))
        self.assertTrue(out.endswith(crlf(after)))
        self.assertNotIn("오래된", out)
        self.assertIn("공통 규칙 (이 구간은", out)
        self.assertEqual(out.count("\n"), out.count("\r\n"))  # CRLF 유지
        self.assertEqual(self.commits(repo), "")
        workspace.command_sync(ns(project="demo", all=False, apply=True))  # 멱등
        self.assertEqual(path.read_bytes().decode("utf-8"), out)

    def test_sync_skips_without_markers_and_validates_args(self) -> None:
        repo = self.base / "nomark"
        repo.mkdir()
        workspace.git("init", repo=repo)
        (repo / "AGENTS.md").write_text("# 내 규칙\n직접 쓴 것\n", encoding="utf-8")
        workspace.save_project("nomark", {"path": str(repo)})
        workspace.command_sync(ns(project="nomark", all=False, apply=True))
        self.assertEqual((repo / "AGENTS.md").read_text(encoding="utf-8"), "# 내 규칙\n직접 쓴 것\n")
        with self.assertRaises(workspace.WorkspaceError):
            workspace.command_sync(ns(project=None, all=False, apply=False))
        with self.assertRaises(workspace.WorkspaceError):
            workspace.find_markers("<!-- COMMON:END -->\n<!-- COMMON:BEGIN -->")

    def test_sync_reports_failure_exit_code(self) -> None:
        repo = self.new("faulty")
        (repo / "AGENTS.md").write_text("<!-- COMMON:BEGIN --> broken", encoding="utf-8")
        self.assertEqual(workspace.command_sync(ns(project="faulty", all=False, apply=False)), 1)

    def test_portability_scans_python_code(self) -> None:
        repo = self.new("unsafe")
        (repo / "main.py").write_text('SOURCE = "D:\\\\company\\\\data"\n', encoding="utf-8")
        found = workspace.check_portability(repo)
        self.assertTrue(any(f.file == "main.py" and f.code == "ABS_PATH" for f in found))

    def test_cli_menu_default_is_copy(self) -> None:
        with patch("builtins.input", return_value=""):
            self.assertEqual(workspace.choose_mode(), "copy")

    def test_portability_detects_violations(self) -> None:
        repo = self.base / "bad"
        (repo / "docs").mkdir(parents=True)
        workspace.git("init", repo=repo)
        (repo / "AGENTS.md").write_text(
            "# bad\nC:\\CODEX\\x 에서 연다\nOrca 사용\n슬랙 알림\n"
            "경로 D:\\data\\a 와 https://cdn.example.com/x.js\n`docs/NOPE.md` 와 `docs/REAL.md`\n",
            encoding="utf-8")
        (repo / "docs" / "REAL.md").write_text("ok\n", encoding="utf-8")
        workspace.save_project("bad", {"path": str(repo)})
        found = workspace.check_portability(repo)
        codes = {f.code for f in found}
        for code in ("HOME_PATH", "ORCA", "SLACK", "ABS_PATH", "EXTERNAL_URL",
                     "MISSING_REF", "NO_MARKER", "NO_CURRENT"):
            self.assertIn(code, codes)
        self.assertEqual(len([f for f in found if f.code == "MISSING_REF"]), 1)
        self.assertEqual(workspace.command_portability(ns(project="bad", stale_days=30)), 1)

    def test_portability_flags_stale_current(self) -> None:
        repo = self.new("demo")
        cur = repo / "docs" / "CURRENT.md"
        today = workspace.date.today().isoformat()
        cur.write_text(cur.read_text(encoding="utf-8").replace(today, "2020-01-01"), encoding="utf-8")
        self.assertIn("STALE", [f.code for f in workspace.check_portability(repo)])

    def test_cold_start_pack_clones_without_remote(self) -> None:
        repo = self.new("demo")
        cmd("git", "config", "user.name", "Fixture", cwd=repo)
        cmd("git", "config", "user.email", "f@example.invalid", cwd=repo)
        cmd("git", "add", ".", cwd=repo)
        cmd("git", "commit", "-m", "init", cwd=repo)
        out = self.base / "cold"
        workspace.command_cold_start(ns(project="demo", task=None, out=str(out)))
        clone = out / "repo"
        self.assertTrue((clone / "docs" / "CURRENT.md").is_file())
        self.assertEqual(workspace.git("remote", repo=clone).stdout.strip(), "")
        packs = list((self.root / "runs" / "demo").glob("COLDSTART-*.md"))
        self.assertEqual(len(packs), 1)
        text = packs[0].read_text(encoding="utf-8")
        self.assertIn("채점표", text)
        with self.assertRaises(workspace.WorkspaceError):
            workspace.command_cold_start(ns(project="demo", task=None, out=str(out)))


if __name__ == "__main__":
    unittest.main()
