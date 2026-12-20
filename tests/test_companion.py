import tempfile, unittest, os, time
from pathlib import Path
from unittest.mock import patch
from app.companion import SyntheticLivingBrain
from app.sandbox import run, repair


class Companion(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Path(self.tmp.name) / "test.db"
        self.enterContext(patch.dict(os.environ, {"SLB_LLM_PROVIDER": "offline"}))

    def test_chat(self):
        with SyntheticLivingBrain(db=self.db, background=False) as b:
            self.assertIn("Python file", b.hear("python3 app.py"))
            self.assertEqual(b.hear("0.1+0.2"), "3/10")
            self.assertIn("SymPy", b.hear("why?"))
            self.assertEqual(b.hear("solve 2x+4=10"), "x = 3")
            b.hear("/teach snow is frozen water")
            for i in range(14):
                b.hear("Hi")
            self.assertEqual(len(b.context("cli")["turns"]), 24)
        with SyntheticLivingBrain(db=self.db, background=False) as b:
            self.assertEqual(b.hear("define snow"), "frozen water")

    def test_tracks(self):
        for n in (0, 1):
            with (
                patch.dict(
                    os.environ,
                    {"BRAIN_DISABLE_RUST": str(n), "BRAIN_DISABLE_CPP": str(n)},
                ),
                SyntheticLivingBrain(
                    db=self.db.with_name(str(n) + ".db"), background=False
                ) as b,
            ):
                for t in ["explore", "thought", "practice", "practice", "sleep"]:
                    r = b.autonomy.step(t)
                    self.assertEqual(r["outcome"], "ok", r.get("reason"))
                self.assertEqual(
                    b.memory.query(
                        "select count(*) from skills where status='verified'"
                    ),
                    [[2]],
                )

    def test_safety(self):
        for code in [
            "open('test','w')",
            "import os\nos.remove('sample')",
            "import socket",
            "import subprocess",
            "eval('2')",
        ]:
            self.assertEqual(run(code)["status"], "blocked")
        self.assertEqual(run("while True: pass", timeout=0.18)["status"], "timeout")
        self.assertEqual(run("print('a'*90000)")["status"], "output_limit")
        self.assertEqual(run("a='a'*400000000")["status"], "memory_limit")
        self.assertEqual(
            repair("def f(x)\n return x+1", "assert f(2)==3")["status"], "passed"
        )
        self.assertEqual(repair("print(0)", "assert False")["status"], "test_failed")

    def test_yield(self):
        with SyntheticLivingBrain(db=self.db, background=False) as b:
            job, future = b.autonomy.submit("explore")
            self.assertIn("Hi", b.hear("Hi"))
            self.assertEqual(future.result(3)["outcome"], "cancelled")
