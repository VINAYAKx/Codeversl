# Phase 5 · Rebuilt edition verification

This report covers the replacement packages. The previous machine's files were unavailable. The reconstruction used the original upload with SHA-256 `ad708adba4e50c16d275dea98a00e644c8a7e2c753d548e3555e4a8ba08299c3`. The code-only download uses a local installer to keep original material, private memory and backups off the hosted download page.

## Results

| Area | Observed result |
|---|---|
| Native build | Rust 1.90.0 release and four Rust tests passed. GCC 14.2.0 compiled the C++20 GMP kernel at -O3. Its ABI, score, path, exact math, matrix and statistics assertions passed. TypeScript 5.9.3 strict checking and esbuild passed on Node 24.22.3. |
| Integration | Python 3.12.14 ran 11 tests in 9.783 seconds. All passed. The suite uses separate temporary profiles. |
| Import | With the original ZIP installed locally, both backends imported 283 facts (four quarantined), 406 episodes, 2,598 words and 11 inert skills. SQLite integrity passed. The original migrated profile had zero test messages. |
| Diversity | The same fifteen unique titles and twelve domains were observed with both engines, either one disabled and both disabled. Each five-item window contained at most two picks from any single domain. |
| Isolation | A real Uvicorn socket served chat, the PIN screen, authenticated console and a successful exploration step. A reconnect delivered all twelve injected event markers. None appeared in public chat, history, preferences, presence or CLI output. Revocation terminated the stream. Missing authorization, CSRF and foreign-origin requests were rejected. |
| Concurrency | Eight clients completed 512 turns while a separate writer inserted 128 synthetic facts. Each backend stored 1,024 messages with 512 unique answer IDs and all 128 facts. Two read-only connections completed 722 snapshots in native mode and 876 in Python mode. No surfaced lock errors or integrity failures occurred. |
| Safety | Both compute engines checked decimals, negative powers and invalid inputs. Independent symbolic arithmetic, a linear equation, restricted execution, blocked file and network imports, immutable repair assertions, a timed-out loop, memory ceiling and output cap passed. |
| Browser | Chromium exercised two real windows, a PIN session, SSE, all four tracks, reversible pinning, chat, regeneration, syntax-highlighted Python execution, theme and math rendering. The checks passed in native mode and again with a clean Phase 4 ZIP using Python fallback. Viewports covered 360, 390, 768 and 1,440 pixels. |

The concurrency test uses the normal store batch interface to force simultaneous learning writes. A separate test verifies that real jobs yield to chat. SQLite may wait internally. These measurements cannot guarantee future performance under every load.

## Retrieval in milliseconds

Each cell reports median / p95 for 50 top-ten queries after three warm-ups. The comparison used synthetic public records, the original BM25 class restored locally, the reference index, C++ through ctypes and complete Rust/FTS5 plus C++ retrieval. Each implementation returned the same ten IDs in the same order on all six fixtures. The snapshot rebuild took 7.06 ms at 1,000 records and 134.79 ms at 10,000 records on this Cloud host.

| Records | Query | Original BM25 | Python index | C++ index | Full native |
|---:|---|---:|---:|---:|---:|
| 1,000 | field5 | .230 / .256 | .013 / .014 | .004 / .005 | .139 / .241 |
| 1,000 | signal3 | .258 / .339 | .024 / .040 | .006 / .006 | .274 / .508 |
| 1,000 | example data | .951 / 1.084 | .532 / .725 | .066 / .104 | 1.040 / 1.156 |
| 10,000 | field5 | 2.514 / 2.815 | .081 / .146 | .015 / .020 | .363 / .487 |
| 10,000 | signal3 | 2.754 / 2.997 | .210 / .275 | .033 / .075 | .626 / .728 |
| 10,000 | example data | 10.157 / 10.934 | 5.307 / 5.707 | .592 / .704 | 7.336 / 7.771 |

The C++ index alone had sub-millisecond medians across these queries. Full retrieval also performs IPC and SQL work. On the smaller corpus two of three full-path medians exceeded the original Python times. The benchmark excludes model inference. Without the uploaded ZIP, the comparison script uses the same baseline formula implemented locally.

## Limits

Speech events were simulated. Microphone and speaker quality, external model availability, live Wikipedia access, GitHub-hosted runs and platforms other than Linux were not verified. The new release uses a finite reading collection. Earlier release checksums and performance numbers do not apply here. The app and legacy libraries are accessed through the new entry points. Some prior commands and internal interfaces have changed. See README.md for setup and AGENTS.md for the component boundaries.
