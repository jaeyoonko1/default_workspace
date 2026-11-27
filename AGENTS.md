# 0. Workspace — 집 전용 공장 규칙

이 폴더는 집에서만 쓴다. repo에 깔 규약의 원본을 관리하고, 각 repo로 복사(sync)하고, 이식 가능한지 검사한다. 회사에는 없다.

## 지킬 것
- repo 안의 문서·코드가 이 폴더 경로, Orca, 봇, 슬랙을 가리키면 안 된다 (`portability-check`로 확인).
- 공통 규칙 원본은 `rules/common.md` 하나, 40줄 이내. 프로젝트 전용 규칙은 넣지 않는다 (`docs/PROJECT_RULES_TRANSFER.md`).
- `sync`는 기본 dry-run이다. 적용해도 커밋·push는 하지 않는다. 마커 밖은 건드리지 않는다.
- 실제 사내 자료는 넣지 않는다. 가짜 값만 쓴다. 비밀(토큰·키)을 기록에 쓰지 않는다.
- push·PR·배포·외부 게시는 재윤의 승인이 있어야 한다. 강제 push, `reset --hard`, 광범위 삭제는 금지다.
- 작업 ID 하나당 worktree·브랜치 하나. 승인된 범위만 바꾼다. 기존 파일과 Git 이력을 보존한다.

## 완료 기준
- `py -3 -m pytest -q`(tests/)를 통과한다. 명령·결과·커밋 SHA·미실행을 기록한다.
- 집 운영 흐름(역할·검토)은 `docs/WORKFLOW.md`를 본다.
