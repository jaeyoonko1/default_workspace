"""Actual Edge WebView2 host/bridge smoke on Windows; no real project or CLI calls."""
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import webview
import web_launcher as app

class Fixture(app.Api):
    def _projects(self):
        return [{"name": "Demo", "path": "../Demo"}]
    def project_metadata(self, paths):
        return {"ok": True, "items": {p: {"branch": "main", "state": "clean", "changed": 0} for p in paths}}

errors = []
window = webview.create_window("Workspace GUI smoke", html=app.HTML.read_text(encoding="utf-8"),
                               js_api=Fixture(), width=1320, height=900)
def check():
    try:
        window.events.loaded.wait(20)
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            if window.evaluate_js("document.getElementById('start')?.disabled === false"):
                break
            time.sleep(.2)
        else:
            raise RuntimeError("JavaScript bridge did not become ready")
        assert window.evaluate_js("document.querySelectorAll('.nav').length") == 4
        assert window.evaluate_js("document.getElementById('project').value") == "../Demo"
        window.evaluate_js("document.querySelector('.nav[data-mode=fresh]').click()")
        assert window.evaluate_js("!document.getElementById('nameRow').hidden")
    except Exception as exc:
        errors.append(str(exc))
    finally:
        window.destroy()
webview.start(check, gui="edgechromium", debug=False, http_server=False)
if errors:
    raise RuntimeError("; ".join(errors))
print("Native Edge WebView2 and JS bridge smoke passed")
