"""Public behavior, forwarded-origin security and portable verification regressions."""

import os, shutil, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from app import sandbox, worker, mind
from app.store import ROOT, insert
from app.companion import SyntheticLivingBrain
from app.bench import CHAT, PROBLEMS, run_suite
from app.coding import LESSONS, answer
from tests.test_release import serve
from language_cortex import clean


class Patch(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(
            patch.dict(os.environ, {"CODESPACES": "false", "BRAIN_ALLOWED_HOSTS": ""})
        )
        self.b = self.enterContext(
            SyntheticLivingBrain(
                db=self.tmp / "db", source_root=self.tmp, background=False, offline=True
            )
        )

    def test_retrieval_boundary(self):
        s = self.b.memory
        s.batch(
            [
                insert(title, body, 1, "fixture", [])
                for title, body in [
                    ("JC Latham", "College football"),
                    ("Proper right and proper left", "right side"),
                    ("Python", "A language"),
                    ("HTML", "A language"),
                    ("Gravity", "Gravity attracts massive bodies."),
                ]
            ]
        )
        s.refresh()
        with patch.object(
            s, "search", side_effect=AssertionError("Unexpected retrieval")
        ) as lookup:
            for name, prompt, expected, marker in CHAT[:20]:
                trace = {}
                reply = self.b.send(prompt, trace=trace)
                self.assertEqual(trace.get("intent"), expected, name)
                if expected == "identity":
                    marker = f"{len(s.graph.docs)} active readings"
                self.assertIn(marker.lower(), reply["text"].lower(), name)
            lookup.assert_not_called()
        for prompt in (
            "What is college?",
            "What is right?",
            "What is college tuition?",
            "What is proper right navigation?",
        ):
            trace = {}
            self.b.send(prompt, trace=trace)
            self.assertEqual(trace["intent"], "clarify")
        self.assertIn("attracts", self.b.hear("What is gravity?"))
        self.assertIn("drier", self.b.hear("Tell me about rain shadows"))
        self.assertIn("mountain", self.b.hear("simplify that"))

    def test_recency_and_visibility(self):
        s = self.b.memory
        self.assertEqual(self.b.autonomy.step("thought")["outcome"], "ok")
        self.assertIn("connection", self.b.hear("what did you learn recently?"))
        s.batch(
            [
                [
                    "UPDATE facts SET deleted=1 WHERE id IN (SELECT a FROM self_thoughts)",
                    [],
                ],
                [
                    "UPDATE facts SET quarantine='manual' WHERE title='Prosodic stress'",
                    [],
                ],
                insert("Bad data", "Untrusted", 2, "Local reading", []),
            ]
        )
        s.refresh()
        text = self.b.hear("What did you learn recently?")
        self.assertNotRegex(text, "prosodic|connection|Untrusted")
        self.assertIn(str(len(s.graph.docs)) + " active", self.b.hear("Who are you?"))
        self.assertEqual(self.b.autonomy.step("practice")["outcome"], "ok")
        self.assertIn(
            "1 verified practice skill",
            self.b.hear("what can you do?", conversation_id="another"),
        )
        self.b.hear("Implement two sum")
        self.assertIn("index", self.b.hear("give an example"))

    def test_sanitizer(self):
        self.assertEqual(
            clean("Certainly! Great great job. Great job. (amygdala 5)"), "Great job."
        )
        self.assertEqual(clean("It works it works. (skill-active xyz)"), "It works.")
        self.assertEqual(
            clean('Keep this.\n{"seq":3,"kind":"engine","data":{}}'),
            "Keep this.",
        )
        self.assertEqual(clean("Hey! [DEV] dopamine=550"), "Hey!")
        self.assertEqual(clean("Ok.\nscheduler.ready: test"), "Ok.")
        self.assertEqual(
            clean("```python\nprint('go go')\n```"), "```python\nprint('go go')\n```"
        )

    def test_offline_samples_on_installed_profile(self):
        with SyntheticLivingBrain(
            db=self.tmp / "restored", offline=True, background=False
        ) as brain:
            with patch.object(brain.memory, "search") as search:
                for name, prompt, intent, marker in CHAT[:6]:
                    trace = {}
                    reply = brain.send(prompt, trace=trace)
                    self.assertEqual(trace.get("intent"), intent, name)
                    self.assertTrue(reply["text"])
                    self.assertNotRegex(reply["text"], r"^\*\*[^\n]+\*\*\n")
                    if intent == "coding":
                        self.assertIn(
                            trace.get("sandboxStatus"),
                            ("passed", "syntax passed", "HTML only"),
                        )
                search.assert_not_called()

    def test_forwarded_security(self):
        host = "my-space-3000.app.github.dev"
        headers = {"host": host, "origin": "https://" + host}
        with serve(self.b, "test-pin") as c:
            self.assertEqual(c.get("/", headers=headers).status_code, 403)
            self.assertEqual(
                c.get("/", headers={"host": "localhost:1"}).status_code, 403
            )
        with patch.dict(os.environ, CODESPACES="true"), serve(self.b, "test-pin") as c:
            for h in (host, "space-3000.githubpreview.dev"):
                self.assertEqual(
                    c.get(
                        "/", headers={"host": h, "origin": "https://" + h}
                    ).status_code,
                    200,
                )
            for bad in (
                host + ".example.com",
                "app.github.dev",
                "-a.app.github.dev",
                "a..app.github.dev",
                "evilgithubpreview.dev",
                "a.app.github.dev:8080",
            ):
                self.assertEqual(c.get("/", headers={"Host": bad}).status_code, 403)
            for origin in ("http://" + host, "null", "https://other.app.github.dev"):
                self.assertEqual(
                    c.get("/", headers=dict(headers, origin=origin)).status_code, 403
                )
            self.assertEqual(
                c.get(
                    "/", headers={**headers, "Sec-Fetch-Site": "cross-site"}
                ).status_code,
                403,
            )
            self.assertEqual(
                c.post(
                    "/api/dev/session", headers=headers, json={"pin": "test-pin"}
                ).status_code,
                403,
            )
            token = c.get("/api/chat/session", headers=headers).json()["csrf"]
            h = {**headers, "X-CSRF-Token": token}
            self.assertEqual(
                c.post(
                    "/api/dev/tests/run", headers=h, json={"suite": "all"}
                ).status_code,
                401,
            )
            self.assertEqual(
                c.post("/api/dev/session", headers=h, json={"pin": "bad"}).status_code,
                401,
            )
            resp = c.post("/api/dev/session", headers=h, json={"pin": "test-pin"})
            cookie = resp.headers["set-cookie"]
            self.assertTrue(
                all(
                    attr in cookie.lower()
                    for attr in ("secure", "httponly", "samesite=strict")
                )
            )
            h["cookie"] = cookie.split(";")[0]
            self.assertEqual(
                c.post(
                    "/api/dev/tests/custom", headers=h, json={"prompt": "hi"}
                ).status_code,
                200,
            )
        with (
            patch.dict(
                os.environ, BRAIN_ALLOWED_HOSTS="qa.example.test, dev.example.test:8443"
            ),
            serve(self.b, "test-pin") as c,
        ):
            for h in ("qa.example.test", "dev.example.test:8443"):
                self.assertEqual(
                    c.get(
                        "/", headers={"host": h, "origin": "https://" + h}
                    ).status_code,
                    200,
                )
            self.assertEqual(
                c.get("/", headers={"host": "other.example.test"}).status_code, 403
            )

    def test_dev_api(self):
        with serve(self.b, "test-pin") as c:
            path = "/api/dev/tests/"
            c.headers["X-CSRF-Token"] = c.get("/api/chat/session").json()["csrf"]
            for suffix, data in [
                ("custom", {"prompt": "hi"}),
                ("run", {"suite": "math_logic"}),
            ]:
                self.assertEqual(c.post(path + suffix, json=data).status_code, 401)
            c.post("/api/dev/session", json={"pin": "test-pin"}).raise_for_status()
            self.assertEqual(
                c.post(path + "run", json={"suite": "unknown"}).status_code, 400
            )
            self.assertEqual(
                c.post(path + "custom", json={"prompt": " "}).status_code, 400
            )
            r = c.post(path + "custom", json={"prompt": "Implement Fibonacci"}).json()
            self.assertEqual(r["passed"], 1)
            self.assertIn("def fibonacci", r["cases"][0]["reply"])
            self.assertEqual(
                c.post(
                    path + "run",
                    json={"suite": "math_logic"},
                    headers={"X-Test-Run": "unit"},
                ).json()["failed"],
                0,
            )
            self.assertFalse(c.get("/api/chat/conversations").json())
            self.assertEqual(
                sum(e["kind"] == "tests.case" for e in self.b.events.after(0)), 6
            )
            text = c.post("/api/chat", json={"text": "Hi"}).text
            self.assertNotRegex(
                text, "tests.case|runId|latencyMs|intent|sandboxStatus|privateMarker"
            )
            c.delete("/api/dev/session")
            self.assertEqual(
                c.post(path + "custom", json={"prompt": "hi"}).status_code, 401
            )

    def test_missing_seccomp(self):
        # Only modify a throwaway child, including its background worker.
        directory = self.tmp / "fixture"
        directory.mkdir()
        for folder in ["app", "schema"]:
            shutil.copytree(
                ROOT / folder,
                directory / folder,
                ignore=shutil.ignore_patterns("__pycache__"),
            )
        shutil.copyfile(
            ROOT / "reasoning_and_research_cortex.py",
            directory / "reasoning_and_research_cortex.py",
        )
        child = directory / "app/isolated.py"
        child.write_text(
            child.read_text().replace(
                "libseccomp.so.2", "libseccomp-missing-for-test.so.2"
            )
        )
        with (
            patch.object(sandbox, "__file__", str(directory / "app/sandbox.py")),
            patch.object(mind, "ROOT", directory),
        ):
            for key in LESSONS:
                trace = {}
                answer(key, trace)
                self.assertEqual(
                    (trace["mode"], trace["sandboxStatus"]),
                    ("restricted", "passed"),
                    key,
                )
            for source in (
                "import os",
                "open('x')",
                "eval('3')",
                "x = (1).__class__",
                "getattr([], 'pop')",
                "import socket",
                "class C: pass",
            ):
                self.assertEqual(sandbox.run(source)["status"], "blocked")
            self.assertEqual(
                sandbox.run("while True: pass", timeout=0.25)["status"], "timeout"
            )
            self.assertEqual(sandbox.run("print('x'*80000)")["status"], "output_limit")
            self.assertEqual(sandbox.run("a='a'*400000000")["status"], "memory_limit")
            for i in range(2):
                self.assertTrue(worker.practice(i)["verified"])
                self.assertEqual(self.b.autonomy.step("practice")["outcome"], "ok")

    @unittest.skipUnless(shutil.which("node"), "Node.js required for JS syntax checks")
    def test_all_suites(self):
        for disabled in ("0", "1"):
            with patch.dict(
                os.environ, BRAIN_DISABLE_CPP=disabled, BRAIN_DISABLE_RUST=disabled
            ):
                r = run_suite("all")
                self.assertEqual([c["name"] for c in r["cases"] if not c["passed"]], [])
                self.assertEqual(r["passed"], len(CHAT) + len(PROBLEMS) + 6 + 7)
                self.assertTrue(all(c["reply"] for c in r["cases"]))
