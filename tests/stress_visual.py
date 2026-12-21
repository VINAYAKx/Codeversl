"""Capture chat, verified code and a complete paged article through the actual chat UI."""

import re, tempfile, secrets, time
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from app.companion import SyntheticLivingBrain
from tests.test_release import serve
from tests.stress_browser import capture, launch
from tests.stress_mock import mock
from tests.stress_cases import conversation


def run():
    pin = secrets.token_hex(12)
    with (
        tempfile.TemporaryDirectory() as tmp,
        mock() as server,
        SyntheticLivingBrain(
            db=Path(tmp) / "chat.db", background=False, source_root=tmp, offline=True
        ) as brain,
        serve(brain, pin) as c,
        sync_playwright() as pw,
    ):
        root = str(c.base_url).rstrip("/")
        c.headers["Connection"] = "close"
        c.headers["X-CSRF-Token"] = c.get("/api/chat/session").json()["csrf"]
        for prompt, _, _ in list(conversation())[:147]:
            c.post(
                "/api/chat",
                json={"conversationId": "marathon", "text": prompt},
                timeout=30,
            ).raise_for_status()
        browser = launch(pw)
        chat = browser.new_page(viewport=dict(width=1280, height=800))
        errors = []
        chat.on("pageerror", lambda e: errors.append(str(e)))
        chat.on(
            "console", lambda m: errors.append(m.text) if m.type == "error" else None
        )
        chat.on(
            "request", lambda r: errors.append(r.url) if "/api/dev" in r.url else None
        )

        def send(prompt):
            with chat.expect_response(
                re.compile("/api/chat$"), timeout=60000
            ) as response:
                chat.fill("#prompt", prompt)
                chat.press("#prompt", "Enter")
            r = response.value.json()
            expect(chat.get_by_text("Regenerate", exact=True)).to_be_visible()
            print(prompt[:55], r["text"][:95], flush=True)
            return r["text"]

        chat.goto(root, wait_until="networkidle")
        chat.locator("#history button").first.click()
        expect(chat.locator("#thread article")).to_have_count(24)
        assert "Mira Patel" in send("What name did I tell you when we met?")
        assert "4750" in send("What budget did I settle on?").replace(",", "")
        assert "accessible study planner" in send("Can you recall my main goal?")
        assert (
            brain.memory.query("SELECT count(*) FROM messages WHERE cid='marathon'")[0][
                0
            ]
            == 300
        )
        capture(chat, "01_stress_150turn_chat")
        chat.click("#new")
        send("Show me a runnable async rate limiter in TypeScript.")
        expect(chat.locator(".verification")).to_contain_text("sample run passed")
        expect(chat.locator(".hljs-keyword").first).to_be_visible()
        capture(chat, "02_stress_polyglot_code")
        chat.get_by_text("Run in sandbox", exact=True).click()
        expect(chat.locator("pre output")).to_contain_text("passed", timeout=16000)
        brain.settings(
            dict(
                provider="ollama", model="Deterministic HTTP mock", baseUrl=server.url
            ),
            False,
        )
        chat.reload(wait_until="networkidle")
        chat.click("#new")
        answer = send(
            "Write a 5,000-word technical article on service reliability with examples, counterarguments and a conclusion."
        )
        assert (
            len(answer) > 35000
            and len(answer.split()) >= 5000
            and "## Conclusion" in answer
        )
        expect(chat.locator(".reader")).to_be_visible()
        assert len(server.calls) == 11
        capture(chat, "03_stress_longform_output")
        chat.get_by_text("Collapse", exact=True).click()
        expect(chat.locator(".paper")).to_be_hidden()
        chat.get_by_text("Expand", exact=True).click()
        nextpage = chat.locator('[aria-label="Next page"]')
        timings = []
        while nextpage.is_enabled():
            start = time.perf_counter()
            nextpage.click()
            timings.append(round((time.perf_counter() - start) * 1000, 2))
            assert len(timings) < 45 and len(chat.locator(".paper").inner_text()) < 4600
        assert answer[-60:] in chat.locator(".paper").inner_text()
        print(
            "article",
            len(answer),
            len(answer.split()),
            "pages",
            len(timings) + 1,
            "page click ms",
            timings,
        )
        assert not errors, errors
        print(
            "PASS conversation reload, verified TypeScript execution and final article page"
        )
        browser.close()


if __name__ == "__main__":
    run()
