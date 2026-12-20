"""Independent native / reference compute paths. Seal snapshots after construction."""

import ctypes as c, re, sys, os, math, weakref, heapq, statistics, ast, unicodedata
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIB = (
    ROOT
    / "engines_cpp/build"
    / ("brain_kernel.dll" if sys.platform == "win32" else "libbrain_kernel.so")
)


def norm(s):
    return " ".join(
        re.findall(r"[^\W_]+(?:\+\+|#)?", unicodedata.normalize("NFKC", s).casefold())
    )


def jac(a, b):
    return len(a & b) / max(1, len(a | b))


def mag(a):
    return math.sqrt(sum(x * x for x in a.values()))


def sim(a, b):
    x, y = Counter(a.split()), Counter(b.split())

    def grams(s):
        return {s[i : i + 3] for i in range(len(s) - 2)}

    return (
        jac(x.keys(), y.keys()),
        sum(x[w] * y[w] for w in x) / max(1, mag(x) * mag(y)),
        jac(grams(a), grams(b)),
    )


def exact(text):
    def visit(n):
        if isinstance(n, ast.Constant) and type(n.value) in (float, int):
            return Fraction(ast.get_source_segment(text, n))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.UAdd, ast.USub)):
            return visit(n.operand) * (-1 if isinstance(n.op, ast.USub) else 1)
        if not isinstance(n, ast.BinOp):
            raise ValueError()
        a, b = visit(n.left), visit(n.right)
        if isinstance(n.op, ast.Pow) and b.denominator == 1 and abs(b) <= 4096:
            if (
                max(a.numerator.bit_length(), a.denominator.bit_length()) * abs(b)
                > 32768
            ):
                raise ValueError()
            out = a ** int(b)
        elif isinstance(n.op, ast.Add):
            out = a + b
        elif isinstance(n.op, ast.Sub):
            out = a - b
        elif isinstance(n.op, ast.Mult):
            out = a * b
        elif isinstance(n.op, ast.Div):
            out = a / b
        else:
            raise ValueError()
        if max(out.numerator.bit_length(), out.denominator.bit_length()) > 13500:
            raise ValueError()
        return out

    return visit(ast.parse(text, mode="eval").body)


class Hit(c.Structure):
    _fields_ = [("id", c.c_int64), ("score", c.c_double)]


P, I, S, L, D = c.c_void_p, c.c_int, c.c_char_p, c.c_int64, c.c_double


def check(n):
    if n < 0:
        raise ValueError("Invalid input or numeric limit")
    return n


def library():
    lib = c.CDLL(str(LIB))
    for name, args in {
        "create": [],
        "destroy": [P],
        "add": [P, L, I, S, S],
        "search": [P, S, P, I],
        "bridge": [P, L, L, P, I],
        "compute": [S, P, I],
        "stats": [P, I, P],
        "similarity": [S, S, P],
        "matmul": [P, P, I, I, I, P],
    }.items():
        fn = getattr(lib, "bk_" + name)
        fn.argtypes = args
        fn.restype = P if name == "create" else None if name == "destroy" else I
    if lib.bk_version() != 1:
        raise ValueError()
    return lib


class Kernel:
    def __init__(self, docs=(), native=True):
        self.docs = {d["id"]: d for d in docs}
        self.lib = None
        if native and os.getenv("BRAIN_DISABLE_CPP") != "1":
            try:
                lib = library()
                p = lib.bk_create()
                if not p:
                    raise ValueError()
                self.release = weakref.finalize(self, lib.bk_destroy, p)
                for i, d in self.docs.items():
                    check(
                        lib.bk_add(
                            p,
                            i,
                            d["domain"],
                            norm(d["title"] + " " + d["summary"]).encode(),
                            norm(" ".join(d["concepts"])).encode(),
                        )
                    )
                self.lib = lib
                self.p = p
                if self.compute("1/2") != Fraction(1, 2):
                    raise ValueError()
                return
            except (AttributeError, OSError, ValueError):
                self.lib = None
        self.idx = defaultdict(list)
        self.links = defaultdict(list)
        self.tags = {}
        self.meta = {}
        for i, d in self.docs.items():
            f = Counter(norm(d["title"] + " " + d["summary"]).split())
            self.meta[i] = (sum(f.values()), mag(f))
            for w, n in f.items():
                self.idx[w].append((i, n))
            self.tags[i] = set(norm(" ".join(d["concepts"])).split())
            for w in self.tags[i]:
                self.links[w].append(i)
        self.avg = max(
            1, sum(v[0] for v in self.meta.values()) / max(1, len(self.docs))
        )

    def search(self, q, k=10):
        q = norm(q)
        if not 0 < k <= 10000:
            raise ValueError()
        if self.lib:
            hits = (Hit * k)()
            n = check(self.lib.bk_search(self.p, q.encode(), hits, k))
            return [(h.id, h.score) for h in hits[:n]]
        f = Counter(q.split())
        s = defaultdict(float)
        m = mag(f)
        for w, cnt in f.items():
            rows = self.idx.get(w, ())
            idf = math.log(1 + (len(self.docs) - len(rows) + 0.5) / (len(rows) + 0.5))
            for i, n in rows:
                length, r = self.meta[i]
                s[i] += idf * n * 2.4 / (
                    n + 1.4 * (0.25 + 0.75 * length / self.avg)
                ) + 0.15 * n * cnt / (r * m)
        return heapq.nsmallest(k, s.items(), key=lambda x: (-x[1], x[0]))

    def bridge(self, a, b):
        if self.lib:
            ids = (L * len(self.docs))()
            return list(ids[: check(self.lib.bk_bridge(self.p, a, b, ids, len(ids)))])
        if (
            not self.docs[a]["domain"]
            or not self.docs[b]["domain"]
            or self.docs[a]["domain"] == self.docs[b]["domain"]
        ):
            return []
        q = [(0, a, [a])]
        dist = {a: 0}
        while q:
            cost, u, path = heapq.heappop(q)
            if u == b:
                return path
            if cost > dist[u]:
                continue
            for w in self.tags[u]:
                links = self.links[w]
                new = cost + math.log1p(len(links))
                for v in links:
                    if new < dist.get(v, math.inf):
                        dist[v] = new
                        heapq.heappush(q, (new, v, path + [v]))
        return []

    def similarity(self, a, b):
        a, b = norm(a), norm(b)
        if not self.lib:
            return sim(a, b)
        out = (D * 3)()
        check(self.lib.bk_similarity(a.encode(), b.encode(), out))
        return tuple(out)

    def compute(self, s):
        if (
            len(s) > 400
            or not re.fullmatch(r"[0-9.+*/^()\s-]+", s)
            or re.search(r"[\d.]\s+[\d.]", s)
        ):
            raise ValueError()
        s = "".join(s.split()).replace("**", "^")
        try:
            if not self.lib:
                return exact(s.replace("^", "**"))
            buf = c.create_string_buffer(12000)
            check(self.lib.bk_compute(s.encode(), buf, len(buf)))
            return Fraction(buf.value.decode())
        except (SyntaxError, ArithmeticError, RecursionError) as e:
            raise ValueError("Invalid expression") from e

    def stats(self, x):
        if not x or not all(map(math.isfinite, x)):
            raise ValueError()
        if not self.lib:
            return statistics.mean(x), statistics.pvariance(x)
        out = (D * 2)()
        check(self.lib.bk_stats((D * len(x))(*x), len(x), out))
        return tuple(out)

    def matmul(self, a, b):
        m, k, n = len(a), len(b), len(b[0]) if b else 0
        if (
            not m * k * n
            or m * k * n > 16000000
            or max(m, k, n) > 4096
            or any(len(x) != k for x in a)
            or any(len(x) != n for x in b)
            or not all(math.isfinite(v) for row in a + b for v in row)
        ):
            raise ValueError()
        if not self.lib:
            return [[sum(x * y for x, y in zip(r, col)) for col in zip(*b)] for r in a]

        def buf(t):
            return (D * (len(t) * len(t[0])))(*(v for r in t for v in r))

        out = (D * (m * n))()
        check(self.lib.bk_matmul(buf(a), buf(b), m, k, n, out))
        return [list(out[i * n : i * n + n]) for i in range(m)]
