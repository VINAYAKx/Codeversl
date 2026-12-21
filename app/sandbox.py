import json, subprocess, sys, selectors, tempfile, os, time
from pathlib import Path


def run(code, tests="", timeout=2):
    if sys.platform != "linux":
        return {"status": "sandbox_unavailable"}
    payload = json.dumps([code, tests]).encode()
    if len(payload) > 48000:
        return {"status": "input_limit"}
    with (
        tempfile.TemporaryDirectory() as cwd,
        tempfile.TemporaryFile() as f,
        selectors.DefaultSelector() as selector,
    ):
        f.write(payload)
        f.seek(0)
        p = subprocess.Popen(
            [
                sys.executable,
                "-I",
                "-B",
                "-S",
                "-u",
                str(Path(__file__).with_name("isolated.py").resolve()),
            ],
            stdin=f,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            cwd=cwd,
            env={"LANG": "C.UTF-8"},
            start_new_session=True,
        )
        end = time.monotonic() + min(timeout, 2)
        data = bytearray()
        selector.register(p.stdout, selectors.EVENT_READ)
        result = None
        try:
            while time.monotonic() < end:
                if not selector.select(0.01):
                    continue
                chunk = os.read(p.stdout.fileno(), 8192)
                if not chunk:
                    break
                data.extend(chunk)
                if len(data) > 65536:
                    result = "output_limit"
                    break
            else:
                result = "timeout"
        finally:
            if result or p.poll() is None:
                try:
                    p.wait(timeout=0.02)
                except subprocess.TimeoutExpired:
                    p.kill()
            p.wait()
            p.stdout.close()
        status = result or {
            0: "passed",
            65: "blocked",
            66: "syntax_error",
            67: "memory_limit",
            68: "test_failed",
            69: "runtime_error",
            70: "sandbox_unavailable",
        }.get(p.returncode, "sandbox_unavailable")
        return dict(status=status, stdout=bytes(data[:65536]).decode("utf8", "replace"))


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
