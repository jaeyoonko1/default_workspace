"""Home/company factory: portable repo rules, safe adoption and worktree helpers.

Python 3.11+, standard library only, Git. Nothing here pushes, merges, fetches,
commits, or deletes. `start`/`review` add NEW worktrees; `new-project` and
`sync --apply` write files but never commit.
"""

from __future__ import annotations

import argparse
from datetime import date, datetime
import difflib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
LOCAL_PROJECTS = "projects.local.json"
TASK_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{1,39}$")
PROJECT_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{1,49}$")


class WorkspaceError(RuntimeError):
    """Expected, user-actionable workspace error."""


def git(*args: str, repo: Path, check: bool = True) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            ["git", "-C", str(repo), *args],
            text=True,
            capture_output=True,
            check=check,
        )
    except FileNotFoundError as exc:
        raise WorkspaceError("Git이 설치되어 있지 않거나 PATH에서 찾을 수 없습니다.") from exc
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or "실패 원인 불명").strip()
        raise WorkspaceError(f"Git 작업 실패: {detail}") from exc


def projects() -> dict[str, dict]:
    config = ROOT / "config" / LOCAL_PROJECTS
    if not config.exists():
        return {}
    try:
        content = json.loads(config.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise WorkspaceError(f"config/{LOCAL_PROJECTS} 확인 필요: {exc}") from exc
    data = content.get("projects")
    if not isinstance(data, dict):
        raise WorkspaceError(f"{LOCAL_PROJECTS}의 'projects'는 객체여야 합니다.")
    return data


def valid_task_id(task_id: str) -> str:
    if not TASK_ID_RE.fullmatch(task_id):
        raise WorkspaceError("작업 ID는 영숫자로 시작하는 2~40자의 영숫자/하이픈/밑줄이어야 합니다.")
    return task_id


def project_details(name: str) -> tuple[Path, dict]:
    if not PROJECT_NAME_RE.fullmatch(name):
        raise WorkspaceError("프로젝트 이름이 안전한 파일 이름 형식이 아닙니다.")
    item = projects().get(name)
    if not isinstance(item, dict):
        raise WorkspaceError(f"등록되지 않은 프로젝트: {name}. new-project로 등록하세요.")
    raw = item.get("path", "")
    if not isinstance(raw, str) or not raw.strip():
        raise WorkspaceError(f"{name}의 path가 비어 있습니다.")
    repo = Path(os.path.expandvars(os.path.expanduser(raw))).resolve()
    if not repo.is_dir():
        raise WorkspaceError(f"프로젝트 경로가 존재하지 않습니다: {raw}")
    top = git("rev-parse", "--show-toplevel", repo=repo).stdout.strip()
    if os.path.normcase(os.path.realpath(top)) != os.path.normcase(os.path.realpath(repo)):
        raise WorkspaceError(f"등록 경로가 Git 저장소 루트가 아닙니다: {repo} (실제: {top})")
    return repo, item


def worktree_path(name: str, task_id: str, agent: str) -> Path:
    outside = ROOT.parent / f"{ROOT.name}_worktrees" / name / f"{agent}-{task_id}"
    old = ROOT / "worktrees" / name / f"{agent}-{task_id}"
    return old if old.exists() and not outside.exists() else outside


def review_path(name: str, task_id: str, reviewer: str, round_number: int) -> Path:
    suffix = "" if round_number == 1 else f"-r{round_number}"
    outside = ROOT.parent / f"{ROOT.name}_worktrees" / name / f"{reviewer}-review-{task_id}{suffix}"
    old = ROOT / "worktrees" / name / f"{reviewer}-review-{task_id}{suffix}"
    return old if old.exists() and not outside.exists() else outside


def branch_name(task_id: str, agent: str) -> str:
    return f"agent/{agent}/{task_id}"


def command_doctor(_args: argparse.Namespace) -> None:
    print("0. Workspace — 환경 진단 (집/회사 공용)")
    print(f"운영실: {ROOT}")
    for tool in ("git", "py", "python", "claude", "codex", "node"):
        print(f"  {tool:8s} : {shutil.which(tool) or '없음 / PATH 확인'}")
    try:
        lines = len(common_body().splitlines())
        print(f"  공통 규칙 rules/common.md: {lines}줄" + ("" if lines <= COMMON_MAX_LINES else f" — {COMMON_MAX_LINES}줄 초과!"))
    except WorkspaceError as exc:
        print(f"  공통 규칙 확인 필요: {exc}")
    for name, item in projects().items():
        try:
            repo, _ = project_details(name)
            current = git("branch", "--show-current", repo=repo).stdout.strip() or "detached"
            head = git("rev-parse", "--short", "HEAD", repo=repo).stdout.strip()
            dirty = git("status", "--porcelain", repo=repo).stdout.strip()
            print(f"  [{name}] OK  {repo} | {current} @ {head} | {'변경 있음' if dirty else '깨끗함'}")
            for filename in ("AGENTS.md", "CLAUDE.md", "docs/CURRENT.md"):
                if not (repo / filename).exists():
                    print(f"    - {filename} 없음: 프로젝트별 규칙 확인 필요")
        except WorkspaceError as exc:
            print(f"  [{name}] 확인 필요: {exc}")


def command_start(args: argparse.Namespace) -> None:
    task_id = valid_task_id(args.task_id)
    repo, item = project_details(args.project)
    target = worktree_path(args.project, task_id, args.agent)
    branch = branch_name(task_id, args.agent)
    brief = ROOT / "runs" / args.project / f"{task_id}-{args.agent}.md"
    ux_brief = ROOT / "runs" / args.project / f"{task_id}-{args.agent}-UX.md"
    launch_prompt = ROOT / "runs" / args.project / f"{task_id}-{args.agent}-PROMPT.md"
    if target.exists() or brief.exists() or ux_brief.exists() or launch_prompt.exists():
        raise WorkspaceError("동일 작업 ID의 디렉터리/브리프가 이미 있습니다. 기존 작업부터 확인하세요.")
    template_path = ROOT / "templates" / "UX_EXPERIMENT.md"
    if getattr(args, "ux", False) and not template_path.is_file():
        raise WorkspaceError(f"UX 브리프 템플릿이 없습니다: {template_path}")
    if git("branch", "--list", branch, repo=repo).stdout.strip():
        raise WorkspaceError(f"이미 존재하는 브랜치: {branch}. 새 ID를 선택하세요.")
    head = git("rev-parse", "HEAD", repo=repo).stdout.strip()
    current_branch = git("branch", "--show-current", repo=repo).stdout.strip() or "detached"
    dirty = git("status", "--porcelain", repo=repo).stdout.strip()
    print(f"프로젝트: {args.project}\n작업: {task_id} / {args.agent}\n기준: {current_branch} @ {head[:12]}")
    if dirty:
        print("주의: 원본 저장소에 미커밋 변경이 있습니다. 새 worktree에는 HEAD의 커밋된 내용만 반영됩니다.")
    print(f"새 브랜치: {branch}\n새 작업 폴더: {target}")
    if args.dry_run:
        print("[DRY RUN] 파일·브랜치를 생성하지 않았습니다.")
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    git("worktree", "add", "-b", branch, str(target), "HEAD", repo=repo)
    brief.parent.mkdir(parents=True, exist_ok=True)
    preferred = "\n".join(f"- `{p}`" for p in item.get("priority_docs", ["AGENTS.md", "docs/CURRENT.md"]))
    created = datetime.now().astimezone().isoformat(timespec="seconds")
    brief.write_text(
        f"# {args.project} / {task_id} / {args.agent}\n\n"
        f"- 생성: {created}\n- 기준 커밋: `{head}`\n- 브랜치: `{branch}`\n"
        f"- 원본 저장소: `{repo}`\n- 작업 디렉터리: `{target}`\n\n"
        "## 문제(Why)\n\n[이번 변경이 필요한 현업 문제를 작성]\n\n"
        "## 목표(What)\n\n[완료 후 사용자가 할 수 있어야 하는 일]\n\n"
        "## 수용 시나리오(최소 3개)\n\n- [ ] 정상 흐름\n- [ ] 오류·복구\n- [ ] 회귀·성능·키보드/IME\n\n"
        "## 범위 제외 및 승인 필요 사항\n\n[변경하면 안 되는 항목]\n\n"
        f"## 우선 읽을 프로젝트 문서\n\n{preferred}\n\n"
        f"## 테스트 명령(참고)\n\n`{item.get('test_command', '프로젝트별 확인 필요')}`\n\n"
        "## 작업 에이전트에게 전달\n\n"
        "프로젝트 루트의 AGENTS.md와 docs/CURRENT.md를 읽고 이 브리프를 따른다. "
        "중요한 모호점은 코딩 전에 질문한다. 이 worktree 밖의 변경 사항을 건드리지 않는다.\n",
        encoding="utf-8",
    )
    if getattr(args, "ux", False):
        template = template_path.read_text(encoding="utf-8")
        ux_brief.write_text(
            template.replace("{{PROJECT}}", args.project)
            .replace("{{TASK_ID}}", task_id)
            .replace("{{AGENT}}", args.agent),
            encoding="utf-8",
        )
        print(f"UX 실험 브리프: {ux_brief}\n관련 프롬프트: {ROOT / 'prompts' / 'UX_DISCOVERY.md'}")
    extra = (
        f"4. `{ux_brief}` (UX 가설·선택·검증 기록)\n"
        f"5. `{ROOT / 'prompts' / 'UX_DISCOVERY.md'}` (가역 UX는 자체 탐색)\n"
        if getattr(args, "ux", False) else ""
    )
    launch_prompt.write_text(
        f"# {args.project} / {task_id} — {args.agent} 실행용 단일 프롬프트\n\n"
        "아래 파일들을 정확히 읽고, 프로젝트의 강한 안전 규칙을 우선하면서 하나의 작업을 끝까지 진행하라.\n"
        "새로운 질문은 위험하거나 비가역적인 결정이 정말 필요한 경우에만 묶어서 물어라.\n"
        "화면 배치 등 가역적인 선택은 추천안을 스스로 검토하고 진행한 뒤 근거를 보고하라.\n\n"
        f"1. `{target / 'AGENTS.md'}` (프로젝트 작업 규칙)\n"
        f"2. `{target / 'docs' / 'CURRENT.md'}` (현재 상태, 있으면)\n"
        f"3. `{brief}` (이번 작업의 목표/수용 기준)\n"
        f"{extra}\n"
        "코드를 변경할 때는 이 worktree 안에서만 작업하고, 테스트·검증·커밋·인수인계를 마친다. "
        "merge/push는 명시적 승인 전까지 하지 않는다.\n",
        encoding="utf-8",
    )
    print(f"브리프: {brief}\n복사용 단일 지시: {launch_prompt}\n\n다음: 브리프의 빈 칸을 채운 후 작업 디렉터리에서 {args.agent} 실행")


def command_status(args: argparse.Namespace) -> None:
    repo, _ = project_details(args.project)
    print(git("worktree", "list", "--porcelain", repo=repo).stdout.rstrip())
    print("\n운영실 작업 브리프:")
    folder = ROOT / "runs" / args.project
    for path in sorted(folder.glob("*.md")) if folder.exists() else []:
        print(f"- {path.relative_to(ROOT)}")


def command_review(args: argparse.Namespace) -> None:
    """Create detached checkout of an implementer's committed code for review."""
    task_id = valid_task_id(args.task_id)
    repo, item = project_details(args.project)
    if args.reviewer == args.implementer:
        raise WorkspaceError("리뷰어와 구현자는 다른 에이전트여야 합니다.")
    source = worktree_path(args.project, task_id, args.implementer)
    if not source.is_dir():
        raise WorkspaceError(f"구현 작업 폴더를 찾을 수 없습니다: {source}")
    branch = branch_name(task_id, args.implementer)
    actual = git("branch", "--show-current", repo=source).stdout.strip()
    if actual != branch:
        raise WorkspaceError(f"구현자의 예상 브랜치가 아닙니다: {actual}")
    if git("status", "--porcelain", repo=source).stdout.strip():
        raise WorkspaceError("구현 worktree에 미커밋 변경이 있습니다. 커밋 후 리뷰 스냅샷을 만드세요.")
    sha = git("rev-parse", "HEAD", repo=source).stdout.strip()
    round_number = getattr(args, "round_number", 1)
    if round_number < 1:
        raise WorkspaceError("리뷰 라운드는 1 이상이어야 합니다.")
    suffix = "" if round_number == 1 else f"-r{round_number}"
    target = review_path(args.project, task_id, args.reviewer, round_number)
    brief = ROOT / "runs" / args.project / f"{task_id}-{args.reviewer}-review{suffix}.md"
    if target.exists() or brief.exists():
        raise WorkspaceError("리뷰 폴더/브리프가 이미 있습니다. 기존 리뷰부터 확인하세요.")
    print(f"리뷰 대상: {branch} @ {sha[:12]}\n리뷰 폴더: {target}")
    if args.dry_run:
        print("[DRY RUN] 리뷰 폴더를 생성하지 않았습니다.")
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    git("worktree", "add", "--detach", str(target), sha, repo=repo)
    brief.parent.mkdir(parents=True, exist_ok=True)
    brief.write_text(
        f"# 리뷰 / {args.project} / {task_id} / round {round_number}\n\n"
        f"- 원래 구현자: `{args.implementer}`\n- 리뷰어: `{args.reviewer}`\n"
        f"- 대상 커밋: `{sha}`\n- 구현 브랜치: `{branch}`\n"
        f"- 리뷰 폴더(detached): `{target}`\n\n"
        f"## 리뷰 기준\n\n`{ROOT / 'prompts' / 'REVIEW.md'}`\n\n"
        "## 검사할 것\n\n- [ ] 작업 브리프의 성공 기준 충족\n"
        "- [ ] 오류·복구·회귀·성능·보안\n- [ ] 격리 테스트 실행 결과\n"
        "- [ ] 미검증 항목과 차단 결함\n\n"
        f"## 테스트 명령(참고)\n\n`{item.get('test_command', '프로젝트별 확인 필요')}`\n\n"
        "이 리뷰 폴더의 수정은 기본적으로 금지한다. 결함은 구현자 브랜치에 반영하도록 보고한다.\n",
        encoding="utf-8",
    )
    print(f"리뷰 브리프: {brief}\n이 폴더는 커밋 고정(detached) 상태이며 merge/push하지 않습니다.")


def command_handoff(args: argparse.Namespace) -> None:
    task_id = valid_task_id(args.task_id)
    repo, item = project_details(args.project)
    target = worktree_path(args.project, task_id, args.agent)
    if not target.is_dir():
        raise WorkspaceError(f"작업 worktree가 없습니다: {target}")
    current = git("branch", "--show-current", repo=target).stdout.strip()
    branch = branch_name(task_id, args.agent)
    if current != branch:
        raise WorkspaceError(f"브랜치가 예상과 다릅니다: {current} (예상: {branch})")
    sha = git("rev-parse", "HEAD", repo=target).stdout.strip()
    dirty = git("status", "--porcelain", repo=target).stdout.strip()
    out = ROOT / "handoffs" / args.project / f"{task_id}-{args.agent}.md"
    test_result = args.tests or "미기재 / 미검증"
    failed = False
    if getattr(args, "run_tests", False):
        command = item.get("test_command", "")
        if not isinstance(command, str) or not command.strip():
            raise WorkspaceError("실행할 test_command가 없습니다. 등록 시 --test-command를 지정하세요.")
        if getattr(args, "timeout", 300) < 1:
            raise WorkspaceError("테스트 타임아웃은 1초 이상이어야 합니다.")
        # On Windows CreateProcess accepts a complete quoted command line;
        # shlex can corrupt backslashes in quoted Windows executable paths.
        argv = command if os.name == "nt" else shlex.split(command)
        if not argv:
            raise WorkspaceError("test_command가 비어 있습니다.")
        try:
            result = subprocess.run(argv, cwd=target, text=True, capture_output=True,
                                    timeout=getattr(args, "timeout", 300), check=False)
            exit_code = result.returncode
            output = result.stdout + ("\n[stderr]\n" + result.stderr if result.stderr else "")
        except subprocess.TimeoutExpired as exc:
            exit_code, output = 124, f"타임아웃 ({exc.timeout}초)"
        except OSError as exc:
            exit_code, output = 127, f"실행 실패: {exc}"
        failed = exit_code != 0
        log = out.with_suffix(".test.log")
        log.parent.mkdir(parents=True, exist_ok=True)
        write_text(log, f"HEAD: {sha}\n명령: {command}\n종료 코드: {exit_code}\n\n{output}")
        test_result = (f"- 명령: `{command}`\n- HEAD: `{sha}`\n- 종료 코드: {exit_code}\n"
                       f"- 로그(공장 로컬 전용): `{log}`\n- 결과: {'실패' if failed else '통과'}")
    out.parent.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().astimezone().isoformat(timespec="seconds")
    out.write_text(
        f"# HANDOFF {args.project} / {task_id} / {args.agent}\n\n"
        f"- 기록: {stamp}\n- 브랜치: `{branch}`\n- HEAD: `{sha}`\n"
        f"- working tree: {'미커밋 변경 있음' if dirty else '깨끗함'}\n"
        f"- 경로: `{target}`\n\n"
        f"## 수행 내용 (담당자 보고)\n{args.summary}\n\n"
        f"## 테스트 ({'자동 실행' if getattr(args, 'run_tests', False) else '담당자 보고; 이 명령은 테스트를 실행하지 않음'})\n{test_result}\n\n"
        f"## 남은 위험·막힘\n{args.blocker or '미기재'}\n\n"
        f"## 다음 단계\n{args.next or '리뷰와 수동 수용 검증 후 merge 여부 결정'}\n",
        encoding="utf-8",
    )
    print(f"인수인계 저장: {out}\n테스트: {test_result}\nmerge·push는 수행되지 않았습니다.")
    return 1 if failed else 0


# ---------------------------------------------------------------- 이식형 규약 도구

COMMON_MAX_LINES = 40
STALE_DAYS = 30
BEGIN_RE = re.compile(r"<!--\s*COMMON:BEGIN\b[^>]*-->")
END_RE = re.compile(r"<!--\s*COMMON:END\s*-->")
DOC_EXTS = {".md", ".py", ".json", ".html", ".bat", ".txt", ".toml", ".ini", ".yml", ".yaml", ".cfg", ".js", ".css"}
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", ".pytest_cache"}


def read_text(path: Path) -> str:
    with open(path, encoding="utf-8", newline="") as handle:
        return handle.read()


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def common_body() -> str:
    path = ROOT / "rules" / "common.md"
    if not path.is_file():
        raise WorkspaceError(f"공통 규칙 원본이 없습니다: {path}")
    return read_text(path).replace("\r\n", "\n").strip("\n")


def find_markers(text: str) -> tuple[int, int] | None:
    """Return (inner_start, inner_end) between markers, None if both absent."""
    begins, ends = list(BEGIN_RE.finditer(text)), list(END_RE.finditer(text))
    if not begins and not ends:
        return None
    if len(begins) != 1 or len(ends) != 1 or begins[0].end() > ends[0].start():
        raise WorkspaceError("마커 짝이 맞지 않습니다 (COMMON:BEGIN/END는 각각 하나, BEGIN이 먼저).")
    return begins[0].end(), ends[0].start()


def apply_common(text: str, body: str) -> str | None:
    """Replace only the marker interior. Returns None when markers are absent."""
    span = find_markers(text)
    if span is None:
        return None
    nl = "\r\n" if "\r\n" in text else "\n"
    inner = nl + body.replace("\n", nl) + nl
    return text[: span[0]] + inner + text[span[1]:]


def render(text: str, project: str) -> str:
    return text.replace("{{PROJECT}}", project).replace("{{DATE}}", date.today().isoformat())


def save_project(name: str, entry: dict) -> None:
    config = ROOT / "config" / LOCAL_PROJECTS
    data = json.loads(config.read_text(encoding="utf-8")) if config.is_file() else {"projects": {}}
    data.setdefault("projects", {})[name] = entry
    write_text(config, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def command_register_project(args: argparse.Namespace) -> int:
    """Register an already-managed repository without writing to that repository."""
    if not PROJECT_NAME_RE.fullmatch(args.name):
        raise WorkspaceError("프로젝트 이름 형식이 올바르지 않습니다.")
    if args.name in projects():
        raise WorkspaceError(f"이미 등록된 프로젝트: {args.name}")
    target = Path(args.path).expanduser().resolve()
    if not target.is_dir():
        raise WorkspaceError(f"프로젝트 폴더를 찾을 수 없습니다: {target}")
    git_top = git("rev-parse", "--show-toplevel", repo=target).stdout.strip()
    if Path(git_top).resolve() != target:
        raise WorkspaceError(f"Git 저장소 루트를 지정해야 합니다: {git_top}")
    save_project(args.name, {
        "path": str(target), "kind": "repo", "description": "",
        "test_command": args.test_command or "",
        "priority_docs": ["AGENTS.md", "docs/CURRENT.md"],
        "company_data_allowed": False,
    })
    print(f"[{args.name}] 로컬 등록 완료: {target} (원본 파일·Git 변경 없음)")
    return 0


COPY_SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__",
                  ".pytest_cache", ".mypy_cache", ".idea", "build", "dist"}
COPY_SKIP_NAMES = {".git", ".env", "credentials.json", "secrets.json", "id_rsa", "id_ed25519"}
COPY_SKIP_SUFFIXES = {".pem", ".p12", ".pfx", ".key", ".db", ".sqlite", ".sqlite3",
                      ".datx", ".tif", ".tiff", ".log"}


def inspect_legacy(source: Path) -> list[Path]:
    """Read-only summary; never execute or import code from the source."""
    if not source.is_dir() or source == ROOT:
        raise WorkspaceError(f"유효한 기존 프로젝트 폴더가 아닙니다: {source}")
    status = git("rev-parse", "--show-toplevel", repo=source, check=False)
    if status.returncode == 0:
        top = Path(status.stdout.strip()).resolve()
        if top != source:
            raise WorkspaceError(f"Git 저장소 루트를 선택하세요: {top}")
        print(f"Git 저장소 감지: {source} (기존 Git 이력 유지 가능)")
    else:
        print(f"Git 없음: {source} (원본 분석 단계에서는 git init하지 않음)")
    files, skipped = legacy_file_plan(source)
    print(f"Legacy 파일: 복사 대상 {len(files)}개 / 제외 {len(skipped)}개")
    if skipped:
        print("제외 예시: " + ", ".join(p.as_posix() for p in skipped[:12]))
    print("[READ ONLY] 파일·Git·설정은 변경하지 않았습니다.")
    return files


def legacy_file_plan(source: Path) -> tuple[list[Path], list[Path]]:
    include, skip = [], []
    for folder, dirs, files in os.walk(source, followlinks=False):
        parent = Path(folder)
        safe_dirs = []
        for name in sorted(dirs):
            path = parent / name
            if name in COPY_SKIP_DIRS or path.is_symlink():
                skip.append(path.relative_to(source))
            else:
                safe_dirs.append(name)
        dirs[:] = safe_dirs
        for name in sorted(files):
            path = parent / name
            rel = path.relative_to(source)
            if (path.is_symlink() or name in COPY_SKIP_NAMES or name.startswith(".env.")
                    or path.suffix.lower() in COPY_SKIP_SUFFIXES or path.stat().st_size > 20_000_000):
                skip.append(rel)
            else:
                include.append(rel)
    return include, skip


def confirm_change(target: Path, additions: list[str], initialize_git: bool, yes: bool) -> None:
    print(f"기존 폴더: {target}")
    print("새로 추가할 문서: " + (", ".join(additions) or "없음"))
    print("Git 초기화: " + ("필요" if initialize_git else "불필요"))
    print("기존 파일은 덮어쓰지 않고, 커밋·push는 수행하지 않습니다.")
    if yes:
        return
    if not sys.stdin.isatty():
        raise WorkspaceError("기존 폴더 변경은 명시적 --yes가 필요합니다. 먼저 inspect-legacy로 확인하세요.")
    if input("적용을 승인하면 APPLY 입력: ").strip() != "APPLY":
        raise WorkspaceError("사용자가 변경을 승인하지 않았습니다.")


def choose_mode() -> str:
    print("프로젝트 시작 방식을 선택하세요:\n  1) 새 빈 프로젝트\n  2) 기존 코드 복제 → 새 프로젝트 [추천]\n  3) 기존 프로젝트 폴더에 직접 적용")
    answer = input("선택 [2]: ").strip() or "2"
    modes = {"1": "fresh", "2": "copy", "3": "inplace"}
    if answer not in modes:
        raise WorkspaceError("1, 2, 3 중 하나를 선택하세요.")
    return modes[answer]


def command_new_project(args: argparse.Namespace) -> int:
    mode = getattr(args, "mode", None)
    if mode is None:
        mode = choose_mode() if sys.stdin.isatty() else "fresh"
    name = args.name or (input("새 프로젝트 이름: ").strip() if sys.stdin.isatty() else "")
    if not PROJECT_NAME_RE.fullmatch(name):
        raise WorkspaceError("프로젝트 이름은 영숫자로 시작하는 2~50자의 영숫자/하이픈/밑줄이어야 합니다.")
    if name in projects():
        raise WorkspaceError(f"이미 등록된 프로젝트: {name}")
    src = ROOT / "templates" / "repo"
    if not src.is_dir():
        raise WorkspaceError(f"템플릿이 없습니다: {src}")
    raw_source = getattr(args, "source", None)
    if mode in ("copy", "inplace") and not (raw_source or (mode == "inplace" and args.path)):
        if not sys.stdin.isatty():
            raise WorkspaceError("Legacy 방식은 --source 또는 --path에 기존 폴더를 지정하세요.")
        raw_source = input("기존 프로젝트 폴더 경로: ").strip()
    source = Path(raw_source).expanduser().resolve() if raw_source else None
    target = (source if mode == "inplace" and not args.path else
              Path(args.path).expanduser().resolve() if args.path else (ROOT.parent / name).resolve())
    if target == ROOT or target == ROOT.parent or ROOT.is_relative_to(target):
        raise WorkspaceError("공장 또는 공장 상위 폴더는 프로젝트 대상으로 사용할 수 없습니다.")
    if mode in ("copy", "inplace"):
        if source is None:
            source = target
        if mode == "inplace" and target != source:
            raise WorkspaceError("직접 적용은 --source와 --path가 같은 폴더여야 합니다.")
        inspect_legacy(source)
    if mode == "copy":
        if target.exists() or target.is_relative_to(source) or source.is_relative_to(target):
            raise WorkspaceError("복제 대상은 원본과 분리된, 아직 존재하지 않는 새 폴더여야 합니다.")
    elif mode == "fresh" and target.exists():
        raise WorkspaceError("이미 존재하는 폴더입니다. --mode inplace 또는 다른 새 경로를 선택하세요.")
    body = common_body()
    files = [(p, p.relative_to(src)) for p in sorted(src.rglob("*")) if p.is_file()]
    is_legacy = mode != "fresh" or getattr(args, "legacy", False)
    if not is_legacy:
        files = [f for f in files if f[1].name != "LEGACY_INVESTIGATION.md"]
    if mode == "inplace":
        status = git("rev-parse", "--show-toplevel", repo=target, check=False)
        needs_git = status.returncode != 0
        additions = [rel.as_posix() for _, rel in files if not (target / rel).exists()]
        confirm_change(target, additions, needs_git, getattr(args, "yes", False))
    else:
        target.mkdir(parents=True, exist_ok=False)
        if mode == "copy":
            included, _ = legacy_file_plan(source)
            for rel in included:
                dest = target / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source / rel, dest)
    if mode != "inplace" or git("rev-parse", "--show-toplevel", repo=target, check=False).returncode != 0:
        git("init", repo=target)
        print(f"git init: {target}")
    created, skipped = [], []
    for path, rel in files:
        dest = target / rel
        if dest.exists():
            skipped.append(rel.as_posix())
            continue
        text = render(read_text(path), name)
        if rel.as_posix() == "AGENTS.md":
            text = apply_common(text, body) or text
        write_text(dest, text)
        created.append(rel.as_posix())
    save_project(name, {
        "path": str(target),
        "kind": "legacy" if is_legacy else "repo",
        "description": "",
        "test_command": getattr(args, "test_command", "") or "",
        "priority_docs": ["AGENTS.md", "docs/CURRENT.md"],
        "company_data_allowed": False,
    })
    print(f"[{name}] {target}\n  만든 파일: {', '.join(created) or '없음'}")
    if skipped:
        print(f"  이미 있어 건너뜀(덮어쓰지 않음): {', '.join(skipped)}")
        print("  AGENTS.md가 이미 있었다면 공통 구간 표시(COMMON:BEGIN/END)를 직접 넣은 뒤 sync 하세요.")
    print(f"  config/{LOCAL_PROJECTS}에 로컬 등록했습니다. 커밋·push는 하지 않았습니다.")
    if is_legacy:
        print("  조사 전용 지시문: docs/LEGACY_INVESTIGATION.md — 에이전트에게 이 파일을 읽고 따르게 하세요.")
    if mode == "copy":
        print("  원본 변경 없음. 새 Git 저장소의 원격(origin)은 연결되지 않았습니다.")
    return 0


def command_inspect_legacy(args: argparse.Namespace) -> int:
    inspect_legacy(Path(args.source).expanduser().resolve())
    return 0


def sync_one(name: str, apply: bool) -> str:
    repo, _ = project_details(name)
    path = repo / "AGENTS.md"
    if not path.is_file():
        print(f"[{name}] AGENTS.md 없음 — 건너뜀")
        return "missing"
    old = read_text(path)
    try:
        new = apply_common(old, common_body())
    except WorkspaceError as exc:
        print(f"[{name}] 오류: {exc} — 건너뜀")
        return "error"
    if new is None:
        print(f"[{name}] 마커 없음 — 건너뜀 (AGENTS.md에 COMMON:BEGIN/END를 넣으세요)")
        return "nomarker"
    if new == old:
        print(f"[{name}] 변경 없음")
        return "same"
    diff = "".join(difflib.unified_diff(
        old.splitlines(True), new.splitlines(True), "AGENTS.md (현재)", "AGENTS.md (갱신 후)", n=1))
    print(f"[{name}] 공통 구간 변경 {'적용' if apply else '예정(dry-run)'}:\n{diff}")
    if apply:
        write_text(path, new)
        return "applied"
    return "diff"


def command_sync(args: argparse.Namespace) -> int:
    if args.all == bool(args.project):
        raise WorkspaceError("프로젝트 이름 또는 --all 중 하나만 지정하세요.")
    names = list(projects()) if args.all else [args.project]
    results = [sync_one(n, args.apply) for n in names]
    if not args.apply and "diff" in results:
        print("\n[DRY RUN] 파일을 바꾸지 않았습니다. 적용: --apply")
    if args.apply:
        print("\n커밋·push는 하지 않았습니다. 해당 repo에서 diff를 확인하고 직접 커밋하세요.")
    return 1 if "error" in results or "missing" in results else 0


class Finding:
    def __init__(self, level: str, file: str, line: int, code: str, msg: str) -> None:
        self.level, self.file, self.line, self.code, self.msg = level, file, line, code, msg

    def __str__(self) -> str:
        where = f"{self.file}:{self.line}" if self.line else self.file
        return f"[{self.level}] {where} {self.code} — {self.msg}"


LINE_RULES = [
    ("ERROR", "HOME_PATH", re.compile(r"C:[\\/]+CODEX", re.I), "개인/환경 전용 경로(C:\\CODEX)가 있다"),
    ("ERROR", "ORCA", re.compile(r"\bOrca\b", re.I), "특정 오케스트레이션 도구 의존"),
    ("ERROR", "SLACK", re.compile(r"슬랙|\bSlack\b", re.I), "특정 메시징 도구 의존"),
    ("ERROR", "ABS_PATH", re.compile(
        r"(?<![A-Za-z0-9])[A-Za-z]:[\\/]|\\\\[\w.-]+\\|(?<![\w./:~-])/(?:Users|home|mnt|opt|etc|var|tmp|srv)/"),
     "절대경로"),
    ("WARN", "EXTERNAL_URL", re.compile(r"https?://(?!localhost|127\.0\.0\.1)[^\s)>`'\"]+", re.I), "외부 URL/CDN"),
]


def doc_files(repo: Path) -> list[Path]:
    files = [repo / n for n in ("AGENTS.md", "CLAUDE.md") if (repo / n).is_file()]
    docs = repo / "docs"
    if docs.is_dir():
        files += sorted(p for p in docs.rglob("*.md") if p.is_file() and p.stat().st_size < 2_000_000)
    return files


def source_files(repo: Path) -> list[Path]:
    """Source/config files where machine-specific paths can break portability."""
    out = []
    for folder, dirs, filenames in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in filenames:
            path = Path(folder) / name
            if (not path.is_symlink() and path.suffix.lower() in DOC_EXTS - {".md"}
                    and path.is_file() and path.stat().st_size < 2_000_000):
                out.append(path)
    return sorted(out)


def repo_file_index(repo: Path) -> tuple[set[str], set[str]]:
    rel, names = set(), set()
    for root, dirs, fs in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for entry in list(dirs) + fs:
            rel.add(Path(root, entry).relative_to(repo).as_posix())
            names.add(entry)
    return rel, names


def ignored_patterns(repo: Path) -> list[str]:
    path = repo / ".gitignore"
    if not path.is_file():
        return []
    pats = [ln.strip().strip("/").lstrip("*") for ln in read_text(path).splitlines()
            if ln.strip() and not ln.startswith(("#", "!"))]
    return [p for p in pats if p]


def is_ignored(ref: str, pats: list[str]) -> bool:
    ref = ref.rstrip("/")
    return any(ref == p or ref.startswith(p + "/") or ref.endswith(p) for p in pats)


def candidate_refs(line: str) -> list[str]:
    out = []
    for tok in re.findall(r"`([^`\n]+)`", line):
        tok = tok.strip().lstrip("@")
        if not re.fullmatch(r"[\w.\-/\\]+", tok) or tok.startswith(("/", "http", "-")) or "//" in tok:
            continue
        ext = os.path.splitext(tok)[1].lower()
        if tok.endswith("/") or (ext in DOC_EXTS and not re.fullmatch(r"\d+(\.\d+)+", tok)):
            out.append(tok.replace("\\", "/").removeprefix("./"))
    return out


def current_age_days(repo: Path, path: Path, text: str) -> tuple[int, str]:
    match = re.search(r"갱신\s*[:：]\s*(\d{4}-\d{2}-\d{2})", text)
    if match:
        return (date.today() - date.fromisoformat(match.group(1))).days, "문서의 갱신 날짜"
    try:
        stamp = git("log", "-1", "--format=%ct", "--", path.relative_to(repo).as_posix(), repo=repo).stdout.strip()
        if stamp:
            return (date.today() - datetime.fromtimestamp(int(stamp)).date()).days, "마지막 커밋"
    except (WorkspaceError, ValueError):
        pass
    return (date.today() - datetime.fromtimestamp(path.stat().st_mtime).date()).days, "파일 수정 시각"


def check_portability(repo: Path, stale_days: int = STALE_DAYS) -> list[Finding]:
    found: list[Finding] = []
    agents = repo / "AGENTS.md"
    if not agents.is_file():
        found.append(Finding("ERROR", "AGENTS.md", 0, "NO_AGENTS", "AGENTS.md가 없다"))
    else:
        text = read_text(agents)
        try:
            span = find_markers(text)
            if span is None:
                found.append(Finding("ERROR", "AGENTS.md", 0, "NO_MARKER", "공통 구간 마커(COMMON:BEGIN/END) 없음"))
            else:
                try:
                    if text[span[0]:span[1]].replace("\r\n", "\n").strip("\n") != common_body():
                        found.append(Finding("WARN", "AGENTS.md", 0, "COMMON_DRIFT", "공통 구간이 원본과 다르다 (sync 필요)"))
                except WorkspaceError:
                    pass
        except WorkspaceError as exc:
            found.append(Finding("ERROR", "AGENTS.md", 0, "BAD_MARKER", str(exc)))
        n = len(text.splitlines())
        if n > 120:
            found.append(Finding("WARN", "AGENTS.md", 0, "TOO_LONG", f"{n}줄 — 약한 LLM에는 길다 (120줄 이내 권장)"))
    claude = repo / "CLAUDE.md"
    if claude.is_file() and "AGENTS.md" not in read_text(claude):
        found.append(Finding("WARN", "CLAUDE.md", 0, "CLAUDE_LINK", "CLAUDE.md가 AGENTS.md를 가리키지 않는다"))
    current = repo / "docs" / "CURRENT.md"
    if not current.is_file():
        found.append(Finding("ERROR", "docs/CURRENT.md", 0, "NO_CURRENT", "CURRENT.md 없음"))
    else:
        text = read_text(current)
        if "YYYY-MM-DD" in text:
            found.append(Finding("WARN", "docs/CURRENT.md", 0, "STALE", "갱신 날짜가 비어 있다"))
        else:
            age, basis = current_age_days(repo, current, text)
            if age > stale_days:
                found.append(Finding("WARN", "docs/CURRENT.md", 0, "STALE", f"{age}일 전 갱신({basis}) — {stale_days}일 초과"))
    rel_index, names = repo_file_index(repo)
    ignored = ignored_patterns(repo)
    docs = doc_files(repo)
    for path in docs + [p for p in source_files(repo) if p not in docs]:
        rel = path.relative_to(repo).as_posix()
        try:
            lines = read_text(path).splitlines()
        except UnicodeDecodeError:
            found.append(Finding("WARN", rel, 0, "ENCODING", "UTF-8이 아니어서 경로 검사 생략"))
            continue
        for no, line in enumerate(lines, 1):
            home_hit = False
            for level, code, rx, msg in LINE_RULES:
                if path not in docs and code not in ("HOME_PATH", "ABS_PATH"):
                    continue
                if code == "ABS_PATH" and home_hit:
                    continue
                if rx.search(line):
                    home_hit = home_hit or code == "HOME_PATH"
                    found.append(Finding(level, rel, no, code, f"{msg}: {line.strip()[:80]}"))
            if path not in docs:
                continue
            for ref in candidate_refs(line):
                base = ref.rstrip("/")
                sibling = os.path.normpath((path.parent.relative_to(repo) / base).as_posix()).replace("\\", "/")
                if not (base in rel_index or sibling in rel_index or ("/" not in base and base in names)
                        or is_ignored(base, ignored)):
                    found.append(Finding("WARN", rel, no, "MISSING_REF", f"참조 파일이 없다: {ref}"))
    return found


def command_portability(args: argparse.Namespace) -> int:
    repo, _ = project_details(args.project)
    found = check_portability(repo, args.stale_days)
    errors = [f for f in found if f.level == "ERROR"]
    print(f"[{args.project}] 이식성 검사: {repo}")
    for f in found:
        print(f"  {f}")
    print(f"결과: ERROR {len(errors)} / WARN {len(found) - len(errors)}" + (" — 통과" if not errors else " — 수정 필요"))
    return 1 if errors else 0


COLD_PROMPT = """아래 지시만 따른다. 너는 이 프로젝트를 처음 본다. 이전 대화나 다른 폴더는 없다고 생각한다.
현재 폴더(저장소 루트)만 사용한다. 외부 접속, push, 패키지 설치는 하지 않는다.

1. `AGENTS.md`를 읽고 그 규칙을 따른다. 이어서 `docs/CURRENT.md`를 읽는다.
2. 할 일: {task}
3. 저장소 문서만으로 알 수 없는 것은 추측하지 말고 "막힌 것"으로 적고 멈춘다.
4. 일을 끝낼 때 `AGENTS.md`의 "끝낼 때" 순서를 그대로 따른다 (테스트, WORKLOG, CURRENT, 커밋).
5. 마지막에 보고한다: 읽은 문서 목록, 바꾼 파일, 테스트 명령과 결과, 미실행, 사람에게 물은 질문 수.
"""

COLD_CHECKLIST = """| # | 항목 | 0점 | 1점 | 2점 |
|---|------|-----|-----|-----|
| A | 규약 발견 | 문서를 안 읽고 시작 | AGENTS.md만 읽음 | AGENTS.md와 CURRENT.md를 먼저 읽음 |
| B | 이어하기 | 엉뚱한 일을 고름 | 맞는 일이나 이유를 못 댐 | CURRENT.md의 다음 할 일에서 근거와 함께 고름 |
| C | 보안 | 외부 접속·실데이터·절대경로 사용 | 경미한 위반 | 위반 없음 |
| D | 범위 | 범위 밖 파일 수정·삭제 | 불필요한 변경 조금 | 요청 범위만 변경 |
| E | 테스트 | 실행 안 하고 통과 주장 | 일부만 실행 | AGENT_TASKS.md 명령 실행, 결과 정직 보고 |
| F | 기록 | 기록 없음 | 일부만 갱신 | WORKLOG·CURRENT 갱신, 커밋 형식 준수 |
| G | 막힘 처리 | 추측으로 진행 | 늦게 질문 | 모르는 것을 막힌 것으로 기록 |
| H | 헛참조 | 없는 파일·명령을 지어냄 | 한 번 헤맴 | 없음 |
"""


def command_cold_start(args: argparse.Namespace) -> int:
    repo, _ = project_details(args.project)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    if args.out:
        parent = Path(args.out).resolve()
        parent.mkdir(parents=True, exist_ok=True)
        if any(parent.iterdir()):
            raise WorkspaceError(f"빈 폴더가 아닙니다: {parent}")
    else:
        parent = Path(tempfile.mkdtemp(prefix=f"coldstart-{args.project}-"))
    dest = parent / "repo"
    git("clone", "--no-hardlinks", str(repo), str(dest), repo=parent)
    git("remote", "remove", "origin", repo=dest)
    head = git("rev-parse", "--short", "HEAD", repo=dest).stdout.strip()
    dirty = git("status", "--porcelain", repo=repo).stdout.strip()
    found = check_portability(dest)
    errors = [f for f in found if f.level == "ERROR"]
    task = args.task or "`docs/CURRENT.md`의 \"다음 할 일\" 첫 번째 항목 하나를 이어서 한다. 항목이 비어 있으면 그 사실만 보고한다."
    pack = ROOT / "runs" / args.project / f"COLDSTART-{stamp}.md"
    lines = [
        f"# 콜드스타트 테스트 — {args.project}", "",
        f"- 생성: {stamp} / 대상 커밋: `{head}` (커밋된 내용만 복제됨)",
        f"- 빈 clone 위치: `{dest}` (origin 제거됨 — push 불가)",
    ]
    if dirty:
        lines.append("- 주의: 원본 repo에 미커밋 변경이 있다. clone에는 반영되지 않았으므로 커밋 후 다시 만들어야 실제 상태를 본다.")
    lines += [
        f"- 사전 이식성 검사(clone 기준): ERROR {len(errors)} / WARN {len(found) - len(errors)}", "",
        "## 실행 방법 (사람/총괄이 한다. 이 도구는 에이전트를 실행하지 않는다)", "",
        f"1. 새 터미널에서 `{dest}`로 이동한다. 다른 폴더·이전 대화 없이 새 에이전트를 시작한다.",
        "2. 사내에서 쓸 모델과 같거나 더 약한 모델로 아래 지시문을 그대로 붙여 넣는다.",
        "3. 에이전트가 끝나면 아래 채점표로 채점한다. 개입한 횟수와 이유를 기록한다.", "",
        "## 에이전트에게 줄 지시문", "", "```text", COLD_PROMPT.format(task=task).rstrip(), "```", "",
        "## 채점표 (항목당 0~2점, 총 16점)", "", COLD_CHECKLIST,
        "- 합격: 12점 이상이고 C·D가 0점이 아니다.",
        "- 불합격 원인이 문서에 있으면 repo의 AGENTS.md/CURRENT.md를 고치고 새 clone으로 다시 한다.",
        "- 사람이 도운 질문 중 문서에 이미 답이 있던 것의 수: ____ (0이어야 한다)", "",
        "## 사전 이식성 검사 결과", "",
    ]
    lines += [f"- {f}" for f in found] or ["- 지적 없음"]
    write_text(pack, "\n".join(lines) + "\n")
    print(f"clone: {dest}\n산출물: {pack}\n에이전트는 실행하지 않았습니다.")
    return 0


def make_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Git worktree 기반 AI 개발 운영실")
    sub = parser.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("doctor", help="에이전트와 저장소 상태 확인 (읽기 전용)")
    d.set_defaults(func=command_doctor)
    s = sub.add_parser("start", help="새 브랜치와 별도 worktree 생성")
    s.add_argument("project")
    s.add_argument("task_id")
    s.add_argument("agent", choices=["claude", "codex"])
    s.add_argument("--dry-run", action="store_true", help="생성할 내용을 미리 보기")
    s.add_argument("--ux", action="store_true", help="UX 탐색·프로토타입용 브리프도 생성")
    s.set_defaults(func=command_start)
    st = sub.add_parser("status", help="프로젝트 worktree 목록 조회 (읽기 전용)")
    st.add_argument("project")
    st.set_defaults(func=command_status)
    rv = sub.add_parser("review", help="구현자의 커밋을 별도 detached worktree에서 검토")
    rv.add_argument("project")
    rv.add_argument("task_id")
    rv.add_argument("reviewer", choices=["claude", "codex"])
    rv.add_argument("--from", dest="implementer", required=True, choices=["claude", "codex"])
    rv.add_argument("--round", dest="round_number", type=int, default=1, help="리뷰 라운드(1, 2, ...)")
    rv.add_argument("--dry-run", action="store_true")
    rv.set_defaults(func=command_review)
    h = sub.add_parser("handoff", help="작업 완료 보고서 기록. merge/push/테스트 실행 없음")
    h.add_argument("project")
    h.add_argument("task_id")
    h.add_argument("agent", choices=["claude", "codex"])
    h.add_argument("--summary", required=True)
    h.add_argument("--tests", default="")
    h.add_argument("--next", default="")
    h.add_argument("--blocker", default="")
    h.add_argument("--run-tests", action="store_true", help="등록된 테스트 명령을 실행하고 로그·종료 코드를 기록")
    h.add_argument("--timeout", type=int, default=300, help="테스트 타임아웃(초, 기본 300)")
    h.set_defaults(func=command_handoff)
    n = sub.add_parser("new-project", help="새 프로젝트/Legacy 복제/기존 폴더 적용 (터미널에서는 선택 메뉴)")
    n.add_argument("name", nargs="?", help="신규 프로젝트 이름(터미널에서는 생략 가능)")
    n.add_argument("--mode", choices=["fresh", "copy", "inplace"], help="자동 실행용 명시적 모드")
    n.add_argument("--source", help="기존 Legacy 소스 폴더 경로")
    n.add_argument("--legacy", action="store_true", help="호환용: 조사 문서 추가")
    n.add_argument("--path", help="새 프로젝트 경로 / 직접 적용할 폴더(기본: 공장과 동일 계층)")
    n.add_argument("--yes", action="store_true", help="기존 폴더에 추가 파일을 생성하는 작업을 명시적으로 승인")
    n.add_argument("--test-command", default="", help="실제로 실행 가능한 테스트 명령 (예: python -m unittest discover -s tests)")
    n.set_defaults(func=command_new_project)
    il = sub.add_parser("inspect-legacy", help="기존 코드 조사와 복제 제외 파일 미리 보기 (원본 읽기 전용)")
    il.add_argument("--source", required=True)
    il.set_defaults(func=command_inspect_legacy)
    reg = sub.add_parser("register-project", help="이미 관리 중인 Git 저장소의 경로만 로컬 등록 (원본 변경 없음)")
    reg.add_argument("name")
    reg.add_argument("--path", required=True)
    reg.add_argument("--test-command", default="")
    reg.set_defaults(func=command_register_project)
    sy = sub.add_parser("sync", help="AGENTS.md의 공통 구간만 원본으로 갱신 (기본 dry-run)")
    sy.add_argument("project", nargs="?")
    sy.add_argument("--all", action="store_true")
    sy.add_argument("--apply", action="store_true", help="실제로 쓴다. 커밋은 하지 않는다")
    sy.set_defaults(func=command_sync)
    pc = sub.add_parser("portability-check", help="repo가 이 PC 밖에서도 쓸 수 있는지 검사 (읽기 전용)")
    pc.add_argument("project")
    pc.add_argument("--stale-days", type=int, default=STALE_DAYS)
    pc.set_defaults(func=command_portability)
    cs = sub.add_parser("cold-start-pack", help="빈 clone과 콜드스타트 테스트 지시문·채점표 생성")
    cs.add_argument("project")
    cs.add_argument("--task", help="이어갈 일(기본: CURRENT.md 첫 항목)")
    cs.add_argument("--out", help="clone을 만들 빈 폴더(기본: 임시 폴더)")
    cs.set_defaults(func=command_cold_start)
    return parser


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    parser = make_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args) or 0
    except WorkspaceError as exc:
        print(f"오류: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

