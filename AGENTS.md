# Codeversl contributor guide

These instructions apply to the reconstructed repository. Consult README.md for setup and PHASE_5.md for the measured verification run.

## Preserve user data

Use temporary profiles for tests and demonstrations. The default data directory may contain real conversations. Never delete input JSON, dynamic skills, backups or user databases. Inspect private memory through counts and hashes. For large legacy modules use symbols, short AST queries and bounded line ranges. Keep uploaded source, private compatibility modules, runtime data, build output, secrets and logs out of Git and out of the code-only download. A source ZIP can contain private episodes even when it has no database.

`import_original.py` validates the exact original ZIP, saves a recovery archive and individual SHA-256 checksums, and reconstitutes selected compatibility modules locally. Work in the small active modules. Keep integrations instance-scoped. Do not reactivate dormant generated skills. The only changes to the imported skills are two deprecated status fields.

## Where changes belong

| Area | Change together |
|---|---|
| Build and launch | `build.py`, `run.py`, `app/cli.py` and the three compatibility entry points |
| Core protocol | Rust `core_rust/src/main.rs` and `lib.rs`, Python `app/core.py` and `app/fallback.py`, shared `schema/init.sql` |
| Compute | `engines_cpp/brain_kernel.h`, `kernel.cpp`, `app/kernel.py` and both native and Python tests |
| Memory and conversation | `app/store.py`, `app/companion.py`, `language_cortex.py` and `reasoning_and_research_cortex.py` |
| Work and verification | `app/mind.py`, `app/worker.py`, `app/sandbox.py` and `app/isolated.py` |
| Browser | `app/api.py` and `frontend/src`. Regenerate dist with the locked build. |

- Only the stdio core owns the writable SQLite profile. The private JSON-lines protocol uses `id`, `op` and `arg` and returns a matching `result` or `error`. Ready events have a separate queue. SQL batches are trusted internal calls. Never expose SQL or arbitrary operations to web clients. Both implementations must commit complete batches or roll back.
- The C ABI uses opaque graph handles and borrowed UTF-8 data. Keep handles alive through concurrent reads. Free them exactly once. Build a new graph after visibility changes. Keep private episodes out of chat retrieval.
- Preserve score terms, noise checks, similarity threshold, cooldown and rolling frequency limits on both paths. Resolve exhaustion by skipping. Chat cancellation takes priority over background commit. Check the cancellation flag under the same lock as job finalization.
- Preserve the restricted Python subprocess, seccomp, resource limits, timeout and cleanup. Never execute user snippets or imported skill source inside the server. Keep verification assertions and expected results independent of repair attempts.
- Local API clients obtain `csrf` from `GET /api/chat/session`, then include `X-CSRF-Token` and JSON on mutations. `POST /api/chat` accepts `text` and optional `conversationId` and `turnId`. Public replies include only the identifiers, text, status and coarse presence. Stop and regenerate require both conversation and turn IDs. Keep event payloads out of chat, CLI, the DOM, model context and speech.
- `POST /api/dev/session` accepts the PIN. Every remaining developer route needs a session cookie. `GET /api/dev/events` supports replay with Last-Event-ID. State, working memory and facts are developer reads. Use `PATCH /api/dev/scheduler` for intervalMs, paused and domainId (0 means free selection). `POST /api/dev/step` accepts explore, thought, practice or sleep and returns HTTP 202 with a job ID. Check the completion event before declaring success. Fact changes need expectedRevision. Revoke sessions with DELETE.
- Keep the UI on local bundled assets. Sanitize rich text. Require explicit speech consent, ignore interim results, split playback and discard stale callbacks. The PIN protects the developer surface only.

## Verify a change

Run the commands in the README under native and fallback operation. Confirm the release with a new extraction and a disposable database. Inspect the code-only member list, check ZIP CRCs, verify digests after download and test the local importer with an untouched source ZIP. Report measured limits and distinguish simulated speech from actual audio. Keep the scheduled GitHub check read-only. Never push, publish private material or change remote secrets without explicit authorization.
