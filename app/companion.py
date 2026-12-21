"""Composition root for per-profile services."""

import os, re, threading, json, ast
from uuid import uuid4
from concurrent.futures import Future
from app.store import Store, DOMAINS, READINGS, setting, insert, tags
from app.mind import Mind, Events
from app.kernel import norm
from language_cortex import clean, topic, mood
from reasoning_and_research_cortex import calculate, configure, example
from app.sandbox import repair


class DefaultModeNetwork:
    def __init__(self, brain):
        self.brain = brain

    def daydream(self):
        return self.brain.autonomy.step("thought").get("payload")


class SyntheticLivingBrain:
    def __init__(
        self, creator_name=None, *, db=None, fresh=False, background=True, online=False
    ):
        self.memory = s = Store(db, fresh=fresh)
        if not fresh and not s.graph.docs and not s.get("import"):
            s.batch(
                [
                    insert(
                        r["title"],
                        r["summary"],
                        r["domain"],
                        r["source"],
                        tags(r["title"], r["summary"]),
                    )
                    for r in READINGS[3::4]
                ]
            )
            s.refresh()
        self.events = Events()
        self.events.emit("engine", s.status)
        self.prefs = s.get(
            "preferences",
            dict(
                provider=os.getenv("SLB_LLM_PROVIDER", "offline"),
                model=os.getenv("SLB_LLM_MODEL", ""),
                baseUrl=os.getenv("SLB_LLM_BASE_URL", ""),
                theme="light",
                voice="",
                voiceLanguage="en-US",
                autoVoice=False,
            ),
        )
        self.guard = threading.RLock()
        self.active = {}
        self.locks = {}
        self.slots = threading.BoundedSemaphore(2)
        self.provider = None
        self.keys = {}
        try:
            self.settings(self.prefs, False)
        except ValueError:
            self.prefs.update(provider="offline", model="", baseUrl="")
        self.autonomy = Mind(s, self.events, background, online)
        self.dmn = DefaultModeNetwork(self)
        self.pending = None
        self.closed = False

    def status(self):
        return self.memory.status

    def settings(self, patch, persist=True):
        with self.guard:
            conf = dict(self.prefs, **patch)
            key = conf.pop("apiKey", None)
            name = conf["provider"]
            if key is None:
                key = self.keys.get(name, "")
            model = configure(name, conf["model"], conf["baseUrl"], key)
            if persist:
                self.memory.batch([setting("preferences", conf)])
            self.keys[name] = key
            self.prefs = conf
            self.provider = model
            return conf

    def curiosity_candidates(self):
        return [
            r["title"]
            for r in READINGS
            if not self.memory.query("SELECT id FROM facts WHERE title=?", r["title"])
        ]

    def pick_curiosity(self):
        self.pending = self.memory.pick(
            lock=self.autonomy.opts["domainId"],
            interval=self.autonomy.opts["intervalMs"],
        )
        return self.pending["title"] if self.pending else None

    def explore(self, topic=None, **opts):
        pick = self.pending
        self.pending = None
        if topic and (not pick or pick["title"] != topic):
            raise ValueError("Reserve the topic with pick_curiosity first")
        return self.autonomy.step("explore", pick).get("payload")

    def sleep(self):
        return self.autonomy.step("sleep")

    def evolve(self):
        return self.autonomy.step("practice")

    def context(self, cid):
        turns = self.memory.query(
            "SELECT role,body FROM messages WHERE cid=? ORDER BY id DESC LIMIT 24", cid
        )[::-1]
        return dict(
            turns=turns,
            **self.memory.get(
                "context:" + cid, dict(topic="", goal="", mood="calm", cursor=0)
            ),
        )

    def say(self, text):
        return clean(text)

    def hear(self, text, *, conversation_id="cli", **kwargs):
        return self.send(text, conversation_id)["text"]

    def stop(self, cid, turn):
        with self.guard:
            cancel = self.active.get((cid, turn))
            if cancel:
                cancel.set()
            return bool(cancel)

    def send(self, text, cid="cli", turn=None, regenerate=False):
        turn = turn or uuid4().hex
        with self.guard:
            lock = self.locks.setdefault(cid, threading.RLock())
        with lock:
            s = self.memory
            cancel = threading.Event()
            if regenerate:
                rows = s.query(
                    'SELECT turn,body FROM messages WHERE cid=? AND role="user" ORDER BY id DESC LIMIT 1',
                    cid,
                )
                if not rows or rows[0][0] != turn:
                    raise ValueError()
                text = rows[0][1]
            elif s.query("SELECT 1 FROM messages WHERE cid=? AND turn=?", cid, turn):
                raise ValueError()
            if not text.strip() or len(text) > 24000:
                raise ValueError()
            with self.guard:
                self.active[cid, turn] = cancel
            self.autonomy.turn(1)
            try:
                ctx = self.context(cid)
                if regenerate:
                    ctx["turns"] = ctx["turns"][:-2]
                ctx["mood"] = mood(text)
                try:
                    reply = clean(self.route(text.strip(), ctx, cancel))[:26000]
                except (ArithmeticError, ValueError, SyntaxError, RecursionError):
                    reply = "I could not verify that expression. Check its notation and limits."
                except Exception as exc:
                    self.events.emit("chat_error", {"type": type(exc).__name__})
                    reply = "I couldn’t finish this request. Try a shorter question."
                with self.guard:
                    stopped = cancel.is_set()
                    self.active.pop((cid, turn), None)
                if stopped:
                    reply = ""
                rows = []
                mid = ""
                if not stopped:
                    if not regenerate:
                        rows = [
                            [
                                "INSERT OR IGNORE INTO conversations VALUES(?,?)",
                                [cid, text[:70]],
                            ],
                            [
                                "INSERT INTO messages(cid,turn,role,body) VALUES(?,?,'user',?)",
                                [cid, turn, text],
                            ],
                        ]
                    rows.extend(
                        [
                            [
                                "INSERT INTO messages(cid,turn,role,body) VALUES(?,?,'assistant',?) ON CONFLICT(cid,turn,role) DO UPDATE SET body=excluded.body",
                                [cid, turn, reply],
                            ],
                            setting(
                                "context:" + cid,
                                {k: v for k, v in ctx.items() if k != "turns"},
                            ),
                        ]
                    )
                    s.batch(rows)
                    mid = str(
                        s.query(
                            "SELECT id FROM messages WHERE cid=? AND turn=? AND role='assistant'",
                            cid,
                            turn,
                        )[0][0]
                    )
                    self.events.emit("chemistry", s.tick("chat"))
                return dict(
                    text=reply,
                    turnId=turn,
                    conversationId=cid,
                    messageId=mid,
                    status="stopped" if stopped else "complete",
                    presence=dict(state="idle", mood=ctx["mood"]),
                )
            finally:
                with self.guard:
                    self.active.pop((cid, turn), None)
                self.autonomy.turn(-1)

    def route(self, text, ctx, cancel):
        low = text.lower()
        s = self.memory
        words = norm(low)
        if re.match(r"^(python(?:3(?:\.\d+)?)?|py)\s+\S+\.py\b", low):
            ctx["topic"] = "Python command"
            return (
                "That command runs a Python file. Open a terminal in the folder containing the file and enter `"
                + text.replace("`", "")
                + "`. If it fails, paste the traceback and I can help interpret it."
            )
        if low.startswith("/teach ") and " is " in low:
            k, v = re.split(" is ", text[7:], maxsplit=1, flags=re.I)
            s.batch([["INSERT OR REPLACE INTO lessons VALUES(?,?)", [norm(k), v]]])
            return "I'll remember that definition."
        if low.startswith("/verify "):
            try:
                ast.parse(text[8:])
                return "Python syntax passed. No code ran."
            except SyntaxError as exc:
                return f"Syntax problem on line {exc.lineno}."
        if words in ("why", "how so", "explain that") and ctx.get("math"):
            return "I evaluated the expression as an exact fraction and checked the same result independently with SymPy."
        ctx.pop("math", None)
        result = calculate(text, s.graph)
        if result is not None:
            ctx.update(topic="Mathematics", math=text)
            return result
        if words in ("hi", "hello", "hey", "hello there"):
            return "Hi! What would you like to work on?"
        if words in ("thank you", "thanks"):
            return "You're welcome."
        if words in ("who are you", "what can you do"):
            return "I’m Codeversl. I can search local knowledge, remember definitions, solve equations and check small Python programs."
        if "fibonacci" in low:
            ctx.update(topic="Fibonacci", goal=text[:240])
            return example()
        if re.search(r"\b(need|want|goal|help|build|write|learn)\b", low):
            ctx["goal"] = text[:250]
        follow = words in (
            "why",
            "more",
            "explain",
            "tell me more",
            "continue",
            "what else",
            "how",
            "go on",
            "example",
        )
        if not follow:
            ctx["topic"] = topic(text) or text[:100]
            ctx["cursor"] = 0
        key = norm(re.sub("^(define|what is|who is) ", "", low))
        stored = s.query("SELECT definition FROM lessons WHERE term=?", key)
        if stored:
            return stored[0][0]
        if low.startswith("define "):
            row = s.query("SELECT entry FROM lexicon WHERE word=?", key)
            if row:
                entry = json.loads(row[0][0])
                if isinstance(entry, dict) and entry.get("definition"):
                    return str(entry["definition"])
        if self.provider:
            answer = self.ask_model(text, ctx, cancel)
            if answer:
                return answer
        hits = s.search(ctx["topic"], 8)
        if hits:
            i = ctx["cursor"] if follow else 0
            if i < len(hits):
                ctx["cursor"] = i + 1
                d = hits[i]
                return f"**{d['title']}**\n\n{d['summary']}"
            return "I've reached the end of the related local readings. Which angle should we try next?"
        if follow and ctx["turns"]:
            return (
                "Could you specify which part of the last answer you want to explore?"
            )
        return "I don’t have a reliable local answer yet. Share a definition with `/teach term is definition` or connect a model in Settings."

    def ask_model(self, text, ctx, cancel):
        if not self.slots.acquire(False):
            return None
        future = Future()
        model = self.provider

        def ask():
            try:
                sysmsg = (
                    "Give a clear answer. Do not invent tool results. Goal: "
                    + ctx["goal"]
                    + " Topic: "
                    + ctx["topic"]
                )
                history = [*ctx["turns"], ["user", text]]
                answer = model.chat(sysmsg, history)

                def guard(m):
                    code = m[1]
                    result = repair(
                        code,
                        "",
                        lambda c, r: (
                            model.chat(
                                "Return only corrected Python source, no fences.",
                                [("user", c + "\\n" + r["status"])],
                            )
                            if not cancel.is_set()
                            else c
                        ),
                    )
                    if result["status"] == "passed":
                        return (
                            "```python\n"
                            + result["code"]
                            + "\n```\n\nRan in isolation without independent tests."
                        )
                    return "I withheld a Python block that failed the sandbox check."

                future.set_result(
                    re.sub(
                        r"```(?:python|py)\s*\n(.*?)```",
                        guard,
                        answer,
                        flags=re.S | re.I,
                    )
                )
            except Exception as exc:
                self.events.emit("provider", {"type": type(exc).__name__})
                future.set_result(None)
            finally:
                self.slots.release()

        threading.Thread(target=ask, daemon=True).start()
        while not cancel.wait(0.03):
            if future.done():
                return future.result()

    def shutdown(self):
        if not self.closed:
            self.closed = True
            self.autonomy.close()
            self.memory.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.shutdown()
