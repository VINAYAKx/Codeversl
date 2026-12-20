"""Bounded Python runner. The trusted child validates both programs before execution."""

import json, subprocess, sys, threading, tempfile, os
from pathlib import Path


def run(code, tests="", timeout=2):
    payload = json.dumps([code, tests]).encode()
    if len(payload) > 48000:
        return {"status": "input_limit"}
    with tempfile.TemporaryDirectory() as cwd, tempfile.TemporaryFile() as f:
        f.write(payload)
        f.seek(0)
        env = {"LANG": "C.UTF-8"}
        if os.name == "nt":
            env["SystemRoot"] = os.environ["SystemRoot"]
        with subprocess.Popen(
            [
                sys.executable,
                "-I",
                "-B",
                "-S",
                "-u",
                "-X",
                "utf8",
                str(Path(__file__).with_name("isolated.py").resolve()),
            ],
            stdin=f,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=cwd,
            env=env,
            start_new_session=os.name == "posix",
        ) as p:
            # Anonymous pipes cannot be selected on Windows.
            data = bytearray()

            def drain():
                data.extend(p.stdout.read(65537))
                if len(data) > 65536:
                    p.kill()

            reader = threading.Thread(target=drain)
            reader.start()
            status = None
            try:
                p.wait(timeout=min(timeout, 2))
            except subprocess.TimeoutExpired:
                status = "timeout"
                p.kill()
                p.wait()
            reader.join()
            mode = p.stderr.read(64).decode("ascii", "replace")
            if len(data) > 65536:
                status = "output_limit"
            return dict(
                status=status
                or {
                    0: "passed",
                    65: "blocked",
                    66: "syntax_error",
                    67: "memory_limit",
                    68: "test_failed",
                    69: "runtime_error",
                }.get(p.returncode, "sandbox_unavailable"),
                stdout=data[:65536].decode("utf8", "replace"),
                mode=mode if mode in ("seccomp", "restricted") else "unavailable",
            )


def repair(code, tests, correct=None, expected=None):
    for i in range(3):
        result = run(code, tests)
        if (
            result["status"] == "passed"
            and expected is not None
            and result["stdout"].strip() != expected
        ):
            result["status"] = "test_failed"
        if (
            result["status"] not in ("syntax_error", "test_failed", "runtime_error")
            or i == 2
        ):
            break
        new = (
            correct(code, result)
            if correct
            else code.replace(")\n", "):\n", 1)
            if code.startswith("def ") and result["status"] == "syntax_error"
            else code
        )
        if new == code:
            break
        code = new
    return dict(result, code=code, attempts=i + 1)
