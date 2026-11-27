"""Safe local orchestration for Claude Code and Codex without external services.

Python 3.11+, Git. Only `start` modifies a Git repository, by adding a NEW
worktree and NEW branch. No operation deletes, merges, pushes, or fetches.
"""

from __future__ import annotations

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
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
    config = ROOT / "config" / "projects.json"
    try:
        content = json.loads(config.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise WorkspaceError(f"config/projects.json 확인 필요: {exc}") from exc
    data = content.get("projects")
    if not isinstance(data, dict):
        raise WorkspaceError("projects.json의 'projects'는 객체여야 합니다.")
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
        raise WorkspaceError(f"등록되지 않은 프로젝트: {name}. config/projects.json에서 등록하세요.")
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
    return ROOT / "worktrees" / name / f"{agent}-{task_id}"


def branch_name(task_id: str, agent: str) -> str:
    return f"agent/{agent}/{task_id}"


def command_doctor(_args: argparse.Namespace) -> None:
    print("AI Engineering Workspace — 환경 진단")
    print(f"운영실: {ROOT}")
    for tool in ("git", "py", "python", "claude", "codex", "node"):
        print(f"  {tool:8s} : {shutil.which(tool) or '없음 / PATH 확인'}")
    for name, item in projects().items():
        try:
            repo, _ = project_details(name)
            current = git("branch", "--show-current", repo=repo).stdout.strip() or "detached"
            head = git("rev-parse", "--short", "HEAD", repo=repo).stdout.strip()
            dirty = git("status", "--porcelain", repo=repo).stdout.strip()
            print(f"  [{name}] OK  {repo} | {current} @ {head} | {'변경 있음' if dirty else '깨끗함'}")
            for filename in ("AGENTS.md", "CLAUDE.md"):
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
    preferred = "\n".join(f"- `{p}`" for p in item.get("priority_docs", ["AGENTS.md"]))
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
        "프로젝트 루트의 AGENTS.md/CLAUDE.md를 읽고, 이 브리프와 운영실의 prompts/IMPLEMENT.md를 따른다. "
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
        f"2. `{brief}` (이번 작업의 목표/수용 기준)\n"
        f"3. `{ROOT / 'prompts' / 'IMPLEMENT.md'}` (구현 절차)\n"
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
    target = ROOT / "worktrees" / args.project / f"{args.reviewer}-review-{task_id}"
    brief = ROOT / "runs" / args.project / f"{task_id}-{args.reviewer}-review.md"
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
        f"# 리뷰 / {args.project} / {task_id}\n\n"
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
    repo, _ = project_details(args.project)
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
    out.parent.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().astimezone().isoformat(timespec="seconds")
    out.write_text(
        f"# HANDOFF {args.project} / {task_id} / {args.agent}\n\n"
        f"- 기록: {stamp}\n- 브랜치: `{branch}`\n- HEAD: `{sha}`\n"
        f"- working tree: {'미커밋 변경 있음' if dirty else '깨끗함'}\n"
        f"- 경로: `{target}`\n\n"
        f"## 수행 내용 (담당자 보고)\n{args.summary}\n\n"
        f"## 테스트 (담당자 보고; 이 명령은 테스트를 실행하지 않음)\n{args.tests or '미기재 / 미검증'}\n\n"
        f"## 남은 위험·막힘\n{args.blocker or '미기재'}\n\n"
        f"## 다음 단계\n{args.next or '리뷰와 수동 수용 검증 후 merge 여부 결정'}\n",
        encoding="utf-8",
    )
    print(f"인수인계 저장: {out}\n주의: 테스트·merge·push는 자동으로 수행되지 않았습니다.")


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
    h.set_defaults(func=command_handoff)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = make_parser()
    args = parser.parse_args(argv)
    try:
        args.func(args)
    except WorkspaceError as exc:
        print(f"오류: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

