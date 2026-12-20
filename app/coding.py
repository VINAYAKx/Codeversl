"""Bounded offline synthesis. Only fixed lessons reach the automatic verifier."""

import os
import re
import shutil
import subprocess
from html.parser import HTMLParser
from app.algorithms import LESSONS, Lesson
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
