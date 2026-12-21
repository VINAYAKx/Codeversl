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
    """Cancellable streaming with bounded continuation and section assembly."""

    def __init__(self, name, model, base, key):
        self.key, self.base, self.name, self.model = key, base, name, model
        self.tokens = max(4096, min(65536, int(os.getenv("BRAIN_MAX_TOKENS", "16384"))))
        self.timeout = max(1, min(300, float(os.getenv("BRAIN_MODEL_TIMEOUT", "110"))))

    def scrub(self, text):
        if self.key:
            text = text.replace(self.key, "[redacted]")
        return re.sub(
            r"(?i)(?:api[_-]?key|password|token)\s*[:=]\s*\S+", "[redacted]", text
        )

    def chat(self, system, messages, cancel=None):
        import asyncio

        async def watch():
            work = asyncio.create_task(self.generate(system, messages))
            try:
                while not work.done():
                    if cancel and cancel.is_set():
                        return ""
                    await asyncio.wait({work}, timeout=0.04)
                return work.result()
            finally:
                if not work.done():
                    work.cancel()
                    await asyncio.gather(work, return_exceptions=True)

        return asyncio.run(watch())

    async def generate(self, system, messages):
        import asyncio, httpx

        system = self.scrub(system)
        history = []
        remaining = 32000
        for role, value in reversed(messages[:-1]):
            if remaining < 128:
                break
            value = self.scrub(value[: min(3500, remaining)])
            remaining -= len(value)
            history.append(dict(role=role, content=value))
        history.reverse()
        if history and history[0]["role"] == "assistant":
            history.pop(0)
        last = self.scrub(messages[-1][1])
        history.append(dict(role="user", content=last))
        long = re.search(
            r"\b(?:[\d,]{4,}[ -]?(?:word|line|row)|multi.file|article|long.form|project plan|executive report|full.stack)",
            last,
            re.I,
        )
        async with httpx.AsyncClient(
            timeout=self.timeout, follow_redirects=False, trust_env=False
        ) as client:

            async def part(instructions, limit):
                text = ""
                for _ in range(16):
                    suffix = ""
                    if text:
                        suffix = (
                            f"\nContinue from character {len(text)} without repeating any previous text. Last excerpt follows.\n"
                            + text[-1200:]
                        )
                    piece, finish = await asyncio.wait_for(
                        self.request(
                            client,
                            system + "\n" + instructions + suffix,
                            history,
                            limit,
                        ),
                        timeout=self.timeout,
                    )
                    if not piece or (text and text.endswith(piece)):
                        raise ValueError("Stalled generation")
                    text += piece
                    if len(text) > 220000:
                        raise ValueError("Output limit")
                    if finish not in ("length", "max_tokens"):
                        if finish in ("content_filter", "error"):
                            raise ValueError("Provider stopped")
                        return text
                raise ValueError("Continuation limit")

            count = re.search(r"([\d,]+)[ -]+words?\b", last, re.I)
            if not count or int(count[1].replace(",", "") or "0") < 3000:
                return await part("", self.tokens if long else min(self.tokens, 4096))
            target = min(22000, int(count[1].replace(",", "")))
            plan = await part(
                "Outline only. Give ten lines naming the introduction, eight distinct sections and conclusion.",
                4096,
            )
            if len(plan) > 4000:
                raise ValueError("Outline too long")
            sections = []
            known = set()
            titles = []
            for i in range(10):
                spec = (
                    f"Section {i + 1} of 10. Write only this section in Markdown. Target {target // 10 + 50} words with one heading. Use original examples. Avoid previous points.\nOutline:\n{plan}\nFinished headings: "
                    + str(titles)
                )
                text = await part(spec, min(self.tokens, 8192))
                if "```" in text:
                    paragraphs = [text]
                else:
                    paragraphs = re.split(r"\n\s*\n", text.strip())
                fresh = []
                for para in paragraphs:
                    key = " ".join(para.lower().split())
                    if key and key not in known:
                        fresh.append(para)
                        known.add(key)
                if not fresh:
                    raise ValueError("Repeated section")
                titles.append(fresh[0][:110])
                sections.append("\n\n".join(fresh))
            article = "\n\n".join(sections)
            if len(article.split()) < target:
                article += f"\n\n*Draft is short of the requested {target:,} words.*"
            return article

    async def request(self, client, system, history, limit):
        headers = {"Content-Type": "application/json"}
        payload = dict(model=self.model, messages=list(history), max_tokens=limit)
        if self.name == "anthropic":
            url = self.base + "/v1/messages"
            headers.update({"x-api-key": self.key, "anthropic-version": "2023-06-01"})
            payload["system"] = system
        else:
            url = self.base + "/chat/completions"
            if self.key:
                headers["Authorization"] = "Bearer " + self.key
            payload["messages"].insert(0, dict(role="system", content=system))
            payload["stream"] = True
        async with client.stream(
            "POST", url, headers=headers, json=payload
        ) as response:
            response.raise_for_status()
            if "text/event-stream" not in response.headers.get("content-type", ""):
                buf = bytearray()
                async for b in response.aiter_bytes():
                    buf.extend(b)
                    if len(buf) > 2000000:
                        raise ValueError("Provider body too large")
                item = json.loads(buf)
                if self.name == "anthropic":
                    return "".join(
                        c.get("text", "") for c in item["content"]
                    ), item.get("stop_reason", "stop")
                choice = item["choices"][0]
                return choice["message"]["content"], choice.get("finish_reason", "stop")
            out = []
            size = 0
            finish = None
            async for line in response.aiter_lines():
                if not line.startswith("data:"):
                    continue
                size += len(line)
                if size > 8000000:
                    raise ValueError("Oversized stream")
                frame = line[5:].strip()
                if frame == "[DONE]":
                    finish = finish or "stop"
                    break
                choices = json.loads(frame).get("choices")
                if choices:
                    choice = choices[0]
                    out.append(choice.get("delta", {}).get("content") or "")
                    finish = choice.get("finish_reason") or finish
            if not finish:
                raise ValueError("Incomplete stream")
            return "".join(out), finish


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
            and (numeric or b >= 0 and (not a.has(x) or (sp.degree(a, x) * b <= 32)))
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
    import statistics

    t = re.sub(
        r"^(?:(?:calculate|what is|solve|compute|evaluate)\s+)+",
        "",
        text.strip().lower(),
    ).rstrip(" ?")
    if len(text) > 5000:
        return

    def number(x):
        if not __import__("math").isfinite(x):
            raise ValueError()
        return int(x) if x == int(x) else x

    def array(raw):
        if not re.fullmatch(r"[\[\]\d,.\s+-]+", raw) or len(raw) > 3500:
            raise ValueError()
        a = json.loads(raw)
        if not isinstance(a, list) or not a:
            raise ValueError()
        return a

    m = re.fullmatch(r"(mean|median|variance)\s*(\[.*\])", t)
    if m:
        values = array(m[2])
        if not all(type(x) in (float, int) and abs(x) < 1e50 for x in values):
            raise ValueError()
        value = (
            statistics.median(values)
            if m[1] == "median"
            else kernel.stats(values)[int(m[1] == "variance")]
        )
        return str(number(value))
    m = re.fullmatch(
        r"(?:matrix multiply|multiply matrices) (\[.*\]) (?:by|and) (\[.*\])", t
    )
    if m:
        a, b = array(m[1]), array(m[2])
        if any(
            not isinstance(row, list)
            or any(type(x) not in (float, int) or abs(x) > 1e50 for x in row)
            for row in a + b
        ):
            raise ValueError()
        return str([[number(x) for x in row] for row in kernel.matmul(a, b)])
    m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*% of (\d+(?:\.\d+)?)", t)
    if m:
        return str(verified(f"({m[1]}*{m[2]})/100", kernel))
    m = re.search(
        r"(\d+(?:\.\d+)?)\s*(km|miles?) in (\d+(?:\.\d+)?) hours?\b.*(?:speed|rate)", t
    )
    if m:
        return str(verified(m[1] + "/" + m[3], kernel)) + (
            " km/h" if m[2] == "km" else " mph"
        )
    if re.fullmatch(r"[0-9 ./*()+^-]+", t) and re.search(r"\d", t):
        return str(verified(t, kernel))
    if re.match(r"^(?:calculate|solve|evaluate|compute)\b", text.lower()) and re.search(
        r"__|;|import\b", t
    ):
        raise ValueError()
    if t.startswith(("differentiate ", "integrate ")) or (
        "=" in t and "x" in t and re.fullmatch(r"[0-9 x=./*()+^-]+", t)
    ):
        import sympy as sp

        t = re.sub(r"(?<=\d)x", "*x", t)
        x = sp.Symbol("x")
        if t.startswith("differentiate "):
            return str(sp.diff(verified(t[14:], kernel), x))
        if t.startswith("integrate "):
            raw, *limits = t[10:].split(" from ")
            poly = sp.Poly(verified(raw, kernel), x)
            if poly.degree() > 32:
                raise ValueError()
            result = poly.integrate().as_expr()
            if not limits:
                return f"{result} + C"
            lo, hi = limits[0].split(" to ")
            if not all(re.fullmatch(r"-?\d{1,8}", v) for v in [lo, hi]):
                raise ValueError()
            return str(result.subs(x, int(hi)) - result.subs(x, int(lo)))
        a, b = t.split("=")
        expr = verified(a, kernel) - verified(b, kernel)
        if sp.degree(expr, x) > 3:
            raise ValueError()
        if expr == 0:
            return "All real x"
        roots = sp.real_roots(expr) if expr.has(x) else []
        return (
            "x = " + ", ".join(dict.fromkeys(map(str, roots)))
            if roots
            else "No real roots"
        )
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
