"""Deterministic HTTP load generator. It has no language model or answer key."""

import json, re, time, threading, hashlib, random
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from contextlib import contextmanager

HEADINGS = [
    "Introduction",
    "Cost boundaries",
    "Data collection",
    "Failure modes",
    "Capacity planning",
    "Consistency",
    "Operational examples",
    "Counterarguments",
    "Evaluation",
    "Conclusion",
]


def section(i, seed):
    rng = random.Random(seed + str(i))
    out = ["## " + HEADINGS[i]]
    layers = "ingestion storage indexing replication coordination routing caching scheduling retrieval monitoring".split()
    events = "failures bursts retries migrations delays outages restarts deployments peaks upgrades".split()
    measures = "latency throughput utilization backlog availability capacity consistency durability overhead cost".split()
    for n in range(14):
        a, b = rng.sample(layers, 2)
        x, y = rng.sample(measures, 2)
        incident = rng.choice(events)
        number = rng.randrange(11, 998)
        lines = [
            f"For example, a team studying {a} could replay {number} requests during {incident}. Measure {x} before changing the {b} policy, then compare {y} under the same load. Report the observation separately from any explanation of its cause.",
            f"Consider the trade-off between {x} and {y} when {incident} interrupt {b}. A controlled trial across {number} synthetic batches can isolate the contribution of {a}. The resulting difference is meaningful only when the workload and sampling window stay constant.",
            f"One objection to expanding {a} is that additional {b} may reduce {x}. To test this concern, simulate {number} events and record {y} during {incident}. Repeat the comparison at lower demand to check whether the relationship persists.",
            f"An engineer responsible for {b} might watch {y} during {incident} and miss changes in {x}. Compare {number} matched samples across the {a} boundary. Document the measurement error before deciding whether the difference warrants a change in policy.",
        ]
        out.append(rng.choice(lines))
    return "\n\n".join(out)


def project(topic):
    # A routing fixture, intentionally missing app-specific functionality.
    return f"""# {topic}
## index.html
```html
<!doctype html><title>Records</title><main id="records"></main><script src="client.js"></script>
```
## client.js
```javascript
fetch('/api/items').then(r=>r.json()).then(v=>document.querySelector('main').textContent=JSON.stringify(v))
```
## server.js
```javascript
const http = require('node:http');
http.createServer((req,res)=>{{res.setHeader('Content-Type','application/json'); res.end('[]')}}).listen(8080,'127.0.0.1');
```
## schema.sql
```sql
CREATE TABLE items(id INTEGER PRIMARY KEY, title TEXT);
```"""


def generate(messages, fixture=None):
    sys = messages[0]["content"]
    prompt = messages[-1]["content"]
    context = "\n".join(x["content"] for x in messages[:-1])
    seed = hashlib.sha256(prompt.encode()).hexdigest()[:12]
    if "Outline only" in sys:
        return "\n".join(HEADINGS)
    match = re.search(r"Section (\d+) of (\d+)", sys)
    if match:
        return section(int(match[1]) - 1, seed)
    if fixture is not None:
        return fixture
    if re.search(r"\barticle\b", prompt, re.I):
        return "\n\n".join(section(i, seed) for i in range(10))
    if re.search(r"\b(?:lines|rows|line dataset)\b", prompt):
        return "\n".join(
            f"{n:05},{seed},{n * n % 1973:04},ready" for n in range(1, 5001)
        )
    if "project plan" in prompt or "executive report" in prompt:
        return "\n\n".join(
            f"## {h}\n{section(i, seed)}"
            for i, h in enumerate(
                ["Scope", "Budget", "Risks", "Milestones", "Next steps"]
            )
        )
    if "multi-file" in prompt:
        return project(prompt)
    if "concurrent request" in prompt:
        time.sleep(0.075)
        return "Acknowledged " + seed
    if "What" in prompt or "?" in prompt:
        # Extract matching user assertions from provided context only.
        keys = set(re.findall(r"[a-z]{4,}", prompt.lower())) - set(
            "what tell from which that where recall remind again about earlier".split()
        )
        candidates = [
            line[:400]
            for line in context.splitlines()
            if "?" not in line
            and keys.intersection(re.findall(r"[a-z]{4,}", line.lower()))
            and len(line) < 1000
        ]
        if candidates:
            return "From the supplied context, " + " ".join(candidates[-3:])
    # Echo and vary the frame. This only exercises response plumbing.
    return (
        random.Random(seed).choice(
            ["You mentioned ", "I heard ", "Let’s examine ", "I’m following "]
        )
        + prompt[:130]
        + " ["
        + seed
        + "]"
    )


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        try:
            payload = json.loads(self.rfile.read(int(self.headers["content-length"])))
            messages = payload["messages"]
            if isinstance(messages, str):
                raise ValueError
            text = generate(messages, self.server.fixture)
            skip = (
                int(
                    re.search(r"Continue from character (\d+)", messages[0]["content"])[
                        1
                    ]
                )
                if "Continue from character" in messages[0]["content"]
                else 0
            )
            limit = int(payload.get("max_tokens", 1024))
            value = text if self.server.unmetered else text[skip : skip + limit * 4]
            finish = "length" if skip + len(value) < len(text) else "stop"
            streaming = payload.get("stream", False)
            item = dict(
                budget=limit,
                contextChars=sum(len(m["content"]) for m in messages),
                outChars=len(value),
                finish=finish,
                stream=streaming,
            )
            self.server.calls.append(item)
            if self.server.delay:
                time.sleep(self.server.delay)
            if streaming:
                frames = [
                    {"choices": [{"delta": {"content": value[i : i + 1500]}}]}
                    for i in range(0, len(value), 1500)
                ]
                frames.append({"choices": [{"delta": {}, "finish_reason": finish}]})
                body = (
                    "".join("data: " + json.dumps(f) + "\n\n" for f in frames)
                    + "data: [DONE]\n\n"
                ).encode()
            else:
                body = json.dumps(
                    dict(
                        choices=[
                            dict(
                                message=dict(role="assistant", content=value),
                                finish_reason=finish,
                            )
                        ]
                    )
                ).encode()
            self.send_response(200)
            self.send_header(
                "Content-Type", "text/event-stream" if streaming else "application/json"
            )
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            for i in range(0, len(body), 2048):
                self.wfile.write(body[i : i + 2048])
        except (BrokenPipeError, ConnectionResetError):
            pass


@contextmanager
def mock():
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        server.calls = []
        server.fixture = None
        server.delay = 0
        server.unmetered = False
        server.url = f"http://127.0.0.1:{server.server_port}/v1"
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield server
        finally:
            server.shutdown()
            thread.join()
