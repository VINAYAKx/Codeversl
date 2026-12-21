"""Exercise the protected UI against disposable profiles and capture the measured run."""

import argparse
import json
import os
from pathlib import Path
import secrets
import shutil
import tempfile

from playwright.sync_api import sync_playwright, expect
from app.companion import SyntheticLivingBrain
from tests.test_release import serve


def capture(page, name):
    page.mouse.move(2, 1)
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(250)
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    page.screenshot(path="screenshots/" + name + ".png")


def launch(pw):
    return pw.chromium.launch(
        executable_path=os.getenv("CHROMIUM") or shutil.which("chromium"), headless=True
    )


def run(out):
    pin = secrets.token_hex(12)
    with (
        tempfile.TemporaryDirectory() as tmp,
        SyntheticLivingBrain(
            db=Path(tmp) / "stress.db", background=False, source_root=tmp, offline=True
        ) as brain,
        serve(brain, pin) as c,
        sync_playwright() as pw,
    ):
        root = str(c.base_url).rstrip("/")
        browser = launch(pw)
        dev = browser.new_page(viewport=dict(width=1280, height=800))
        errors = []
        dev.on("pageerror", lambda e: errors.append(str(e)))
        dev.on(
            "console", lambda m: errors.append(m.text) if m.type == "error" else None
        )
        dev.goto(root + "/dev")
        dev.fill("#pin", pin)
        dev.click("button.primary")
        expect(dev.locator("#connection")).to_have_text("Live")
        dev.click("#benchTab")
        dev.click("#stressTab")
        assert dev.locator("[data-track]").count() == 6
        dev.click('[data-track="all"]')
        print("Chromium", browser.version, flush=True)
        try:
            expect(dev.locator("#runStatus")).to_contain_text("Running", timeout=18000)
            dev.wait_for_selector("#exportStress", timeout=600000)
        finally:
            print(dev.locator("#runStatus").inner_text(), errors, flush=True)
        print(dev.locator("#scorecard").inner_text(), flush=True)
        with dev.expect_download() as download:
            dev.click("#exportStress")
        result = json.loads(download.value.path().read_text())
        assert not result["errors"], result["errors"]
        assert len(result["rows"]) == result["total"] == 746
        out.mkdir(exist_ok=True, parents=True)
        for m in ("offline", "mock"):
            data = {
                **result["results"][m],
                "rows": [r for r in result["rows"] if r["mode"] == m],
            }
            assert (
                len(data["rows"]) == 373
                and data["integrity"] == "ok"
                and not data["foreignKeyErrors"]
            )
            (out / f"final-{m}.json").write_text(json.dumps(data, ensure_ascii=False))
        dev.evaluate("window.scrollTo(0,0)")
        capture(dev, "04_dev_stress_bench")
        for choice in ["Failed", "Passed", "All"]:
            dev.select_option("#stressFilter", label=choice)
            if choice != "All":
                assert (
                    dev.locator(
                        "#stressRows ." + ("fail" if choice == "Failed" else "pass")
                    ).count()
                    == 12
                )
            dev.click("#newerStress")
            expect(dev.locator("#showing")).to_contain_text("13–24")
            dev.click("#olderStress")
        dev.locator("#stressRows summary").first.click()
        expect(dev.locator("#stressRows pre").first).to_be_visible()
        assert not errors, errors
        browser.close()
        print("PASS live updates, export, failure filters, pagination and detail views")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=Path("qa"))
    run(ap.parse_args().out)
