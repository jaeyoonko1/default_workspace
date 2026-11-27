# MI_Planner 실사 진단

## 확인 범위

- 기준: 사용자 공개 GitHub URL `https://github.com/jaeyoonko1/MI_Planner`
- 확인 날짜: 2026-11-27
- 로컬 복제에서 확인한 HEAD: `dd230a1` (`[P8-06] Refresh private roadmap [skip ci]`)
- repo 코드는 **읽기 전용으로 조사**, 별도 branch·commit·push·파일 수정은 수행하지 않음

## 이미 잘 갖춰진 것

- `AGENTS.md`에 공통 규칙/보안/오프라인/테스트/세션 운영이 문서화되어 있다.
- `CLAUDE.md`가 `@AGENTS.md`를 불러오는 단일 규칙 정책을 채택했다.
- `docs/VOC.md` → `project_flow.html` → `docs/WORKLOG.md`의 추적 체계가 있다.
- `docs/DESIGN.md`와 `web/design/prototype_final.html`을 UI 기준으로 명시한다.
- FastAPI + SQLite + 빌드 없는 JS, pytest 및 JS 테스트, 마이그레이션, 로컬 스킬이 실제 폴더로 존재한다.
- 2026-11-24 WORKLOG에는 464 passed 등 구체적 테스트 근거가 기록되어 있다. 이는 **당시 보고된 결과**이며 이 진단에서 전체 MI_Planner 테스트를 재실행한 것은 아니다.

## 운영상 구조적 부채 / 우선순위

| 중요도 | 확인 내용 | 권장 조치 |
| --- | --- | --- |
| 높음 | 같은 저장소에서 두 AI의 동시 작업이 파일·런타임 DB·포트 충돌을 일으킬 수 있음. WORKLOG에 테스트 포트 충돌 언급도 있음 | 작업별 Git worktree + 임시 데이터 디렉터리·포트 격리 |
| 높음 | `docs/WORKLOG.md`가 약 136KB, `SPEC.md` 약 119KB, `DECISIONS.md` 약 65KB | 요약형 `CURRENT.md` 또는 task brief를 얇게 추가하고 큰 문서는 필요한 절만 열기 |
| 높음 | UI 완성 판단이 pytest 통과와 분리되어 있지 않은 과제가 있음 | 작업별 실제 UX 수용 시나리오, 복붙/IME/에러/대량 파일 체크리스트 |
| 중간 | `README.md`에 `설계 단계(P0)`라는 과거 소개가 남아 있고 `PROJECT_FLOW_STATUS.md`는 P8까지 기록 | 변경마다 자동 생성을 하거나 단일 현황 정본을 지정해 문서 드리프트 제거 |
| 중간 | `AGENTS.md`가 한 작업당 전체 pytest 성공을 요구하지만, WORKLOG에 환경 때문에 제외한 테스트 기록이 반복됨 | 실패/스킵 분류를 명확히 하고 테스트 격리 환경을 개선 |
| 중간 | 직접 구현과 독립 리뷰의 역할이 문서 수준에서 느슨하게 구분됨 | 역할별 `prompts/IMPLEMENT.md`, `prompts/REVIEW.md` |

## 하지 않은 것 / 다음 작업

- 기존 MI_Planner `AGENTS.md`나 `CLAUDE.md`를 덮어쓰지 않았다.
- MI_Planner의 `AGENTS.md`는 `prototype_final.html`을 기준으로 삼고 변경 시 사용자 확인을 요구한다. 새 운영실에서 UX 실험은 자유롭게 하더라도 **그 저장소의 확정 시안을 자동으로 덮어쓸 수는 없다**. 선택된 새 안의 적용은 별도 VOC/승인 작업으로 수행한다.
- `project_flow.html`의 완료 표시를 변경하지 않았다.
- 실제 회사 Windows 환경, Edge/Whale, Excel/PPT/OneNote 통합은 이 컨테이너에서 확인할 수 없으므로 **현장 수용 검증 필요**.
- 후속: MI_Planner에 `docs/CURRENT.md`를 도입하고 싶으면 별도 작업 ID/사용자 승인으로 적용한다. 기존 WORKLOG를 삭제하거나 과거 기록을 요약으로 덮어쓰지 않는다.

