"""Headless real-server test with simulated Web Speech callbacks."""

from pathlib import Path
from tempfile import TemporaryDirectory
import time, os, sys, secrets, shutil, socket, subprocess, urllib.request
from contextlib import contextmanager
from playwright.sync_api import sync_playwright, expect


@contextmanager
def live():
    with TemporaryDirectory() as tmp:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        url = f"http://127.0.0.1:{port}"
        pin = secrets.token_hex(6)
        proc = subprocess.Popen(
            [
                sys.executable,
                "-B",
                "run.py",
                "--db",
                str(Path(tmp) / "profile.db"),
                "--port",
                str(port),
                "--dev",
            ],
            env={**os.environ, "BRAIN_DEV_PIN": pin, "SLB_LLM_PROVIDER": "offline"},
        )
        try:
            for _ in range(120):
                if proc.poll() != None:
                    raise RuntimeError("Server exited")
                try:
                    with urllib.request.urlopen(url, timeout=1) as r:
                        if r.status == 200:
                            break
                except OSError:
                    time.sleep(0.1)
            else:
                raise RuntimeError("Timeout")
            yield url, pin
        finally:
            proc.terminate()
            try:
                proc.wait(6)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def until(page, s):
    for _ in range(150):
        if page.evaluate(s):
            return
        page.wait_for_timeout(60)
    raise AssertionError(s)


def check(url, pin):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=True,
            executable_path=os.getenv("CHROMIUM") or shutil.which("chromium"),
        )
        c = browser.new_context()
        chat = c.new_page()
        dev = c.new_page()
        errors = []
        calls = []
        chat.add_init_script("""window.mock={played:[],rec:null};
window.SpeechRecognition=class {start(){mock.rec=this}abort(){mock.rec=null}stop(){this.onend()}};
window.SpeechSynthesisUtterance=class {constructor(s){this.text=s}};
Object.defineProperty(window,'speechSynthesis',{value:{getVoices(){return []},speak(u){mock.played.push(u.text);mock.u=u;u.onboundary()},cancel(){mock.u=null}}});
mock.say=(text,final=true)=>mock.rec.onresult({resultIndex:0,results:[{0:{transcript:text},isFinal:final}]})""")
        for page in [chat, dev]:
            page.set_default_timeout(9000)
            page.on("pageerror", lambda e: errors.append(str(e)))
        chat.on("request", lambda r: calls.append(r.url))
        chat.goto(url, wait_until="networkidle")
        dev.goto(url + "/dev")
        dev.fill("#pin", pin)
        dev.click("button.primary")
        expect(dev.locator("#connection")).to_have_text("Live")
        expect(dev.locator(".cell")).to_have_count(12)
        dev.click("#pause")
        expect(dev.locator("#pause")).to_have_text("Resume")
        for w, h in [(360, 640), (390, 844), (768, 1024), (1440, 900)]:
            chat.set_viewport_size(dict(width=w, height=h))
            assert chat.evaluate(
                'document.documentElement.scrollWidth<=innerWidth && document.querySelector("#composer").getBoundingClientRect().bottom<=innerHeight'
            )
        chat.fill("#prompt", "1/3+1/6")
        chat.press("#prompt", "Enter")
        expect(chat.locator(".katex")).to_be_visible()
        chat.get_by_text("Regenerate", exact=True).click()
        expect(chat.locator(".user")).to_have_count(1)
        expect(chat.get_by_text("Regenerate", exact=True)).to_be_visible()
        chat.click("#new")
        chat.fill("#prompt", "Python for Fibonacci")
        chat.press("#prompt", "Enter")
        chat.get_by_text("Run in sandbox").click()
        expect(chat.locator("pre output")).to_contain_text("passed")
        chat.click("#settings")
        chat.select_option("#theme", "dark")
        chat.click("#prefsForm .primary")
        expect(chat.locator("html")).to_have_attribute("data-theme", "dark")
        chat.click("#new")
        chat.click("#call")
        chat.click("#allow")
        until(chat, "!!mock.rec")
        chat.evaluate("mock.say('ignored',false)")
        expect(chat.locator(".user")).to_have_count(0)
        chat.evaluate("mock.say('Python Fibonacci')")
        until(chat, "!!mock.u&&!!mock.rec")
        assert all("def " not in v for v in chat.evaluate("mock.played"))
        chat.evaluate("mock.say('Hi')")
        until(chat, "mock.played.length>=2&&!!mock.u")
        chat.evaluate("mock.u.onend()")
        until(chat, "!!mock.rec")
        chat.click("#mute")
        until(chat, "!mock.rec")
        chat.click("#mute")
        chat.click("#end")
        until(chat, "!mock.rec")
        for t, token in [
            ("explore", "Score"),
            ("thought", "observedRank"),
            ("practice", "Verified practice"),
            ("sleep", "retained"),
        ]:
            dev.click(f'[data-step="{t}"]')
            until(
                dev, f"document.querySelector('#feed').textContent.includes('{token}')"
            )
        expect(dev.locator("#context")).to_contain_text("Goal")
        dev.click("#facts .fact button >> nth=0")
        expect(dev.locator("#facts .fact button").first).to_have_text("unpin")
        dev.click("#logout")
        expect(dev.locator("#pin")).to_be_visible()
        assert not any("/api/dev" in u or "/assets/dev" in u for u in calls)
        assert not errors, errors
        browser.close()
        print(
            "PASS: two tabs, live SSE, PIN, chat, regeneration, sandbox, simulated calls, 4 tracks, hygiene and 4 viewports"
        )


if __name__ == "__main__":
    with live() as args:
        check(*args)
