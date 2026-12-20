"""Only private child processes use this protocol. Never expose SQL via HTTP."""

import json, os, queue, subprocess, sys, threading
from pathlib import Path
from app.kernel import ROOT

BIN = (
    ROOT
    / "core_rust/target/release"
    / ("brain-core.exe" if os.name == "nt" else "brain-core")
)


class Core:
    def __init__(self, path):
        self.path = Path(path).resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.events = queue.Queue(8)
        self.lock = threading.Lock()
        self.counter = 0
        if os.getenv("BRAIN_DISABLE_RUST") != "1" and BIN.is_file():
            try:
                self.start([str(BIN)])
                return
            except (OSError, RuntimeError):
                self.close()
        self.start([sys.executable, "-B", "-m", "app.fallback"])

    def start(self, cmd):
        self.q = queue.Queue()
        self.proc = subprocess.Popen(
            [*cmd, str(self.path)],
            cwd=ROOT,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            encoding="utf8",
            env={
                k: v
                for k, v in os.environ.items()
                if k in ("PATH", "SYSTEMROOT", "LANG", "LC_ALL")
            },
        )
        self.thread = threading.Thread(
            target=self.read, args=(self.proc, self.q), daemon=True
        )
        self.thread.start()
        self.info = self.call("hello")

    def read(self, p, q):
        try:
            for line in p.stdout:
                msg = json.loads(line)
                if "event" in msg:
                    try:
                        self.events.put_nowait(msg["event"])
                    except queue.Full:
                        pass
                else:
                    q.put(msg)
        finally:
            q.put(None)

    def call(self, op, arg=None):
        with self.lock:
            self.counter += 1
            msg = json.dumps(
                dict(id=self.counter, op=op, arg=arg),
                ensure_ascii=False,
                allow_nan=False,
            )
            self.proc.stdin.write(msg + "\n")
            self.proc.stdin.flush()
            try:
                r = self.q.get(timeout=45)
            except queue.Empty:
                raise RuntimeError("Core timeout")
            if not r or r["id"] != self.counter:
                raise RuntimeError(
                    "Profile unavailable. Check the owner and SQLite support."
                )
            if "error" in r:
                raise RuntimeError(r["error"])
            return r["result"]

    def close(self):
        p = getattr(self, "proc", None)
        if not p:
            return
        p.stdin.close()
        try:
            p.wait(timeout=4)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
        self.thread.join(timeout=1)
        p.stdout.close()

    def query(self, sql, *params):
        return self.call("query", [sql, params])

    def batch(self, rows):
        return self.call("batch", rows)
