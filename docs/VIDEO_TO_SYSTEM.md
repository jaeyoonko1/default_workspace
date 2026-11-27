# 영상 5개 → 재윤의 실제 워크스페이스 설계 결정

> 출처 한계: 2026-11-27 기준 각 영상의 **원본 페이지 메타데이터·공개 설명·목차**를 확인했다. 자막 전문은 내려받지 못했으므로 영상 발언을 직접 인용하거나 전체 내용을 시청·검증한 것처럼 서술하지 않는다. '적용 설계'는 영상 제작자의 주장과 구별되는 이 패키지의 판단이다.

| 영상 (원본) | 설명에서 확인한 핵심 | 실제 적용 | 의도적으로 보류 |
| --- | --- | --- | --- |
| [1. 챗대리 — AI 업무 시스템 4단계](https://youtu.be/3Me5BJgsG7E) | 스킬 → 세컨드 브레인 → 루틴 → 익스텐션 | `prompts/`, 관련 문서 선별 읽기, `handoff` 기록 | 운영 상태 검증 전 예약 실행/외부 서비스 연결 |
| [2. 허드 — 의도 전달/Reverse Prompting](https://youtu.be/NDVAXNHUlio) | What보다 Why, AI가 되묻기, `/interview-me` 사례 | `prompts/INTERVIEW.md`; 수용 시나리오 우선 | 질문 무한 반복, 자동 원샷 구현 강제 |
| [3. 달비 — Claude/Codex/Antigravity 협업](https://youtu.be/IoRV8nEj-2A) | Orca 기반 오케스트레이션, 설치/프로젝트/모바일 연결 | 독립 Git worktree + 공통 작업 브리프 + 다른 에이전트 검증 | Orca에 프로젝트·권한을 종속시키기, 사내 데이터 외부 전송 |
| [4. 보스턴빌더 — 8개 스킬](https://youtu.be/XJILzLeuAfg) | Grill Me, Ponytail, UI UX Pro Max, Marketing, Humanizer, Claude-Mem, Archify, HyperFrames | 인터뷰·UX 검증·인수인계 프로세스만 우선 반영 | 모든 플러그인 일괄 설치, 마케팅/영상 스킬 자동 도입 |
| [5. 짐코딩 — AI 티 제거 4개](https://youtu.be/PidbWM48T-g) | unslop, UI UX Pro Max, Diagram Design, Humanizer | `WORKSPACE_MAP.html`의 시각 구조, UX 리뷰 체크리스트, 문구 검수 | 스킬이 생성한 UI를 사람 검증 없이 배포 |

## 추가로 내린 설계 판단

1. **왜 Orca를 바로 채택하지 않았나?** 재윤의 가장 빈번한 실패는 실행 인프라의 부재보다 *동시 수정 충돌, 의도와 UI 사이의 차이, 테스트 재현성, 컨텍스트 부피*였다. 이 네 가지를 먼저 Git worktree + 태스크 계약으로 해결한다. Orca 등은 이후 UI/오케스트레이션 레이어로 추가할 수 있다.
2. **왜 메모리 플러그인 대신 브리프와 HANDOFF인가?** 중요한 내용은 검색·diff·리뷰 가능한 파일로 남아야 한다. 개인 AI 메모리는 보조 검색 수단이며 커밋·수용 증거를 대체하지 못한다.
3. **왜 스킬을 전부 설치하지 않았나?** 비슷한 규칙이 중복되면 오히려 충돌·토큰 증가·불투명한 외부 접근이 발생한다. 적합성이 증명된 절차만 설치한다.
4. **AI 티 제거보다 중요한 것:** 검사의 사용성은 감성적 스타일보다 실제 Excel/PowerPoint/OneNote 호환성, 데이터 검증, 성능, 복구 흐름이 핵심이다. 시각적 완성도는 이 위에 쌓는다.

## 관련 1차 자료

- [Codex — AGENTS.md 작성과 적용](https://learn.chatgpt.com/docs/agent-configuration/agents-md)
- [Codex — Git worktree](https://learn.chatgpt.com/docs/environments/git-worktrees)
- [Codex — 실무 모범 사례](https://learn.chatgpt.com/docs/codex/best-practices)
- [Anthropic — Claude Code best practices](https://code.claude.com/docs/en/best-practices)
- [Orca 소스 저장소](https://github.com/stablyai/orca)
- [Addy Osmani — agent skills](https://github.com/addyosmani/agent-skills)

