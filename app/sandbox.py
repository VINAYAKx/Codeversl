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


# Non-Python runtimes are never an arbitrary shell. Only reviewed programs and
# a narrow numeric expression grammar may reach an external compiler/runtime.
def toolchains():
    import shutil, sqlite3

    tsc = (
        Path(__file__).resolve().parents[1] / "frontend/node_modules/typescript/bin/tsc"
    )
    return dict(
        python=sys.executable,
        node=shutil.which("node"),
        typescript=str(tsc) if tsc.is_file() else shutil.which("tsc"),
        cpp=shutil.which("g++"),
        rust=shutil.which("rustc"),
        sql=sqlite3.sqlite_version,
        platform=sys.platform,
    )


def _approved(language, source):
    import re
    from app.recipes import PROGRAMS

    if any(
        lang == language and code == source for (lang, _), (code, _) in PROGRAMS.items()
    ):
        return True
    expr = r"([0-9 +*/%()\-]{1,150})"
    patterns = {
        "javascript": r"console\.log\(" + expr + r"\);?",
        "typescript": r"console\.log\(" + expr + r"\);?",
        "cpp": r"#include *<iostream>\s+int main\(\)\s*\{\s*std::cout\s*<<\s*"
        + expr
        + r";\s*\}",
        "rust": r'fn main\(\)\s*\{\s*println!\("\{\}",\s*' + expr + r"\);\s*\}",
    }
    m = re.fullmatch(patterns[language], source)
    if not m:
        return False
    import ast

    try:
        return all(
            isinstance(
                n,
                (
                    ast.Expression,
                    ast.Constant,
                    ast.UnaryOp,
                    ast.UAdd,
                    ast.USub,
                    ast.BinOp,
                    ast.Add,
                    ast.Sub,
                    ast.Mult,
                    ast.Div,
                    ast.Mod,
                ),
            )
            for n in ast.walk(ast.parse(m[1].strip(), mode="eval"))
        )
    except (SyntaxError, ValueError):
        return False


def _execute(cwd, env, phase, cmd, source=""):
    import signal

    runner = str(Path(__file__).with_name("tool_child.py").resolve())
    with tempfile.TemporaryFile() as output, tempfile.TemporaryFile() as error:
        with subprocess.Popen(
            [sys.executable, "-I", "-B", "-S", "-X", "utf8", runner, phase, *cmd],
            cwd=cwd,
            env=env,
            start_new_session=True,
            stdin=subprocess.PIPE,
            stdout=output,
            stderr=error,
        ) as process:
            try:
                process.communicate(
                    source.encode(), timeout=18 if phase == "build" else 3
                )
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()
                return {"status": "timeout"}
            output.seek(0)
            raw = output.read(65537)
            if len(raw) >= 65536:
                return {"status": "output_limit"}
            if process.returncode:
                return {
                    "status": "blocked"
                    if process.returncode == 65
                    else "compile_error"
                    if phase == "build"
                    else "runtime_error"
                }
            return {"status": "passed", "stdout": raw.decode("utf8", "replace")}


def verify(language, code):
    lang = {
        "py": "python",
        "python3": "python",
        "js": "javascript",
        "ts": "typescript",
        "c++": "cpp",
        "c++20": "cpp",
        "rs": "rust",
        "sqlite": "sql",
    }.get(language.lower(), language.lower())
    if lang == "python":
        return run(code)
    if lang not in ("javascript", "typescript", "cpp", "rust", "sql", "html"):
        return {"status": "unsupported"}
    code = code.strip()
    if not code or len(code.encode()) > 48000:
        return {"status": "input_limit"}
    if lang == "html":
        from app.coding import Document

        doc = Document()
        try:
            doc.feed(code)
            doc.close()
            if doc.stack or not {"html", "head", "body", "style"} <= doc.tags:
                raise ValueError()
            return {"status": "passed", "stdout": "structure", "mode": "structure only"}
        except (ValueError, AssertionError):
            return {"status": "invalid HTML"}
    if os.name != "posix":
        return {"status": "sandbox_unavailable"}
    if lang != "sql" and not _approved(lang, code):
        return {
            "status": "blocked",
            "mode": "reviewed examples or numeric expressions only",
        }
    tools = toolchains()
    with tempfile.TemporaryDirectory() as tmp:
        cwd = Path(tmp)
        env = {
            "LANG": "C.UTF-8",
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": tmp,
            "TMPDIR": tmp,
        }
        if lang == "sql":
            return dict(_execute(cwd, env, "sql", [], code), mode="read-only SQLite")
        if lang in ("cpp", "rust"):
            if not tools[lang]:
                return {"status": "toolchain_missing"}
            if lang == "rust":
                for k in ("RUSTUP_HOME", "CARGO_HOME", "RUSTUP_TOOLCHAIN"):
                    if k in os.environ:
                        env[k] = os.environ[k]
                env.setdefault("RUSTUP_HOME", os.path.expanduser("~/.rustup"))
                flags = ["--edition=2021", "-C", "debuginfo=0", "main.rs"]
            else:
                flags = ["-std=c++20", "-O0", "main.cpp"]
            (cwd / flags[-1]).write_text(code, encoding="utf-8")
            result = _execute(cwd, env, "build", [tools[lang], *flags, "-o", "program"])
            if result["status"] != "passed":
                return result
            return dict(
                _execute(cwd, env, "run", [str(cwd / "program")]),
                mode="reviewed compile and run",
            )
        if not tools["node"]:
            return {"status": "toolchain_missing"}
        if lang == "typescript":
            if not tools["typescript"]:
                return {"status": "toolchain_missing"}
            (cwd / "main.ts").write_text(code, encoding="utf-8")
            cmd = [
                tools["node"],
                "--max-old-space-size=200",
                tools["typescript"],
                "--strict",
                "--skipLibCheck",
                "--target",
                "ES2022",
                "main.ts",
            ]
            result = _execute(cwd, env, "build", cmd)
            if result["status"] != "passed":
                return result
        else:
            (cwd / "main.js").write_text(code, encoding="utf-8")
        return dict(
            _execute(
                cwd, env, "node", [tools["node"], "--max-old-space-size=80", "main.js"]
            ),
            mode="reviewed execution",
        )
