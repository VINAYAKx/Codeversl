"""Local browser gateway. Only the PIN-gated router consumes the event log."""

import os, secrets, asyncio, threading, time, hashlib, json, re
from typing import Literal, Annotated
from uuid import uuid4
from fastapi import FastAPI, Request, Response, HTTPException, APIRouter, Depends
from fastapi.responses import (
    HTMLResponse,
    FileResponse,
    JSONResponse,
    StreamingResponse,
)
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, Field
from app.store import ROOT, DOMAINS
from app.sandbox import verify, toolchains

WEB = ROOT / "frontend/dist"
ID = Annotated[str, Field(pattern="^[a-zA-Z0-9_-]{1,96}$")]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Send(Input):
    conversationId: ID = Field(default_factory=lambda: uuid4().hex)
    turnId: ID = Field(default_factory=lambda: uuid4().hex)
    text: str = Field(min_length=1, max_length=250000)


class Turn(Input):
    conversationId: ID
    turnId: ID


class Options(Input):
    provider: str = Field(default="offline", max_length=30)
    model: str = Field(default="", max_length=180)
    baseUrl: str = Field(default="", max_length=200)
    apiKey: str | None = Field(default=None, max_length=1000)
    voice: str = Field(default="", max_length=256)
    voiceLanguage: str = Field(default="en-US", max_length=35)
    autoVoice: bool = False
    theme: Literal["dark", "light"] = "light"


class Code(Input):
    language: str = "python"
    code: str = Field(max_length=44000)


class Pin(Input):
    pin: str = Field(max_length=128)


class Schedule(Input):
    intervalMs: int = Field(default=60000, ge=100, le=86400000)
    domainId: int = Field(default=0, ge=0, le=12)
    paused: bool = False


class Step(Input):
    track: Literal["explore", "thought", "practice", "sleep"]


class Change(Input):
    action: Literal["delete", "restore", "quarantine", "pin", "unpin"]
    expectedRevision: int = Field(ge=0)


class TestRun(Input):
    suite: Literal[
        "chat_stress", "dsa_coding", "math_logic", "isolation_diversity", "all"
    ]


class StressRun(Input):
    mode: Literal["both", "offline", "mock"] = "both"
    track: Literal["all", "chat", "code", "study", "writing", "soak"] = "all"


class CustomRun(Input):
    prompt: str = Field(min_length=1, max_length=250000)


LABEL = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
FORWARD = re.compile(rf"(?:{LABEL}\.)+(?:app\.github\.dev|githubpreview\.dev)")
HOST = re.compile(rf"{LABEL}(?:\.{LABEL})*(?::[0-9]{{1,5}})?")


def origins(port):
    local = {f"127.0.0.1:{port}", f"localhost:{port}"}
    codespaces = os.getenv("CODESPACES", "").lower() == "true"
    extra = {
        x.strip().lower()
        for x in os.getenv("BRAIN_ALLOWED_HOSTS", "").split(",")
        if x.strip()
    }
    if any(
        not HOST.fullmatch(x)
        or (":" in x and not 0 < int(x.rsplit(":", 1)[-1]) <= 65535)
        for x in extra
    ):
        raise ValueError(
            "BRAIN_ALLOWED_HOSTS requires comma-separated exact hostnames with optional ports"
        )

    def origin(host):
        if host in local:
            return "http://" + host
        if host in extra or (
            codespaces and len(host) <= 253 and FORWARD.fullmatch(host)
        ):
            return "https://" + host

    return origin


class Gate:
    def __init__(self, pin):
        self.salt = secrets.token_bytes(16)
        self.digest = self.code(pin) if pin else None
        self.sessions = {}
        self.failed = []
        self.lock = threading.Lock()

    def code(self, pin):
        return hashlib.scrypt(pin.encode(), salt=self.salt, n=16384, r=8, p=1)

    def login(self, pin):
        with self.lock:
            now = time.monotonic()
            self.failed = [f for f in self.failed if f > now - 60]
            if len(self.failed) >= 5:
                raise HTTPException(429)
            if not self.digest or not secrets.compare_digest(
                self.digest, self.code(pin)
            ):
                self.failed.append(now)
                raise HTTPException(401)
            self.failed = []
            self.sessions = {k: v for k, v in self.sessions.items() if v > now}
            key = secrets.token_urlsafe(32)
            self.sessions[key] = now + 1800
            return key

    def valid(self, key):
        with self.lock:
            return self.sessions.get(key, 0) > time.monotonic()

    def auth(self, request: Request):
        key = request.cookies.get("dev", "")
        if not self.valid(key):
            raise HTTPException(401)
        return key


def app_for(b, pin="", port=3000):
    app = FastAPI(
        openapi_url=None, docs_url=None, redoc_url=None, redirect_slashes=False
    )
    gate = Gate(pin)
    allowed_origin = origins(port)
    token = secrets.token_urlsafe(30)
    s = b.memory
    mind = b.autonomy
    slots = threading.BoundedSemaphore(2)

    def page(name):
        return HTMLResponse(
            (WEB / (name + ".html")).read_text().replace("TOKEN_HERE", token)
        )

    @app.middleware("http")
    async def protect(request: Request, call_next):
        h = request.headers
        host = h.get("host", "").lower()
        origin = allowed_origin(host)
        if (
            not origin
            or len(h.getlist("host")) != 1
            or len(h.getlist("origin")) > 1
            or h.get("origin", origin) != origin
            or h.get("sec-fetch-site") in ("same-site", "cross-site")
        ):
            return Response(status_code=403)
        request.state.forwarded = origin.startswith("https://")
        if request.method != "GET":
            if not secrets.compare_digest(
                h.get("x-csrf-token", "").encode(), token.encode()
            ):
                return Response(status_code=403)
            size = h.get("content-length", "0")
            if (
                h.get("transfer-encoding")
                or not size.isdigit()
                or len(size) > 8
                or int(size) > 3200000
            ):
                return Response(status_code=413)
            if (
                request.method != "DELETE"
                and h.get("content-type", "").split(";")[0] != "application/json"
            ):
                return Response(status_code=415)
        r = await call_next(request)
        r.headers.update(
            {
                "Cache-Control": "no-store",
                "Referrer-Policy": "no-referrer",
                "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; style-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'none'; img-src 'self' data:",
                "X-Content-Type-Options": "nosniff",
                "Permissions-Policy": "camera=(), microphone=(self)",
            }
        )
        return r

    @app.exception_handler(RequestValidationError)
    @app.exception_handler(ValueError)
    async def invalid(request, exc):
        return JSONResponse(
            {"error": "Check the input fields, provider and credentials."}, 400
        )

    @app.exception_handler(RuntimeError)
    async def conflict(request, exc):
        return JSONResponse({"error": "Busy or changed. Refresh and try again."}, 409)

    @app.get("/")
    def home():
        return page("chat")

    @app.get("/assets/{name}")
    def assets(name: str, request: Request):
        if (
            not re.fullmatch(
                r"(chat|dev|gate)\.js|style\.css|[a-zA-Z0-9_.-]+\.woff2", name
            )
            or not (WEB / name).is_file()
        ):
            raise HTTPException(404)
        if name in ("dev.js", "gate.js"):
            if not gate.digest:
                raise HTTPException(404)
            if name == "dev.js":
                gate.auth(request)
        return FileResponse(WEB / name)

    @app.get("/api/chat/session")
    def session():
        return {"csrf": token}

    @app.post("/api/chat")
    @app.post("/api/chat/send")
    def chat(x: Send):
        return b.send(x.text, x.conversationId, x.turnId)

    @app.post("/api/chat/stop")
    def stop(x: Turn):
        return {"stopped": b.stop(x.conversationId, x.turnId)}

    @app.post("/api/chat/regenerate")
    def regen(x: Turn):
        return b.send("", x.conversationId, x.turnId, True)

    @app.get("/api/chat/conversations")
    def history():
        return [
            dict(id=i, title=t)
            for i, t in s.query(
                "SELECT c.id,c.title FROM conversations c JOIN messages m ON m.cid=c.id GROUP BY c.id ORDER BY max(m.id) DESC"
            )
        ]

    @app.get("/api/chat/conversations/{cid}")
    def messages(cid: ID):
        return [
            dict(turnId=t, role=r, text=m)
            for t, r, m in s.query(
                "SELECT turn,role,body FROM messages WHERE cid=? ORDER BY id", cid
            )
        ]

    @app.get("/api/chat/presence")
    def presence():
        v = s.get("chemistry", {})
        return dict(
            state="idle",
            mood="tired"
            if v.get("sleep_due")
            else "warm"
            if v.get("oxytocin", 0) > 700
            else "calm",
        )

    @app.get("/api/chat/settings")
    def settings():
        return b.prefs

    @app.patch("/api/chat/settings")
    def update(x: Options):
        fields = x.model_dump(exclude_unset=True)
        if "provider" in fields and x.provider != b.prefs["provider"]:
            fields.setdefault("baseUrl", "")
        return b.settings(fields)

    @app.post("/api/chat/sandbox")
    def sandbox(x: Code):
        if not slots.acquire(False):
            raise HTTPException(429)
        try:
            return verify(x.language, x.code)
        finally:
            slots.release()

    if not pin:
        return app

    @app.get("/dev")
    def console(request: Request):
        return page("dev" if gate.valid(request.cookies.get("dev", "")) else "gate")

    @app.post("/api/dev/session")
    def login(x: Pin, response: Response, request: Request):
        response.set_cookie(
            "dev",
            gate.login(x.pin),
            httponly=True,
            secure=request.state.forwarded,
            samesite="strict",
            max_age=1800,
        )
        return {"ok": True}

    dev = APIRouter(prefix="/api/dev", dependencies=[Depends(gate.auth)])

    tests_lock = threading.BoundedSemaphore(1)

    def execute_tests(suite, request, prompt=None):
        from app.bench import run_suite

        if not tests_lock.acquire(False):
            raise HTTPException(429)
        try:
            run_id = request.headers.get("x-test-run", "")

            def progress(case, index, total):
                if prompt is None and re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", run_id):
                    b.events.emit(
                        "tests.case",
                        dict(runId=run_id, index=index, total=total, case=case),
                    )

            return run_suite(suite, prompt, progress)
        finally:
            tests_lock.release()

    from app.bench import StressBench

    stress = StressBench()

    @dev.post("/tests/stress", status_code=202)
    def start_stress(x: StressRun):
        return stress.start(x.mode, x.track)

    @dev.get("/tests/stress/{run}")
    def stress_progress(run: ID, after: int = 0):
        return stress.get(run, max(0, after))

    @dev.get("/tests/stress/{run}/report")
    def stress_report(run: ID):
        return JSONResponse(
            stress.get(run, full=True),
            headers={
                "Content-Disposition": 'attachment; filename="stress-report.json"'
            },
        )

    @dev.post("/tests/run")
    def tests(x: TestRun, request: Request):
        return execute_tests(x.suite, request)

    @dev.post("/tests/custom")
    def custom(x: CustomRun, request: Request):
        if not x.prompt.strip():
            raise HTTPException(400)
        return execute_tests("custom", request, x.prompt)

    @dev.delete("/session")
    def logout(response: Response, key: str = Depends(gate.auth)):
        with gate.lock:
            gate.sessions.pop(key, None)
        response.delete_cookie("dev")
        return {"ok": True}

    @dev.get("/toolchains")
    def tools_installed():
        return toolchains()

    @dev.get("/state")
    def state():
        totals = dict(
            s.query(
                "SELECT domain,count(*) FROM facts WHERE deleted=0 AND quarantine IS NULL GROUP BY domain"
            )
        )
        return dict(
            engines=b.status(),
            scheduler=mind.opts,
            job=mind.job[0] if mind.job else None,
            chemistry=s.get("chemistry", {}),
            domains=[
                dict(id=i, name=t, count=totals.get(i, 0))
                for i, t in enumerate(DOMAINS, 1)
            ],
        )

    @dev.patch("/scheduler")
    def schedule(x: Schedule):
        mind.configure(**x.model_dump(exclude_unset=True))
        return mind.opts

    @dev.post("/step", status_code=202)
    def step(x: Step):
        key, _ = mind.submit(x.track)
        return dict(jobId=key, track=x.track)

    @dev.get("/working-memory/{cid}")
    def inspect(cid: ID):
        return b.context(cid)

    @dev.get("/facts")
    def facts(query: str = "", scope: str = "all", after: int = 0):
        where = {
            "all": "1",
            "junk": "quarantine IS NOT NULL",
            "pinned": "pinned=1",
            "deleted": "deleted=1",
        }.get(scope, "1")
        return [
            dict(id=i, title=t, pinned=p, quarantine=q, deleted=d, revision=r)
            for i, t, p, q, d, r in s.query(
                "SELECT id,title,pinned,quarantine,deleted,revision FROM facts WHERE id>? AND instr(lower(title),lower(?))>0 AND "
                + where
                + " ORDER BY id LIMIT 40",
                after,
                query,
            )
        ]

    @dev.patch("/facts/{i}")
    def change(i: int, x: Change):
        with s.lock:
            if not s.query(
                "SELECT id FROM facts WHERE id=? AND revision=?", i, x.expectedRevision
            ):
                raise HTTPException(409)
            action = dict(
                pin="pinned=1",
                unpin="pinned=0",
                delete="deleted=1",
                quarantine="quarantine='manual'",
                restore="deleted=0,quarantine=NULL",
            )[x.action]
            s.batch(
                [
                    [
                        "UPDATE facts SET revision=revision+1,"
                        + action
                        + " WHERE id=?",
                        [i],
                    ]
                ]
            )
            s.refresh()
        b.events.emit("hygiene", dict(id=i, action=x.action))
        return {"ok": True}

    @dev.get("/events")
    async def stream(request: Request, key: str = Depends(gate.auth)):
        raw = request.headers.get("last-event-id", "")

        async def generate():
            n = int(raw) if raw.isdigit() and len(raw) < 18 else 0
            yield "retry: 2000\n\n"
            last = time.monotonic()
            while gate.valid(key) and not await request.is_disconnected():
                if n > b.events.seq:
                    n = 0
                    yield "event: reset\ndata: {}\n\n"
                rows = b.events.after(n)
                if rows and rows[0]["seq"] > n + 1:
                    yield "event: reset\ndata: {}\n\n"
                for item in rows:
                    if not gate.valid(key):
                        return
                    n = item["seq"]
                    yield f"id: {n}\ndata: {json.dumps(item)}\n\n"
                if time.monotonic() - last > 10:
                    yield ": heartbeat\n\n"
                    last = time.monotonic()
                await asyncio.sleep(0.18)

        return StreamingResponse(
            generate(),
            media_type="text/event-stream",
            headers={"X-Accel-Buffering": "no"},
        )

    app.include_router(dev)
    return app
