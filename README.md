# default_workspace

**개발할 프로젝트를 고르고, 바로 시작하세요.**

## Windows — 사용법은 딱 3단계

1. 최초 1회 **`02_install_launcher.bat`** 실행 (승인 후 pywebview 설치; Python 3.11+ / Git / Edge WebView2 Runtime 필요). 이후 **`01_시작.bat`** 더블클릭.
2. **기존 프로젝트 열기 / 새 프로젝트 / Legacy 복제 / 격리 작업** 중 선택.
3. 프로젝트와 실행 도구를 선택하고 요청 입력 → **시작**. 열린 AI 터미널에 자동 복사된 프롬프트 붙여넣기.

<!-- LAUNCHER_SCREENSHOTS_BEGIN -->

### Premium Launcher — 실제 프런트엔드 화면

![기존 프로젝트 열기: 1 메뉴, 2 프로젝트, 3 실행 도구, 4 요청, 5 시작](docs/assets/launcher-existing.png)

① 왼쪽 **기존 프로젝트** → ② 검색 가능한 목록에서 프로젝트 선택 → ③ 실행 도구 선택 → ④ 요청 입력 → ⑤ **프로젝트 열기**. 열린 터미널에서 복사된 프롬프트를 붙여넣는다.

<details><summary>새 프로젝트 · Legacy 복제 · 격리 작업 화면 보기</summary>

#### 새 프로젝트

![새 프로젝트](docs/assets/launcher-new.png)

① 새 프로젝트 → ② 이름 → ③ 실제 테스트 명령(선택) → ④ 생성하고 시작.

#### Legacy 복제

![Legacy 복제](docs/assets/launcher-legacy.png)

① Legacy 복제 → ② 새 이름 → ③ 원본 폴더 선택 → ④ 진단하고 복제. 진단 로그를 확인 후 승인한다.

#### 격리 작업

![격리 작업](docs/assets/launcher-isolated.png)

① 격리 작업 → ② 프로젝트 → ③ 작업 담당 → ④ UX 실험(선택) → ⑤ 요청 → ⑥ 격리 작업 시작.

</details>

*배포되는 HTML/CSS 프런트엔드를 Chromium에서 합성 데이터 및 모의 브리지로 실제 렌더링한 화면이다. Windows WebView2 앱 자체의 캡처와는 구분한다. 번호는 사용 순서 표시이며 실제 UI에는 없다.*
<!-- LAUNCHER_SCREENSHOTS_END -->

| 하고 싶은 일 | 런처에서 누를 메뉴 |
|---|---|
| 기존 프로젝트 이어서 개발 | 기존 프로젝트 열기 (기본값; 형제 Git 폴더 자동 검색) |
| 처음부터 개발 | 새 프로젝트 |
| 기존 코드 원본을 보존하고 개선 | Legacy 복제 → 진단 확인 → 승인 |
| Claude/Codex를 별도 작업 폴더에서 사용 | 격리 작업 / 병렬 개발 (각 독립 요청마다 한 번씩 시작) |

기본 실행 도구는 **터미널만**이다. Claude Code/Codex를 선택하면 설치된 CLI를 열고, 외부 AI 사용 확인을 받는다. 승인된 회사 환경에서는 회사 도구를 직접 실행한다. 자동 프롬프트 전송이나 로그인/설치, push/merge는 하지 않는다. 격리 작업에는 최초 Git 커밋이 필요하다. 원본 미커밋 변경은 새 작업 폴더에 반영되지 않는다.

## 디자인 스킬 — Claude Code / Codex 공용

**설치/업데이트: `04_install_design_skills.bat` 더블클릭 → 변경 계획 확인 → Y → 에이전트 재시작.** 로컬 복사만 수행하며 변경된 기존 스킬은 활성 검색 폴더 밖에 전체 백업한다.

| 모드 | Claude Code | Codex | 자연어 |
|---|---|---|---|
| Premium (기본) | `/design-premium` | `$design-premium` | GUI 디자인 개선해줘 / design_premium |
| Simple (명시 호출) | `/design-simple` | `$design-simple` | 단정하게 / 단정허게 / design_simple |

각 모드는 세 가지 진입 경로를 지원한다: **audit** (기존 코드 분석), **image** (이미지 기반 개선), **interview** (인터뷰 → UX 고도화 → 디자인 확정). 자연어로 요청하면 경로를 선택한다. 신규 설계 인터뷰는 관련 질문 2~4개를 묶어 진행하고 사용자 디자인 승인 후에만 구현한다. 두 스킬은 12개 UX 점검, 파일:줄 근거, 모드별 시각 토큰, Visual QA를 제공한다. 상세: [두 스킬의 사용 예시](docs/DESIGN_SKILLS.md).

## 설치 및 보안

- GUI는 pywebview 6.2.1 + Windows Edge WebView2를 사용한다. 첫 실행 전 승인된 패키지 설치 필요. 앱은 로컬 인라인 HTML을 로드하고 서버·CDN·외부 웹 자산을 사용하지 않는다.
- 회사 환경은 승인된 패키지 저장소 또는 검증된 wheelhouse로 `py -3 -m pip install --no-index --find-links <wheelhouse> -r requirements-launcher.txt` 설치. 외부 네트워크 연결을 자동 시도하지 않는다.
- 기존 의존성 없는 Tkinter 런처는 `03_legacy_launcher.bat`으로 선택 실행 가능하다. 기본은 새 UI다.

## 상세 명령 / 고급 운영

<details><summary>공장 구조 및 CLI 흐름 보기</summary>

![개발 공장의 구조 및 작업 흐름](docs/assets/workspace-guide.png)

</details>

아래 CLI는 자동화 및 문제 진단용이다. 평소에는 런처만 사용해도 된다. [기술 평가](docs/HARNESS_REVIEW_2026-12.md) · [작업 규약](docs/WORKFLOW.md)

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
