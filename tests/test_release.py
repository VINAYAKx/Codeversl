"""Web contracts on real sockets and WAL readers on independent connections."""

import os, unittest, threading, sqlite3, time, secrets, json, socket, httpx, uvicorn
from contextlib import closing, contextmanager
from tempfile import TemporaryDirectory
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from app.store import insert
from app.api import app_for, Gate
from app.companion import SyntheticLivingBrain
from app.kernel import ROOT
from hashlib import sha256


def digests():
    return [
        sha256(p.read_bytes()).digest()
        for p in [ROOT / "brain_memory_state.json", ROOT / "dynamic_skills.json"]
        if p.exists()
    ]


@contextmanager
def serve(brain, pin):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        app = app_for(brain, pin, port)
        server = uvicorn.Server(
            uvicorn.Config(
                app,
                host="127.0.0.1",
                port=port,
                log_level="error",
                timeout_graceful_shutdown=2,
            )
        )
        thread = threading.Thread(
            target=server.run, kwargs={"sockets": [sock]}, daemon=True
        )
        thread.start()
        try:
            for _ in range(120):
                if server.started:
                    break
                time.sleep(0.025)
            assert server.started
            with httpx.Client(
                base_url=f"http://127.0.0.1:{port}", trust_env=False, timeout=10
            ) as c:
                yield c
        finally:
            server.should_exit = True
            thread.join(5)
            assert not thread.is_alive()


def entries(r):
    for l in r.iter_lines():
        if l.startswith("data: "):
            yield json.loads(l[6:])


class Release(unittest.TestCase):
    def setUp(self):
        self.before = digests()
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, {"SLB_LLM_PROVIDER": "offline"}))

    def tearDown(self):
        self.assertEqual(digests(), self.before)

    def brain(self, name="test"):
        return SyntheticLivingBrain(db=self.root / (name + ".db"), background=False)

    def test_live(self):
        pin = secrets.token_hex(8)
        with self.brain() as b, serve(b, pin) as c:
            self.assertEqual(c.get("/").status_code, 200)
            self.assertIn("gate.js", c.get("/dev").text)
            self.assertEqual(c.post("/api/chat", json={"text": "hi"}).status_code, 403)
            c.headers["X-CSRF-Token"] = c.get("/api/chat/session").json()["csrf"]
            self.assertEqual(c.get("/api/dev/events").status_code, 401)
            self.assertEqual(
                c.post("/api/dev/step", json={"track": "explore"}).status_code, 401
            )
            self.assertEqual(
                c.post(
                    "/api/chat",
                    headers={"Origin": "https://example.invalid"},
                    json={"text": "hi"},
                ).status_code,
                403,
            )
            c.post("/api/dev/session", json={"pin": pin}).raise_for_status()
            self.assertIn("dev.js", c.get("/dev").text)
            with c.stream("GET", "/api/dev/events") as response:
                events = entries(response)
                self.assertEqual(next(events)["kind"], "engine")
                job = c.post("/api/dev/step", json={"track": "explore"})
                self.assertEqual(job.status_code, 202)
                for e in events:
                    if e["kind"] == "explore":
                        self.assertEqual(e["data"]["job"], job.json()["jobId"])
                        self.assertEqual(e["data"]["outcome"], "ok")
                        last = e["seq"]
                        break
            markers = set()
            for k in (
                "matrix",
                "scheduler.ready",
                "scheduler.cancel",
                "engine",
                "chemistry",
                "explore",
                "thought",
                "practice",
                "sleep",
                "hygiene",
                "provider",
                "chat_error",
            ):
                m = secrets.token_hex(16)
                markers.add(m)
                b.events.emit(k, {"privateMarker": m})
            with c.stream(
                "GET", "/api/dev/events", headers={"Last-Event-ID": str(last)}
            ) as response:
                events = entries(response)
                chat = c.post(
                    "/api/chat", json=dict(conversationId="test", text="python3 app.py")
                ).raise_for_status()
                self.assertEqual(
                    set(chat.json()),
                    {
                        "messageId",
                        "text",
                        "turnId",
                        "conversationId",
                        "presence",
                        "status",
                    },
                )
                self.assertEqual(set(chat.json()["presence"]), {"mood", "state"})
                found = set()
                for item in events:
                    self.assertGreater(item["seq"], last)
                    if "privateMarker" in item["data"]:
                        found.add(item["data"]["privateMarker"])
                    if found == markers:
                        break
                self.assertEqual(found, markers)
                for page in [
                    chat.text,
                    b.hear("hello"),
                    *[
                        c.get("/api/chat/" + p).text
                        for p in (
                            "settings",
                            "conversations",
                            "conversations/test",
                            "presence",
                        )
                    ],
                ]:
                    self.assertFalse(any(m in page for m in markers))
                    self.assertNotRegex(
                        page, "privateMarker|scheduler|dopamine|skill-active|amygdala"
                    )
                c.delete("/api/dev/session").raise_for_status()
                b.events.emit("private", {"secret": 1})
                self.assertFalse(any(e["kind"] == "private" for e in events))
            self.assertEqual(c.get("/api/dev/state").status_code, 401)

    def test_hidden(self):
        with self.brain() as b, serve(b, "") as c:
            for path in (
                "/dev",
                "/api/dev/events",
                "/assets/dev.js",
                "/brain_memory_state.json",
                "/data/brain.db",
                "/app/api.py",
            ):
                self.assertEqual(c.get(path).status_code, 404)

    def test_expiration(self):
        gate = Gate("temporary")
        key = gate.login("temporary")
        self.assertTrue(gate.valid(key))
        with patch("app.api.time.monotonic", return_value=gate.sessions[key]):
            self.assertFalse(gate.valid(key))

    def test_traffic(self):
        with self.brain() as b:
            b.autonomy.configure(paused=False, intervalMs=200)
            end = time.monotonic() + 12
            while time.monotonic() < end:
                b.memory.query("SELECT count(*) FROM facts")
                if any(
                    e["kind"] == "explore" and e["data"]["outcome"] == "ok"
                    for e in b.events.after(0)
                ):
                    break
                time.sleep(0.005)
            else:
                self.fail("Scheduler stalled")
            b.autonomy.configure(paused=True)

    def test_concurrent(self):
        for native in [True, False]:
            with (
                patch.dict(
                    os.environ,
                    {
                        "BRAIN_DISABLE_RUST": str(int(not native)),
                        "BRAIN_DISABLE_CPP": str(int(not native)),
                    },
                ),
                self.brain(str(native)) as b,
            ):
                self.load(b)

    def load(self, b):
        s = b.memory
        q = s.query
        before = q("SELECT count(*) FROM facts")[0][0]
        done = threading.Event()
        barrier = threading.Barrier(11, timeout=8)

        def chat(i):
            barrier.wait()
            return [
                b.send("Hello", f"client-{i}", f"turn-{i}-{j}")["messageId"]
                for j in range(64)
            ]

        def learn():
            barrier.wait()
            for i in range(128):
                s.batch(
                    [
                        insert(
                            f"test-{i}",
                            "Synthetic observation",
                            i % 12 + 1,
                            "fixture",
                            ["subject"],
                        )
                    ]
                )
                time.sleep(0.003)

        def read():
            n = 0
            with closing(
                sqlite3.connect(s.core.path.as_uri() + "?mode=ro", uri=True, timeout=0)
            ) as db:
                db.execute("SELECT count(*) FROM messages").fetchone()
                barrier.wait()
                while not done.is_set():
                    db.execute("BEGIN")
                    a = db.execute("select count(*) from messages").fetchone()[0]
                    self.assertEqual(a % 2, 0)
                    self.assertEqual(
                        db.execute("select count(*) from messages").fetchone()[0], a
                    )
                    db.rollback()
                    n += 1
                    done.wait(0.002)
            return n

        with ThreadPoolExecutor(11) as pool:
            readers = [pool.submit(read) for _ in range(2)]
            writer = pool.submit(learn)
            threads = [pool.submit(chat, i) for i in range(8)]
            try:
                ids = [k for f in threads for k in f.result(120)]
                writer.result(45)
            finally:
                done.set()
            counts = [f.result(5) for f in readers]
        self.assertGreater(min(counts), 0)
        self.assertEqual(len(set(ids)), 512)
        self.assertEqual(q("SELECT count(*) FROM messages"), [[1024]])
        self.assertEqual(q("SELECT count(*) FROM facts"), [[before + 128]])
        self.assertEqual(q("pragma integrity_check"), [["ok"]])
        self.assertFalse(q("pragma foreign_key_check"))
        print(b.status()["mode"], sum(counts), "snapshots, 1024 messages and 128 facts")
