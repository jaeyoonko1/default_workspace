"""Render the shipped HTML, with an inert synthetic bridge, using Chromium."""
from pathlib import Path
import shutil
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "ui/launcher.html").read_text(encoding="utf-8")
OUT = ROOT / "docs/assets"
OUT.mkdir(parents=True, exist_ok=True)
MOCK = """window.pywebview={api:{
 projects:async()=>({ok:true,items:[{name:'Demo',path:'../Demo'},{name:'Sample_UI',path:'../Sample_UI'},{name:'Legacy_Demo',path:'../Legacy_Demo'},{name:'Tools',path:'../Tools'}]}),
 project_metadata:async(paths)=>({ok:true,items:Object.fromEntries(paths.map((x,i)=>[x,{branch:i===2?'dev':'main',state:i===0?'dirty':'clean',changed:i===0?3:0,commit:1796083200-i*86400}]))}),
 choose_folder:async(kind)=>({ok:true,path:kind==='source'?'../OldCode':'../Demo',items:[{name:'Demo',path:'../Demo'}]}),
 start:async(req)=>({ok:true,pending:true,report:'Synthetic inspection report',token:'sample'}),
 cancel_legacy:async()=>({ok:true}),
 confirm_legacy:async()=>({ok:true,path:'../NewApp',message:'Synthetic success',log:'No command executed'})
}}"""
cases = [
    ("existing", "existing", [".nav.active", "#projectList", ".segments", "#task", "#start"]),
    ("new", "fresh", [".nav.active", "#name", "#test", "#start"]),
    ("legacy", "legacy", [".nav.active", "#name", "#source", "#start"]),
    ("isolated", "isolated", [".nav.active", "#projectList", "#owner", "#ux", "#task", "#start"]),
]
with sync_playwright() as p:
    exe = shutil.which("google-chrome") or shutil.which("chromium")
    browser = p.chromium.launch(executable_path=exe, args=["--no-sandbox"])
    page = browser.new_page(viewport={"width":1320,"height":900}, device_scale_factor=1)
    errors = []
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.evaluate(MOCK)
    page.set_content(HTML)
    page.wait_for_function("!document.getElementById('start').disabled")
    page.wait_for_function("document.querySelectorAll('.projectitem').length === 4 && document.querySelector('.gitstate.dirty') !== null")
    page.locator("#projectSearch").fill("Sample_UI")
    assert page.locator(".projectitem").count() == 1
    page.locator(".projectitem").click()
    assert page.locator("#project").input_value() == "../Sample_UI"
    page.locator("#projectSearch").fill("")
    page.locator(".projectitem").first.click()
    page.locator('[data-agent="Claude Code"]').click()
    page.locator("#task").fill("샘플 프로그램의 검색 속도를 개선하고 회귀 테스트를 실행해 줘.")
    for name, mode, markers in cases:
        page.locator(f'.nav[data-mode="{mode}"]').click()
        if mode in ("fresh", "legacy"):
            page.locator("#name").fill("NewApp" if mode == "fresh" else "Modernized")
        if mode == "legacy":
            page.locator("#sourceBrowse").click()
            page.wait_for_function("document.getElementById('source').value === '../OldCode'")
        if mode != "existing":
            page.locator("#test").fill("python -m unittest discover -s tests")
        if mode == "isolated":
            page.locator("#ux").check()
        page.evaluate("document.activeElement.blur()")
        assert page.locator("#start").is_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.evaluate("Array.from(document.querySelectorAll('.nav')).every(x=>x.getBoundingClientRect().height<=48)")
        page.evaluate("""selectors=>{document.querySelectorAll('.shot-marker').forEach(x=>x.remove());
          selectors.forEach((s,i)=>{const r=document.querySelector(s).getBoundingClientRect();
          const el=document.createElement('span');el.className='shot-marker';el.textContent=i+1;
          Object.assign(el.style,{position:'absolute',left:(r.right+scrollX-12)+'px',
          top:(r.top+scrollY-8)+'px',width:'24px',height:'24px',borderRadius:'50%',
          display:'grid',placeItems:'center',background:'#1768e5',color:'white',
          font:'bold 14px sans-serif',border:'2px solid white',zIndex:99,pointerEvents:'none'});
          document.body.append(el)})}""", markers)
        page.screenshot(path=str(OUT / f"launcher-{name}.png"), full_page=True)
        page.evaluate("document.querySelectorAll('.shot-marker').forEach(x=>x.remove())")
    # Verify actual UI consent flow without executing any commands.
    page.locator('.nav[data-mode="legacy"]').click()
    page.locator("#start").click()
    page.locator("#cancel").click()
    page.wait_for_function("!document.getElementById('start').disabled")
    assert "취소" in page.locator("#status").inner_text()
    page.locator("#start").click()
    page.locator("#approve").click()
    page.wait_for_function("document.getElementById('dialogReport').textContent === 'Synthetic inspection report'")
    page.locator("#approve").click()
    page.wait_for_function("!document.getElementById('start').disabled")
    assert page.locator("#status").inner_text() == "Synthetic success"
    assert not errors, errors
    browser.close()
