"""Portable reference process for the private core protocol."""

import json, sys, time, threading, queue, sqlite3, os
from app.kernel import sim, ROOT


def noise(t):
    return (
        t.startswith(("list of ", "lists of "))
        or "disambiguation" in t
        or "discograph" in t
        or " season " in (" " + t + " ")
        and "transaction" in t
    )


def rank(a):
    hist = a["history"]
    rng = a["seed"]
    best = None
    for c in a["candidates"]:
        d = c["domain"]
        title = c["norm"]
        if (
            noise(title)
            or not 1 <= d <= 12
            or a["lock"]
            and d != a["lock"]
            or a["cooldown"].get(str(d), 0) > a["now"]
        ):
            continue
        if sum(h[1] == d for h in hist[:4]) >= 2:
            continue
        if not a["lock"]:
            prev = [h[1] for h in hist if h[2]][:14]
            if any(
                len(set(prev[: i + 1] + [d])) + 13 - i < 6 for i in range(len(prev))
            ):
                continue
        similarity = max((max(sim(title, h[0])[::2]) for h in hist), default=0)
        if similarity >= 0.45:
            continue
        rng = (rng * 6364136223846793005 + 1) % (2**64)
        terms = dict(
            OptimalNovelty=1 - abs(similarity - 0.18),
            DomainScarcity=1 / (1 + sum(h[1] == d for h in hist)),
            CrossDomainBridge=c.get("bridge", 0),
            HabituationPenalty=sum(
                0.8**i for i, h in enumerate(hist[:15]) if h[1] == d
            ),
            SemanticRepetitionPenalty=similarity,
            FreeWillJitter=(rng >> 32) / 2**32 * 0.1 - 0.05,
        )
        x, y, z, h, s, j = terms.values()
        score = x + y + z - h - s + j
        if best is None or score > best["score"]:
            best = dict(c, terms=terms, score=score)
    return best


def tick(a):
    s = a["state"].copy()
    delta = {
        "chat": [15, 6, 16, -10, 8],
        "reward": [35, 9, 1, -4, 16],
        "sleep": [-35, 50, 5, -180, -1000],
    }.get(a["kind"], [-4, 1, -2, 6, 18])
    for k, n in zip(
        ("dopamine", "serotonin", "oxytocin", "cortisol", "adenosine"), delta
    ):
        s[k] = min(1000, max(100 if k == "adenosine" else 0, s.get(k, 500) + n))
    s["sleep_due"] = s["adenosine"] >= 750
    return s


def serve(path):
    owner = open(path + ".owner", "a+b")
    if os.name == "nt":
        import msvcrt

        msvcrt.locking(owner.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl

        fcntl.flock(owner, fcntl.LOCK_EX | fcntl.LOCK_NB)
    db = sqlite3.connect(path)
    db.executescript((ROOT / "schema/init.sql").read_text())
    period = 60
    due = time.monotonic() + period
    paused = True
    q = queue.Queue(16)

    def read():
        with os.fdopen(os.dup(0), encoding="utf-8") as f:
            for line in f:
                q.put(line)
            q.put(None)

    threading.Thread(target=read, daemon=True).start()
    while True:
        try:
            line = q.get(timeout=0.025)
        except queue.Empty:
            line = ""
        if line is None:
            break
        if line:
            req = json.loads(line)
            op = req["op"]
            arg = req["arg"]
            try:
                if op == "hello":
                    result = dict(engine="Python", wal=True, fts5=True, v=1)
                elif op == "query":
                    result = db.execute(*arg).fetchall()
                elif op == "batch":
                    with db:
                        db.execute("BEGIN IMMEDIATE")
                        for statement in arg:
                            db.execute(*statement)
                    result = len(arg)
                elif op == "clock":
                    paused = arg["paused"] or arg["active"]
                    period = max(0.1, arg["ms"] / 1000)
                    due = time.monotonic() + period
                    result = True
                elif op == "rank":
                    result = rank(arg)
                elif op == "tick":
                    result = tick(arg)
                else:
                    raise ValueError("Unsupported request")
                print(json.dumps(dict(id=req["id"], result=result)), flush=True)
            except Exception as e:
                print(json.dumps(dict(id=req["id"], error=str(e))), flush=True)
        if not paused and time.monotonic() >= due:
            print('{"event":"ready"}', flush=True)
            due = time.monotonic() + period
    db.close()
    owner.close()


if __name__ == "__main__":
    serve(sys.argv[1])
