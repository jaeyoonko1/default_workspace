"""Local HTML desktop shell. Trusted inline UI; no web server or remote assets."""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import uuid
from functools import wraps
from concurrent.futures import ThreadPoolExecutor

import launcher as core

ROOT = core.ROOT
HTML = ROOT / "ui" / "launcher.html"


def guarded(fn):
    @wraps(fn)
    def wrapper(self, *args):
        with self._lock:
            try:
                return dict(ok=True, **fn(self, *args))
            except Exception as exc:
                return {"ok": False, "error": str(exc)}
    return wrapper


def clipboard(text: str):
    if os.name == "nt":
        # clip.exe detects the UTF-16LE BOM. No shell, no task text in argv.
        command = [shutil.which("clip.exe") or "clip.exe"]
        data = ("\ufeff" + text).encode("utf-16-le")
    elif sys.platform == "darwin":
        command, data = ["pbcopy"], text.encode("utf-8")
    else:
        command, data = ["xclip", "-selection", "clipboard"], text.encode("utf-8")
    subprocess.run(command, input=data, check=True, timeout=10,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def spawn_terminal(agent, path):
    cmd = core.terminal_command(agent)
    if os.name == "nt" and agent != core.AGENTS[0]:
        # cmd.exe does not interpret C-runtime backslash-escaped quotes.
        # core validates the resolved executable path before constructing CALL.
        cmd = f'"{cmd[0]}" /d /k {cmd[-1]}'
    subprocess.Popen(cmd, cwd=path,
                     creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))


def project_metadata(path: Path):
    """Read-only status; do not fetch, write index, or invoke a configured fsmonitor."""
    command = ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", "-C", str(path)]
    env = dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")
    def git(*args):
        return subprocess.run(command + list(args), capture_output=True, check=True,
                              timeout=3, env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
    try:
        raw = git("status", "--porcelain=v2", "--branch", "-z", "--untracked-files=normal")
        records = raw.split(b"\0")
        branch, count, skip = "—", 0, False
        for record in records:
            if skip:
                skip = False
                continue
            if record.startswith(b"# branch.head "):
                branch = record[len(b"# branch.head "):].decode("utf-8", "replace")
            elif record.startswith((b"1 ", b"2 ", b"u ", b"? ")):
                count += 1
                skip = record.startswith(b"2 ")
        try:
            commit = int(git("log", "-1", "--format=%ct").strip())
        except (subprocess.SubprocessError, ValueError):
            commit = None
        return {"branch": branch, "state": "dirty" if count else "clean", "changed": count, "commit": commit}
    except (OSError, subprocess.SubprocessError):
        return {"branch": "—", "state": "unknown", "changed": None, "commit": None}


class Api:
    def __init__(self):
        self._lock = threading.RLock()
        self._window = None
        self._extra = {}
        self._source = None
        self._pending = None
        self._last_path = None
        self._last_prompt = ""

    def _projects(self):
        found = {str(path): name for name, path in core.discover(ROOT, core.ws.projects())}
        found.update(self._extra)
        return [{"path": p, "name": n} for p, n in sorted(found.items(), key=lambda x: x[1].casefold())]

    @guarded
    def projects(self):
        return {"items": self._projects()}

    def project_metadata(self, paths):
        # Snapshot the allowed paths under lock, then release before slow reads.
        try:
            with self._lock:
                allowed = {x["path"] for x in self._projects()}
                if not isinstance(paths, list) or len(paths) > 8 or any(
                        not isinstance(p, str) or p not in allowed for p in paths):
                    raise ValueError("프로젝트 상태 조회 대상 오류")
            with ThreadPoolExecutor(max_workers=4) as pool:
                data = dict(zip(paths, pool.map(project_metadata, map(Path, paths))))
            return {"ok": True, "items": data}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    @guarded
    def choose_folder(self, kind):
        import webview
        if kind not in ("project", "source"):
            raise ValueError("알 수 없는 폴더 선택 유형")
        chosen = self._window.create_file_dialog(webview.FileDialog.FOLDER,
                                                 directory=str(ROOT.parent))
        if not chosen:
            return {"path": None}
        path = Path(chosen[0]).resolve()
        if kind == "project":
            core.git_root(path)
            self._extra[str(path)] = path.name
            return {"path": str(path), "items": self._projects()}
        if not path.is_dir() or path == ROOT or ROOT.is_relative_to(path):
            raise ValueError("공장과 분리된 Legacy 원본 폴더를 선택하세요.")
        self._source = path
        return {"path": str(path)}

    def _validate_name(self, name):
        if not core.ws.PROJECT_NAME_RE.fullmatch(name):
            raise ValueError("프로젝트 이름은 영문·숫자·하이픈·밑줄 2~50자입니다.")
        if name in core.ws.projects() or (ROOT.parent / name).exists():
            raise ValueError("같은 이름의 프로젝트가 이미 있습니다.")

    def _request(self, raw):
        if not isinstance(raw, dict):
            raise ValueError("요청 형식 오류")
        mode, agent = raw.get("mode"), raw.get("agent")
        if mode not in core.MODES or agent not in core.AGENTS:
            raise ValueError("알 수 없는 작업 유형 또는 실행 도구")
        if agent != core.AGENTS[0] and raw.get("approved") is not True:
            raise ValueError("외부 AI 실행에는 명시적인 승인이 필요합니다.")
        def string(key, maxlen=10000):
            value = raw.get(key, "")
            if not isinstance(value, str) or len(value) > maxlen or "\0" in value:
                raise ValueError(f"입력값 확인 필요: {key}")
            return value.strip()
        data = dict(mode=mode, agent=agent, name=string("name", 50),
                    task=string("task"), test=string("test", 3000),
                    project=string("project"), source=string("source"),
                    owner=string("owner", 10), ux=raw.get("ux") is True)
        if mode in ("existing", "isolated"):
            allowed = {x["path"] for x in self._projects()}
            if data["project"] not in allowed:
                raise ValueError("프로젝트 목록에서 폴더를 선택하세요.")
            core.git_root(Path(data["project"]))
        if mode in ("fresh", "legacy"):
            self._validate_name(data["name"])
        if mode == "legacy":
            if self._source is None or Path(data["source"]).resolve() != self._source:
                raise ValueError("폴더 선택 버튼으로 Legacy 원본을 지정하세요.")
            if not self._source.is_dir():
                raise ValueError("원본 폴더를 찾을 수 없습니다.")
        if mode == "isolated":
            if not data["task"]:
                raise ValueError("격리 작업에 전달할 요청을 입력하세요.")
            if data["owner"] not in ("claude", "codex"):
                raise ValueError("작업 담당을 선택하세요.")
            if agent != core.AGENTS[0]:
                data["owner"] = "claude" if agent == core.AGENTS[1] else "codex"
        # Validate installed CLI before writing files.
        core.terminal_command(agent)
        return data

    def _finish(self, path, prompt, agent, log):
        self._last_path, self._last_prompt = Path(path), prompt
        warnings = []
        try:
            clipboard(prompt)
        except Exception as exc:
            warnings.append(f"프롬프트 복사 실패: {exc}")
        try:
            spawn_terminal(agent, path)
        except Exception as exc:
            warnings.append(f"터미널 실행 실패: {exc}")
        return {"path": str(path), "warning": bool(warnings),
                "message": "환경 준비 완료 · 작업 로그 확인" if warnings else
                    "터미널을 열었습니다. 복사된 프롬프트를 붙여넣으세요.",
                "log": "\n".join([log, *warnings])}

    @guarded
    def start(self, raw):
        if self._pending:
            raise ValueError("먼저 Legacy 복제 승인 또는 취소를 완료하세요.")
        d = self._request(raw)
        mode = d["mode"]
        if mode == "existing":
            return self._finish(Path(d["project"]), core.direct_prompt(d["task"]),
                                d["agent"], "기존 프로젝트 파일 및 Git 변경 없음.")
        if mode == "legacy":
            report = core.run_cli("inspect-legacy", "--source", d["source"])
            token = uuid.uuid4().hex
            self._pending = (token, d)
            return {"pending": True, "report": report, "token": token}
        if mode == "fresh":
            log = core.run_cli("new-project", d["name"], "--mode", "fresh",
                               "--test-command", d["test"])
            return self._finish(ROOT.parent / d["name"], core.direct_prompt(d["task"]),
                                d["agent"], log)
        path = Path(d["project"])
        alias, registered = core.project_alias(path, core.ws.projects())
        # Don't register a project that cannot yet produce a worktree.
        core.ws.git("rev-parse", "--verify", "HEAD", repo=path)
        logs = []
        if not registered:
            logs.append(core.run_cli("register-project", alias, "--path", str(path),
                                     "--test-command", d["test"]))
        elif d["test"]:
            logs.append("기존에 등록된 테스트 명령을 유지합니다.")
        tid = core.new_id()
        args = ["start", alias, tid, d["owner"]]
        if d["ux"]:
            args.append("--ux")
        logs.append(core.run_cli(*args))
        prefix = ROOT / "runs" / alias / f'{tid}-{d["owner"]}'
        core.populate_brief(prefix.with_suffix(".md"), d["task"])
        prompt = prefix.with_name(prefix.name + "-PROMPT.md").read_text(encoding="utf-8")
        return self._finish(core.ws.worktree_path(alias, tid, d["owner"]), prompt,
                            d["agent"], "\n".join(logs))

    @guarded
    def cancel_legacy(self, token):
        if not self._pending or token != self._pending[0]:
            raise ValueError("유효하지 않은 복제 요청")
        self._pending = None
        return {"message": "복제를 취소했습니다."}

    @guarded
    def confirm_legacy(self, token):
        if not self._pending or token != self._pending[0]:
            raise ValueError("유효하지 않은 복제 요청")
        _, d = self._pending
        self._pending = None
        self._validate_name(d["name"])
        core.terminal_command(d["agent"])
        log = core.run_cli("new-project", d["name"], "--mode", "copy",
                           "--source", d["source"], "--test-command", d["test"])
        return self._finish(ROOT.parent / d["name"], core.direct_prompt(d["task"], True),
                            d["agent"], log)

    @guarded
    def copy_prompt(self):
        if not self._last_prompt:
            raise ValueError("복사할 프롬프트가 없습니다.")
        clipboard(self._last_prompt)
        return {"message": "프롬프트를 복사했습니다."}

    @guarded
    def open_folder(self):
        if not self._last_path or not self._last_path.is_dir():
            raise ValueError("작업 폴더가 없습니다.")
        if os.name == "nt":
            os.startfile(str(self._last_path))
        else:
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open",
                              str(self._last_path)])
        return {"message": "작업 폴더를 열었습니다."}


def main():
    try:
        import webview
    except ImportError:
        print("pywebview가 설치되지 않았습니다. 02_런처설치.bat을 실행하거나 README의 오프라인 설치 방법을 확인하세요.")
        return 2
    api = Api()
    # An inline HTML document avoids a listening HTTP server altogether.
    api._window = webview.create_window("Workspace Launcher", html=HTML.read_text(encoding="utf-8"),
                                       js_api=api, width=1320, height=940,
                                       min_size=(1000, 740), background_color="#F5F6F9")
    webview.start(gui="edgechromium" if os.name == "nt" else None, debug=False, http_server=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
