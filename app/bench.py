"""Developer-only checks against the production router in disposable offline profiles."""

from pathlib import Path
import re
import tempfile
import time
import json
from uuid import uuid4
from app.companion import SyntheticLivingBrain
from app.coding import STARTERS, LESSONS, SKELETON
from language_cortex import DUPLICATE, LEAK

# Each chat row requires a specific intent and at least one content marker.
CHAT = [
    (
        "Casual greeting",
        "Hey bro, how are you doing today?",
        "greeting",
        "ready to chat",
    ),
    (
        "Exam fatigue",
        "I'm feeling a bit tired from college exams, any advice?",
        "support",
        "practice question",
    ),
    (
        "Current abilities",
        "Who are you and what can you actually do right now?",
        "identity",
        "12 active readings",
    ),
    (
        "Recent learning",
        "tell me something interesting you learned recently",
        "recent",
        "prosodic stress",
    ),
    (
        "Prime request",
        "Write a Python function to check if a number is prime",
        "coding",
        "def is_prime",
    ),
    ("Web request", "Write a simple snake game in HTML and JS", "coding", "<canvas"),
    ("Typos", "heyyy bro hw r u?", "greeting", "hear from you"),
    ("Morning", "good morning", "greeting", "morning"),
    ("Greeting variation", "hi there", "greeting", "how"),
    ("Check-in", "what's up?", "greeting", "stopped by"),
    ("Overwhelmed", "I’m overwhelmed by all this work", "support", "one thing"),
    ("Short reply", "ok", "acknowledgment", "step"),
    ("Follow-up", "why?", "follow_up", "energy"),
    ("Encouragement", "cool", "acknowledgment", "easy"),
    ("Concentration", "I can't focus on anything today", "support", "timer"),
    ("Low mood", "I’m feeling down today", "support", "trust"),
    ("Study pressure", "I'm stressed about my exam tomorrow", "support", "exam"),
    ("Reasoning", "why?", "follow_up", "recall"),
    ("Example", "give an example", "follow_up", "past exam"),
    ("Simplification", "simplify that", "follow_up", "rest first"),
    ("Local geography", "What are rain shadows?", "knowledge", "drier"),
    ("Geography context", "explain more", "follow_up", "mountain"),
    ("Control systems", "Explain feedback control", "knowledge", "measurement"),
    ("Applied example", "give me an example", "follow_up", "thermostat"),
    ("Sparse match", "What is college?", "clarify", "match"),
    ("Ambiguous match", "What is proper right navigation?", "clarify", "verify"),
    ("Knowledge count", "What do you know?", "identity", "12 domains"),
    ("New greeting", "hey bro", "greeting", "going"),
    ("Greeting again", "hey bro", "greeting", "mind"),
    ("Thanks", "thank you", "acknowledgment", "welcome"),
]
PROBLEMS = [
    ("Prime check", "Check if a number is prime in Python", "prime"),
    ("Two Sum", "Solve Two Sum with a hash map", "two_sum"),
    ("Valid Parentheses", "Implement valid parentheses with a stack", "brackets"),
    ("Binary Search", "Python binary search", "binary"),
    ("Merge Sort", "Write merge sort", "merge"),
    ("Reverse Linked List", "Reverse a linked list in Python", "reverse"),
    ("Climbing Stairs", "Solve climbing stairs with DP", "stairs"),
    ("Fibonacci", "Iterative Fibonacci in Python", "fibonacci"),
    ("Sieve", "Sieve of Eratosthenes", "sieve"),
    ("Quick Sort", "Implement Quick Sort", "quick"),
    ("Breadth-first search", "BFS graph traversal", "bfs"),
    ("Depth-first search", "DFS tree traversal", "dfs"),
    ("Palindrome", "Write a palindrome checker", "palindrome"),
    ("Anagram", "Test for anagrams", "anagram"),
    ("Sliding window", "Maximum sum sliding window", "window"),
    ("Coin Change", "Coin change DP in Python", "coins"),
    ("Knapsack", "Solve 0/1 knapsack", "knapsack"),
    ("Snake", "Write a simple snake game in HTML and JS", "snake"),
    ("Tic-Tac-Toe", "Create a tic-tac-toe game", "tic"),
    ("Calculator", "Build a calculator in HTML and JS", "calculator"),
    ("Todo app", "Write a todo app", "todo"),
    ("Landing page", "Build a landing page", "landing"),
    ("Custom project limit", "Build a multi-user video streaming app", "starter"),
]
MATH = [
    ("Exact fractions", "1/3+1/6", "math", "1/2"),
    ("Decimal accuracy", "0.1+0.2", "math", "3/10"),
    ("Method", "why?", "follow_up", "SymPy"),
    ("Precedence", "2+3*4", "math", "14"),
    ("Linear equation", "solve 2x+4=10", "math", "x = 3"),
    ("Derivative", "differentiate x^3", "math", "3*x**2"),
]
TRACKS = ("explore", "thought", "practice", "sleep")
ISOLATION = [(n.title(), n) for n in TRACKS] + [
    ("Curiosity coverage", "diversity"),
    ("Public envelope", "isolation"),
    ("Repeated greeting", "variety"),
]
GROUPS = {
    "chat_stress": CHAT,
    "dsa_coding": PROBLEMS,
    "math_logic": MATH,
    "isolation_diversity": ISOLATION,
}
PUBLIC = {"text", "messageId", "turnId", "conversationId", "status", "presence"}


def isolated_case(brain, key, trace):
    trace["intent"] = key
    if key in TRACKS:
        result = brain.autonomy.step(key)
        ok = result["outcome"] == "ok"
        if key == "practice":
            ok = ok and result["payload"]["verified"]
            trace["sandboxStatus"] = "passed" if ok else "failed"
        return f"{key} · {result['outcome']}", "" if ok else "No successful completion"
    if key == "diversity":
        picks = [brain.memory.pick(seed=i, now=10**13 + 60000 * i) for i in range(15)]
        titles = [p["norm"] for p in picks if p]
        domains = {p["domain"] for p in picks if p}
        ok = len(set(titles)) == 15 and len(domains) >= 6
        return (
            f"{len(set(titles))} distinct picks · {len(domains)} domains · {len(titles) - len(set(titles))} duplicates",
            "" if ok else "Insufficient diversity",
        )
    if key == "isolation":
        marker = uuid4().hex
        brain.events.emit("chemistry", {"privateMarker": marker})
        result = brain.send("Hey there", "public")
        ok = (
            set(result) == PUBLIC
            and marker not in json.dumps(result)
            and set(result["presence"]) == {"state", "mood"}
        )
        return result["text"], "" if ok else "Unexpected field or private event data"
    values = [brain.hear("hey bro", conversation_id="repeat") for _ in range(8)]
    return "\n".join(values), "" if all(
        a != b for a, b in zip(values, values[1:])
    ) else "Adjacent greetings match"


def quality(reply, last):
    prose = re.sub(r"```[\s\S]*?```|`[^`\n]*`", "", reply)
    if (
        not reply
        or "couldn’t finish this request" in reply
        or "could not verify that expression" in reply
    ):
        return "No usable reply"
    if LEAK.search(reply) or re.search(
        r"(?i)privateMarker|/api/dev|self_thoughts|dopamine\s*[:=]|scheduler\.ready",
        reply,
    ):
        return "Private event data in reply"
    if re.search(
        r"(?i)Turing completeness|JC Latham|Proper right and proper left|^\*\*Criticism|^\*\*(HTML|Python)\*\*",
        reply,
    ):
        return "Unrelated article"
    if DUPLICATE.search(prose) or re.search(
        r"\ufffd|[a-z]{25,}|[a-z][A-Z][a-z]{2,}[A-Z]", prose
    ):
        return "Possible repeated or malformed words"
    sentences = lambda s: {
        x.strip().casefold()
        for x in re.split(r"(?<=[.?!])\s+", s)
        if len(x.strip().split()) >= 4
    }
    if reply == last or sentences(prose) & sentences(last):
        return "Consecutive duplicate reply or sentence"
    return ""


def run_suite(suite, prompt=None, progress=None):
    groups = (
        {"custom": [("Custom prompt", prompt)]}
        if prompt is not None
        else GROUPS
        if suite == "all"
        else {suite: GROUPS[suite]}
    )
    total = sum(map(len, groups.values()))
    cases = []
    with (
        tempfile.TemporaryDirectory() as tmp,
        SyntheticLivingBrain(
            db=Path(tmp) / "bench.db", source_root=tmp, background=False, offline=True
        ) as brain,
    ):
        for group, rows in groups.items():
            last = ""
            for row in rows:
                started = time.perf_counter()
                name, text, *expected = row
                trace = {}
                reply = ""
                failure = ""
                try:
                    if group == "isolation_diversity":
                        reply, failure = isolated_case(brain, text, trace)
                    else:
                        result = brain.send(text, group, trace=trace)
                        reply = result["text"]
                        failure = quality(reply, last)
                        if group == "dsa_coding":
                            key = expected[0]
                            if trace.get("lesson") != key:
                                failure = "Incorrect coding lesson"
                            elif key in STARTERS:
                                if (
                                    trace.get("sandboxStatus") != "syntax passed"
                                    or STARTERS[key].render() not in reply
                                ):
                                    failure = "HTML or JavaScript verification missing. Check Node.js."
                            else:
                                lesson = LESSONS.get(key, SKELETON)
                                if (
                                    trace.get("checks") != len(lesson.tests)
                                    or "checks passed" not in reply
                                    or lesson.code not in reply
                                    or "Output `" + lesson.output + "`" not in reply
                                ):
                                    failure = (
                                        "Missing verified code or expected test output"
                                    )
                        elif expected:
                            if (
                                trace.get("intent") != expected[0]
                                or expected[1].lower() not in reply.lower()
                            ):
                                failure = (
                                    "Expected " + expected[0] + " with " + expected[1]
                                )
                            if expected[0] == "math" and reply != expected[1]:
                                failure = "Wrong exact result"
                        if trace.get("sandboxStatus") not in (
                            None,
                            "passed",
                            "syntax passed",
                        ):
                            failure = "Verification failed or unavailable"
                        if (
                            group == "chat_stress"
                            and len(reply) > 500
                            and trace.get("intent") != "coding"
                        ):
                            failure = "Unexpected long answer"
                        last = reply
                except Exception as exc:
                    failure = type(exc).__name__
                case = dict(
                    suite=group,
                    name=name,
                    prompt=text,
                    intent=trace.get("intent", "unknown"),
                    passed=not failure,
                    replyPreview=" ".join(reply.split())[:160],
                    reply=reply,
                    latencyMs=round((time.perf_counter() - started) * 1000, 1),
                    sandboxStatus=trace.get("sandboxStatus", "n/a"),
                    checks=trace.get("checks", 0),
                    failureReason=failure or None,
                )
                cases.append(case)
                if progress:
                    progress(case, len(cases), total)
    passed = sum(c["passed"] for c in cases)
    return dict(
        suite=suite, total=total, passed=passed, failed=total - passed, cases=cases
    )


class StressBench:
    """One private, fixed-command, disposable workload per developer window."""

    def __init__(self):
        import threading

        self.lock = threading.Lock()
        self.active = False
        self.run_id = None
        self.rows = []
        self.results = {}

    def start(self, mode, track):
        import threading
        from tests.stress_gauntlet import TRACKS
        from app.store import ROOT

        if track not in {"all", *TRACKS} or mode not in ("mock", "offline", "both"):
            raise ValueError()
        baseline = json.loads((ROOT / "qa/baseline-5.1.json").read_text())
        modes = ["offline", "mock"] if mode == "both" else [mode]
        with self.lock:
            if self.active:
                raise RuntimeError("Already running")
            self.active = True
            self.run_id = uuid4().hex
            self.baseline = baseline
            self.rows = []
            self.errors = []
            self.results = {}
            self.total = (
                sum(TRACKS.values()) if track == "all" else TRACKS[track]
            ) * len(modes)
            run = self.run_id
            self.track = track

        def supervise():
            from concurrent.futures import ThreadPoolExecutor

            try:
                with ThreadPoolExecutor(len(modes)) as pool:
                    list(pool.map(self.worker, modes))
            finally:
                with self.lock:
                    self.active = False

        threading.Thread(target=supervise, daemon=True).start()
        return {"runId": run, "total": self.total, "before": baseline}

    def worker(self, mode):
        import os, sys, subprocess, threading
        from app.store import ROOT

        keep = {
            "PATH",
            "LANG",
            "LC_ALL",
            "SYSTEMROOT",
            "CARGO_HOME",
            "RUSTUP_HOME",
            "RUSTUP_TOOLCHAIN",
            "BRAIN_DISABLE_RUST",
            "BRAIN_DISABLE_CPP",
            "VIRTUAL_ENV",
        }
        env = {k: v for k, v in os.environ.items() if k in keep}
        if os.name == "posix":
            env.setdefault("RUSTUP_HOME", os.path.expanduser("~/.rustup"))
        try:
            with subprocess.Popen(
                [
                    sys.executable,
                    "-B",
                    "-u",
                    "-m",
                    "tests.stress_gauntlet",
                    "--track",
                    self.track,
                    "--mode",
                    mode,
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                cwd=ROOT,
                env=env,
                encoding="utf8",
            ) as p:
                clock = threading.Timer(900, p.kill)
                clock.start()
                try:
                    for line in p.stdout:
                        item = json.loads(line)
                        with self.lock:
                            if "track" in item:
                                self.rows.append(item)
                            else:
                                self.results[mode] = item
                    if p.wait() or mode not in self.results:
                        raise RuntimeError("incomplete run")
                finally:
                    clock.cancel()
                    if p.poll() is None:
                        p.kill()
        except Exception as exc:
            with self.lock:
                self.errors.append(
                    mode
                    + " worker failed ("
                    + type(exc).__name__
                    + "). Check the QA dependencies and toolchains."
                )

    def get(self, run, after=0, full=False):
        with self.lock:
            if run != self.run_id:
                raise ValueError()
            rows = self.rows[after:]
            if not full:
                rows = [
                    {
                        k: v
                        for k, v in r.items()
                        if k not in ("burst", "requests", "inputHash", "outputHash")
                    }
                    for r in rows
                ]
            return dict(
                runId=run,
                rows=rows,
                total=self.total,
                finished=not self.active,
                errors=list(self.errors),
                results=self.results.copy(),
                before=self.baseline,
            )
