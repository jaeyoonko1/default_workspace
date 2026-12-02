# Harness review — 2026-12-03

검토 기준: `main`의 ff585185fa5f55a73986d8e0380816dd78957093. README, 규칙, 템플릿, CLI 주요 구현을 정적 검토했다. 최신 모델의 실측 생산성이나 Windows 환경 실행은 검증하지 않았다.

## 결정: 기존 공장 유지, 오케스트레이션 경량화
공장은 런타임 에이전트가 아니라 생성·규칙 배포·격리·검증을 위한 CLI다. Claude/Codex/사내 승인 도구는 교체 가능해야 한다. 에이전트 제품에 내장된 worktree 및 세션 관리가 있다면 중복 구축하지 않는다. 일반 변경에는 단일 에이전트, 병렬 변경 및 위험한 변경에만 별도 리뷰와 worktree를 사용한다. UI는 계획→구현의 일방향이 아니라 프로토타입→관찰→수정→수용 테스트 루프다.

| 우선순위 | 관찰 | 권고 및 수용 기준 |
|---|---|---|
| P0 | handoff는 dirty tree에서도 실행 가능하며 HEAD만 로그에 남김 | 자동 검증은 깨끗한 tree에서만 인정. 테스트 전후 HEAD/status 기록, 변경 발견 시 실패 처리. 동일 SHA의 테스트/리뷰만 승인 |
| P0 | review의 detached checkout은 권한상 read-only가 아님 | 리뷰어에 쓰기 금지 지시 및 가능한 도구의 읽기 전용 권한 설정. 전후 git status 검사; 필요한 테스트는 격리된 임시 데이터 |
| P0 | legacy copy 제외 필터는 비밀 탐지기가 아님 | 복제 및 push 전 파일 목록·diff·이력 점검. 승인된 환경에서만 작업. 공개 repo에는 합성 데이터만 |
| P1 | start는 원본 현재 HEAD를 사용하며 dirty 변경은 반영하지 않음 | 기준 브랜치와 SHA 확인. 신규 repo는 첫 커밋 필요. 필요 시 명시 base 선택 옵션 검토 |
| P1 | AGENTS / common / workspace / user 규칙 중복 가능 | 규칙 계층 유지하되 프로젝트 진입 지침을 짧게. CURRENT와 테스트 명령 경로만 제공. 장문 절차는 필요할 때 읽기 |
| P1 | 글로벌 Claude 템플릿은 ../.codex/AGENTS.md 참조 | 실제 설치 경로 및 import 동작을 검증. Codex/Claude 각각 프로젝트 시작 시 적용 규칙 확인; 누락 시 도구별 독립 파일 |
| P1 | active skills 폴더 대신 prompts와 archive만 존재 | 반복 검토·UX 탐색의 성과가 입증되면 SKILL.md 표준으로 승격. 도구별 발견 경로 확인, 기본은 수동 호출 |
| P1 | 운영 역할이 많은 문서 | 작은 변경은 직접 수행; 중대한 변경만 별도 리뷰. 위험 기준으로 라우팅하고 불필요한 문서 생성 금지 |
| P2 | handoff는 동일 파일을 덮어쓰며 회차별 증거 보존에 취약 | SHA 또는 실행 ID별 불변 로그, 현재 상태 포인터 분리 검토 |
| P2 | cold-start-pack은 clone과 평가표를 준비하지만 모델 실행은 하지 않음 | 새 세션에서 직접 수행해 개입 횟수·수용 테스트·소요 시간·실제 사용량(측정 가능 시)을 기록. 3~5개 반복 과제의 중앙값 비교 |

## 적용 범위
이번 변경은 문서만 추가/갱신한다. 위 개선 사항은 구현 완료가 아니라 후속 작업 후보다. CLI 인터페이스와 템플릿, 권한, 원격 설정은 변경하지 않는다.

## 근거
- [OpenAI · Harness engineering](https://openai.com/index/harness-engineering/)
- [OpenAI · Rethinking skills and prompts (2026-09)](https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra)
- [Anthropic · Harness design for long-running apps (2026-03)](https://www.anthropic.com/research/harness-design-long-running-apps)
- [Agent Skills · Open specification](https://github.com/agentskills/agentskills)
- [OpenAI · Iterating development workflows](https://developers.openai.com/cookbook/examples/codex/iterating-development-workflows-with-codex)
