# Codeversl · Rebuilt release

This is the **Phase 5.2** package. It contains the complete rebuilt application, browser assets, source, native build instructions and release tests. The first four phase ZIPs are independent historical checkpoints of this reconstruction. You do not need to install them in order.

The original Cloud workspace was unavailable. This edition was reconstructed from the verified original upload, your specifications and the earlier reports. Its implementation, checksums and test counts differ from the earlier run. The code-only distribution excludes all personal memory, uploaded files and backups.

## Start here

Use Python 3.12 on Linux. Extract the Phase 5.2 ZIP into a new folder and open a terminal in the extracted `Codeversl-main` folder. Keep a separate copy of the original ZIP you initially uploaded.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
```

**If you want your previous knowledge and original modules**, restore them before first launch. Replace the example path with the path of your original, unmodified upload.

```sh
python3 import_original.py /path/to/Codeversl-main.zip
```

The importer validates the upload's SHA-256, saves the untouched archive in `backups/phase-1` and installs local compatibility modules. It preserves the memory JSON byte for byte. In the working copy of the skills manifest it deprecates the v2 and v7 curiosity rankers. Imported code in the skills manifest is never executed. The installer refuses conflicting files. Without the original ZIP you can still use the rebuilt app and its small built-in reading set. Use a new database path if you first experimented without the original data.

```sh
python3 run.py --dev
```

Choose a private PIN of 4 to 128 characters at the hidden prompt. Open the two URLs printed by the launcher in separate windows on the same machine.

| Window | Default address | Quick check |
|---|---|---|
| Conversation | `http://127.0.0.1:3000/` | Try `1/3+1/6`, then `why?` or `Write Python for Fibonacci`. |
| Mind monitor | `http://127.0.0.1:3000/dev` | Sign in. Pause the scheduler and step Explore. Expand a matrix event to see each contribution. |

Use `python3 run.py` for chat alone. Use Ctrl+C to stop. The bundled web assets and fallback engines work without Rust, Node.js or a C++ build. Python must have SQLite 3.38+ with FTS5. Linux uses libseccomp2 when present. A restricted subprocess also works without the library. Windows and macOS branches have not been exercised on those operating systems. Install Node.js 20+ to run the JavaScript syntax checks in the Live Test Bench.

### Launch options

| Option | Effect |
|---|---|
| `--port 3400` | Change both local addresses. |
| `--db data/second.db` | Use a separate profile. One process owns each profile. |
| `--no-background` | Suspend automatic work at launch. Manual steps remain available. |
| `--online` | Permit Wikipedia summaries during exploration. |
| `--rebuild-web` | Recompile the TypeScript files using Node and npm. |
| `--once --track explore` | Run one track from the command line and exit. |

For unattended developer access set `BRAIN_DEV_ENABLED=1` and supply `BRAIN_DEV_PIN` through the local process environment. A missing PIN disables developer routes. Sessions expire after 30 minutes. Select Lock to revoke a session. The PIN protects the developer features only. Chat is unauthenticated and stored locally without encryption. Use a trusted machine and keep the service on loopback.

## Phase 5.2 stress bench

See [the measurement report](STRESS_TEST_REPORT.md) and [recorded rounds](qa/stress-report.json). Open **Live Test Bench → Adversarial Stress Test** in the PIN-protected developer window. Select an individual track or the full 373-round suite. Selecting both modes starts two independent workers with fresh temporary databases, so the combined total is 746. The 5.1 column comes from the historical run in `qa/baseline-5.1.json`. The mock provider listens on loopback and uses generated data. No user chat or saved provider keys are needed. The bench runs local compilers and uses CPU, RAM and temporary disk space.

The gateway accepts `POST /api/dev/tests/stress` with `{"mode":"both","track":"all"}`. Choose `offline`, `mock` or `both` and one of `all`, `chat`, `study`, `writing`, `code` or `soak`. Use the returned `runId` in `GET /api/dev/tests/stress/{runId}?after=0` and `GET /api/dev/tests/stress/{runId}/report`. The offset counts rows already received. Download the JSON before starting the next run. Only the latest in-memory run remains available. Inspect local tools at `GET /api/dev/toolchains`. All these routes require developer authentication. POST requests also require the CSRF token.

### Quick tests and private forwarding

Keep the port private. In a GitHub Codespace with `CODESPACES=true`, open the private forwarded HTTPS URL from the Ports panel and append `/dev` for the developer surface. The gateway accepts matching HTTPS origins for subdomains of `app.github.dev` and `githubpreview.dev`. For a different trusted HTTPS proxy, set `BRAIN_ALLOWED_HOSTS=dev.example.org,other.example.org:8443` before launch. List exact hostnames with optional ports, without schemes, paths or wildcards. Preserve the browser Host header at the proxy. Loopback retains its HTTP host and port checks. Forwarded developer cookies require HTTPS. CSRF and developer PIN checks remain active. This setting does not add authentication to chat.

Open **Live Test Bench** in `/dev`. The custom runner and suites use the same offline router in a temporary profile with the 12 bundled starter readings. Each run starts fresh. A suite can exercise follow-ups within a conversation. Your active chat, imported memory, provider keys and scheduler stay separate. Select a score filter and expand a row to inspect the prompt and full reply. A custom pass checks that the reply completed and passed basic safety and applicable code checks. It cannot judge arbitrary answer correctness.

The session cookie and `X-CSRF-Token` are required on both JSON POST routes.

| Endpoint | Body |
|---|---|
| `/api/dev/tests/run` | `{"suite":"all"}` or one of `chat_stress`, `dsa_coding`, `math_logic`, `isolation_diversity` |
| `/api/dev/tests/custom` | `{"prompt":"Solve Two Sum"}` |

The response includes `passed`, `failed`, `total` and `cases`. The UI supplies an optional `X-Test-Run` identifier to receive per-case progress through the existing authenticated event stream. Custom prompts stay out of that stream.

## Using the companion

Use the sidebar to create conversations or search titles. Press Enter to send or Shift+Enter for a line break. Attach text using the plus button. Each input can contain up to 250,000 characters. Text over 8,000 characters is indexed as a document in the current conversation. Ask a separate question about it. The browser shows recent messages first and paginates blocks above 6,000 characters. Stop cancels a pending answer. Regenerate replaces the latest response. The companion retains twelve recent exchanges, selected facts, up to six recent groups of topic excerpts, an inferred mood, a goal and a topic per conversation. The avatar breathes, blinks, tracks the pointer and follows voice timing and coarse mood.

Choose an input language and voice in Settings. Tap the microphone to dictate or hold and release after consenting. Auto voice reads replies. Voice call returns to listening after a response. Interrupt stops playback and requests cancellation. Use headphones for better recognition while talking over speech. Recognition and synthesis depend on the browser and can use external services even in offline mode. Use typed chat if you need to avoid transmitting audio.

The offline engine offers intent routing, gated lookup, definitions, everyday advice, exact arithmetic, limited symbolic math, 47 Python algorithm examples and five self-contained HTML starters. Use the Copy button on an HTML block and save it as `index.html`. The browser does not automatically execute the generated HTML. Python lessons use explicit assertions plus a printed example. Big-O estimates use the standard unit-cost model. Try `/teach snow is frozen water` and `define snow`. For open-ended dialogue, select a model in Settings. Enter the exact model ID served by your provider.

| Provider | Connection |
|---|---|
| Ollama, llama.cpp, LM Studio | Loopback defaults at ports 11434, 8080 or 1234 with the OpenAI-compatible /v1 API |
| OpenAI, Gemini | `OPENAI_API_KEY`, `GEMINI_API_KEY` |
| Anthropic, OpenRouter, Groq | `ANTHROPIC_API_KEY`, `OPENROUTER_API_KEY`, `GROQ_API_KEY` |

The starting configuration can use `SLB_LLM_PROVIDER`, `SLB_LLM_MODEL` and `SLB_LLM_BASE_URL`. Saved preferences override these defaults. Hosted providers use fixed HTTPS endpoints. Keys typed in Settings stay in memory. Restarting clears them. A connected model may receive recent conversation, saved personal facts, topic excerpts and relevant passages from attached documents. Use only a provider you trust. Pure personal recall runs locally. If you change providers, prior conversations are still available to the new provider when you continue them.

Set `BRAIN_MAX_TOKENS` to control the per-request output cap, default 16,384 and range 4,096–65,536. Ordinary replies request up to 4,096 tokens. Large drafts can use multiple calls. The default `BRAIN_MODEL_TIMEOUT` is 110 seconds per call, configurable from 1 to 300. The model adapter collects streamed OpenAI-compatible responses. The browser receives the completed reply. Provider limits still apply. The application ceiling is 220,000 reply characters. Stopping a reply cannot recall a request already transmitted. If a provider fails, the local route remains available.

### Autonomous work

The core controls an idle clock. Separate workers propose or process readings, compare graph connections, test generated Python and arithmetic, and consolidate statistics. The monitor exposes pause, resume, manual steps, a domain lock, interval controls, coverage, neurochemistry, event evidence, working context and reversible hygiene changes. A chat turn cancels the active worker. A reserved topic can remain in history after cancellation.

The 12-domain selector rejects noisy titles and exact duplicates. The token or character-trigram Jaccard boundary is 0.45. A domain may occur at most twice in five picks and a completed free window of fifteen must span at least six domains. A domain lock or exhausted reading set can leave no eligible item. Such a step skips. The built-in set of 48 readings is finite. The optional online mode looks up the selected topics. Graph hypotheses describe observations within the local collection. The chemistry model is a simulation.

### Shell and code execution

Run `python3 synthetic_living_brain.py --db data/shell.db` or either of the other original script names. Use `/explore`, `/dream`, `/practice`, `/sleep` and `/quit` in the shell. `/verify print(4)` checks Python syntax without execution. The local importer also restores access to WernickeArea, BrocaArea, CalcEngine, CodeVerifier, CodeSynth, BM25 and LLMBridge. These legacy classes are optional. The new shell and UI use the rebuilt services. Prior command and hook behavior may differ.

Run in sandbox supports a restricted subset of Python. On POSIX, the app can also execute reviewed JavaScript, TypeScript, C++20 and Rust examples or simple numeric print expressions under resource limits in fresh directories. Other external programs are blocked. Use `npm ci` under `frontend` for the pinned TypeScript compiler and install Node, g++ and rustc on PATH. SQLite uses a separate in-memory, read-only query process. HTML checks cover structure only. Treat the compiler environment as trusted. Never add unreviewed programs to the example catalog.

For Python, the isolated child allows selected AST nodes, builtins and methods, with a two-second wall timeout and 64 KiB output limit. Linux enforces a 256 MiB address-space cap and uses seccomp when available. Missing libseccomp selects the restricted mode. macOS uses a data-segment limit, which does not cap all mappings. Windows uses a Job Object for process memory and CPU. These modes do not provide a system-call filter outside Linux. Setup errors fail closed. Do not expose the runner as a public code execution service. Program repair is bounded to two retries. Passing execution without independent tests is not proof of correctness. Keep this single-user application private.

## Native build and QA

Install rustup, the pinned Rust 1.90.0 toolchain, GNU Make, g++ with C++20 support, GMP headers and Node.js 20+ with npm. On Debian the system packages include `build-essential`, `libgmp-dev` and `libseccomp2`. The first native build fetches Cargo crates and npm packages.

```sh
python3 build.py --strict --ci
python3 run.py --dev
```

`--strict` makes native build failures fatal. `--ci` reinstalls dependencies from the npm lockfile. `--web-only` compiles the frontend alone. The launcher reports NATIVE, MIXED or FALLBACK. Set `BRAIN_DISABLE_RUST=1` and/or `BRAIN_DISABLE_CPP=1` to test the Python substitutes. Linux native binaries are deliberately excluded from the downloads.

```sh
python3 -m pip install -r requirements-dev.txt
(cd core_rust && cargo test --locked)
make -C engines_cpp test
python3 -m unittest discover -v -s tests
python3 -m tests.browser
python3 -m tests.patch_browser
python3 -m tests.stress_browser --out qa/replay
python3 -m tests.stress_visual
python3 -m tests.bench_retrieval
```

Use Chromium on PATH or supply its path via `CHROMIUM`. Playwright's Chromium can also be installed using `python3 -m playwright install chromium`. The benchmark requires a native build. The patch browser test refreshes the older captures. The two stress browser modules refresh four 5.2 captures under `screenshots/`. Verify the original checksums before regenerating any evidence. See [Phase 5.1 evidence](PATCH_5_1_REPORT.md), [earlier measurements](PHASE_5.md) and [developer guide](AGENTS.md).

## Protect and recover your profile

The default SQLite file is `data/brain.db`. Keep the entire project private after import. SQLite WAL can contain committed writes outside the main file. Use SQLite's backup API to take a consistent snapshot. For the default path, run the following from the project folder.

```sh
python3 - <<'PY'
from contextlib import closing
from pathlib import Path
from uuid import uuid4
import sqlite3
source = Path("data/brain.db").resolve(strict=True)
snapshot = source.with_name("snapshot-" + uuid4().hex + ".db")
snapshot.touch(mode=0o600, exist_ok=False)
with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as src, closing(sqlite3.connect(snapshot)) as dst:
    src.backup(dst)
    assert dst.execute("PRAGMA integrity_check").fetchone() == ("ok",)
print(snapshot)
PY
```

To recover, make a working copy under a new name and pass its path to `--db`. Preserve the snapshot and all sidecars. The original ZIP alone cannot recover new chats. Stop other processes using the profile before running `python3 -m app.migrate` to inspect the import. A changed source digest requires a separate profile. If the console is missing, check the PIN and `--dev`. If the browser returns 403, open the exact loopback URL and reload stale tabs after a restart. If speech is unavailable, check browser support and permissions. If a native engine is missing, run the strict build and restart.

