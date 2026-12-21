"""Bounded offline synthesis. Only fixed lessons reach the automatic verifier."""

import os
import re
import shutil
import subprocess
from html.parser import HTMLParser
from app.algorithms import LESSONS as BASIC, Lesson
from app.advanced import catalog

LESSONS = {**catalog(), **BASIC}
from app.web_starters import STARTERS
from app.sandbox import run


def detect(words):
    for key, project in STARTERS.items():
        if re.search(r"\b(?:" + project.match + r")\b", words):
            if key != "snake" or re.search(
                r"\b(game|play|html|js|javascript|build|code|make|create)\b", words
            ):
                return key
    for key, lesson in LESSONS.items():
        if re.search(r"\b(?:" + lesson.match + r")\b", words):
            if key == "prime" and re.search(
                r"\bprime (minister|video|meridian|time)\b", words
            ):
                continue
            if key == "reverse" and not re.search(r"\brevers", words):
                return "starter"
            return key
    if re.search(
        r"\b(code|coding|implement|programming|dsa|pseudocode|debug|algorithm|leetcode)\b",
        words,
    ) or (
        re.search(
            r"\b(write|make|build|design|create|generate|develop|solve|program|show|give|need|want)\b",
            words,
        )
        and re.search(
            r"\b(python|javascript|html|js|css|app|software|api|website|game|function|program|script|class|site|bot|dashboard|sql|java|rust|react|server|frontend|backend)\b",
            words,
        )
    ):
        return "starter"


class Document(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []
        self.tags = set()

    def handle_starttag(self, tag, attrs):
        self.tags.add(tag)
        if tag not in {"meta", "input", "br", "hr", "img", "link"}:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if not self.stack or self.stack.pop() != tag:
            raise ValueError("Unbalanced HTML")


def check_project(project):
    parser = Document()
    try:
        parser.feed(project.render())
        parser.close()
    except ValueError:
        return "invalid HTML"
    if (
        parser.stack
        or not {"html", "head", "title", "style", "body", "script"} <= parser.tags
    ):
        return "invalid HTML"
    node = shutil.which("node")
    if not node:
        return "HTML only"
    try:
        result = subprocess.run(
            [node, "--check", "-"],
            input=project.script.encode(),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=3,
            env={k: v for k, v in os.environ.items() if k in ("PATH", "SystemRoot")},
        )
    except (OSError, subprocess.TimeoutExpired):
        return "JS check unavailable"
    return "syntax passed" if result.returncode == 0 else "invalid JS"


SKELETON = Lesson(
    "",
    "This runnable Python starter separates input, processing and output. Replace the body of `process` with your own rules.",
    "n",
    "n",
    """def process(items):
    return [item.strip() for item in items if item.strip()]


def main():
    items = [" First task ", "", "Second task"]
    print(process(items))""",
    "main()",
    "['First task', 'Second task']",
    ("process([]) == []", 'process([" x ", "  "]) == ["x"]'),
    "Start with one example input and the output you expect. Then put that rule in `process`.",
)


def answer(key, trace):
    trace["lesson"] = key
    if key in STARTERS:
        project = STARTERS[key]
        status = trace["sandboxStatus"] = check_project(project)
        if status not in ("syntax passed", "HTML only", "JS check unavailable"):
            return (
                "I found a syntax problem in the local starter. I can’t verify it here."
            )
        note = (
            "HTML structure and JavaScript syntax passed."
            if status == "syntax passed"
            else "HTML structure passed. Install Node.js to check JavaScript syntax."
        )
        return f"Save this as `index.html` and open it in a browser. {project.hint}\n\n```html\n{project.render()}\n```\n\n{note}"
    a = LESSONS.get(key, SKELETON)
    intro = ""
    if key == "starter":
        intro = "I can’t build that full project offline. Connect an API model in Settings for custom coding.\n\n"
    code = a.code + "\n\n" + ("main()" if key == "starter" else f"print({a.demo})")
    tests = "\n".join("assert " + expr for expr in a.tests)
    result = run(code, tests)
    status = result["status"]
    actual = result.get("stdout", "").strip()
    if status == "passed" and actual != a.output:
        status = "output mismatch"
    trace.update(sandboxStatus=status, checks=len(a.tests), mode=result.get("mode"))
    note = (
        f"**Verified · {len(a.tests)}/{len(a.tests)} checks passed** · Output `{actual}`"
        if status == "passed"
        else "Verification failed. I couldn’t confirm this example here."
    )
    avg = " average" if key in ("quick", "two_sum", "anagram") else ""
    return f"{intro}{a.explanation}\n\n```python\n{code}\n```\n\n{note}\n\nTime O({a.time}){avg} · Space O({a.space})"


def follow(key, words):
    if key in STARTERS:
        project = STARTERS[key]
        return f"For {project.title}, the `<style>` block controls the appearance and the `<script>` block handles interaction. {project.hint}"
    a = LESSONS.get(key, SKELETON)
    if re.search(r"\b(time|space|complexity|efficient)\b", words):
        return f"The time cost is O({a.time}) and the extra space is O({a.space}). {a.explanation}"
    return a.example


def recipe(text):
    from app.recipes import PROGRAMS
    from app.kernel import norm
    from app.sandbox import verify

    words = norm(text)
    aliases = {
        "js": "javascript",
        "ts": "typescript",
        "c++": "cpp",
        "c++20": "cpp",
        "sqlite": "sql",
        "rs": "rust",
    }
    languages = {aliases.get(k, k) for k in words.split()}
    for (lang, title), (source, expected) in PROGRAMS.items():
        if lang not in languages:
            continue
        terms = set(norm(title).split()) - {"a", "the", "in"}
        if not terms.issubset(set(words.split())):
            continue
        result = verify(lang, source)
        passed = (
            result.get("status") == "passed"
            and result.get("stdout", "").strip() == expected
        )
        if lang == "html":
            note = (
                "HTML structure passed. Browser behavior hasn’t been tested here."
                if passed
                else "Structure check failed."
            )
        elif passed:
            note = f"**Verified · sample run passed** · Output `{expected}`"
        else:
            note = f"Sample verification incomplete ({result['status']})."
        return (
            f"Here’s a runnable {title} example from the local {lang} library.\n\n```{lang}\n{source}\n```\n\n{note}",
            result["status"],
        )


def blueprint(text):
    import re

    if not re.search(
        r"\b(full.stack|multi.file|frontend and backend|backend and frontend)\b",
        text,
        re.I,
    ):
        return
    focus = [
        (
            "chat|live|stream|real.time",
            "events",
            "Use an ordered event ID and resume from the last acknowledged ID after reconnecting.",
            "Disconnect during a send and check that reconnecting shows the message once.",
        ),
        (
            "cart|checkout|payment|booking|stock|inventory",
            "orders",
            "Reserve stock and write the order in one database transaction. Use an idempotency key for retries.",
            "Submit the same order twice and verify that stock falls only once.",
        ),
        (
            "game|canvas",
            "scores",
            "Update physics with a fixed timestep and keep rendering separate. Validate score submissions on the server.",
            "Test edge collisions and simultaneous hits before storing the score.",
        ),
        (
            "authentication|auth|tenant",
            "accounts",
            "Use a maintained identity provider and authorize every row against the active account.",
            "Check that signing out revokes the session and that data stays per account.",
        ),
        (
            "planner|board|task|reminder",
            "tasks",
            "Store times in UTC alongside the calendar time zone. Schedule reminders by a stable task ID.",
            "Edit a deadline twice and check only the last reminder fires.",
        ),
    ]
    resource, rule, test = next(
        ((r, a, b) for pattern, r, a, b in focus if re.search(pattern, text, re.I)),
        (
            "records",
            "Validate fields on the server and paginate by stable identifiers.",
            "Create, refresh and remove a record in a fresh test profile.",
        ),
    )
    return f"""I can outline this project offline. A complete, tested implementation needs additional development or a connected model.

### Suggested files

- `web/index.html` — responsive view with loading, empty and error states.
- `web/client.js` — read and submit `/api/{resource}` requests.
- `server/routes.py` — validate inputs, authorize access and commit updates.
- `db/schema.sql` — define `{resource}` with an ID, owner, creation time and version.

### Key decision

{rule}

### First integration check

{test}"""


def review(text):
    if not re.search(
        r"\b(debug|bug|fix|wrong|never|race|leak|risk|precision|vulnerable)\b",
        text,
        re.I,
    ):
        return
    rules = [
        (
            r"range\s*\(\s*len\(.+?\)\s*\+\s*1",
            "The upper bound includes an invalid index. Use `range(len(items))` or iterate over the values directly.",
        ),
        (
            "race|racing|shared counter",
            "The read and write can interleave. Guard both with one lock or use an atomic update. Check the final count over repeated runs.",
        ),
        (
            "sql injection|concatenat.*query|query.*concatenat",
            "Bind each value as a parameter. For SQLite, use `db.execute('SELECT name FROM items WHERE id = ?', (item_id,))` and validate allowed column names separately.",
        ),
        (
            "raw pointer|memory leak",
            "Make ownership explicit with RAII. A `std::unique_ptr` releases its object automatically on early returns.",
        ),
        (
            "while true|infinite loop",
            "The loop has no exit condition. Bound the iterations or add a reachable break when the task finishes.",
        ),
        (
            "mutable default",
            "Use `None` as the default and create a fresh list inside the function. Mutable defaults are shared across calls.",
        ),
        (
            "eras|remov.*iterat",
            "Filter into a new list or iterate over a copy. Removing the current element shifts the following index.",
        ),
        (
            "integer division",
            "Both operands are integers. Cast one to double before division and check for a zero divisor.",
        ),
        (
            "unawaited|coroutine",
            "Await the coroutine in an async function or create a task and retain it until completion.",
        ),
        (
            "recursive|recursion",
            "Return a result in the base case and reduce the input at every recursive call. Check zero and one separately.",
        ),
    ]
    return next((v for k, v in rules if re.search(k, text, re.I)), None)
