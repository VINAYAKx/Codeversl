import os, unittest, tempfile
from unittest.mock import patch
from pathlib import Path
from collections import Counter
from fractions import Fraction
from app.kernel import Kernel, LIB, ROOT
from app.store import Store
from app.core import BIN


class CoreTests(unittest.TestCase):
    def test_compute(self):
        for native in (False, True):
            k = Kernel(native=native)
            self.assertEqual(bool(k.lib), native and LIB.exists())
            self.assertEqual(k.compute("1/3+0.1"), Fraction(13, 30))
            self.assertEqual(k.compute("2**-3"), Fraction(1, 8))
            for invalid in ["2^99999", "1/0", "eval(2)"]:
                with self.assertRaises(ValueError):
                    k.compute(invalid)
            self.assertEqual(k.matmul([[1, 2]], [[2], [3]]), [[8]])
            self.assertEqual(k.stats([1, 3]), (2, 1))

    def test_engines(self):
        ref = None
        for r, c in ((1, 1), (1, 0), (0, 1), (0, 0)):
            with (
                tempfile.TemporaryDirectory() as tmp,
                patch.dict(
                    os.environ,
                    {"BRAIN_DISABLE_RUST": str(1 - r), "BRAIN_DISABLE_CPP": str(1 - c)},
                ),
            ):
                p = Path(tmp) / "test.db"
                with Store(p) as s:
                    self.assertEqual(
                        s.status["rust"] == "ACTIVE", bool(r and BIN.exists())
                    )
                    self.assertEqual(
                        s.status["cpp"] == "ACTIVE", bool(c and LIB.exists())
                    )
                    self.assertEqual(s.query("pragma journal_mode")[0][0], "wal")
                    if (ROOT / "brain_memory_state.json").exists():
                        self.assertEqual(
                            s.query("select count(*),count(quarantine) from facts"),
                            [[283, 4]],
                        )
                        self.assertEqual(
                            s.query("select count(*) from episodes"), [[406]]
                        )
                        self.assertEqual(
                            s.query("select count(*) from lexicon"), [[2598]]
                        )
                        self.assertEqual(s.query("select count(*) from skills"), [[11]])
                        self.assertTrue(s.search("brain"))
                    items = [s.pick(seed=i, now=i * 60000) for i in range(15)]
                    rows = [(x["domain"], x["title"]) for x in items]
                    self.assertEqual(ref or rows, rows)
                    ref = rows
                    self.assertEqual(len({t for d, t in rows}), 15)
                    self.assertGreaterEqual(len({d for d, t in rows}), 6)
                    for i in range(11):
                        self.assertLessEqual(
                            max(Counter(d for d, t in rows[i : i + 5]).values()), 2
                        )
                with Store(p) as s:
                    self.assertEqual(s.query("select count(*) from history"), [[15]])
                    self.assertEqual(s.query("pragma integrity_check"), [["ok"]])
        print("15 unique titles,", len(set(d for d, _ in ref)), "domains")
