# 검토할 스킬 — 설치 전 후보 목록

이 문서는 **설치된 SKILL.md가 아니라** 운영실에 추가하면 가치가 큰 반복 절차의 후보를 기록한다. 즉시 사용할 수 있는 기능은 `prompts/`에 작성되어 있다. 검증되지 않은 제3자 스킬/플러그인을 자동 설치하지 않는다.

| 우선 | 후보 | 무엇을 해결하나 | 지금 사용 가능한 프롬프트 |
| --- | --- | --- | --- |
| 1 | Requirements Interview | 막연한 요구 → Why/What/수용 기준 | `prompts/INTERVIEW.md` |
| 1 | MI UX Acceptance | 구현 화면과 실제 Excel/PPT/OneNote 동작 차이 | `prompts/UX_REVIEW.md` |
| 1 | Safe Agent Handoff | 장기 세션 컨텍스트 재탐색 | `prompts/SESSION_HANDOFF.md` |
| 2 | Test Triage | pytest/Node 실패를 환경/회귀로 분류 | `prompts/REVIEW.md` |
| 3 | Architecture Diagram | 코드와 실행 흐름을 한눈에 문서화 | `WORKSPACE_MAP.html` 참고 |

외부 후보(선택적): [Addy Osmani agent-skills](https://github.com/addyosmani/agent-skills), [UI UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill), [Claude-Mem](https://github.com/thedotmack/claude-mem), [Archify](https://github.com/tt-a1i/archify). 설치 전에 라이선스·스크립트·권한·네트워크 연결 여부와 프로젝트 동작을 확인한다.

