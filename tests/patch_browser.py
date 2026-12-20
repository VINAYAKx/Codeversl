"""Use a real HTTP server, real bundles and a fresh built-in profile for visual QA."""

from pathlib import Path
import os, shutil, secrets, json, re, tempfile, sys
from playwright.sync_api import sync_playwright, expect
from app.companion import SyntheticLivingBrain
from app.bench import CHAT, GROUPS
from tests.test_release import serve


def play(page, result):
    for item in result["cases"]:
        if item["suite"] != "dsa_coding" or "```html" not in item["reply"]:
            continue
        document = item["reply"].split("```html\n")[1].split("\n```")[0]
        page.goto("about:blank")
        page.set_content(document)
        if item["name"] == "Snake":
            page.click("#start")
            page.keyboard.press("ArrowUp")
            page.wait_for_function("snake[0] < 200")
            expect(page.locator("#score")).to_contain_text("Game over")
            page.click("#start")
            expect(page.locator("#score")).to_have_text("Score · 0")
        elif item["name"] == "Tic-Tac-Toe":
            for idx in [0, 3, 1, 4, 2]:
                page.locator("#board button").nth(idx).click()
            expect(page.locator("#turn")).to_have_text("X wins")
            page.click("#reset")
            expect(page.locator("#turn")).to_have_text("X to play")
        elif item["name"] == "Calculator":
            for i, n in enumerate(["6", "7"]):
                page.locator("input").nth(i).fill(n)
            page.select_option("select", "×")
            page.click("button")
            expect(page.locator("output")).to_have_text("42")
            page.select_option("select", "÷")
            page.locator("input").nth(1).fill("0")
            page.click("button")
            expect(page.locator("output")).to_contain_text("zero")
        elif item["name"] == "Todo app":
            page.fill("input", "test <b>text</b>")
            page.click("button")
            expect(page.locator("li")).to_contain_text("<b>text</b>")
            page.check("li input")
            expect(page.locator("label")).to_have_css(
                "text-decoration-line", "line-through"
            )
            page.click("li button")
            expect(page.locator("li")).to_have_count(0)
        elif item["name"] == "Landing page":
            expect(page.locator("#walk")).to_be_hidden()
            page.click("button")
            expect(page.locator("#walk")).to_be_visible()
        else:
            raise AssertionError(item["name"])
        print("Interactive check passed", item["name"], flush=True)


def check(client, pin):
    root = str(client.base_url).rstrip("/")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=os.getenv("CHROMIUM") or shutil.which("chromium"),
            headless=True,
        )
        print("Chromium", browser.version, flush=True)
        context = browser.new_context(
            viewport={"width": 1280, "height": 800},
            device_scale_factor=1,
            locale="en-US",
        )
        chat, dev, starter = [context.new_page() for _ in range(3)]
        errors = []
        urls = []
        for p in (chat, dev, starter):
            p.set_default_timeout(14000)
            p.on("pageerror", lambda e: errors.append(str(e)))
            p.on(
                "console",
                lambda m: (
                    errors.append((m.text, m.location)) if m.type == "error" else None
                ),
            )
        chat.on("request", lambda r: urls.append(r.url))
        dev.goto(root + "/dev")
        dev.fill("#pin", pin)
        dev.click("button.primary")
        expect(dev.locator("#connection")).to_have_text("Live")
        expect(dev.locator(".cell")).to_have_count(12)
        dev.click("#benchTab")
        dev.fill("#customPrompt", "Solve Two Sum")
        dev.click("#customRun button")
        expect(dev.locator("#cases pre")).to_contain_text("def two_sum")
        dev.fill("#customPrompt", "")

        def suite(which):
            with dev.expect_response(
                re.compile("/api/dev/tests/run$"), timeout=40000
            ) as response:
                dev.click(f'[data-suite="{which}"]')
            data = response.value.json()
            assert data["failed"] == 0, [
                (c["name"], c["failureReason"])
                for c in data["cases"]
                if not c["passed"]
            ]
            expect(dev.locator("#progressText")).to_contain_text(
                "Complete", timeout=20000
            )
            expect(dev.locator("#cases .pass")).to_have_count(data["total"])
            print(which, data["passed"], data["failed"], flush=True)
            return data

        for which in GROUPS:
            suite(which)
        dev.evaluate("""() => {
            window.counts = [];
            new MutationObserver(()=>window.counts.push(document.querySelectorAll('#cases .pass').length))
              .observe(document.querySelector('#cases'),{childList:true});
        }""")
        data = suite("all")
        assert any(0 < n < data["total"] for n in dev.evaluate("counts")), (
            "Missing live updates"
        )
        if len(sys.argv) > 1:
            Path(sys.argv[1]).write_text(json.dumps(data, indent=2, ensure_ascii=False))
        dev.locator("#cases button").first.click()
        expect(dev.locator("#cases pre").first).to_be_visible()
        dev.locator("#cases button").first.click()
        dev.get_by_role("button", name=re.compile("DSA & Coding 23")).click()
        expect(dev.locator("#cases .pass")).to_have_count(23)
        dev.get_by_text("All results", exact=True).click()
        assert not client.get("/api/chat/conversations").json()
        play(starter, data)
        assert not errors, errors
        directory = Path("screenshots")
        directory.mkdir(exist_ok=True)

        def capture(page, file):
            page.mouse.move(2, 1)
            page.evaluate("document.fonts.ready")
            page.wait_for_timeout(300)
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            page.screenshot(path=str(directory / file))

        capture(dev, "03_dev_test_bench.png")
        dev.click("#monitorTab")
        for track in ["explore", "thought", "practice", "sleep"]:
            dev.click(f'[data-step="{track}"]')
            expect(dev.locator("#track-" + track + " b")).to_have_text(
                "ok", timeout=20000
            )
        dev.click("#pause")
        expect(dev.locator("#pause")).to_have_text("Pause")
        capture(dev, "04_dev_mind_monitor.png")
        chat.goto(root, wait_until="networkidle")

        def send(text):
            with chat.expect_response(re.compile("/api/chat$")) as reply:
                chat.fill("#prompt", text)
                chat.press("#prompt", "Enter")
            actual = reply.value.json()
            assert set(actual) == {
                "messageId",
                "text",
                "turnId",
                "conversationId",
                "presence",
                "status",
            }
            expect(chat.get_by_text("Regenerate", exact=True)).to_be_visible()
            assert not re.search(
                "tests.case|dopamine|scheduler|privateMarker|/api/dev", actual["text"]
            )
            return actual["text"]

        for i in range(2):
            assert send(CHAT[i][1]) == data["cases"][i]["reply"]
        capture(chat, "01_chat_normal_stress.png")
        chat.click("#new")
        assert send(CHAT[4][1]) == data["cases"][4]["reply"]
        expect(chat.locator(".hljs-keyword").first).to_be_visible()
        expect(chat.locator(".verification")).to_contain_text("6/6")
        capture(chat, "02_chat_dsa_coding.png")
        assert not any("/api/dev" in u or "/assets/dev" in u for u in urls)
        assert not errors, errors
        browser.close()
        print("Four screenshots at 1280x800. Zero console errors or page errors.")


if __name__ == "__main__":
    pin = secrets.token_hex(12)
    with (
        tempfile.TemporaryDirectory() as tmp,
        SyntheticLivingBrain(
            db=Path(tmp) / "shots.db", background=False, source_root=tmp, offline=True
        ) as brain,
        serve(brain, pin) as client,
    ):
        print(brain.status())
        check(client, pin)
