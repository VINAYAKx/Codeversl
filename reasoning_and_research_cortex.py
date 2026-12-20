"""Exact arithmetic, local code checks and optional model providers."""

import os, json, re, ast, urllib.request, urllib.parse
from app.sandbox import repair
from app.kernel import Kernel

PROVIDERS = {
    "ollama": "http://localhost:11434/v1",
    "llamacpp": "http://localhost:8080/v1",
    "lmstudio": "http://localhost:1234/v1",
    "openai": "https://api.openai.com/v1",
    "anthropic": "https://api.anthropic.com",
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai",
    "openrouter": "https://openrouter.ai/api/v1",
    "groq": "https://api.groq.com/openai/v1",
}
LOCAL = {"llamacpp", "ollama", "lmstudio"}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def configure(provider, model="", baseUrl="", apiKey=""):
    if provider == "offline":
        return None
    if provider not in PROVIDERS or not model.strip():
        raise ValueError("Select a provider and model")
    base = (baseUrl or PROVIDERS[provider]).rstrip("/")
    u = urllib.parse.urlsplit(base)
    if (
        u.username
        or u.password
        or u.query
        or u.fragment
        or any(x.isspace() for x in base)
    ):
        raise ValueError("Invalid endpoint")
    if provider in LOCAL:
        if (
            u.scheme not in ("http", "https")
            or u.hostname not in ("localhost", "127.0.0.1", "::1")
            or u.path not in ("", "/v1")
        ):
            raise ValueError("Use a local endpoint")
        if not u.path:
            base += "/v1"
    elif base != PROVIDERS[provider]:
        raise ValueError("Use the official endpoint")
    key = apiKey or os.getenv(provider.upper() + "_API_KEY", "")
    if provider not in LOCAL and not key:
        raise ValueError("Missing credential")
    if "\n" in key or "\r" in key:
        raise ValueError("Invalid credential")
    return Model(provider, model, base, key)


class Model:
    def __init__(self, name, model, base, key):
        self.key = key
        self.base = base
        self.name = name
        self.model = model
        self.net = urllib.request.build_opener(
            NoRedirect(), *([urllib.request.ProxyHandler({})] if name in LOCAL else [])
        )
        self.legacy = None
        if name != "gemini":
            try:
                from compatibility.reasoning_and_research_cortex import (
                    LLMConfig,
                    LLMBridge,
                )
            except ImportError:
                return
            self.legacy = LLMBridge(
                LLMConfig(name, model, base, key, timeout=20, local=name in LOCAL),
                net=self,
            )

    def request(self, url, method, headers, body, *, timeout, max_bytes, **kwargs):
        from compatibility.reasoning_and_research_cortex import Resp

        if not url.startswith(self.base + "/"):
            raise ValueError()
        with self.net.open(
            urllib.request.Request(url, data=body, headers=headers, method=method),
            timeout=20,
        ) as r:
            return Resp(r.status, dict(r.headers), r.read(max_bytes), url)

    def chat(self, system, messages):
        if self.legacy:
            return self.legacy.chat(system, messages)

        def scrub(s):
            if self.key:
                s = s.replace(self.key, "[redacted]")
            return re.sub(
                r"(?i)(?:api[_-]?key|password|token)\s*[:=]\s*\S+", "[redacted]", s
            )

        msgs = [dict(role=r, content=scrub(t)) for r, t in messages]
        h = {"Content-Type": "application/json"}
        payload = dict(model=self.model, messages=msgs, max_tokens=1024)
        if self.name == "anthropic":
            url = self.base + "/v1/messages"
            h.update({"x-api-key": self.key, "anthropic-version": "2023-06-01"})
            payload["system"] = system
        else:
            url = self.base + "/chat/completions"
            msgs.insert(0, dict(role="system", content=system))
            if self.key:
                h["Authorization"] = "Bearer " + self.key
        with self.net.open(
            urllib.request.Request(url, data=json.dumps(payload).encode(), headers=h),
            timeout=20,
        ) as r:
            x = json.loads(r.read(1000000))
        return (
            x["content"][0]["text"]
            if self.name == "anthropic"
            else x["choices"][0]["message"]["content"]
        )


def verified(s, kernel):
    import sympy as sp

    text = s.strip().replace("^", "**")
    if len(text) > 400 or not re.fullmatch(r"[0-9x()+*/ .-]+", text):
        raise ValueError()
    numeric = "x" not in text
    reference = kernel.compute(text) if numeric else None
    tree = ast.parse(text, mode="eval")
    if sum(1 for n in ast.walk(tree)) > 110:
        raise ValueError()
    x = sp.Symbol("x")

    def parse(n):
        if isinstance(n, ast.Name) and n.id == "x":
            return x
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            return sp.Rational(ast.get_source_segment(text, n))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.UAdd, ast.USub)):
            return parse(n.operand) * (-1 if isinstance(n.op, ast.USub) else 1)
        if not isinstance(n, ast.BinOp):
            raise ValueError()
        a, b = parse(n.left), parse(n.right)
        if isinstance(n.op, ast.Add):
            return a + b
        if isinstance(n.op, ast.Sub):
            return a - b
        if isinstance(n.op, ast.Mult):
            return a * b
        if isinstance(n.op, ast.Div) and b != 0 and not b.has(x):
            return a / b
        if (
            isinstance(n.op, ast.Pow)
            and b.is_Integer
            and abs(b) <= (4096 if numeric else 16)
            and (numeric or b >= 0 and not a.has(sp.Pow))
        ):
            return a**b
        raise ValueError()

    if not numeric:
        if sum(isinstance(n, ast.Pow) for n in ast.walk(tree)) > 2 or len(text) > 100:
            raise ValueError()
    result = parse(tree.body)
    if numeric and result != sp.Rational(reference.numerator, reference.denominator):
        raise ValueError()
    return result


def calculate(text, kernel):
    t = re.sub(
        r"^(?:calculate|what is|solve|compute|evaluate)\s+", "", text.strip().lower()
    ).rstrip(" ?")
    if re.fullmatch(r"[0-9 ./*()+^-]+", t) and re.search(r"\d", t):
        return str(verified(t, kernel))
    if t.startswith("differentiate ") or (
        "=" in t and "x" in t and re.fullmatch(r"[0-9 x=./*()+^-]+", t)
    ):
        import sympy as sp

        t = re.sub(r"(?<=\d)x", "*x", t)
        x = sp.Symbol("x")
        if t.startswith("differentiate "):
            return str(sp.diff(verified(t[14:], kernel), x))
        a, b = t.split("=")
        expr = verified(a, kernel) - verified(b, kernel)
        if sp.degree(expr, x) > 2:
            raise ValueError()
        return "x = " + ", ".join(map(str, sp.solve(expr, x)))
    return None


def example():
    code = "def fibonacci(n):\n    a, b = 0, 1\n    for _ in range(n):\n        a, b = b, a + b\n    return a\n\nprint(fibonacci(10))"
    out = repair(code, "assert fibonacci(0)==0 and fibonacci(8)==21", expected="55")
    return (
        (
            "This version passed its checks."
            if out["status"] == "passed"
            else "I couldn't verify this example here."
        )
        + "\n\n```python\n"
        + code
        + "\n```"
    )


def __getattr__(name):
    if name in (
        "LLMBridge",
        "LLMConfig",
        "CalcEngine",
        "CodeVerifier",
        "CodeSynth",
        "BM25",
    ):
        from compatibility import reasoning_and_research_cortex as legacy

        return getattr(legacy, name)
    raise AttributeError(name)


if __name__ == "__main__":
    from app.cli import main

    raise SystemExit(main())
