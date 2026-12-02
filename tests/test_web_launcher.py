"""Bridge contract: synthetic fixtures and mocked process launch, no external AI."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import web_launcher as w


class BridgeTests(unittest.TestCase):
    def test_approval_and_no_arbitrary_project(self):
        api = w.Api()
        self.assertFalse(api.start({"mode": "fresh", "agent": "Codex", "name": "Demo"})["ok"])
        with patch.object(api, "_projects", return_value=[]):
            self.assertFalse(api.start({"mode": "existing", "agent": "터미널만",
                                        "project": "/not-selected"})["ok"])

    def test_existing_does_not_mutate_git(self):
        api = w.Api()
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            with patch.object(api, "_projects", return_value=[{"path": str(path), "name": "Demo"}]), \
                 patch.object(w.core, "git_root"), patch.object(w.core, "terminal_command"), \
                 patch.object(w.core, "run_cli") as cli, patch.object(w, "clipboard") as cb, \
                 patch.object(w, "spawn_terminal") as spawn:
                r = api.start({"mode": "existing", "agent": "터미널만",
                               "project": str(path), "task": "sample"})
                self.assertTrue(r["ok"], r)
                cli.assert_not_called()
                spawn.assert_called_once_with("터미널만", path)
                self.assertIn("sample", cb.call_args.args[0])

    def test_legacy_requires_one_time_token(self):
        api = w.Api()
        with TemporaryDirectory() as tmp:
            api._source = Path(tmp).resolve()
            req = {"mode": "legacy", "agent": "터미널만", "name": "NewApp", "source": str(api._source)}
            with patch.object(api, "_validate_name"), patch.object(w.core, "terminal_command"), \
                 patch.object(w.core, "run_cli", return_value="inspection") as cli, \
                 patch.object(api, "_finish", return_value={"path": "Demo"}):
                r = api.start(req)
                self.assertTrue(r["pending"])
                self.assertEqual(cli.call_args.args[0], "inspect-legacy")
                self.assertFalse(api.confirm_legacy("wrong")["ok"])
                self.assertEqual(cli.call_count, 1)
                self.assertTrue(api.confirm_legacy(r["token"])["ok"])
                self.assertEqual(cli.call_args.args[0], "new-project")
                self.assertFalse(api.confirm_legacy(r["token"])["ok"])

    def test_metadata_read_only_and_bound(self):
        api = w.Api()
        self.assertFalse(api.project_metadata(["/not-selected"])["ok"])
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            w.core.ws.git("init", repo=path)
            (path / "untracked.txt").write_text("demo", encoding="utf-8")
            before = w.core.ws.git("status", "--porcelain", repo=path).stdout
            with patch.object(api, "_projects", return_value=[{"path": str(path), "name": "Demo"}]):
                r = api.project_metadata([str(path)])
                self.assertTrue(r["ok"], r)
                self.assertEqual(r["items"][str(path)]["state"], "dirty")
                self.assertEqual(r["items"][str(path)]["changed"], 1)
            self.assertEqual(w.core.ws.git("status", "--porcelain", repo=path).stdout, before)

    def test_launch_failure_retains_recovery_actions(self):
        api = w.Api()
        with patch.object(w, "clipboard", side_effect=OSError("clipboard")), \
             patch.object(w, "spawn_terminal", side_effect=OSError("terminal")):
            r = api._finish(Path("."), "sample", "터미널만", "prepared")
            self.assertTrue(r["warning"])
            self.assertEqual(api._last_prompt, "sample")
            self.assertIn("clipboard", r["log"])


if __name__ == "__main__":
    unittest.main()
