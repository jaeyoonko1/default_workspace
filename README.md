# AI Engineering Workspace

독립 프로젝트를 함께 운영하는 로컬 작업 폴더다. 공통 정본은 `AGENTS.md`, 역할과 승인 흐름은 `docs/WORKFLOW.md`에 있다. 제품 계약과 실행·검증 명령은 대상 저장소에서 확인한다.

## 시작

1. Workspace CLI를 쓸 프로젝트의 확인된 Git 루트를 `config/projects.json`에 등록한다. Orca 등록부는 별도로 관리한다.
2. 이 폴더에서 `py -3 scripts/workspace.py doctor` 또는 `00_진단.bat`을 실행한다.
3. 총괄이 과제 ID·기준 커밋·권한·담당을 정한 다음 Orca 또는 Workspace CLI 중 하나로 작업 트리를 준비한다.

```powershell
py -3 scripts/workspace.py start MI_Planner V-012 claude --ux
py -3 scripts/workspace.py review MI_Planner V-012 codex --from claude
py -3 scripts/workspace.py handoff MI_Planner V-012 claude --summary "변경 내용" --tests "검증 결과" --next "후속 작업"
```

명령의 프로젝트와 작업 ID는 예시다. `start` 전 기준 HEAD를 확인한다. 생성 브리프를 채우고 해당 작업 트리에서 실행한다. `--ux`는 UX 기록 양식을 만든다. `review`는 구현 커밋을 분리 체크아웃한다. 추가 리뷰의 스냅샷은 `docs/WORKFLOW.md`를 따른다. `handoff`는 보고를 저장한다.

## 찾을 곳

- `prompts/`의 파일은 역할이나 검증 조건에 맞춰 선택한다. 일반 Markdown 경로로 연결한다.
- `templates/UX_EXPERIMENT.md`는 UX 실험용 양식이다. `docs/UX_OPERATING_MODEL.md`는 탐색 배경이다.
- `runs/`, `handoffs/`, `worktrees/`는 CLI 실행 결과다. `WORKSPACE_MAP.html`과 두 진단·설계 배경 문서는 초기 예시를 담고 있다.
- 설치 검토가 필요한 때만 `skills/CATALOG.md`를 연다.
