"""Supplement the frozen workload with transport, boundary and isolation checks."""

import hashlib, os, secrets, tempfile, time, unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from app.companion import SyntheticLivingBrain
from app.sandbox import verify
from tests.stress_mock import mock
from tests.test_release import serve


class StressChecks(unittest.TestCase):
    def setUp(self):
        self.tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.brain = self.enterContext(
            SyntheticLivingBrain(
                db=Path(self.tmp) / "memory.db",
                source_root=self.tmp,
                background=False,
                offline=True,
            )
        )

    def connect(self):
        server = self.enterContext(mock())
        self.brain.settings(
            dict(provider="ollama", model="local fixture", baseUrl=server.url), False
        )
        return server

    def test_long_context_over_real_http(self):
        b = self.brain
        server = self.connect()
        b.send("My name is Ada Neri.", "one")
        b.send("My budget is 620 units.", "one")
        b.send("My budget is now 850 units.", "one")
        b.send("My name is Sam.", "two")
        with patch.object(b.provider, "chat", wraps=b.provider.chat) as call:
            for i in range(150):
                msg = (
                    f"Reflect on observation {i} from the neighborhood design workshop."
                )
                result = b.send(msg, "one")
                self.assertIn(
                    hashlib.sha256(msg.encode()).hexdigest()[:12], result["text"]
                )
            self.assertEqual(len(server.calls), 150)
            self.assertTrue(
                all(c["stream"] and c["contextChars"] < 50000 for c in server.calls)
            )
            system = call.call_args_list[144].args[0]
            self.assertIn("Ada Neri", system)
            self.assertIn("850 units", system)
            self.assertNotIn("Sam", system)
            self.assertNotIn("620 units", system)
            self.assertEqual(len(b.context("one")["turns"]), 24)
            self.assertLessEqual(len(b.context("one")["summaries"]), 6)
            self.assertIn("Ada Neri", b.send("What is my name?", "one")["text"])
            self.assertIn("Sam", b.send("What is my name?", "two")["text"])
            self.assertEqual(len(server.calls), 150)
            print(
                "150 consecutive streamed requests. Largest context in characters",
                max(x["contextChars"] for x in server.calls),
            )

    def test_cancel_timeout(self):
        b = self.brain
        s = self.connect()
        s.delay = 2
        msg = "Reflect on architecture trends."
        with ThreadPoolExecutor(1) as pool:
            pending = pool.submit(b.send, msg, "one", "cancel")
            end = time.monotonic() + 4
            while not s.calls and time.monotonic() < end:
                time.sleep(0.01)
            self.assertTrue(s.calls)
            start = time.perf_counter()
            self.assertTrue(b.stop("one", "cancel"))
            self.assertEqual(pending.result(timeout=1)["status"], "stopped")
            print("Cancellation ms", round(1000 * (time.perf_counter() - start), 2))
            self.assertEqual(b.context("one")["turns"], [])
        b.provider.timeout = 0.18
        start = time.perf_counter()
        self.assertIn("could not finish", b.send(msg, "one")["text"])
        self.assertLess(time.perf_counter() - start, 1.5)
        print("Timeout ms", round(1000 * (time.perf_counter() - start), 2))

    def test_message_bounds_and_private_routes(self):
        pin = secrets.token_hex(16)
        with serve(self.brain, pin) as c:
            stress = "/api/dev/tests/stress"
            self.assertEqual(c.post(stress, json={}).status_code, 403)
            c.headers["X-CSRF-Token"] = c.get("/api/chat/session").json()["csrf"]
            self.assertEqual(c.post(stress, json={}).status_code, 401)
            self.assertEqual(c.get(stress + "/absent/report").status_code, 401)
            self.assertEqual(c.get("/api/dev/toolchains").status_code, 401)
            c.post("/api/dev/session", json={"pin": pin}).raise_for_status()
            self.assertIn("sql", c.get("/api/dev/toolchains").json())
            self.assertEqual(c.post(stress, json={"track": "invalid"}).status_code, 400)
            for n, status in [(250000, 200), (250001, 400)]:
                msg = "The granite deposit contains quartz."
                r = c.post(
                    "/api/chat",
                    json={"text": msg.ljust(n, "x"), "conversationId": "stone"},
                    timeout=30,
                )
                self.assertEqual(r.status_code, status)
            self.assertTrue(
                self.brain.memory.excerpts(
                    "stone", "Which granite deposit contains quartz?"
                )
            )
            self.assertFalse(
                self.brain.memory.excerpts(
                    "sand", "Which granite deposit contains quartz?"
                )
            )
            self.assertEqual(
                self.brain.memory.query("pragma integrity_check")[0][0], "ok"
            )

    def test_reply_ceiling(self):
        s = self.connect()
        s.unmetered = True
        for n in (220000, 220001):
            s.fixture = ("payload " * 28000)[: n - 1] + "!"
            out = self.brain.send("Summarize the supplied record.", "payload" + str(n))[
                "text"
            ]
            if n == 220000:
                self.assertEqual(len(out), n)
                self.assertTrue(out == s.fixture)
            else:
                self.assertIn("could not finish", out)

    @unittest.skipUnless(os.name == "posix", "POSIX tools only")
    def test_unreviewed_tools_and_read_only_sql(self):
        for lang, src in [
            ("js", "console.log('text');"),
            ("typescript", "let y=5;"),
            ("cpp", "int main(){return 0;}"),
            ("rust", "fn main(){}"),
            ("sql", "CREATE TABLE x(a INT)"),
        ]:
            self.assertEqual(verify(lang, src)["status"], "blocked", lang)
        self.assertEqual(verify("sql", "SELECT 21 * 2")["stdout"].strip(), "42")


if __name__ == "__main__":
    unittest.main()
