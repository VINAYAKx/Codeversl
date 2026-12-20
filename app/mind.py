"""Private events and cancellable subprocess leases."""

import threading, time, json, os, subprocess, sys, queue, hashlib, tempfile
from concurrent.futures import ThreadPoolExecutor
from collections import deque
from uuid import uuid4
from app.store import ROOT, DOMAINS, insert, setting

TRACKS = ("explore", "thought", "practice", "sleep")


class Events:
    def __init__(self):
        self.lock = threading.Lock()
        self.seq = 0
        self.items = deque(maxlen=512)

    def emit(self, kind, data):
        with self.lock:
            self.seq += 1
            self.items.append(
                dict(seq=self.seq, kind=kind, data=data, time=int(time.time() * 1000))
            )

    def after(self, seq):
        with self.lock:
            return [x for x in self.items if x["seq"] > seq]


class Mind:
    def __init__(self, s, events, background, online):
        self.store = s
        self.events = events
        self.lock = threading.RLock()
        self.active = 0
        self.job = None
        self.closed = False
        self.online = online
        self.opts = s.get("scheduler", dict(intervalMs=60000, paused=False, domainId=0))
        if not background:
            self.opts["paused"] = True
        self.pool = ThreadPoolExecutor(1)
        self.clock()
        self.reader = threading.Thread(target=self.listen, daemon=True)
        self.reader.start()

    def clock(self):
        self.store.core.call(
            "clock",
            {
                "ms": self.opts["intervalMs"],
                "paused": self.opts["paused"],
                "active": bool(self.active or self.job),
            },
        )

    def cancel(self):
        if self.job:
            self.job[1].set()
            self.events.emit("scheduler.cancel", {"job": self.job[0]})

    def turn(self, delta):
        with self.lock:
            self.active += delta
            if delta > 0:
                self.cancel()
            self.clock()

    def configure(self, **opts):
        with self.lock:
            self.cancel()
            self.opts.update(opts)
            self.store.batch([setting("scheduler", self.opts)])
            self.clock()
            self.events.emit("scheduler", self.opts.copy())

    def listen(self):
        while not self.closed:
            try:
                self.store.core.events.get(timeout=0.1)
            except queue.Empty:
                continue
            with self.lock:
                if self.closed or self.active or self.job or self.opts["paused"]:
                    continue
                track = (
                    "sleep"
                    if self.store.get("chemistry", {}).get("sleep_due")
                    else TRACKS[self.store.get("cursor", 0) % 3]
                )
                self.submit(track)

    def submit(self, track, pick=None):
        with self.lock:
            if self.closed or self.active or self.job:
                raise RuntimeError("Busy")
            if track not in TRACKS:
                raise ValueError("Unknown track")
            key = uuid4().hex
            stop = threading.Event()
            self.job = (key, stop)
            self.clock()
            self.events.emit("scheduler.ready", dict(job=key, track=track))
            return key, self.pool.submit(self.execute, key, track, stop, pick)

    def step(self, t, pick=None):
        return self.submit(t, pick)[1].result(timeout=35)

    def run(self, payload, stop):
        env = {
            k: v
            for k, v in os.environ.items()
            if k in ("PATH", "SYSTEMROOT", "BRAIN_DISABLE_CPP", "LANG")
        }
        with tempfile.TemporaryFile() as data:
            data.write(json.dumps(payload).encode())
            data.seek(0)
            with subprocess.Popen(
                [sys.executable, "-B", "-m", "app.worker"],
                cwd=ROOT,
                env=env,
                stdin=data,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            ) as p:
                deadline = time.monotonic() + 18
                try:
                    while not stop.is_set():
                        if time.monotonic() > deadline:
                            raise TimeoutError()
                        try:
                            out, _ = p.communicate(timeout=0.04)
                        except subprocess.TimeoutExpired:
                            continue
                        if p.returncode:
                            raise RuntimeError("worker error")
                        return json.loads(out)
                finally:
                    if p.poll() is None:
                        p.kill()
                        p.communicate()

    def execute(self, key, t, stop, pick):
        s = self.store
        result = dict(job=key, track=t, outcome="cancelled")
        try:
            task = dict(track=t)
            if stop.is_set():
                return result
            if t == "explore":
                item = pick or s.pick(
                    lock=self.opts["domainId"], interval=self.opts["intervalMs"]
                )
                if item:
                    self.events.emit("matrix", item)
                    task.update(pick=item, online=self.online)
            elif t == "thought":
                task.update(
                    docs=list(s.graph.docs.values()),
                    used=s.query("SELECT a,b FROM self_thoughts"),
                )
            elif t == "practice":
                task.update(
                    n=s.query("SELECT count(*) FROM skills WHERE status='verified'")[0][
                        0
                    ]
                )
            else:
                n, dup = s.query(
                    "SELECT count(*),count(*)-count(distinct body) FROM episodes"
                )[0]
                task.update(
                    episodes=n,
                    duplicates=dup,
                    coverage=s.query(
                        "SELECT domain,count(*) FROM facts GROUP BY domain"
                    ),
                )
            payload = (
                None
                if t == "explore" and not task.get("pick")
                else self.run(task, stop)
            )
            with self.lock, s.lock:
                if stop.is_set() or self.active or self.closed:
                    return result
                rows = []
                if payload:
                    p = payload
                    if t == "explore":
                        rows.append(
                            insert(
                                p["title"],
                                p["summary"],
                                p["domain"],
                                p["source"],
                                p["concepts"],
                            )
                        )
                    if t == "thought":
                        if p["domainA"] == p["domainB"]:
                            raise ValueError()
                        rows.append(
                            [
                                "INSERT INTO self_thoughts VALUES(?,?,?)",
                                [p["a"], p["b"], p["hypothesis"]],
                            ]
                        )
                    if t == "practice":
                        if (
                            not p["verified"]
                            or not p["check"]
                            or p["sha256"]
                            != hashlib.sha256(p["code"].encode()).hexdigest()
                        ):
                            raise ValueError()
                        rows.append(
                            [
                                "INSERT INTO skills VALUES(?,?,'verified',?)",
                                [p["name"], p["code"], json.dumps(p)],
                            ]
                        )
                if t != "sleep":
                    rows.append(setting("cursor", (TRACKS.index(t) + 1) % 3))
                result.update(outcome="ok" if payload else "skipped", payload=payload)
                rows.append(
                    [
                        "INSERT INTO learning_events(kind,payload) VALUES(?,?)",
                        [t, json.dumps(result)],
                    ]
                )
                s.batch(rows)
                if payload and t == "explore":
                    s.refresh()
                self.events.emit(
                    "chemistry",
                    s.tick(
                        "sleep"
                        if t == "sleep"
                        else "reward"
                        if t == "practice"
                        else "work"
                    ),
                )
        except Exception as exc:
            result.update(outcome="failed", reason=type(exc).__name__)
        finally:
            with self.lock:
                self.job = None
                self.events.emit(t, result)
                if not self.closed:
                    self.clock()
        return result

    def close(self):
        with self.lock:
            self.closed = True
            self.cancel()
        self.reader.join()
        self.pool.shutdown(wait=True)
