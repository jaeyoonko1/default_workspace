"""Small local launcher; no service, new dependency, or automatic network access."""
from __future__ import annotations

import json
import os
from pathlib import Path
import queue
import re
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import datetime
import uuid

import workspace as ws

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "scripts" / "workspace.py"
MODES = {
    "existing": ("기존 프로젝트 열기", "바로 이어서 개발합니다. 원본 파일과 Git을 수정하지 않습니다."),
    "fresh": ("새 프로젝트", "형제 폴더에 독립 Git과 개발 규칙을 생성합니다."),
    "legacy": ("Legacy 복제", "원본을 읽기 전용 진단한 뒤 새 프로젝트에 복제합니다."),
    "isolated": ("격리 작업 / 병렬 개발", "기준 커밋에서 별도 작업 폴더와 브리프를 만듭니다."),
}
AGENTS = ("터미널만", "Claude Code", "Codex")


def normalized(path: Path) -> str:
    return os.path.normcase(str(path.resolve()))


def discover(root: Path, entries: dict) -> list[tuple[str, Path]]:
    """Only registered paths and immediate sibling Git roots; never read project files."""
    result = {}
    for name, entry in entries.items():
        if isinstance(entry, dict) and isinstance(entry.get("path"), str) and entry["path"]:
            p = Path(entry["path"]).expanduser()
            if p.is_dir() and normalized(p) != normalized(root):
                result[normalized(p)] = (name, p.resolve())
    for p in sorted(root.parent.iterdir(), key=lambda x: x.name.casefold()):
        if p.is_dir() and p != root and not p.is_symlink() and (p / ".git").exists():
            result.setdefault(normalized(p), (p.name, p.resolve()))
    return sorted(result.values(), key=lambda x: x[0].casefold())


def project_alias(path: Path, entries: dict) -> tuple[str, bool]:
    for name, item in entries.items():
        if isinstance(item, dict) and item.get("path") and normalized(Path(item["path"])) == normalized(path):
            return name, True
    name = re.sub(r"[^A-Za-z0-9_-]", "-", path.name).strip("-_")[:40]
    if not name or not name[0].isalnum():
        name = "Project"
    if len(name) < 2:
        name += "-project"
    candidate = name
    i = 2
    while candidate in entries:
        candidate = f"{name}-{i}"
        i += 1
    return candidate, False


def cli_args(*args: str) -> list[str]:
    return [sys.executable, str(CLI), *args]


def run_cli(*args: str) -> str:
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    p = subprocess.run(cli_args(*args), cwd=ROOT, env=env, capture_output=True,
                       encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    out = (p.stdout + "\n" + p.stderr).strip()
    if p.returncode:
        raise RuntimeError(out or f"CLI 종료 코드: {p.returncode}")
    return out


def git_root(path: Path) -> None:
    if not path.is_dir() or normalized(path) == normalized(ROOT):
        raise ValueError("공장 외부의 프로젝트 폴더를 선택하세요.")
    top = ws.git("rev-parse", "--show-toplevel", repo=path).stdout.strip()
    if normalized(Path(top)) != normalized(path):
        raise ValueError("Git 저장소의 최상위 폴더를 선택하세요.")


def new_id() -> str:
    return "T-" + datetime.now().strftime("%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:4]


def direct_prompt(task: str, legacy: bool = False) -> str:
    intro = ("먼저 docs/LEGACY_INVESTIGATION.md가 있으면 따라 기존 동작을 조사해. "
             if legacy else "")
    return (intro + "이 프로젝트의 AGENTS.md와 CLAUDE.md 중 해당 규칙, docs/CURRENT.md가 "
            "있다면 관련 부분만 읽고 git status를 확인해. 기존 변경을 보존하고 "
            "아래 요청을 최소 범위로 구현·검증해. 위험한 변경은 승인받고 "
            "테스트 결과와 미실행을 기록해. 승인 없이 push/merge 하지 마.\n\n"
            + (task.strip() or "현재 상태를 요약하고 다음 작업을 나와 정하자."))


def populate_brief(path: Path, task: str) -> None:
    text = path.read_text(encoding="utf-8")
    marker = "[이번 변경이 필요한 현업 문제를 작성]"
    if marker not in text:
        raise RuntimeError("새 브리프의 예상 양식이 아닙니다. 파일을 직접 확인하세요.")
    text = text.replace(marker, task.strip(), 1)
    text = text.replace("[완료 후 사용자가 할 수 있어야 하는 일]",
                        "요청의 구체적인 결과 및 수용 기준을 구현 전 확정한다.", 1)
    path.write_text(text, encoding="utf-8")


def terminal_command(agent: str, windows: bool | None = None) -> list[str]:
    """No task text or project path enters a shell command. Only chosen installed CLI."""
    windows = os.name == "nt" if windows is None else windows
    if agent not in AGENTS:
        raise ValueError("지원하지 않는 에이전트입니다.")
    if windows:
        cmd = [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/k"]
        if agent == AGENTS[0]:
            return cmd
        exe = shutil.which("claude" if agent == AGENTS[1] else "codex")
        if not exe:
            raise ValueError(f"{agent} CLI가 PATH에 없습니다. 터미널만 선택하거나 설치를 확인하세요.")
        # cmd CALL reparses strings: reject shell expansion/metacharacters even inside quotes.
        if any(c in exe for c in '%!&|<>^"\r\n'):
            raise ValueError("CLI 설치 경로에 셸 특수문자가 있습니다. 터미널에서 직접 실행하세요.")
        return cmd + [f'call "{exe}"']
    if agent != AGENTS[0]:
        exe = shutil.which("claude" if agent == AGENTS[1] else "codex")
        if not exe:
            raise ValueError(f"{agent} CLI가 PATH에 없습니다.")
        args = [exe]
    else:
        args = [os.environ.get("SHELL", "/bin/sh")]
    for terminal in ("x-terminal-emulator", "xterm"):
        binary = shutil.which(terminal)
        if binary:
            return [binary, "-e", *args]
    raise ValueError("지원되는 터미널을 찾을 수 없습니다. 작업 폴더에서 직접 실행하세요.")


class Launcher:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("Workspace Launcher")
        root.geometry("1160x800")
        root.minsize(1000, 740)
        root.configure(bg="#F6F7F9")
        self.mode = tk.StringVar(value="existing")
        self.choice = tk.StringVar()
        self.name = tk.StringVar()
        self.source = tk.StringVar()
        self.agent = tk.StringVar(value=AGENTS[0])
        self.owner = tk.StringVar(value="claude")
        self.ux = tk.BooleanVar()
        self.test = tk.StringVar()
        self.status = tk.StringVar(value="프로젝트를 선택하면 시작할 수 있습니다.")
        self.items = {}
        self.events = queue.Queue()
        self.busy = False
        self.last_path = None
        self.last_prompt = ""
        self.style()
        self.build()
        self.refresh()
        self.set_mode("existing")
        root.after(80, self.poll)

    def style(self):
        """Light native-inspired palette; nine-slice rounded buttons, no UI dependency."""
        import tkinter.font as tkfont

        families = set(tkfont.families(self.root))
        preferred = ("Malgun Gothic", "Segoe UI") if os.name == "nt" else (
            "Noto Sans CJK KR", "Noto Sans", "DejaVu Sans")
        self.font = next((name for name in preferred if name in families), "TkDefaultFont")
        self.bg = "#F6F7F9"
        self.sidebar = "#EEF0F4"
        self.ink = "#1D2430"
        self.muted = "#697484"
        self.blue = "#1768E5"
        self.root.configure(bg=self.bg)
        s = ttk.Style(self.root)
        s.theme_use("clam")
        s.configure(".", background=self.bg, foreground=self.ink, font=(self.font, 10))
        s.configure("TFrame", background=self.bg)
        s.configure("Side.TFrame", background=self.sidebar)
        s.configure("Panel.TFrame", background="#FFFFFF")
        s.configure("TLabel", background=self.bg, foreground=self.ink)
        s.configure("Muted.TLabel", foreground=self.muted)
        s.configure("Title.TLabel", font=(self.font, 26, "bold"), foreground=self.ink)
        s.configure("SideTitle.TLabel", background=self.sidebar, foreground=self.ink,
                    font=(self.font, 13, "bold"))
        s.configure("SideMuted.TLabel", background=self.sidebar, foreground=self.muted,
                    font=(self.font, 9))
        s.configure("Panel.TLabel", background="#FFFFFF", foreground=self.ink)
        s.configure("PanelMuted.TLabel", background="#FFFFFF", foreground=self.muted, font=(self.font, 10))
        s.configure("Section.TLabel", background="#FFFFFF", font=(self.font, 18, "bold"),
                    foreground=self.ink)
        s.configure("Field.TLabel", background="#FFFFFF", foreground=self.ink,
                    font=(self.font, 10, "bold"))
        s.configure("Info.TFrame", background="#EFF5FE")
        s.configure("Info.TLabel", background="#EFF5FE", foreground="#345278", font=(self.font, 9))
        s.configure("TEntry", fieldbackground="#FFFFFF", foreground=self.ink,
                    bordercolor="#D6DCE5", lightcolor="#FFFFFF", darkcolor="#FFFFFF",
                    padding=(9, 7), insertcolor=self.ink)
        s.configure("TCombobox", fieldbackground="#FFFFFF", foreground=self.ink,
                    background="#F4F6F9", arrowcolor="#687384", bordercolor="#D6DCE5",
                    lightcolor="#FFFFFF", darkcolor="#FFFFFF", padding=(9, 7))
        s.map("TCombobox", fieldbackground=[("readonly", "#FFFFFF")],
              foreground=[("readonly", self.ink)], selectbackground=[("readonly", "#FFFFFF")],
              selectforeground=[("readonly", self.ink)])
        s.configure("TCheckbutton", background="#FFFFFF", foreground=self.ink)
        s.map("TCheckbutton", background=[("active", "#FFFFFF")])
        self.root.option_add("*TCombobox*Listbox.background", "#FFFFFF")
        self.root.option_add("*TCombobox*Listbox.foreground", self.ink)
        self.root.option_add("*TCombobox*Listbox.selectBackground", "#E2ECFF")
        self.root.option_add("*TCombobox*Listbox.selectForeground", "#155FCB")

        # Keep PhotoImage objects alive for the lifetime of the style.
        self._button_images = []
        def rounded(fill, stroke=None):
            size, radius = 24, 8
            img = tk.PhotoImage(master=self.root, width=size, height=size)
            # Transparent pixels outside a rounded rectangle; the image is
            # stretched by ttk with fixed-size corners.
            def inside(x, y, inset):
                r = radius - inset
                if not (inset <= x < size-inset and inset <= y < size-inset):
                    return False
                cx = min(max(x, radius), size-radius-1)
                cy = min(max(y, radius), size-radius-1)
                return (x-cx)**2 + (y-cy)**2 <= r*r
            for y in range(size):
                for x in range(size):
                    if inside(x, y, 0):
                        img.put(fill if not stroke or inside(x, y, 1) else stroke, (x, y))
            self._button_images.append(img)
            return img

        def button(name, fill, hover, pressed, disabled, fg, border=None, padding=(12, 8),
                   anchor="center", bold=False):
            normal = rounded(fill, border)
            hot = rounded(hover, border)
            down = rounded(pressed, border)
            off = rounded(disabled, border)
            focused = rounded(fill, "#1768E5")
            element = "DW." + name.replace(".", "_") + ".border"
            s.element_create(element, "image", normal,
                             ("disabled", off), ("pressed", down), ("active", hot),
                             ("focus", focused), border=9, sticky="nsew")
            s.layout(name, [(element, {"sticky": "nsew", "children": [
                ("Button.padding", {"sticky": "nsew", "children": [
                    ("Button.label", {"sticky": "nsew"})]})]})])
            s.configure(name, background=fill, foreground=fg, padding=padding, anchor=anchor,
                        font=(self.font, 10, "bold" if bold else "normal"))
            s.map(name, foreground=[("disabled", "#A0A8B4"), ("!disabled", fg)])
        button("TButton", "#FFFFFF", "#F4F6FA", "#E8EDF5", "#F6F7F9", self.ink,
               "#D9DEE7")
        button("Primary.TButton", "#1768E5", "#125BD0", "#104BAE", "#E0E7F1",
               "#FFFFFF", padding=(21, 11), bold=True)
        button("Nav.TButton", self.sidebar, "#E3E7ED", "#DCE2EA", self.sidebar,
               "#3D4858", padding=(13, 12), anchor="w")
        button("Selected.Nav.TButton", "#DCE9FF", "#D1E2FF", "#C5DAFF", "#E3E8F0",
               "#165DC3", padding=(13, 12), anchor="w", bold=True)
        button("Segment.TButton", "#FFFFFF", "#F4F6FA", "#E8EDF5", "#F6F7F9",
               "#495568", "#D8DEE7", padding=(13, 8))
        button("Selected.Segment.TButton", "#EAF2FF", "#DDEBFF", "#D2E3FF", "#F0F3F8",
               "#155EC8", "#8CB5F8", padding=(13, 8), bold=True)
        button("Quiet.TButton", self.bg, "#E9EDF3", "#DFE5EE", self.bg, "#596779",
               padding=(9, 6))

    def build(self):
        # Sidebar is navigation, not decoration: every item selects a real workflow.
        shell = ttk.Frame(self.root)
        shell.pack(fill="both", expand=True)
        sidebar = ttk.Frame(shell, style="Side.TFrame", padding=(18, 23))
        sidebar.pack(side="left", fill="y")
        sidebar.configure(width=236)
        sidebar.pack_propagate(False)
        brand = ttk.Frame(sidebar, style="Side.TFrame")
        brand.pack(fill="x", pady=(0, 32))
        logo = tk.Canvas(brand, width=38, height=38, bg=self.sidebar, highlightthickness=0)
        logo.pack(side="left", padx=(0, 10))
        logo.create_rectangle(3, 3, 35, 35, fill="#1768E5", outline="", width=0)
        for dy in (0, 5, 10):
            logo.create_line(10, 12+dy, 19, 17+dy, 28, 12+dy, fill="white", width=2,
                             capstyle="round", joinstyle="round")
        brand_text = ttk.Frame(brand, style="Side.TFrame")
        brand_text.pack(side="left", fill="x")
        ttk.Label(brand_text, text="Workspace", style="SideTitle.TLabel").pack(anchor="w")
        ttk.Label(brand_text, text="개발 런처", style="SideMuted.TLabel").pack(anchor="w")
        ttk.Label(sidebar, text="작업 유형", style="SideMuted.TLabel").pack(anchor="w", padx=10, pady=(0, 8))
        labels = {"existing": "기존 프로젝트", "fresh": "새 프로젝트",
                  "legacy": "Legacy 복제", "isolated": "격리 작업"}
        symbols = {"existing": "▱", "fresh": "+", "legacy": "▣", "isolated": "◇"}
        self.mode_buttons = {}
        for key in MODES:
            btn = ttk.Button(sidebar, text=f"{symbols[key]}    {labels[key]}", style="Nav.TButton",
                             command=lambda k=key: self.set_mode(k))
            btn.pack(fill="x", pady=3)
            self.mode_buttons[key] = btn
        footer = ttk.Frame(sidebar, style="Side.TFrame")
        footer.pack(side="bottom", fill="x")
        ttk.Separator(footer).pack(fill="x", pady=(0, 14))
        ttk.Label(footer, text="●  로컬 작업 환경", style="SideTitle.TLabel").pack(anchor="w", padx=5)
        ttk.Label(footer, text="자동 Push / Merge 없음", style="SideMuted.TLabel").pack(anchor="w", padx=5, pady=5)
        # One quiet utility, not a fake Settings/Review screen.
        ttk.Button(footer, text="목록 새로고침", style="Nav.TButton",
                   command=self.refresh).pack(fill="x", pady=(9, 0))
        tk.Frame(shell, bg="#DDE1E8", width=1).pack(side="left", fill="y")

        main = ttk.Frame(shell, padding=(28, 24, 28, 18))
        main.pack(side="left", fill="both", expand=True)
        header = ttk.Frame(main)
        header.pack(fill="x", pady=(0, 22))
        ttk.Label(header, text="Workspace Launcher", style="Title.TLabel").pack(anchor="w")
        ttk.Label(header, text="프로젝트를 고르고, 필요한 작업만 준비하세요.", style="Muted.TLabel").pack(anchor="w", pady=(5, 0))

        # Bottom bar stays visible when the optional activity panel expands.
        footerbar = ttk.Frame(main)
        footerbar.pack(side="bottom", fill="x", pady=(12, 0))
        ttk.Label(footerbar, textvariable=self.status, wraplength=720,
                  style="Muted.TLabel").pack(side="left", fill="x", expand=True)
        self.log_toggle = ttk.Button(footerbar, text="작업 로그 ▾", style="Quiet.TButton",
                                     command=self.toggle_log)
        self.log_toggle.pack(side="right")
        self.log_panel = ttk.Frame(main)
        self.log = tk.Text(self.log_panel, height=5, wrap="word", bg="#F2F4F8", fg="#485466",
                           relief="flat", padx=10, pady=8, font=(self.font, 9), state="disabled")
        scroll = ttk.Scrollbar(self.log_panel, command=self.log.yview)
        self.log.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.log.pack(side="left", fill="both", expand=True)
        self.log_visible = False

        # Fine border, white form, no dashboard clutter.
        card_border = tk.Frame(main, background="#DDE2EA", padx=1, pady=1)
        card_border.pack(fill="both", expand=True)
        card = ttk.Frame(card_border, style="Panel.TFrame", padding=(25, 21))
        card.pack(fill="both", expand=True)
        self.mode_title = ttk.Label(card, style="Section.TLabel")
        self.mode_title.pack(anchor="w")
        self.description = ttk.Label(card, wraplength=690, style="PanelMuted.TLabel")
        self.description.pack(anchor="w", pady=(6, 19))
        ttk.Separator(card).pack(fill="x", pady=(0, 13))
        self.form = ttk.Frame(card, style="Panel.TFrame")
        self.form.pack(fill="x")
        self.form.columnconfigure(1, weight=1)
        self.rows = {}
        self.row("project", "프로젝트", ttk.Combobox(self.form, textvariable=self.choice, state="readonly"),
                 ttk.Button(self.form, text="폴더 선택", command=self.browse_project))
        self.combo = self.rows["project"][1]
        self.row("name", "프로젝트 이름", ttk.Entry(self.form, textvariable=self.name))
        self.row("source", "Legacy 원본", ttk.Entry(self.form, textvariable=self.source),
                 ttk.Button(self.form, text="찾기", command=lambda: self.browse(self.source)))
        self.row("owner", "작업 담당", ttk.Combobox(self.form, textvariable=self.owner,
                 values=("claude", "codex"), state="readonly"),
                 ttk.Checkbutton(self.form, text="UX 실험", variable=self.ux))
        self.row("test", "테스트 명령", ttk.Entry(self.form, textvariable=self.test))
        segment = ttk.Frame(self.form, style="Panel.TFrame")
        self.agent_buttons = {}
        for i, agent in enumerate(AGENTS):
            segment.columnconfigure(i, weight=1, uniform="agent")
            btn = ttk.Button(segment, text=agent, style="Segment.TButton",
                             command=lambda a=agent: self.agent.set(a))
            btn.grid(row=0, column=i, sticky="ew", padx=(0, 6 if i < 2 else 0))
            self.agent_buttons[agent] = btn
        self.row("agent", "실행 도구", segment)
        self.agent.trace_add("write", self.agent_changed)
        self.agent_changed()

        ttk.Label(card, text="작업 요청", style="Field.TLabel").pack(anchor="w", pady=(20, 7))
        input_border = tk.Frame(card, background="#D6DCE5", padx=1, pady=1)
        input_border.pack(fill="both", expand=True)
        self.task = tk.Text(input_border, height=4, wrap="word", bg="#FFFFFF", fg=self.ink,
                            insertbackground=self.ink, relief="flat", padx=12, pady=11,
                            font=(self.font, 11), highlightthickness=0, undo=True)
        self.task.pack(fill="both", expand=True)
        self.task.bind("<FocusIn>", lambda _: input_border.configure(background=self.blue))
        self.task.bind("<FocusOut>", lambda _: input_border.configure(background="#D6DCE5"))
        ttk.Label(card, text="요청을 입력하면 실행 시 프롬프트가 자동 복사됩니다.",
                  style="PanelMuted.TLabel").pack(anchor="w", pady=(6, 12))
        info = ttk.Frame(card, style="Info.TFrame", padding=(12, 9))
        info.pack(fill="x")
        ttk.Label(info, text="보안  ·  외부 AI는 승인된 환경에서만 사용하세요.",
                  style="Info.TLabel", wraplength=690).pack(anchor="w")
        actions = ttk.Frame(card, style="Panel.TFrame")
        actions.pack(fill="x", pady=(15, 0))
        self.open_btn = ttk.Button(actions, text="작업 폴더", command=self.open_folder, state="disabled")
        self.open_btn.pack(side="left")
        self.copy_btn = ttk.Button(actions, text="프롬프트 복사", command=self.copy_prompt, state="disabled")
        self.copy_btn.pack(side="left", padx=7)
        self.go = ttk.Button(actions, text="프로젝트 열기", style="Primary.TButton", command=self.start)
        self.go.pack(side="right")
        self.root.bind("<Control-Return>", lambda _: self.start())

    def toggle_log(self):
        if self.log_visible:
            self.log_panel.pack_forget()
            self.log_visible = False
            self.log_toggle.configure(text="작업 로그 ▾")
        else:
            self.log_panel.pack(side="bottom", fill="x", pady=(8, 0))
            self.log_visible = True
            self.log_toggle.configure(text="작업 로그 ▴")

    def confirm_legacy(self, output):
        """Show the entire inspection report before an explicit copy approval."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Legacy 복제 전 확인")
        dialog.geometry("760x500")
        dialog.minsize(540, 360)
        dialog.transient(self.root)
        result = [False]
        outer = ttk.Frame(dialog, padding=18)
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="복제 대상 및 제외 파일 확인", style="Title.TLabel").pack(anchor="w")
        ttk.Label(outer, text="복제 필터는 비밀 탐지기가 아닙니다. 원본은 변경하지 않습니다.",
                  style="Muted.TLabel", wraplength=650).pack(anchor="w", pady=(6, 12))
        box = ttk.Frame(outer)
        box.pack(fill="both", expand=True)
        log = tk.Text(box, wrap="word", bg="white", fg=self.ink, padx=10, pady=8, relief="flat")
        bar = ttk.Scrollbar(box, command=log.yview)
        log.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        log.pack(side="left", fill="both", expand=True)
        log.insert("1.0", output)
        log.configure(state="disabled")
        buttons = ttk.Frame(outer)
        buttons.pack(fill="x", pady=(12, 0))
        def approve():
            result[0] = True
            dialog.destroy()
        ttk.Button(buttons, text="취소", command=dialog.destroy).pack(side="right")
        ttk.Button(buttons, text="복제 승인", style="Primary.TButton",
                   command=approve).pack(side="right", padx=8)
        dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
        dialog.grab_set()
        self.root.wait_window(dialog)
        return result[0]

    def row(self, key, label, control, button=None):
        i = len(self.rows)
        l = ttk.Label(self.form, text=label, width=13, style="Field.TLabel")
        l.grid(row=i, column=0, sticky="w", pady=6)
        control.grid(row=i, column=1, sticky="ew", pady=6)
        widgets = [l, control]
        if button:
            button.grid(row=i, column=2, sticky="w", padx=8)
            widgets.append(button)
        self.rows[key] = widgets

    def agent_changed(self, *_):
        for agent, button in self.agent_buttons.items():
            button.configure(style="Selected.Segment.TButton" if agent == self.agent.get() else "Segment.TButton")
        if self.agent.get() != AGENTS[0]:
            self.owner.set("claude" if self.agent.get() == AGENTS[1] else "codex")

    def set_mode(self, mode):
        if self.busy:
            return
        self.mode.set(mode)
        self.mode_title.configure(text=MODES[mode][0])
        self.description.configure(text=MODES[mode][1])
        visible = {"existing": {"project", "agent"}, "fresh": {"name", "test", "agent"},
                   "legacy": {"name", "source", "test", "agent"},
                   "isolated": {"project", "owner", "test", "agent"}}[mode]
        for key, widgets in self.rows.items():
            for widget in widgets:
                widget.grid() if key in visible else widget.grid_remove()
        for key, btn in self.mode_buttons.items():
            btn.configure(style="Selected.Nav.TButton" if key == mode else "Nav.TButton")
        self.go.configure(text={"existing": "프로젝트 열기", "fresh": "생성하고 시작",
                                "legacy": "진단하고 복제", "isolated": "격리 작업 시작"}[mode])

    def refresh(self):
        if self.busy:
            return
        old = self.items.get(self.choice.get())
        try:
            found = discover(ROOT, ws.projects())
        except (OSError, ws.WorkspaceError) as exc:
            self.status.set(str(exc))
            return
        self.items = {f"{n}  |  {p}": p for n, p in found}
        self.combo.configure(values=list(self.items))
        match = next((k for k,p in self.items.items() if p == old), None)
        self.choice.set(match or next(iter(self.items), ""))

    def browse(self, var):
        path = filedialog.askdirectory(parent=self.root)
        if path:
            var.set(path)

    def browse_project(self):
        path = filedialog.askdirectory(parent=self.root, initialdir=ROOT.parent)
        if path:
            p = Path(path).resolve()
            key = f"{p.name}  |  {p}"
            self.items[key] = p
            self.combo.configure(values=list(self.items))
            self.choice.set(key)

    def append(self, s):
        self.log.configure(state="normal")
        self.log.insert("end", s + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def set_busy(self, busy):
        self.busy = busy
        self.go.configure(state="disabled" if busy else "normal")
        for btn in (*self.mode_buttons.values(), *self.agent_buttons.values()):
            btn.configure(state="disabled" if busy else "normal")

    def worker(self, job):
        def work():
            try:
                self.events.put(("done", job()))
            except Exception as exc:
                self.events.put(("error", str(exc)))
        self.set_busy(True)
        threading.Thread(target=work, daemon=True).start()

    def start(self):
        if self.busy:
            return
        mode, agent = self.mode.get(), self.agent.get()
        task = self.task.get("1.0", "end").strip()
        path = self.items.get(self.choice.get())
        name, source, test = self.name.get().strip(), self.source.get().strip(), self.test.get().strip()
        owner, ux = self.owner.get(), self.ux.get()
        try:
            # Validate executable before any new files are created.
            terminal_command(agent)
            if mode in ("existing", "isolated"):
                if path is None:
                    raise ValueError("프로젝트를 선택하거나 폴더 선택을 눌러 주세요.")
                git_root(path)
            if mode in ("fresh", "legacy"):
                if not ws.PROJECT_NAME_RE.fullmatch(name):
                    raise ValueError("새 이름은 영숫자로 시작하는 2~50자 (영숫자, -, _)입니다.")
                if name in ws.projects() or (ROOT.parent / name).exists():
                    raise ValueError("같은 이름의 프로젝트가 이미 있습니다.")
            if mode == "legacy" and (not source or not Path(source).is_dir()):
                raise ValueError("Legacy 원본 폴더를 선택하세요.")
            if mode == "isolated" and not task:
                raise ValueError("격리 작업에 전달할 요청을 적어 주세요.")
            if agent != AGENTS[0] and not messagebox.askyesno(
                "외부 AI 실행 확인", "선택한 AI는 프로젝트 내용을 외부 서비스에 보낼 수 있습니다.\n"
                "개인 프로젝트 또는 조직이 명시적으로 승인한 환경에서만 실행하세요.\n계속할까요?",
                parent=self.root):
                return
        except (ValueError, OSError, ws.WorkspaceError) as exc:
            self.status.set(str(exc))
            return
        if mode == "legacy":
            self.status.set("원본 읽기 전용 진단 중…")
            self.worker(lambda: ("inspect", run_cli("inspect-legacy", "--source", source),
                                 (name, source, test, agent, task)))
            return
        self.status.set("작업 환경 준비 중…")
        def job():
            if mode == "existing":
                return ("launch", path, direct_prompt(task), agent, "기존 Git 변경 없음.")
            if mode == "fresh":
                out = run_cli("new-project", name, "--mode", "fresh", "--test-command", test)
                return ("launch", ROOT.parent / name, direct_prompt(task), agent, out)
            alias, registered = project_alias(path, ws.projects())
            logs = []
            if not registered:
                logs.append(run_cli("register-project", alias, "--path", str(path), "--test-command", test))
            elif test:
                logs.append("등록된 테스트 명령을 유지했습니다. 새 입력은 미등록 프로젝트에만 적용됩니다.")
            tid = new_id()
            args = ["start", alias, tid, owner]
            if ux:
                args.append("--ux")
            logs.append(run_cli(*args))
            prefix = ROOT / "runs" / alias / f"{tid}-{owner}"
            populate_brief(prefix.with_suffix(".md"), task)
            prompt_file = prefix.with_name(prefix.name + "-PROMPT.md")
            prompt = prompt_file.read_text(encoding="utf-8")
            return ("launch", ws.worktree_path(alias, tid, owner), prompt, agent, "\n".join(logs))
        self.worker(job)

    def poll(self):
        try:
            while True:
                kind, payload = self.events.get_nowait()
                self.set_busy(False)
                if kind == "error":
                    self.status.set("실패 · 작업 로그를 확인하세요.")
                    self.append(payload)
                    if not self.log_visible:
                        self.toggle_log()
                    continue
                if payload[0] == "inspect":
                    _, out, args = payload
                    self.append(out)
                    if self.confirm_legacy(out):
                        n, src, test, agent, task = args
                        self.status.set("원본을 변경하지 않고 복제 중…")
                        self.worker(lambda: ("launch", ROOT.parent / n, direct_prompt(task, True), agent,
                            run_cli("new-project", n, "--mode", "copy", "--source", src, "--test-command", test)))
                    else:
                        self.status.set("복제를 취소했습니다. 원본 변경 없음.")
                    continue
                _, path, prompt, agent, out = payload
                self.append(out)
                self.last_path, self.last_prompt = Path(path), prompt
                self.open_btn.configure(state="normal")
                self.copy_btn.configure(state="normal")
                self.copy_prompt()
                try:
                    subprocess.Popen(terminal_command(agent), cwd=path,
                                     creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
                    self.status.set("터미널 실행 · 프롬프트가 복사되었습니다. 에이전트에 붙여넣으세요.")
                except (OSError, ValueError) as exc:
                    self.status.set("환경 준비 완료 · 실행 실패. 작업 폴더에서 직접 실행하세요.")
                    self.append(str(exc))
                    if not self.log_visible:
                        self.toggle_log()
                self.refresh()
        except queue.Empty:
            pass
        self.root.after(80, self.poll)

    def copy_prompt(self):
        if self.last_prompt:
            self.root.clipboard_clear()
            self.root.clipboard_append(self.last_prompt)
            self.root.update_idletasks()
            self.status.set("프롬프트 복사됨")

    def open_folder(self):
        if not self.last_path:
            return
        try:
            if os.name == "nt":
                os.startfile(str(self.last_path))
            else:
                subprocess.Popen(["xdg-open", str(self.last_path)])
        except OSError as exc:
            self.status.set(str(exc))


def main():
    root = tk.Tk()
    Launcher(root)
    root.mainloop()


if __name__ == "__main__":
    main()
