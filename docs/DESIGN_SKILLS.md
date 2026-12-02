# Design skills

두 모드는 공통 업무 흐름과 QA를 공유하며 시각적 강도만 다르다. 공식 Agent Skills 이름 규격은 하이픈만 허용하므로 실제 이름은 `design-premium`, `design-simple`, 자연어 별칭은 `design_premium`, `design_simple`이다.

## 설치
`04_install_design_skills.bat` 실행 후 Claude Code/Codex를 재시작. 설치 위치: ~/.claude/skills 및 ~/.agents/skills. 네트워크 없음, 기존 파일 덮어쓰기 없음. 동일 파일이면 건너뛰고 충돌이면 중단한다. 특정 에이전트만 설치하려면 `py -3 scripts/install_design_skills.py --agent codex --apply`. 기본 dry-run은 --apply 없이 실행. 기존 전역 AGENTS.md/CLAUDE.md는 수정하지 않는다.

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
