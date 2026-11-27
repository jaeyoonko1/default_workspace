# 0. Workspace — 집 전용 공장

repo 하나만 받아도 사내 에이전트가 이어서 일하도록, 이식형 규약을 만들고 배포하고 검사한다. 회사 PC에는 이 폴더가 없다.

```
rules/common.md        공통 규칙 원본 (40줄 이내, AGENTS.md 마커 구간에 복사됨)
templates/repo/        새 repo용 최소 세트 (AGENTS, CLAUDE, docs/CURRENT·DECISIONS·WORKLOG·AGENT_TASKS)
config/projects.json   등록된 프로젝트와 로컬 경로
scripts/workspace.py   CLI (tests/가 검증)
docs/                  WORKFLOW(집 운영 흐름), PROJECT_RULES_TRANSFER(SAT/KLARF/WLI 규칙 초안)
_archive/              정리한 옛 문서·프롬프트
```

```powershell
py -3 scripts/workspace.py new-project 이름 [--legacy]   # 템플릿 설치 + 등록 (--legacy: 조사 전용 지시문)
py -3 scripts/workspace.py sync [프로젝트|--all] [--apply] # 마커 구간만 갱신, 기본 dry-run, 커밋 안 함
py -3 scripts/workspace.py portability-check 프로젝트     # 집 경로·Orca·슬랙·URL·깨진 참조·CURRENT 점검
py -3 scripts/workspace.py cold-start-pack 프로젝트       # 빈 clone + 콜드스타트 지시문·채점표 (에이전트 실행 안 함)
py -3 scripts/workspace.py doctor | status 프로젝트        # 환경·worktree 확인
py -3 scripts/workspace.py start|review|handoff ...       # 작업 worktree, 리뷰 스냅샷, 인수인계 기록
```

권장 순서: `new-project` → repo에서 AGENTS.md 전용 규칙 채우기 → `portability-check` → 커밋 → `cold-start-pack`으로 새 에이전트 시험 → GitHub private.
`sync --apply` 후에는 해당 repo에서 diff를 보고 직접 커밋한다. 테스트: `py -3 -m pytest -q`.
