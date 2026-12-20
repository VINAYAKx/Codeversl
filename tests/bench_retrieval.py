"""Compare top-ten latency on reproducible synthetic data."""

from app.kernel import Kernel, norm
from app.store import Store, insert
from time import perf_counter
from tempfile import TemporaryDirectory
from pathlib import Path
from statistics import median
import json, math
from collections import Counter


def baseline(docs):
    # Original method when installed. Otherwise use the equivalent BM25 formula.
    corpus = [norm(x["title"] + " " + x["summary"]).split() for x in docs]
    try:
        from compatibility.reasoning_and_research_cortex import BM25

        scores = BM25(corpus).scores
    except ImportError:
        n = len(corpus)
        avg = sum(map(len, corpus)) / n
        tf = [Counter(x) for x in corpus]
        df = Counter(w for x in tf for w in x)

        def scores(words):
            terms = set(words)
            out = []
            for tokens, row in zip(corpus, tf):
                total = 0
                for word in terms:
                    f = row.get(word, 0)
                    if f:
                        total += (
                            math.log(1 + (n - df[word] + 0.5) / (df[word] + 0.5))
                            * 2.4
                            * f
                            / (f + 1.4 * (0.25 + 0.75 * len(tokens) / avg))
                        )
                out.append(total)
            return out

    def search(q):
        return [
            i
            for v, i in sorted(
                (-v, i) for i, v in enumerate(scores(q.split()), 1) if v > 0
            )[:10]
        ]

    return search


def bench(n):
    with TemporaryDirectory() as tmp, Store(Path(tmp) / "bench.db", fresh=True) as s:
        s.batch(
            [
                insert(
                    f"paper {i}",
                    f"field{i % 43} signal{i % 17} example data",
                    i % 12 + 1,
                    "synthetic",
                    ["example"],
                )
                for i in range(1, n + 1)
            ]
        )
        t = perf_counter()
        s.refresh()
        load = perf_counter() - t
        docs = list(s.graph.docs.values())
        legacy = baseline(docs)
        py = Kernel(docs, native=False)
        print(n, s.status["mode"], "snapshot_ms", round(load * 1000, 2))
        for q in ("field5", "signal3", "example data"):
            reference = legacy(q)
            paths = {
                "legacy": legacy,
                "python_index": lambda q: [i for i, _ in py.search(q)],
                "cpp_index": lambda q: [i for i, _ in s.graph.search(q)],
                "full_native": lambda q: [d["id"] for d in s.search(q, 10)],
            }
            assert s.status["mode"] == "NATIVE (Rust + C++)"
            out = {}
            for name, fn in paths.items():
                times = []
                for i in range(53):
                    t = perf_counter()
                    answer = fn(q)
                    ms = (perf_counter() - t) * 1000
                    assert len(answer) == 10 and answer == reference, (
                        name,
                        q,
                        answer,
                        reference,
                    )
                    if i >= 3:
                        times.append(ms)
                out[name] = [round(median(times), 4), round(sorted(times)[47], 4)]
            print(q, json.dumps(out))


if __name__ == "__main__":
    for size in (1000, 10000):
        bench(size)
