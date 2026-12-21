# Codeversl · Rebuilt release

This is the **Phase 5** package. It contains the complete rebuilt application, browser assets, source, native build instructions and release tests. The first four phase ZIPs are independent historical checkpoints of this reconstruction. You do not need to install them in order.

The original Cloud workspace was unavailable. This edition was reconstructed from the verified original upload, your specifications and the earlier reports. Its implementation, checksums and test counts differ from the earlier run. The code-only distribution excludes all personal memory, uploaded files and backups.

## Start here

Use Python 3.12 on Linux. Extract the Phase 5 ZIP into a new folder and open a terminal in the extracted `Codeversl-main` folder. Keep a separate copy of the original ZIP you initially uploaded.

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

Use `python3 run.py` for chat alone. Use Ctrl+C to stop. The bundled web assets and fallback engines work without Rust, Node.js or a C++ build. Python must have SQLite 3.38+ with FTS5. Restricted Python execution requires Linux with libseccomp2. Other operating systems have not been validated.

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

## Using the companion

Use the sidebar to create conversations or search titles. Press Enter to send or Shift+Enter for a line break. Attach short text using the plus button. Stop cancels a pending answer. Regenerate replaces the latest response. The companion retains twelve recent exchanges, an inferred mood, a goal and a topic per conversation. The avatar breathes, blinks, tracks the pointer and follows voice timing and coarse mood.

Choose an input language and voice in Settings. Tap the microphone to dictate or hold and release after consenting. Auto voice reads replies. Voice call returns to listening after a response. Interrupt stops playback and requests cancellation. Use headphones for better recognition while talking over speech. Recognition and synthesis depend on the browser and can use external services even in offline mode. Use typed chat if you need to avoid transmitting audio.

The offline engine offers local retrieval, definitions, basic dialogue, exact arithmetic, limited symbolic math and a tested Python example. Try `/teach snow is frozen water` and `define snow`. For open-ended dialogue, select a model in Settings. Enter the exact model ID served by your provider.

| Provider | Connection |
|---|---|
| Ollama, llama.cpp, LM Studio | Loopback defaults at ports 11434, 8080 or 1234 with the OpenAI-compatible /v1 API |
| OpenAI, Gemini | `OPENAI_API_KEY`, `GEMINI_API_KEY` |
| Anthropic, OpenRouter, Groq | `ANTHROPIC_API_KEY`, `OPENROUTER_API_KEY`, `GROQ_API_KEY` |

The starting configuration can use `SLB_LLM_PROVIDER`, `SLB_LLM_MODEL` and `SLB_LLM_BASE_URL`. Saved preferences override these defaults. Hosted providers use fixed HTTPS endpoints. Keys typed in Settings stay in memory. Restarting clears them. A connected model receives recent conversation and attached text. Stopping a reply cannot recall a request already transmitted. If a provider fails, the local route remains available.

### Autonomous work

The core controls an idle clock. Separate workers propose or process readings, compare graph connections, test generated Python and arithmetic, and consolidate statistics. The monitor exposes pause, resume, manual steps, a domain lock, interval controls, coverage, neurochemistry, event evidence, working context and reversible hygiene changes. A chat turn cancels the active worker. A reserved topic can remain in history after cancellation.

The 12-domain selector rejects noisy titles and exact duplicates. The token or character-trigram Jaccard boundary is 0.45. A domain may occur at most twice in five picks and a completed free window of fifteen must span at least six domains. A domain lock or exhausted reading set can leave no eligible item. Such a step skips. The built-in set of 48 readings is finite. The optional online mode looks up the selected topics. Graph hypotheses describe observations within the local collection. The chemistry model is a simulation.

### Shell and code execution

Run `python3 synthetic_living_brain.py --db data/shell.db` or either of the other original script names. Use `/explore`, `/dream`, `/practice`, `/sleep` and `/quit` in the shell. `/verify print(4)` checks Python syntax without execution. The local importer also restores access to WernickeArea, BrocaArea, CalcEngine, CodeVerifier, CodeSynth, BM25 and LLMBridge. These legacy classes are optional. The new shell and UI use the rebuilt services. Prior command and hook behavior may differ.

The browser's Run in sandbox action supports a restricted subset of Python. The runner restricts imports, file access and system calls and enforces a two-second ceiling, 256 MiB address space and 64 KiB output. Program repair is bounded to two retries. Passing execution without independent tests is not proof of correctness. Keep this single-user application private.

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
python3 -m tests.bench_retrieval
```

Use Chromium on PATH or supply its path via `CHROMIUM`. Playwright's Chromium can also be installed using `python3 -m playwright install chromium`. The benchmark requires a native build. See [test evidence](PHASE_5.md) and [developer guide](AGENTS.md).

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

