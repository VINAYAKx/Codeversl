"""Unprivileged background computation. No access to the database connection."""

import sys, json, hashlib, urllib.request, urllib.parse
from collections import defaultdict
from app.kernel import Kernel, norm
from app.fallback import noise
from app.store import tags
from app.sandbox import repair


def explore(item, online):
    if online:
        try:
            url = (
                "https://en.wikipedia.org/api/rest_v1/page/summary/"
                + urllib.parse.quote(item["title"].replace(" ", "_"), safe="")
            )
            with urllib.request.urlopen(
                urllib.request.Request(
                    url, headers={"User-Agent": "Codeversl/2 local learning client"}
                ),
                timeout=5,
            ) as r:
                x = json.loads(r.read(400000))
            if (
                x.get("type") != "disambiguation"
                and not noise(norm(x["title"]))
                and "may refer to" not in x["extract"][:300].lower()
            ):
                item = dict(item, summary=x["extract"][:5000], source=url)
        except (KeyError, ValueError, OSError):
            pass
    return dict(item, concepts=tags(item["title"], item["summary"]))


def idea(docs, used):
    idx = defaultdict(list)
    k = Kernel(docs)
    seen = {tuple(p) for p in used}
    for d in docs:
        if d["domain"]:
            for t in set(norm(" ".join(d["concepts"])).split()):
                if len(t) > 4:
                    idx[t].append(d)
    for w, group in sorted(idx.items(), key=lambda p: (len(p[1]), p[0])):
        if len(group) < 2:
            continue
        for i, a in enumerate(group):
            for b in group[i + 1 :]:
                if a["domain"] == b["domain"] or (a["id"], b["id"]) in seen:
                    continue
                path = k.bridge(a["id"], b["id"])
                if not path:
                    continue
                query = " ".join(
                    t for t in norm(a["title"] + " " + a["summary"]).split() if t != w
                )
                hits = k.search(query, 10)
                rank = next(
                    (i for i, (j, _) in enumerate(hits, 1) if j == b["id"]), None
                )
                return dict(
                    a=a["id"],
                    b=b["id"],
                    domainA=a["domain"],
                    domainB=b["domain"],
                    path=path,
                    shared=w,
                    hypothesis=f"Does {a['title']} retrieve {b['title']} in the top ten without the shared term “{w}”?",
                    observedRank=rank,
                    supported=rank is not None,
                )


def practice(n):
    from reasoning_and_research_cortex import verified

    x = 3 + n
    if n % 2:
        expr = f"({x}/3 + 0.1) * 30"
        value = str(verified(expr, Kernel()))
        if value != str(10 * x + 3):
            return
        code = f"def evaluate():\n    return {10 * x + 3}"
        kind = "exact arithmetic"
        test = f"assert evaluate()=={value}"
    else:
        code = f"def total(n):\n    return sum(range(1,n+1))"
        kind = "Python"
        test = f"assert total({x})=={x * (x + 1) // 2} and total(0)==0"
    result = repair(code, test)
    if result["status"] != "passed":
        return
    return dict(
        name=f"practice_{n}",
        kind=kind,
        code=code,
        check=test,
        verified=True,
        sha256=hashlib.sha256(code.encode()).hexdigest(),
    )


def main(job):
    t = job["track"]
    if t == "explore":
        return explore(job["pick"], job["online"])
    if t == "thought":
        return idea(job["docs"], job["used"])
    if t == "practice":
        return practice(job["n"])
    if t == "sleep":
        return dict(
            retained=job["episodes"],
            duplicates=job["duplicates"],
            coverage=job["coverage"],
        )
    raise ValueError()


if __name__ == "__main__":
    print(json.dumps(main(json.load(sys.stdin))))
