"""Insert relative screenshot links only after all actual captures exist."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
images = ("existing", "new", "legacy", "isolated")
for name in images:
    assert (root / "docs" / "assets" / f"launcher-{name}.png").is_file()
p = root / "README.md"
s = p.read_text(encoding="utf-8")
begin, end = "<!-- LAUNCHER_SCREENSHOTS_BEGIN -->", "<!-- LAUNCHER_SCREENSHOTS_END -->"
assert s.count(begin) == s.count(end) == 1
block = """
### Workspace Launcher — 실제 실행 화면

![기존 프로젝트 열기: 1 메뉴, 2 프로젝트, 3 실행 도구, 4 요청, 5 시작](docs/assets/launcher-existing.png)

① 왼쪽 **기존 프로젝트** → ② 프로젝트 선택 → ③ 실행 도구 선택 → ④ 요청 입력 → ⑤ **프로젝트 열기**. 열린 터미널에서 복사된 프롬프트를 붙여넣는다.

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

*실제 Tkinter GUI를 Linux 가상 화면에서 합성 프로젝트로 캡처한 이미지. Windows에서는 글꼴·창 장식이 다를 수 있다. 번호는 캡처 후 추가했다. 승인된 디자인 시안에서 실제 제공 기능에 맞춰 메뉴를 구성했으며, macOS 자체 앱은 아니다.*
"""
left, rest = s.split(begin, 1)
_, right = rest.split(end, 1)
p.write_text(left + begin + "\n" + block + end + right, encoding="utf-8")
