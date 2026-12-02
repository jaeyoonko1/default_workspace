# default_workspace

**집·회사 공용 AI 개발 공장** · Claude Code / Codex / 승인된 사내 에이전트

![default_workspace — 구조 및 작업별 사용 흐름](docs/assets/workspace-preview.svg)

> 에이전트를 자동 실행하는 플랫폼이 아니라, 독립 프로젝트 생성 · 규칙 배포 · 작업 격리 · 검증을 위한 가벼운 CLI다. 작은 수정은 프로젝트에서 바로 진행한다.

[상세 기술 평가](docs/HARNESS_REVIEW_2026-12.md) · [전체 작업 규약](docs/WORKFLOW.md)

## 30초 사용법

**공장 루트에서 실행** (Windows / Python 3.11+ / Git). 이미 등록된 프로젝트는 2단계부터 시작한다.

| 상황 | 명령 / 다음 행동 |
|---|---|
| ① 처음 설치 | `py -3 scripts/workspace.py doctor` |
| ② 새 프로젝트 | `py -3 scripts/workspace.py new-project` |
| ② 기존 Git 등록 | `py -3 scripts/workspace.py register-project Demo --path "../Demo"` |
| ③ 일반 버그·기능 | 프로젝트 루트에서 에이전트 하나를 직접 실행 → 수정 → 테스트 |
| ③ UX 실험 | `py -3 scripts/workspace.py start Demo U-001 claude --ux` |
| ③ 독립 구현 | `py -3 scripts/workspace.py start Demo T-012 claude` |
| ④ 후보 검증 | 구현 worktree에서 커밋 → 공장 루트에서 `handoff --run-tests` |
| ⑤ 중요 변경 검토 | `py -3 scripts/workspace.py review Demo T-012 codex --from claude` |

새 프로젝트는 첫 커밋이 있어야 `start` 가능하다. `start`가 출력하는 작업 폴더에서 에이전트를 직접 실행하고, 생성된 `runs/...-PROMPT.md`를 전달한다. `handoff --run-tests` 전 실제 테스트 명령을 등록한다.

### 일상 운영: 실제 복사 가능한 명령

```powershell
# 처음 한 번: 등록 (테스트 명령은 실제 프로젝트에 맞게)
py -3 scripts/workspace.py register-project Demo --path "../Demo" --test-command "python -m unittest discover -s tests"

# 중요한 변경: 기준 HEAD에서 별도 worktree 생성
py -3 scripts/workspace.py start Demo T-012 claude
# 출력된 worktree에서 에이전트 실행 → 브리프 → 수정 → 테스트 → 커밋

# 공장 루트에서 후보 검증 후, 필요할 때만 독립 리뷰
py -3 scripts/workspace.py handoff Demo T-012 claude --summary "후보 완료" --run-tests
py -3 scripts/workspace.py review Demo T-012 codex --from claude
```

**통합 기준:** 깨끗한 후보 SHA에서 실제 테스트 통과 → 필요 시 독립 리뷰 → 사람 승인. `review`는 detached checkout이지 파일 쓰기 권한을 제한하는 기능은 아니다. 공장은 merge/push를 자동 수행하지 않는다.

## 위치

```text
개발_상위폴더/
├── default_workspace/            # 이 공장 Git 저장소
├── MI_Planner/                    # 독립 프로젝트
├── Legacy_Inspection/            # 독립 프로젝트
└── default_workspace_worktrees/   # 작업/리뷰 체크아웃
```

- `rules/common.md`: 프로젝트에 배포하는 최소 공통 규칙(40줄 이내)
- `templates/repo/`: 프로젝트별 `AGENTS.md`, `CLAUDE.md`, 작업 문서
- `scripts/workspace.py`: 생성·등록·진단·동기화·worktree·검증 CLI
- `config/projects.local.json`: **이 PC에서만** 사용하는 프로젝트 목록. Git 비추적
- `prompt.md`: **공장 개조 전용** 설계 명세. 일반 에이전트 작업에서는 열지 않음

## 프로젝트 생성

```powershell
py -3 scripts/workspace.py new-project
```

대화형 터미널에서 다음을 선택한다.

1. 새 빈 프로젝트(`fresh`): 공장과 동일 계층에 폴더 생성
2. **기존 코드 복제(`copy`, 추천)**: 원본 유지, 새 폴더·새 Git 이력으로 시작. 원본 원격은 상속하지 않음
3. 기존 폴더에 직접 적용(`inplace`): 기존 파일은 덮어쓰지 않음. 사전 분석과 적용 승인 필요

대화형 입력이 없는 환경에서는 모드와 경로를 명시한다.

```powershell
py -3 scripts/workspace.py new-project Demo --mode fresh --test-command "python -m unittest discover -s tests"
py -3 scripts/workspace.py inspect-legacy --source "../OldCode"
py -3 scripts/workspace.py new-project Modernized --mode copy --source "../OldCode"
py -3 scripts/workspace.py new-project OldCode --mode inplace --path "../OldCode" # 사전 확인 후 APPLY 입력
```

`inplace`를 비대화형으로 실행하려면 변경 내역을 확인한 뒤 `--yes`를 명시해야 한다. Git이 없는 원본은 승인 이전에 `git init`하지 않는다. 복제 시 `.git`, 가상환경·빌드 산출물, 일반적인 비밀 파일·데이터 파일과 20MB 초과 파일은 제외되므로 검사 후 필요한 비민감 파일을 별도로 판단한다.

이미 운영 중인 Git 프로젝트를 **원본 변경 없이 등록**하려면:

```powershell
py -3 scripts/workspace.py register-project MI_Planner --path "../MI_Planner" --test-command "py -3.11 -m pytest -q"
```

기존 버전 `config/projects.json`의 PC 경로는 공개 추적 파일에서 제거했다. **업데이트 후 위 `register-project`로 각 PC에서 한 번 재등록**하면 된다. `config/projects.local.json`을 Git에 추가하지 않는다.

## 일상 운영 명령

```powershell
py -3 scripts/workspace.py doctor
py -3 scripts/workspace.py sync MI_Planner                  # dry-run
py -3 scripts/workspace.py sync MI_Planner --apply          # 공통 마커 구간만 변경; 커밋·push 안 함
py -3 scripts/workspace.py portability-check MI_Planner    # 문서·코드 절대경로 검사
py -3 scripts/workspace.py start MI_Planner T-012 claude    # 프로젝트 밖 worktree 생성
py -3 scripts/workspace.py review MI_Planner T-012 codex --from claude --round 2
py -3 scripts/workspace.py handoff MI_Planner T-012 claude --summary "완료" --run-tests
py -3 scripts/workspace.py cold-start-pack MI_Planner       # Git clone 기반 콜드스타트 검증용
```

`handoff --run-tests`는 프로젝트별 등록된 실제 테스트 명령이 있을 때만 실행하며 종료 코드·HEAD·로컬 로그를 기록한다. 테스트·Git 작업은 프로젝트마다 별도 확인하고 **push/merge는 자동 수행하지 않는다**.

전체 회귀 테스트: `python -m unittest discover -s tests -v` (Python 3.11+, 별도 패키지 불필요).

## 회사 사용과 보안

- 회사 Legacy 및 실제 업무 데이터는 회사 PC와 사내 승인 저장소에만 둔다.
- 공장에는 가상 데이터와 공통 개발 지침만 둔다. `runs/`, `handoffs/`, 로컬 등록 및 작업 worktree는 Git에서 제외하거나 공장 저장소 밖에 둔다.
- 회사 정책·사내 LLM의 실제 기능이 공장 기능보다 우선한다. Claude/Codex/Orca 등 특정 도구는 필수가 아니다.
- 공개 Git 이력에는 과거 문서/경로가 남아 있을 수 있다. 현재 파일을 수정해도 이전 커밋 기록은 자동 삭제되지 않는다.

## 추가 자료

[인터랙티브 HTML 원본](WORKSPACE_GUIDE.html)은 선택 사항이다. 위 README만으로 설치·작업·검증 흐름을 확인할 수 있다.
