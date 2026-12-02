"""Capture the actual launcher on a local synthetic fixture under Xvfb.

No project sources, credentials, real paths or network calls are used by this script.
"""
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import tkinter as tk
from unittest.mock import patch

from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
import launcher


def capture(root, app, path, markers):
    root.update_idletasks()
    root.update()
    time.sleep(0.2)
    x, y = root.winfo_rootx(), root.winfo_rooty()
    w, h = root.winfo_width(), root.winfo_height()
    subprocess.run(["import", "-window", "root", "-crop",
                    f"{w}x{h}+{x}+{y}", "+repage", str(path)], check=True)
    img = Image.open(path).convert("RGB")
    assert img.size == (w, h), img.size
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16)
    for number, widget in markers:
        cx = widget.winfo_rootx() - x + widget.winfo_width() - 15
        cy = widget.winfo_rooty() - y + 8
        cx, cy = max(15, min(w-15, cx)), max(15, min(h-15, cy))
        draw.ellipse((cx-12, cy-12, cx+12, cy+12), fill="#1768E5", outline="#FFFFFF", width=2)
        draw.text((cx, cy), str(number), fill="#FFFFFF", anchor="mm", font=font)
    img.save(path, optimize=True)


def main():
    out = REPO / "docs" / "assets"
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        factory = Path(tmp) / "factory"
        factory.mkdir()
        demo = factory.parent / "Demo"
        demo.mkdir()
        (demo / ".git").mkdir()
        with patch.object(launcher, "ROOT", factory), patch.object(launcher.ws, "ROOT", factory):
            root = tk.Tk()
            try:
                app = launcher.Launcher(root)
                root.geometry("1160x800+20+20")
                label = "Demo  |  ../Demo"
                app.items = {label: demo}
                app.combo.configure(values=[label])
                app.choice.set(label)
                app.agent.set("Claude Code")
                app.task.insert("1.0", "샘플 프로그램의 검색 속도를 개선하고 회귀 테스트를 실행해 줘.")
                root.update()
                capture(root, app, out / "launcher-existing.png",
                        [(1, app.mode_buttons["existing"]), (2, app.combo),
                         (3, app.rows["agent"][1]), (4, app.task), (5, app.go)])
                app.set_mode("fresh")
                app.name.set("NewApp")
                app.test.set("python -m unittest discover -s tests")
                capture(root, app, out / "launcher-new.png",
                        [(1, app.mode_buttons["fresh"]), (2, app.rows["name"][1]),
                         (3, app.rows["test"][1]), (4, app.go)])
                app.set_mode("legacy")
                app.name.set("Modernized")
                app.source.set("../OldCode")
                capture(root, app, out / "launcher-legacy.png",
                        [(1, app.mode_buttons["legacy"]), (2, app.rows["name"][1]),
                         (3, app.rows["source"][1]), (4, app.go)])
                app.set_mode("isolated")
                app.ux.set(True)
                capture(root, app, out / "launcher-isolated.png",
                        [(1, app.mode_buttons["isolated"]), (2, app.combo),
                         (3, app.rows["owner"][1]), (4, app.rows["owner"][2]),
                         (5, app.task), (6, app.go)])
            finally:
                root.destroy()


if __name__ == "__main__":
    main()
