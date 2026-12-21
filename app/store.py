import json, hashlib, re, secrets, threading, time
from collections import Counter
from pathlib import Path
from app.core import Core
from app.kernel import Kernel, norm, ROOT
from app.fallback import noise

DOMAINS = []
WORDS = []
READINGS = []
for d, line in enumerate((ROOT / "schema/readings.txt").read_text().splitlines(), 1):
    name, keys, *lines = line.split("|")
    DOMAINS.append(name)
    WORDS.append(set(keys.split()))
    for item in lines:
        title, summary = item.split(":", 1)
        READINGS.append(
            dict(
                domain=d,
                title=title,
                summary=summary,
                norm=norm(title),
                source="Local reading",
            )
        )


def classify(title, summary):
    t = set(norm(title).split())
    s = set(norm(summary).split())
    scores = [4 * len(k & t) + len(k & s) for k in WORDS]
    return scores.index(max(scores)) + 1 if max(scores) else 0


def tags(title, summary):
    stop = set(
        "about after before often different across could through where which their these those between number other system from have more some when part most with that they this into such also used been were than same what while many".split()
    )
    return list(
        dict.fromkeys(
            w
            for w in norm(title + " " + summary).split()
            if len(w) >= 4 and w not in stop
        )
    )[:18]


def setting(k, v):
    return ["INSERT OR REPLACE INTO settings VALUES(?,?)", [k, json.dumps(v)]]


def insert(title, summary, domain, source, concepts):
    return [
        "INSERT INTO facts(title,summary,domain,source,concepts,quarantine) VALUES(?,?,?,?,?,?)",
        [
            title,
            summary,
            domain,
            source,
            json.dumps(concepts),
            "noise" if noise(norm(title)) else None,
        ],
    ]


class Store:
    def __init__(self, db=None, root=ROOT, fresh=False):
        self.lock = threading.RLock()
        self.core = Core(db or ROOT / "data/brain.db")
        self.query = self.core.query
        self.batch = self.core.batch
        try:
            if not fresh:
                self.migrate(Path(root))
            self.prepare_documents()
            self.refresh()
        except BaseException:
            self.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def close(self):
        self.core.close()

    def get(self, key, default=None):
        r = self.query("SELECT value FROM settings WHERE key=?", key)
        return json.loads(r[0][0]) if r else default

    def migrate(self, root):
        f = root / "brain_memory_state.json"
        s = root / "dynamic_skills.json"
        if not f.exists() and not s.exists():
            return
        raw = f.read_bytes()
        skills = s.read_bytes()
        digest = hashlib.sha256(raw + skills).hexdigest()
        old = self.get("import")
        if old:
            if old != digest and (old, digest) != (
                "53dd372695b22b2d0c4cd1881c141f7241640a6b40a67a34482be24a5dc7413f",
                "aad953580e20835f55e676fd8f0f09c99e15d8d55e38291f24f9c7001026e6ef",
            ):
                raise ValueError("Source changed. Use a separate --db profile.")
            return
        data = json.loads(raw)
        manifest = json.loads(skills)
        rows = [
            ["INSERT INTO imports VALUES(?,?)", [k, json.dumps(v)]]
            for k, v in data.items()
        ]
        rows.append(
            ["INSERT INTO imports VALUES(?,?)", ["dynamic_skills", skills.decode()]]
        )
        for title, v in data["world_knowledge_graph"].items():
            text = v["summary"]
            rows.append(
                insert(
                    title,
                    text,
                    classify(title, text),
                    v["source"],
                    v["concepts"] or tags(title, text),
                )
            )
        for v in data["episodic_memory"]:
            rows.append(
                [
                    "INSERT INTO episodes(speaker,body,detail) VALUES(?,?,?)",
                    [v["speaker"], v["text"], json.dumps(v)],
                ]
            )
        for w, v in data["lexicon"].items():
            rows.append(["INSERT INTO lexicon VALUES(?,?)", [w, json.dumps(v)]])
        for k, v in manifest.items():
            rows.append(
                [
                    "INSERT INTO skills VALUES(?,?,?,?)",
                    [
                        k,
                        v["code"],
                        "deprecated"
                        if k in ("curiosity_ranker_v7", "curiosity_ranker_v2")
                        else "unverified",
                        json.dumps(v),
                    ],
                ]
            )
        chem = {
            k: int(1000 * min(1, max(0, float(v))))
            for k, v in data["chemistry"].items()
            if k != "newborn"
        }
        rows.extend(
            [
                setting("chemistry", chem),
                setting("import", digest),
                setting("tried", list(map(norm, data["tried_topics"]))),
            ]
        )
        self.batch(rows)

    def refresh(self):
        with self.lock:
            rows = self.query(
                "SELECT id,title,summary,domain,source,concepts FROM facts WHERE deleted=0 AND quarantine IS NULL ORDER BY id"
            )
            self.graph = Kernel(
                [
                    dict(
                        id=i,
                        title=t,
                        summary=s,
                        domain=d,
                        source=u,
                        concepts=json.loads(c),
                    )
                    for i, t, s, d, u, c in rows
                ]
            )

    @property
    def status(self):
        r = self.core.info["engine"] == "Rust"
        c = bool(self.graph.lib)
        return dict(
            mode="NATIVE (Rust + C++)"
            if r and c
            else "FALLBACK (Python)"
            if not r and not c
            else "MIXED",
            rust="ACTIVE" if r else "FALLBACK",
            cpp="ACTIVE" if c else "FALLBACK",
        )

    def search(self, text, k=5):
        terms = norm(text).split()[:24]
        if not terms:
            return []
        with self.lock:
            ids = self.query(
                "SELECT f.id FROM fact_search JOIN facts f ON f.id=fact_search.rowid WHERE fact_search MATCH ? AND f.deleted=0 AND f.quarantine IS NULL ORDER BY rank LIMIT 40",
                " OR ".join('"' + w + '"' for w in terms),
            )
            g = self.graph
            scores = dict(g.search(text, 40))
            found = [g.docs[i] for (i,) in ids if i in g.docs]
            return sorted(
                found,
                key=lambda f: (norm(f["title"]) == norm(text), scores.get(f["id"], 0)),
                reverse=True,
            )[:k]

    def tick(self, kind):
        with self.lock:
            data = self.core.call(
                "tick", dict(state=self.get("chemistry", {}), kind=kind)
            )
            self.batch([setting("chemistry", data)])
            return data

    def pick(self, seed=None, now=None, lock=0, interval=60000, reserve=True, extra=()):
        with self.lock:
            history = self.query(
                "SELECT norm,domain,free FROM history ORDER BY id DESC"
            )
            keys = (
                set(self.get("tried", []))
                | {norm(t) for (t,) in self.query("SELECT title FROM facts")}
                | {h[0] for h in history}
            )
            candidates = []
            g = self.graph
            for item in [*READINGS, *extra]:
                title = item["title"]
                key = norm(title)
                if key in keys or noise(key):
                    continue
                if any(
                    max(g.similarity(key, t)[::2]) >= 0.45 for t, _, _ in history[:5]
                ):
                    continue
                hits = g.search(title, 4)
                cross = next(
                    (
                        s
                        for i, s in hits
                        if g.docs[i]["domain"] not in (0, item["domain"])
                    ),
                    0,
                )
                candidates.append(
                    dict(item, norm=key, bridge=0.12 * cross / (1 + cross))
                )
            now = now if now is not None else int(time.time() * 1000)
            cd = {
                str(i): t
                for i, t in self.query("SELECT domain,cooldown FROM domain_stats")
            }
            result = self.core.call(
                "rank",
                dict(
                    history=history,
                    lock=lock,
                    seed=secrets.randbits(63) if seed is None else seed,
                    now=now,
                    candidates=candidates,
                    cooldown=cd,
                ),
            )
            if result and reserve:
                d = result["domain"]
                expiry = (
                    now + 2 * interval
                    if any(h[1] == d for h in history[:4])
                    else cd.get(str(d), 0)
                )
                self.batch(
                    [
                        [
                            "INSERT INTO history(norm,domain,free,terms) VALUES(?,?,?,?)",
                            [
                                result["norm"],
                                d,
                                int(not lock),
                                json.dumps(result["terms"]),
                            ],
                        ],
                        [
                            "INSERT INTO domain_stats VALUES(?,1,?) ON CONFLICT(domain) DO UPDATE SET picks=picks+1,cooldown=excluded.cooldown",
                            [d, expiry],
                        ],
                    ]
                )
            return result

    def prepare_documents(self):
        self.batch(
            [
                [
                    "CREATE VIRTUAL TABLE IF NOT EXISTS chapter_index USING fts5(cid UNINDEXED,turn UNINDEXED,part UNINDEXED,body)",
                    [],
                ]
            ]
        )

    def index_document(self, cid, turn, text):
        rows = []
        start = 0
        while start < len(text):
            end = min(start + 1900, len(text))
            if end < len(text):
                boundary = text.rfind(" ", start + 1550, end)
                if boundary > start:
                    end = boundary + 1
            rows.append(
                [
                    "INSERT INTO chapter_index(cid,turn,part,body) VALUES (?,?,?,?)",
                    [cid, turn, len(rows), text[start:end]],
                ]
            )
            if end == len(text):
                break
            start = end - 135
        return rows

    def excerpts(self, cid, text):
        stop = set(
            "from chapter what which when with that about have then this there into same does more tell after they would their should could give only explain from both".split()
        )
        keys = set(t for t in norm(text).split()[:80] if len(t) > 3 and t not in stop)
        if not keys:
            return []
        hits = self.query(
            """SELECT part,body FROM chapter_index WHERE cid=? AND chapter_index MATCH ?
                      ORDER BY rank,rowid DESC LIMIT 36""",
            cid,
            " OR ".join('"' + t + '"' for t in sorted(keys)[:16]),
        )
        scored = {}
        for part, chunk in hits:
            sentences = re.split(r"(?<=[.!?])\s+|\n+", chunk)
            for sentence in sentences[int(part > 0) :]:
                if sentence and sentence[-1] not in ".!?" and len(sentences) > 1:
                    continue
                words = set(norm(sentence).split())
                common = words & keys
                if not common or len(sentence) < 12:
                    continue
                if (
                    len(common) == 1
                    and len(keys) > 3
                    and not (
                        common
                        - set(
                            "heat work positive derivative data change inputs tax".split()
                        )
                    )
                ):
                    continue
                scored[sentence[:420]] = (
                    len(common) * 3
                    + 2 * bool(re.search(r"\d", sentence))
                    + len(common) / max(len(words), 1)
                )
        return sorted(scored, key=scored.get, reverse=True)[:4]
