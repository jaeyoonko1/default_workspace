# Workspace Launcher

새 UI는 승인된 시안의 구조(밝은 사이드바, 네 개 작업 카드, 파도 그래픽, 정렬된 입력 행, 세그먼트, 정보 영역, 파란 CTA)를 HTML/CSS로 구현한다. 모든 탐색 버튼은 실제 모드에 연결되며 가짜 설정/리뷰 메뉴는 넣지 않는다.

- `ui/launcher.html`: 자체 포함 HTML/CSS/JS, 외부 자산 없음, CSP 적용.
- `scripts/web_launcher.py`: 로컬 pywebview JS API, 기존 launcher.py의 검증/CLI 호출을 재사용. 임의 셸 명령 노출 금지. 실제 실행 전 외부 AI 승인, Legacy 읽기 전용 진단 및 일회성 승인 토큰. 프로젝트 경로는 cwd로 전달.
- `01_시작.bat`: 기본 WebView GUI. `02_install_launcher.bat`: 사용자 승인 후 의존성 설치. `03_legacy_launcher.bat`: 기존 Tkinter 유지.
- 실제 후보 테스트, 리뷰, push/merge는 이전처럼 프로젝트 규칙 및 기존 CLI를 따른다. 자동 에이전트 오케스트레이션 없음.
- CI: Windows 단위 테스트 + 실제 Edge WebView2/JS API smoke; 별도 Chromium 캡처에서 합성 프로젝트로 UI 상태 및 승인/취소 흐름 확인. 캡처는 실제 프런트엔드이며 실제 Windows 네이티브 캡처가 아니다.
- 사내 소스 및 실제 경로는 외부 저장소에 넣지 않는다. 외부 AI는 승인된 환경에서만 사용한다. GUI 패키지 설치와 WebView2 런타임 배포는 조직 정책에 따른다.

## Premium v2
- 단일 사이드바, 브랜드 헤더의 절제된 파도 그래픽, 프로젝트 검색 및 직접 선택, Git 브랜치/변경 수/최근 커밋, 하단 실행 대상 요약과 Ctrl+1~4/Ctrl+Enter. 최근 커밋은 최근 작업 시각으로 추정하지 않는다.
- Git 상태는 별도 읽기 전용 조회로 8개씩, 최대 4개 동시 실행, 타임아웃 적용. UI는 목록을 먼저 표시하며 상태 실패를 '확인 불가'로 구분한다.
- 원래 UI 대비 네 개 중복 카드 및 드롭다운 클릭 제거. 기존 CLI 및 실행 승인 흐름 유지. 실제 대규모 저장소 성능은 미측정.
