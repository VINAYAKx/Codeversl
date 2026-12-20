# Codeversl 5.1 · Patch and verification report

The patched release includes the rebuilt frontend and complete application source. Install from this ZIP alone. See [START_HERE.md](START_HERE.md) and [README.md](README.md).

## Measured results

The Live Test Bench completed **66 of 66 cases** in Chromium 156.0.8078.79 against a loopback server with the Rust core and C++20 kernel active. The same 66 cases passed through the Python adapters. The full synthetic replies and measured latencies are in [qa/bench-results.json](qa/bench-results.json). Latencies are per case and vary by system.

| Suite | Passed | Failed | Observed result |
|---|---:|---:|---|
| Chat Stress | 30 | 0 | Six regressions, typos, personal advice, short replies, follow-ups, local facts, weak matches and self-knowledge |
| DSA & Coding | 23 | 0 | 17 Python algorithms, five web starters and a runnable starter for an unsupported project |
| Math & Logic | 6 | 0 | Exact arithmetic, an explanation, linear solving and differentiation |
| Isolation & Diversity | 7 | 0 | Four tracks, a 15-pick sample, public response fields and alternating greetings |

**Backend tracks** are included in Isolation & Diversity. Explore, Self-thought, Math / Code and Sleep all returned `outcome: ok`. The sample had **15 different titles in 12 domains** and **0 duplicates**. The server tests injected private events and checked public replies and conversation APIs. No injected markers, developer fields or developer requests from the chat tab were observed.

## Before and after

The six Phase 5 article headings below were reproduced on a temporary database initialized from the original import. The same six requests were rerun on that profile type and the clean built-in profile. The exact replies below use the clean profile, matching the Live Test Bench. Counts, newest verified readings and available cross-domain observations depend on the active profile. The import preserves its original status information. An imported title alone cannot establish that a fact was verified.

| Prompt | Reproduced Phase 5 heading | Phase 5.1 intent | Exact reply |
|---|---|---|---|
| Hey bro, how are you doing today? | **Turing completeness** | greeting | [Reply 1](#reply-1) |
| I'm feeling a bit tired from college exams, any advice? | **JC Latham** | support | [Reply 2](#reply-2) |
| Who are you and what can you actually do right now? | **Proper right and proper left** | identity | [Reply 3](#reply-3) |
| tell me something interesting you learned recently | **Criticism** | recent | [Reply 4](#reply-4) |
| Write a Python function to check if a number is prime | **Python** | coding | [Reply 5](#reply-5) |
| Write a simple snake game in HTML and JS | **HTML** | coding | [Reply 6](#reply-6) |

### Reply 1

> Hey bro, how are you doing today?

Hey! I’m here and ready to chat. How’s your day going?

### Reply 2

> I'm feeling a bit tired from college exams, any advice?

Exams can really wear you out. Take ten minutes away from your notes, get some water, then try one practice question. If you’re still struggling to stay awake, sleep may help more than another hour of revision.

### Reply 3

> Who are you and what can you actually do right now?

I’m Codeversl. I can explain local topics, remember definitions, solve equations, test Python code and build small web apps. Right now I have 12 active readings across 12 domains and 0 verified practice skills.

### Reply 4

> tell me something interesting you learned recently

One of my latest readings was about prosodic stress. Changes in pitch duration and volume can signal emphasis in speech.

### Reply 5

> Write a Python function to check if a number is prime

Check divisors up to the square root. If a number has a pair of factors, at least one is that small.

```python
def is_prime(n):
    if n < 2:
        return False
    d = 2
    while d * d <= n:
        if n % d == 0:
            return False
        d += 1
    return True

print(is_prime(29))
```

**Verified · 6/6 checks passed** · Output `True`

Time O(√n) · Space O(1)

### Reply 6

> Write a simple snake game in HTML and JS

Save this as `index.html` and open it in a browser. Press Start, then steer with the arrow keys or WASD. Catch the oranges and avoid the walls and your tail.

```html
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Orchard Snake</title>
<style>
body { margin:0; min-height:100vh; display:grid; place-items:center;
       background:#102634; color:#f5f8ee; font:18px system-ui }
main { width:min(90vw,420px); text-align:center }
button,input,a { padding:12px; font:inherit; border:0; border-radius:9px }
button,a { cursor:pointer; background:#a7f3cb; color:#102634 }
button:hover,a:hover { background:#ffbf69 }
canvas { width:100%; display:block; border-radius:12px }
</style>
</head>
<body>
<main>
<h1>Orchard Snake</h1>
<canvas width="400" height="400" aria-label="Snake board"></canvas>
<p id="score" aria-live="polite"></p>
<button id="start">Start</button>
</main>
<script>
"use strict";
const ctx = document.querySelector("canvas").getContext("2d");
const score = document.querySelector("#score");
const start = document.querySelector("#start");
const keys = {arrowleft:-1, a:-1, arrowright:1, d:1,
              arrowup:-20, w:-20, arrowdown:20, s:20};
let snake, food, dir, next, timer;

function placeFood() {
  const taken = new Set(snake);
  const free = Array.from({length:400}, (_, i) => i).filter(i => !taken.has(i));
  food = free[Math.floor(Math.random() * free.length)];
}
function paint() {
  ctx.fillStyle = "#183947";
  ctx.fillRect(0, 0, 400, 400);
  snake.forEach((p, i) => {
    ctx.fillStyle = i ? "#49c99d" : "#dcff94";
    ctx.fillRect(p % 20 * 20 + 1, Math.floor(p / 20) * 20 + 1, 18, 18);
  });
  if (food !== undefined) {
    ctx.fillStyle = "#ffad52";
    ctx.beginPath();
    ctx.arc(food % 20 * 20 + 10, Math.floor(food / 20) * 20 + 10, 8, 0, 2 * Math.PI);
    ctx.fill();
  }
  score.textContent = "Score · " + (snake.length - 3);
}
function end(message) {
  clearInterval(timer);
  timer = null;
  score.textContent += " · " + message;
}
function step() {
  dir = next;
  const head = snake[0], p = head + dir;
  const wall = p < 0 || p >= 400 || Math.abs(head % 20 - p % 20) > 1;
  const grow = p === food;
  if (wall || (grow ? snake : snake.slice(0, -1)).includes(p)) {
    end("Game over");
    return;
  }
  if (!grow) snake.pop();
  snake.unshift(p);
  if (grow) placeFood();
  paint();
  if (snake.length === 400) end("You win!");
}
function reset() {
  clearInterval(timer);
  snake = [210, 209, 208];
  dir = next = 1;
  placeFood();
  paint();
}
document.addEventListener("keydown", event => {
  const turn = keys[event.key.toLowerCase()];
  if (timer && typeof turn === "number") {
    event.preventDefault();
    if (turn !== -dir) next = turn;
  }
});
start.onclick = () => {
  reset();
  start.textContent = "Restart";
  timer = setInterval(step, 150);
};
reset();
</script>
</body>
</html>
```

HTML structure and JavaScript syntax passed.

## Other failures and checks

- **Missing libseccomp** reproduced `sandbox_unavailable` and an empty practice result before patching. In a disposable copy using an absent library name, both practice types completed and all 17 Python algorithms passed under the restricted fallback. File and network imports, reflection, timeout, memory and output limits were tested. The child retains strict AST validation, a small builtin set, an isolated working directory and parent-enforced time and output ceilings. Linux prefers seccomp and fails closed on filter initialization errors. Windows Job Objects and macOS resource limits were implemented but were not executed on native Windows or macOS hosts. The fallback does not provide Linux syscall filtering.
- **Forwarded requests** reproduced HTTP 403. The patched server accepted both GitHub host suffixes with matching HTTPS origins when enabled, and separately allowed exact configured hosts. Tests rejected nonmatching origins, malformed suffixes, wrong ports, cross-site requests, missing CSRF and unauthenticated developer access. These were real HTTP requests with simulated proxy headers. No GitHub Codespace was provisioned.
- **Coding** executed 71 fixed assertions across the 17 algorithms plus two on the custom skeleton, and compared each demonstration’s printed output. All five self-contained web starters passed structural parsing and Node syntax checks. Chromium exercised Snake steering, collision and restart, a Tic-Tac-Toe win and reset, calculator arithmetic and division by zero, Todo completion and removal, and the landing page disclosure.
- **Browser** passed strict TypeScript compilation and bundling with `python3 build.py --web-only`. Chromium reported zero console and page errors in the screenshot run. The test also checked PIN login, live result updates, filters, expansion, custom prompts and test-profile separation. The original browser regression exercised four viewports, sandbox execution, regeneration, theme, voice call controls with simulated Web Speech callbacks, SSE, memory hygiene and logout. No physical microphone or real speech service was used.
- **Native and Python checks** passed 19 Python tests, four Rust tests and the C++ kernel test executable. The original concurrency and WAL consistency checks ran with native and fallback engines. The native retrieval benchmark ran on synthetic data. The Rust, C++ and SQL sources were unchanged.
- **Privacy and limits**. The offline engine uses a bounded set of intents and examples. Weak factual matches request clarification. The checks cover the supplied scenarios and regression fixtures, with no unrelated article, malformed reply, repeated adjacent sentence or leaked event detected in the chat suite. They cannot prove every future free-form answer. The distribution contains no private profile, provider credential, original archive or personal memory.

## Chromium captures

### Chat stress

![Chat stress](screenshots/01_chat_normal_stress.png)

### Verified prime check

![Verified prime check](screenshots/02_chat_dsa_coding.png)

### Live Test Bench

![Live Test Bench](screenshots/03_dev_test_bench.png)

### Mind Monitor

![Mind Monitor](screenshots/04_dev_mind_monitor.png)


## Reproduce the checks

Install the dependencies described in the README. For native operation build the Rust core and C++ kernel first. Run from the extracted Codeversl-main directory. Use a clean extraction to reproduce the screenshot fixtures. The browser QA command refreshes the four PNGs.

```sh
sha256sum -c SHA256SUMS.txt
python3 build.py --web-only
(cd core_rust && cargo test --locked)
make -C engines_cpp test
python3 -m unittest discover -s tests -v
python3 -m tests.browser
python3 -m tests.patch_browser
```

The internal manifest covers all other ZIP members. The external checksum file identifies the ZIP, standalone report and browser captures.
