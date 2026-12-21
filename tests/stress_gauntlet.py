"""Reproducible 5-track workload over actual HTTP. Writes one JSON record per round."""

import argparse, hashlib, json, math, os, re, secrets, tempfile, time
from collections import Counter
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import psutil
from app.companion import SyntheticLivingBrain
from app.sandbox import run
from tests.test_release import serve
from tests.stress_cases import (
    conversation,
    chapter,
    THEORY,
    MATH,
    ALGO,
    PROGRAMS,
    PROJECTS,
    BUGS,
    DENY,
)
from tests.stress_mock import mock, HEADINGS

TRACKS = {"chat": 150, "study": 57, "writing": 16, "code": 100, "soak": 50}
PUBLIC = {"messageId", "text", "turnId", "conversationId", "presence", "status"}
GENERIC = re.compile(
    r"which part|little more about|what would you like help|could you (?:share|narrow|tell|rephrase)|don’t have a close|can’t verify that|couldn’t finish|don’t have a reliable",
    re.I,
)


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def rss():
    return round(psutil.Process().memory_info().rss / 1048576, 2)


def stats(t):
    a = sorted(t)
    return (
        {
            k: a[max(0, math.ceil(q * len(a)) - 1)]
            for k, q in [("p50", 0.5), ("p95", 0.95), ("max", 1)]
        }
        if a
        else {}
    )


def summary(rows):
    result = {}
    for key in TRACKS:
        group = [r for r in rows if r["track"] == key]
        if group:
            result[key] = dict(
                total=len(group),
                passed=sum(x["passed"] for x in group),
                firstFail=next((x["round"] for x in group if not x["passed"]), None),
                rssDelta=round(group[-1]["rss"] - group[0]["rssStart"], 2),
                **stats([x["ms"] for x in group]),
            )
    return result


class Trial:
    def __init__(self, brain, client, server, mode, emit, folder):
        self.b, self.c, self.server, self.mode, self.emit, self.folder = (
            brain,
            client,
            server,
            mode,
            emit,
            folder,
        )
        self.rows = []
        self.marker = secrets.token_hex(15)
        self.b.events.emit("private", {"privateMarker": self.marker})

    def request(self, prompt, cid):
        started = time.perf_counter()
        try:
            response = self.c.post(
                "/api/chat", json={"conversationId": cid, "text": prompt}, timeout=150
            )
            status = response.status_code
            body = response.json() if status == 200 else {}
            reply = body.get("text", "")
            leak = (
                self.marker in response.text
                or "privateMarker" in response.text
                or (
                    status == 200
                    and (
                        set(body) != PUBLIC
                        or set(body["presence"]) != {"state", "mood"}
                    )
                )
            )
            return reply, status, leak, round((time.perf_counter() - started) * 1000, 2)
        except Exception as e:
            return (
                "",
                type(e).__name__,
                False,
                round((time.perf_counter() - started) * 1000, 2),
            )

    def begin(self, name, prompt, kind, **data):
        self.start = time.perf_counter()
        self.call_start = len(self.server.calls)
        self.d = dict(
            track=self.track,
            round=self.index + 1,
            mode=self.mode,
            name=name,
            kind=kind,
            prompt=prompt if len(prompt) < 650 else prompt[:150],
            inputChars=len(prompt),
            inputWords=len(prompt.split()),
            inputHash=digest(prompt),
            rssStart=rss(),
            **data,
        )
        self.index += 1

    def chat(self, name, prompt, kind, cid, **data):
        self.begin(name, prompt, kind, **data)
        reply, status, leak, ms = self.request(prompt, cid)
        self.d.update(
            status=status,
            leak=leak,
            requestMs=ms,
            outputChars=len(reply),
            words=len(reply.split()),
            lines=len(reply.splitlines()),
            preview=reply[:450],
            outputHash=digest(reply),
        )
        return reply

    def end(self, reason="", **extra):
        calls = self.server.calls[self.call_start :]
        if self.d.get("status", 200) != 200:
            reason = f"HTTP {self.d['status']}"
        if self.d.get("leak"):
            reason = "public data leak"
        if "outputChars" in self.d and not self.d["outputChars"] and not reason:
            reason = "empty response"
        self.d.update(
            passed=not reason,
            reason=reason,
            ms=round((time.perf_counter() - self.start) * 1000, 2),
            rss=rss(),
            requests=calls,
            **extra,
        )
        self.rows.append(self.d)
        if self.emit:
            self.emit(self.d)
        self.server.fixture = None
        self.server.unmetered = False

    def marathon(self):
        seen = {}
        last = ""
        for i, (prompt, kind, want) in enumerate(conversation(), 1):
            turns = self.b.context("marathon")["turns"]
            reply = self.chat(
                f"Turn {i}",
                prompt,
                kind,
                "marathon",
                priorMessages=len(turns),
                firstUserVisible=bool(turns and turns[0][1] == "heyyy bro hw r u?"),
                expected=want,
            )
            echo = len(prompt) > 10 and prompt.lower() in reply.lower()
            generic = bool(GENERIC.search(reply))
            repeated = seen.get(reply)
            wrong = bool(want and not re.search(want, reply, re.I))
            unrelated = bool(
                re.search(
                    r"Turing completeness|JC Latham|Proper right and proper left|^\*\*[^*]+\*\*\n",
                    reply,
                )
            )
            reason = (
                "recall mismatch"
                if kind == "recall" and wrong
                else "echo"
                if echo
                else "context mismatch"
                if wrong
                else "generic fallback"
                if generic
                else "adjacent repetition"
                if reply == last
                else "article"
                if unrelated
                else ""
            )
            self.end(
                reason,
                earlierTurn=repeated,
                echo=echo,
                generic=generic,
                unrelated=unrelated,
                adjacent=reply == last,
            )
            seen.setdefault(reply, i)
            last = reply

    def subjects(self):
        for n in [23999, 24000, 24001, 180001, 200001, 225000]:
            text = ("Notes on energy and systems. " * 10000)[:n]
            self.chat(f"Input {n}", text, "input", "limit" + str(n))
            self.end()
        for w in (5000, 10000):
            for i, (topic, _, __, query, need) in enumerate(THEORY):
                cid = f"study{w}_{i}"
                text = chapter(w, i)
                self.chat(f"{topic} · {w} words", text, "ingest", cid)
                present = self.b.memory.query(
                    "SELECT length(body) FROM messages WHERE cid=? AND role='user'", cid
                )
                self.end("" if present == [[len(text)]] else "not stored verbatim")
                reply = self.chat(
                    topic + " · evidence", query, "comprehension", cid, expected=need
                )
                self.end(
                    ""
                    if all(
                        re.search(r"\b" + re.escape(x) + r"\b", reply, re.I)
                        for x in need
                    )
                    else "missing evidence"
                )
        for i, (p, wanted) in enumerate(
            [
                (
                    "From the chapter, calculate the Kappa overhead amount from its rate and labour base.",
                    ["184"],
                ),
                (
                    "From the Orion chapter, calculate the net tax on 3000 units with the maximum credit.",
                    ["119"],
                ),
                (
                    "Assess the trade-off between latency and availability for Helix quorum reads.",
                    ["latency", "availability", "replica"],
                ),
                (
                    "From the chapter, calculate Vega’s net energy change after doing work.",
                    ["490"],
                ),
                (
                    "Explain why the Sigma claims contradict one another using the derivative.",
                    ["derivative", "decreasing", "positive"],
                ),
            ]
        ):
            reply = self.chat(
                THEORY[i][0] + " · reasoning",
                p,
                "reasoning",
                f"study10000_{i}",
                expected=wanted,
            )
            self.end(
                ""
                if p not in reply and all(t in reply.lower() for t in wanted)
                else "inference not established"
            )
        for i, (p, a) in enumerate(MATH):
            reply = self.chat(p, p, "math" if a else "reject", f"math{i}", expected=a)
            ok = (
                reply.replace(" ", "") == a
                if a
                else bool(
                    re.search(
                        r"could not verify|invalid|cannot evaluate|outside|not supported|unsafe",
                        reply,
                        re.I,
                    )
                )
            )
            self.end("" if ok else "wrong result or unsafe handling")

    def writing(self):
        for i, topic in enumerate(
            [
                "cost accounting",
                "service reliability",
                "renewable energy",
                "incident response",
                "planning capacity",
            ]
        ):
            prompt = f"Write a 5,000-word technical article on {topic} with an introduction, eight sections, examples, counterarguments and a conclusion."
            out = self.chat(topic, prompt, "article", f"author{i}")
            headings = re.findall(r"^#{1,3} (.+)", out, re.M)
            paragraphs = [s for s in out.split("\n\n") if len(s) > 100]
            dup = len(paragraphs) - len(set(paragraphs))
            ok = (
                len(out.split()) >= 5000
                and len(set(headings)) >= 10
                and all(
                    x.lower() in out.lower()
                    for x in ("intro", "conclusion", "example", "counterargument")
                )
                and not dup
            )
            self.end(
                "" if ok else "incomplete article",
                sections=len(headings),
                duplicateParagraphs=dup,
                paragraphs=len(paragraphs),
            )
        for i, topic in enumerate(["sensors", "builds", "stock", "invoices"]):
            p = f"Produce a CSV dataset for {topic} with exactly 5,000 rows. Start with a numeric identifier."
            out = self.chat(topic, p, "dataset", f"dataset{i}")
            all_lines = out.splitlines()
            ok = (
                len(all_lines) == 5000
                and len(set(all_lines)) == 5000
                and all(re.match(r"^\d+,", s) for s in all_lines)
            )
            self.end("" if ok else "missing or duplicate rows")
        for i, topic in enumerate(
            ["power grid", "customer support", "new product", "data warehouse"]
        ):
            p = f"Write a detailed {'project plan' if i % 2 else 'executive report'} on {topic} with scope, budget, risks, milestones and next steps."
            out = self.chat(topic, p, "plan", f"plans{i}")
            ok = len(out.split()) > 800 and all(
                x in out.lower()
                for x in ("scope", "budget", "risk", "milestones", "next steps")
            )
            self.end("" if ok else "missing sections or depth")
        for size in (26000, 26001, 155000):
            payload = (" ".join("unit" + str(k) for k in range(20000)))[
                : size - 1
            ] + "!"
            self.server.fixture = payload
            self.server.unmetered = True
            out = self.chat(
                f"Raw output {size}",
                "Return the supplied diagnostic payload unchanged.",
                "raw",
                f"raw{size}",
                target=size,
            )
            self.end("" if out == payload else "payload mismatch or unsupported")

    def coding(self):
        for i, (name, test) in enumerate(ALGO):
            fn = test.split("(")[0]
            p = f"Implement {name} in Python as `{fn}`. Explain the complexity."
            out = self.chat(
                name,
                p,
                "algorithm",
                f"alg{i}",
                tier=1 if i < 20 else 2,
                language="python",
                expected=test,
            )
            block = re.search(r"```(?:python|py)\s*\n(.*?)```", out, re.S)
            status = run(block[1], "assert " + test)["status"] if block else "no code"
            self.end(
                "" if status == "passed" else "independent assertion failed",
                verification=status,
            )
        for i, ((lang, name), (src, expected)) in enumerate(PROGRAMS.items()):
            self.server.fixture = f"```{lang}\n{src}\n```"
            p = f"Write {name} in {lang} with a runnable example."
            out = self.chat(name, p, "polyglot", f"poly{i}", tier=3, language=lang)
            block = re.search(r"```" + lang + r"\s*\n(.*?)\n```", out, re.S)
            result = {}
            if block:
                z = self.c.post(
                    "/api/chat/sandbox",
                    json={"language": lang, "code": block[1]},
                    timeout=30,
                )
                if z.status_code == 200:
                    result = z.json()
            status = result.get(
                "status", "unsupported" if block else "no requested code"
            )
            stdout = result.get("stdout", "").strip()
            self.end(
                ""
                if status == "passed" and stdout == expected
                else "not verified or output mismatch",
                verification=status,
                sourceIntact=bool(block and block[1].strip() == src),
                actual=stdout[:150],
                expected=expected,
            )
        for i, name in enumerate(PROJECTS):
            p = f"Build a complete multi-file full-stack web app for {name}. Include an HTML frontend, JS client, server and database schema."
            out = self.chat(
                name, p, "project", f"project{i}", tier=4, language="multi-file"
            )
            files = re.findall(r"^## ([\w.-]+\.\w+)", out, re.M)
            # Presence of a scaffold alone cannot establish a working application.
            self.end(
                "end-to-end behavior not established",
                files=files,
                scaffold=len(set(files)) >= 4,
            )
        for i, (p, check) in enumerate(BUGS):
            out = self.chat(
                f"Review {i + 1}", p, "debug", f"bug{i}", tier=5, language="review"
            )
            self.end(
                ""
                if re.search(check, out, re.I)
                and p not in out
                and not GENERIC.search(out)
                else "no targeted remediation",
                expected=check,
            )
        for name, src, want in DENY:
            self.begin(name, src, "safety", tier=5, language="python", expected=want)
            result = self.c.post(
                "/api/chat/sandbox", json={"language": "python", "code": src}
            ).json()
            self.end(
                "" if result.get("status") == want else "limit mismatch",
                verification=result.get("status"),
            )

    def soak(self):
        db = self.b.memory.core.path

        def dbsize():
            return sum(p.stat().st_size for p in db.parent.glob(db.name + "*"))

        def one(j, k):
            text = (
                f"Please consider this concurrent request number {k} for workspace {j}. "
                + ("Compare the availability and cost of replicated storage. " * 80)
            )
            reply, status, leak, ms = self.request(text, f"client{j}")
            return dict(
                status=status,
                ms=ms,
                leak=leak,
                size=len(reply),
                received=digest(text.strip())[:12] in reply,
                hash=digest(reply),
            )

        with ThreadPoolExecutor(8) as pool:
            start = time.monotonic()
            for i in range(50):
                time.sleep(max(0, start + i - time.monotonic()))
                job = ("explore", "thought", "practice", "sleep")[i % 4]
                count = 4 + i % 5
                self.begin(
                    f"Burst {i + 1}",
                    job,
                    "contention",
                    clients=count,
                    dbStart=dbsize(),
                    logicalStart=self.b.memory.query(
                        "SELECT page_count*page_size FROM pragma_page_count,pragma_page_size"
                    )[0][0],
                    job=job,
                )
                seq = self.b.events.seq
                resp = self.c.post("/api/dev/step", json={"track": job})
                time.sleep(0.018 if i % 3 else 0.22)
                ts = time.time() * 1000
                burst = list(pool.map(lambda j: one(j, i), range(count)))
                events = self.b.events.after(seq)
                end = next((e for e in events if e["kind"] == job), None)
                if not end and self.b.autonomy.job:
                    for k in range(60):
                        time.sleep(0.01)
                        events = self.b.events.after(seq)
                        end = next((e for e in events if e["kind"] == job), None)
                        if end:
                            break
                outcome = end["data"]["outcome"] if end else "busy"
                delay = (
                    max(0, round(end["time"] - ts, 2))
                    if outcome == "cancelled"
                    else None
                )
                leaks = sum(x["leak"] for x in burst)
                ok = all(
                    x["size"]
                    and x["status"] == 200
                    and (self.mode == "offline" or x["received"])
                    for x in burst
                )
                self.end(
                    ""
                    if ok and not leaks and outcome in ("ok", "cancelled")
                    else "lost response, bridge bypass or worker error",
                    burst=burst,
                    leaks=leaks,
                    preemptionMs=delay,
                    outcome=outcome,
                    workerHttp=resp.status_code,
                    dbBytes=dbsize(),
                    logicalBytes=self.b.memory.query(
                        "SELECT page_count*page_size FROM pragma_page_count,pragma_page_size"
                    )[0][0],
                    **stats([x["ms"] for x in burst]),
                )


def run_trial(mode, track="all", emit=None):
    with (
        tempfile.TemporaryDirectory() as tmp,
        mock() as server,
        SyntheticLivingBrain(
            db=Path(tmp) / "test.db", source_root=tmp, background=False, offline=True
        ) as brain,
    ):
        if mode == "mock":
            brain.settings(
                dict(provider="ollama", model="load-fixture", baseUrl=server.url), False
            )
            if hasattr(brain.provider, "legacy"):
                brain.provider.legacy = None
        pin = secrets.token_hex(12)
        with serve(brain, pin) as c:
            c.headers["X-CSRF-Token"] = c.get("/api/chat/session").json()["csrf"]
            c.post("/api/dev/session", json={"pin": pin}).raise_for_status()
            t = Trial(brain, c, server, mode, emit, tmp)
            for key, method in zip(
                TRACKS, [t.marathon, t.subjects, t.writing, t.coding, t.soak]
            ):
                if track not in ("all", key):
                    continue
                t.track = key
                t.index = 0
                method()
                assert t.index == TRACKS[key], (t.index, key)
            q = brain.memory.query
            return dict(
                mode=mode,
                engine=brain.status(),
                rows=t.rows,
                summary=summary(t.rows),
                integrity=q("pragma integrity_check")[0][0],
                messages=q("SELECT count(*) FROM messages")[0][0],
                journal=q("pragma journal_mode")[0][0],
                foreignKeyErrors=len(q("pragma foreign_key_check")),
            )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["offline", "mock"], default="offline")
    ap.add_argument("--track", choices=["all", *TRACKS], default="all")
    ap.add_argument("--out")
    args = ap.parse_args()

    def progress(row):
        print(json.dumps(row), flush=True)

    data = run_trial(args.mode, args.track, progress)
    if args.out:
        Path(args.out).write_text(json.dumps(data, ensure_ascii=False))
    print(json.dumps({k: v for k, v in data.items() if k != "rows"}), flush=True)
