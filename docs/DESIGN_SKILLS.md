# Design skills

두 모드는 공통 업무 흐름과 QA를 공유하며 시각적 강도만 다르다. 공식 Agent Skills 이름 규격은 하이픈만 허용하므로 실제 이름은 `design-premium`, `design-simple`, 자연어 별칭은 `design_premium`, `design_simple`이다.

## 설치 / 업데이트
최신 저장소에서 **`04_install_design_skills.bat` 더블클릭 → 변경 계획 확인 → Y → 에이전트 재시작**. 최초 설치와 업데이트 모두 같은 파일을 사용한다.
- 설치 경로: `~/.claude/skills`, `~/.agents/skills`. 네트워크 없음. 동일 파일이면 건너뛴다.
- 기존 스킬이 다르면 `--update`를 명시한 경우에만 기존 폴더 전체를 `~/.claude/design-skill-backups` 또는 `~/.agents/design-skill-backups` 아래 `<이름>.backup-<시각>-<ID>`로 이동 후 교체한다. 백업을 활성 스킬 폴더 밖에 두어 중복 로딩을 방지한다. 기존 사용자 변경도 백업에 남지만 새 버전에 자동 병합하지 않는다.
- 복구: 에이전트를 종료하고 활성 스킬 폴더를 별도 위치로 이동한 다음 원하는 백업 폴더를 원래 이름으로 되돌린다. 백업은 자동 삭제하지 않는다.
- 기본 명령은 dry-run: `py -3 scripts/install_design_skills.py --update`. 특정 에이전트만 업데이트: `py -3 scripts/install_design_skills.py --agent codex --apply --update`. `--update` 없이는 기존 충돌에 중단한다. 기존 전역 AGENTS.md/CLAUDE.md는 수정하지 않는다.
- 각 스킬은 staging 후 교체하고 실패하면 원본 복구를 시도한다. 후속 스킬에서 실패해도 앞서 성공한 설치는 유지되며 경로가 출력된다.

## 구성 (두 스킬 모두 독립 실행)
| 파일 | 목적 |
|---|---|
| SKILL.md | 모드, 호출 조건, 경로 선택 |
| references/workflow.md | 동일한 audit/image/interview, 12개 UX 체크, 승인·검증 규칙 |
| references/visual.md | 모드별 구체적인 토큰 및 컴포넌트 기준 |

공통 workflow는 바이트 단위 동일성을 테스트한다. visual의 수치와 색상은 기본값이며 제품별 토큰과 승인된 시안을 우선한다. 인터뷰는 관련 질문 2~4개를 묶고, 열린 질문은 필요할 때만 하나씩 진행한다. 코드 감사는 가능한 경우 파일:줄 근거를 제시한다. 스킬 자체는 모델 지침이며, 실제 UI 설계 품질을 보장하는 강제 런타임은 아니다.

## 실제 프롬프트
| 경로 | Premium | Simple |
|---|---|---|
| audit | design_premium 기존 코드 읽고 실제 UI/UX 분석 후 개선 디자인 및 구현 | design_simple 기존 UI/UX 분석해서 단정하게 개선 |
| image | design_premium 첨부 스크린샷과 기존 구현을 비교해서 개선 시안 | design_simple 이미지에서 불필요한 장식만 덜어내 |
| interview | design_premium 처음부터 인터뷰하면서 UX를 고도화하고 확정 후 디자인 | design_simple 새 앱 인터뷰부터 시작하고 단정하게 설계 |

Claude Code는 /design-premium, /design-simple; Codex는 $design-premium, $design-simple. 설치된 클라이언트에서 목록/호출 여부를 확인한다. 명시적 스킬 호출이 가장 확실하다. 별칭 자동 인식은 모델의 지시 따르기이며 별도 명령 등록이 아니다.

## 완료 기준
설계 승인(신규 인터뷰), 실제 UI 연결, 기능 테스트, 실렌더 Visual QA, README 스크린샷. 작업은 프로젝트 내부에서 수행하고 외부 전송·push는 별도 승인. 디자인 스킬은 모델 지침이므로 실제 에이전트 준수율은 별도 평가가 필요하다.

공식 형식: https://agentskills.io/specification
