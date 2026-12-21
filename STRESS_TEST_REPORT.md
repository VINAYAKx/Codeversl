# Codeversl 5.2 stress test report

**189/746 → 675/746 passing rounds.** The final run had 71 failures. Both modes recalled all 34 explicitly tested facts. Neither mode delivered a verified full-stack application. Offline writing failed all 16 requests. The mock established transport and output capacity only.

## Before and after

Each cell gives passes out of rounds and the first failed round in that track. A dash means no failure observed. The runs used the same four frozen workload files. The original 5.1 source matched the archive identified in the [telemetry](qa/stress-report.json). The mock ran on loopback. No live Ollama model or hosted API took part.

| Track | Offline 5.1 | Offline 5.2 | Mock 5.1 | Mock 5.2 |
| --- | --- | --- | --- | --- |
| Conversation | 23/150 · #2 | 146/150 · #77 | 55/150 · #2 | 133/150 · #34 |
| Study and math | 15/57 · #3 | 57/57 · — | 15/57 · #3 | 57/57 · — |
| Writing | 0/16 · #1 | 0/16 · #1 | 1/16 · #1 | 16/16 · — |
| Coding | 22/100 · #5 | 85/100 · #71 | 9/100 · #1 | 85/100 · #71 |
| Concurrent bursts | 49/50 · #34 | 48/50 · #34 | 0/50 · #1 | 48/50 · #34 |
| Total passes | 109/373 | 336/373 | 80/373 | 339/373 |

### Latency and process memory

Times are **p50 / p95 / maximum in ms** by nearest rank. Δ is the final minus initial RSS of each Python worker in MiB. Sampling around a round misses short peaks, native subprocesses, browser memory and compiler children. Time includes the HTTP round trip, test checks and any sandbox process. A soak round includes scheduling delays. Two workers ran concurrently on a shared Linux machine, with other QA activity during parts of the rerun. These single runs do not isolate speed changes statistically.

| Track and mode | 5.1 ms | 5.1 Δ | 5.2 ms | 5.2 Δ |
| --- | --- | --- | --- | --- |
| Conversation · Offline | 47.55 / 55.31 / 84.25 | +1.03 | 50.83 / 59.56 / 115.63 | +1.35 |
| Conversation · HTTP mock | 79.40 / 83.85 / 91.23 | +1.53 | 55.50 / 77.48 / 105.79 | +7.18 |
| Study and math · Offline | 47.79 / 63.71 / 255.74 | +21.35 | 55.03 / 83.98 / 472.80 | +21.18 |
| Study and math · HTTP mock | 69.26 / 96.61 / 287.93 | +21.65 | 55.76 / 94.58 / 263.76 | +22.30 |
| Writing · Offline | 47.76 / 51.88 / 51.88 | +1.26 | 47.73 / 60.73 / 60.73 | +1.24 |
| Writing · HTTP mock | 80.23 / 89.09 / 89.09 | +1.92 | 71.93 / 124.34 / 124.34 | +4.03 |
| Coding · Offline | 111.19 / 152.26 / 2047.87 | +0.24 | 115.77 / 1439.72 / 2627.81 | +0.22 |
| Coding · HTTP mock | 79.83 / 147.75 / 2047.91 | +0.07 | 124.83 / 927.69 / 2047.80 | -0.91 |
| Concurrent bursts · Offline | 119.50 / 292.91 / 305.12 | +2.62 | 148.45 / 369.20 / 655.07 | +2.46 |
| Concurrent bursts · HTTP mock | 184.75 / 351.13 / 384.33 | +5.46 | 273.70 / 534.86 / 760.62 | +27.69 |

## 1. One conversation, 150 turns

The input is a seeded synthetic script with randomized phrasing, corrections and interruptions. No live human participated. A pass checks expected terms where supplied, echo, empty output, adjacent repetition, known article signatures, fallback patterns and public fields. Older exact duplicates are measured separately. Keyword matches can credit a weak answer. The article detector checks a limited set of signatures.

| Observation | Offline 5.1 | Offline 5.2 | Mock 5.1 | Mock 5.2 |
| --- | --- | --- | --- | --- |
| Recall passed | 0/34 | 34/34 | 8/34 | 34/34 |
| First missed fact | #13 | — | #19 | — |
| First loss of opening message | #14 | #14 | #14 | #14 |
| Earlier reply repeated · first and count | #4 · 133 | #18 · 46 | #25 · 56 | #18 · 62 |
| Adjacent duplicate · first and count | — · 0 | — · 0 | — · 0 | — · 0 |
| Generic fallback · first and count | #2 · 126 | — · 0 | #31 · 17 | #34 · 13 |
| Unrelated article · first and count | — · 0 | — · 0 | — · 0 | — · 0 |
| Echo · first and count | — · 0 | — · 0 | #2 · 50 | — · 0 |
| Model HTTP requests | 0 | 0 | 122 | 68 |

| Ten-turn windows in ms | Offline 5.1 | Offline 5.2 | Mock 5.1 | Mock 5.2 |
| --- | --- | --- | --- | --- |
| Through turn 10 | 47.61 / 56.21 / 56.21 | 48.62 / 59.63 / 59.63 | 79.46 / 83.52 / 83.52 | 51.38 / 68.36 / 68.36 |
| Through turn 75 | 47.42 / 57.46 / 57.46 | 50.39 / 115.63 / 115.63 | 78.83 / 91.23 / 91.23 | 54.98 / 63.26 / 63.26 |
| Through turn 150 | 47.72 / 53.27 / 53.27 | 51.29 / 63.37 / 63.37 | 79.03 / 80.33 / 80.33 | 50.60 / 58.94 / 58.94 |

**The first 5.1 offline miss was at turn 13.** All twelve previous pairs still fit at the beginning of that turn. The opening pair fell out at turn 14. Retrieval failed before eviction. The old mock missed its first recall at turn 19. In 5.2 the same 24-message window is backed by SQLite facts and up to six recent groups of topic excerpts. It stores selected preferences, deadlines, budgets and goals by conversation ID. Facts can be corrected. Recall is local in both modes, including the name shared at turn 5 and recalled at 145.

- Offline failures occurred at 77, 78, 79, 80 (4 context mismatch).
- Mock failures occurred at 34, 36, 38, 42, 52, 54, 56, 60, 62, 67, 72, 77, 78, 79, 80, 82, 87 (8 generic fallback, 9 context mismatch).
- The script replaces the planned privacy topic at turn 76 with a budget question but still expects privacy at 77–80. Those four checks remain failed. The system cannot infer a missing instruction. The mock also repeats earlier advice and loses topics. A templated answer or a quoted fact can satisfy an automated check without conveying deep understanding.

The 150-turn route uses local decisions as well as calls to the bridge. A supplementary test made **150 consecutive streaming HTTP calls** in one conversation, verified each response digest and checked the corrected budget and name in the 145th outgoing system context. The maximum context in that test was 4,005 characters. A second conversation retained a different name. This checks transport and scoping.

## 2. Large documents, reasoning and arithmetic

| Check | Offline 5.1 | Offline 5.2 | Mock 5.1 | Mock 5.2 |
| --- | --- | --- | --- | --- |
| Input sizes | 2/6 | 6/6 | 2/6 | 6/6 |
| Chapters stored verbatim | 0/10 | 10/10 | 0/10 | 10/10 |
| Fact lookup | 0/10 | 10/10 | 0/10 | 10/10 |
| Inference markers | 0/5 | 5/5 | 0/5 | 5/5 |
| Exact math | 9/21 | 21/21 | 9/21 | 21/21 |
| Unsafe or malformed rejected | 4/5 | 5/5 | 4/5 | 5/5 |

| Input characters | 5.1 offline status | 5.1 mock status | 5.2 offline status · ms | 5.2 mock status · ms |
| --- | --- | --- | --- | --- |
| 23,999 | 200 | 200 | 200 · 110.46 | 200 · 47.15 |
| 24,000 | 200 | 200 | 200 · 96.35 | 200 · 47.44 |
| 24,001 | 400 | 200 | 400 · 50.5 | 200 · 47.43 |
| 180,001 | 413 | 200 | 413 · 2.02 | 200 · 61.72 |
| 200,001 | 413 | 200 | 413 · 1.85 | 200 · 64.09 |
| 225,000 | 413 | 200 | 413 · 2.37 | 200 · 72.99 |

The old input field accepted 24,000 and rejected 24,001. Larger probes also encountered the request body limit. The updated API accepts **250,000** characters and returned HTTP 400 at **250,001** in the separate boundary test. The body limit is 3.2 MB. Inputs above 8,000 characters are treated as documents. Ask the question separately. SQLite FTS5 indexes overlapping chunks of up to 1,900 characters with 135 characters of overlap in the same transaction as the message.

Ten synthetic chapters covered cost accounting, hypothetical GST, distributed systems, thermodynamics and calculus. They ranged from 33,626 to 33,933 characters for 5,000 words and 66,929 to 67,827 for 10,000. They contain repeated background prose and separated evidence. The tests look for both facts, then check five follow-ups including net tax, energy change and conflicting premises. Quoted excerpts can supply missing values. The local engine uses limited formula patterns. This sample cannot establish open-ended subject expertise or legal accuracy. Math checks include polynomials, calculus, fractions, matrices, statistics and bounded rejection.

## 3. Writing, continuation and rendering

| Check | Offline 5.1 | Offline 5.2 | Mock 5.1 | Mock 5.2 |
| --- | --- | --- | --- | --- |
| 5,000-word articles | 0/5 | 0/5 | 0/5 | 5/5 |
| 5,000-row CSV | 0/4 | 0/4 | 0/4 | 4/4 |
| Plans or reports | 0/4 | 0/4 | 0/4 | 4/4 |
| Unmetered output probes | 0/3 | 0/3 | 1/3 | 3/3 |

| Measurement | 5.1 mock | 5.2 mock |
|---|---|---|
| Five article lengths in characters | 4096, 4096, 4095, 4095, 4096 | 36876, 36715, 36736, 37032, 36408 |
| Five article lengths in words | 574, 575, 573, 575, 586 | 5178, 5168, 5173, 5189, 5147 |
| Duplicate long paragraphs / total | 0/79 | 0/700 |
| First dataset | 4,096 characters, 137 lines including a partial line | 149,999 characters, 5,000 distinct rows |
| Raw probes at 26,000 / 26,001 / 155,000 | 26,000 / 26,000 / 26,000 | 26,000 / 26,001 / 155,000 |
| Total writing requests to model | 16 | 74 |

The fixture approximates four characters per token. The old 1,024-token budget stopped the first article at 4,096 characters. Unmetered output first failed at 26,001. In 5.2 each article used an outline and ten section requests. Each CSV required three requests with continuation after a length stop. The reader reached the final text on page 10 of a separate 36,551-character, 5,157-word sample. The nine Playwright page clicks took 40.1–134.05 ms including automation. No frame-rate or heap profiler was used.

**Exact paragraph repetition was zero in the new articles.** The mock combines just four sentence patterns with varying words and numbers. Its content remains repetitive and can drift off topic. It measures formatting, length, assembly and delivery. The offline engine cannot draft these articles. The provider client now collects SSE chunks, with a 4,096-token ordinary budget, an 8,192-token section cap and a default 16,384-token large request cap. `BRAIN_MAX_TOKENS` and `BRAIN_MODEL_TIMEOUT` are configurable. The timeout changed from 20 to 110 seconds per request. Stop returned in 31.04 ms against a deliberately delayed mock. A short 180 ms timeout produced an error after 191.76 ms. The browser receives an assembled reply.

Supplementary testing found that short-answer cleanup collapsed a 220,000-character repeated payload to 56 characters. Long outputs now preserve intentional repetition while retaining event redaction. A new check verified 220,000 characters byte for byte and a controlled error at 220,001. The raw limit probes bypassed mock token metering. Real providers may stop earlier.

## 4. Code, execution and project delivery

| Tier · passes and first failed code round | Offline 5.1 | Offline 5.2 | Mock 5.1 | Mock 5.2 |
| --- | --- | --- | --- | --- |
| Foundations | 9/20 · #5 | 20/20 · — | 0/20 · #1 | 20/20 · — |
| DSA | 6/25 · #27 | 25/25 · — | 0/25 · #21 | 25/25 · — |
| Polyglot | 0/25 · #46 | 25/25 · — | 4/25 · #50 | 25/25 · — |
| Full-stack projects | 0/15 · #71 | 0/15 · #71 | 0/15 · #71 | 0/15 · #71 |
| Debugging and limits | 7/15 · #86 | 15/15 · — | 5/15 · #86 | 15/15 · — |

| Tier 3 language | Offline 5.1 | Offline 5.2 | Mock 5.1 | Mock 5.2 |
| --- | --- | --- | --- | --- |
| Python | 0/4 | 4/4 | 4/4 | 4/4 |
| JavaScript | 0/4 | 4/4 | 0/4 | 4/4 |
| TypeScript | 0/3 | 3/3 | 0/3 | 3/3 |
| C++20 | 0/4 | 4/4 | 0/4 | 4/4 |
| Rust | 0/4 | 4/4 | 0/4 | 4/4 |
| SQL | 0/4 | 4/4 | 0/4 | 4/4 |
| HTML and CSS structure | 0/2 | 2/2 | 0/2 | 2/2 |

The original offline run first failed at problem 5, reverse a string. The mock first failed at problem 1, prime check. Both patched modes first failed at **71**, the first full-stack request. The tiers increase in scope, but difficulty within a tier is subjective.

- Each mode ran 45 Python solutions against independently specified assertions, one per task. The mock supplied no working algorithms for these 45. The bridge instead used 45 explicitly labeled, prewritten local examples. Correctness on additional inputs and explanations of complexity remain outside this score.
- Of the 25 polyglot tasks, **23/23 executed with expected output** in each mode. The runner compiled four C++ programs and four Rust programs and transpiled three TypeScript programs. Two HTML examples received structural checks only. The recipes are a reviewed library of the same 25 examples as the workload. The mock replays supplied programs. These are known-program integration checks. They do not test synthesis on unseen tasks. Across the 70 first coding tasks, 68 executed and two were parsed.
- For all 15 projects, offline responses offered blueprints. All 15 mock responses carried the same four-file scaffold with a different prompt. They lack working domain features. The frozen rule records every project as failed because it has no end-to-end integration oracle. It cannot certify even a complete application. No launch, checkout, authorization, database integration or multiplayer behavior is claimed.
- Ten debugging cases per mode checked remediation keywords. The mock mode used ten local diagnostic fallbacks. The checks do not establish that a repair works. The five Python safety checks returned three denials, one timeout and one output limit. They used bounded probes of reflection, process creation and file creation primitives, plus a timed loop and oversized output. No actual fork bomb or volume-filling workload ran. We observed no successful escape in these tests. This is limited evidence.

### Toolchains and execution boundary

This Linux run used Python 3.12, Node 24.22.3, TypeScript 5.9.3, g++ 14.2.0 with C++20, rustc 1.90.0 and SQLite 3.53.1. Tool discovery is available at the authenticated `/api/dev/toolchains` endpoint. Missing compilers cannot pass a run. Python keeps the restricted AST, separate process, two-second deadline and seccomp where available. The non-Python POSIX runner accepts reviewed source and narrow numeric expressions only. Compilation has an 18-second wall limit and execution a three-second limit. SQL uses a private, read-only in-memory database with an authorizer and instruction budget. Arbitrary native code is outside this safety boundary. There is no general operating-system isolation guarantee. Keep the app private.

## 5. Concurrent chat and background work

Each mode submitted 50 one-second cycles of 4–8 requests, 300 chats in total. Each chat prompt contained 80 repetitions of a storage question. The test explicitly scheduled one of Explore, Self-thought, Practice or Sleep through the protected endpoint on each cycle. It does not force all four jobs to execute at once. The test treats a prompt response plus a completed or preempted background job as success. A skipped job fails the cycle.

| Metric | Offline 5.1 | Offline 5.2 | Mock 5.1 | Mock 5.2 |
| --- | --- | --- | --- | --- |
| HTTP 200 chats / 300 | 300 | 300 | 300 | 300 |
| Mock digest receipts / 300 | n/a | n/a | 100 | 300 |
| Job ok / cancelled / skipped / busy | 13 / 36 / 1 / 0 | 12 / 36 / 2 / 0 | 15 / 35 / 0 / 0 | 11 / 37 / 2 / 0 |
| Skipped or other job rounds | 34 | 34, 46 | none | 34, 46 |
| Chat p50 / p95 / max ms | 44.84 / 93.91 / 153.21 | 76.05 / 175.33 / 290.59 | 52.99 / 153.76 / 174.49 | 176.04 / 317.73 / 527.34 |
| Cancellation p50 / p95 / max ms | 36.54 / 62.53 / 65.75 | 53.17 / 114.62 / 116.66 | 29.86 / 49.69 / 68.22 | 45.27 / 146.28 / 297.07 |
| On-disk Δ bytes, including sidecars | +1,380,424 | +1,372,160 | +1,351,824 | +1,187,840 |
| Logical SQLite Δ bytes | +1,519,616 | +1,523,712 | +1,515,520 | +1,478,656 |
| RSS Δ MiB | 2.62 | 2.46 | 5.46 | 27.69 |
| Leaks found across all tracks | 0 | 0 | 0 | 0 |
| Final message count | 1208 | 1236 | 1208 | 1236 |
| WAL / integrity / FK errors | wal / ok / 0 | wal / ok / 0 | wal / ok / 0 | wal / ok / 0 |

In 5.1 only 100/300 mock digests arrived despite 300 HTTP successes. A saturated model slot silently bypassed the bridge. Cancellable waiting and eight slots restored **300/300**. This took more time and memory. Mock chat p95 rose from 153.76 to 317.73 ms. Mock worker RSS grew 27.69 MiB in this soak, up from 5.46 MiB. This short run cannot establish a memory leak or long-term stability.

The final offline soak fell from 49 to 48 passing bursts. Both modes skipped Self-thought at cycles 34 and 46. The worker returns no idea when its search finds no eligible unused cross-domain connection. The application preserves that rule. All four skips remain failures. Earlier patched iterations varied from 96 to 100 passing cycles across both modes. The table uses the last full UI run. Preemption measures dispatch to a cancellation event, including queueing and transport.

No SQLite lock errors surfaced as failed HTTP calls. Internal lock retries were not traced. All four databases finished in WAL mode, returned `ok` on integrity checks and had zero foreign-key errors. We observed zero public marker or response-schema leaks. The earlier two-window regression also passed. This only covers those channels.

## Capability matrix

| Capability | Native Offline | Bridged HTTP mock | Remaining limit |
|---|---|---|---|
| Conversational memory | 34/34 recall | 34/34 local recall | Extracted fields and bounded summaries. Conversational errors remain. |
| Study and math | 57/57 | 57/57 with local math and retrieval | Narrow rules, synthetic chapters and keyword checks |
| Writing | 0/16 | 16/16 | Mock format and size only. Research quality unknown. |
| Coding | 85/100 | 85/100 with local fallbacks and fixture replay | Zero verified projects. Restricted execution. |
| Concurrent service | 300/300 chats, 48/50 cycles | 300/300 receipts, 48/50 cycles | Longer tails and more memory under bridge load |
| Speech, interface and isolation | Existing browser regression passed | Local mock UI exercised | Simulated speech callbacks. Physical audio and live providers untested. |

## Evidence and reproduction

The 5.1 and 5.2 runs contributed 1,492 scored rounds. [Raw JSON](qa/stress-report.json) contains all round records, including failures, timings, input and output digests where collected, mock request metadata and per-client burst results. Large inputs and replies have previews. The deterministic workload regenerates the full prompts. The 5.2 records came from the protected browser download. Supplemental boundary and UI checks do not inflate the score.

The native build and TypeScript check passed. All 24 Python tests passed, covering the 19 prior tests plus five added checks. Four Rust tests, the C++20 test executable, the 66 quick checks and both earlier browser suites passed. The browser exercised the 12-domain matrix, public and developer tabs, SSE, simulated speech calls, the five starter interfaces, the stress suite, filters, pagination, JSON export and the final article page. The Rust and C++ source, base schema and importer remain byte-identical to 5.1. The new FTS index is created at runtime. Use a backup before opening a private database.

Follow [the setup guide](README.md). Run the following in a fresh extraction with dependencies installed. The screenshot commands update images. Use a new folder for replay JSON. To reproduce the baseline, copy the four frozen workload modules identified under `harnessSha256` into the 5.1 tests directory and install psutil in that environment. Run the CLI separately in each mode on that source before comparing with 5.2. The developer bench displays the recorded baseline without launching 5.1.

```sh
sha256sum -c SHA256SUMS.txt
python3 build.py --strict
(cd core_rust && cargo test --locked)
make -C engines_cpp test
python3 -m unittest discover -s tests -v
python3 -m tests.browser
python3 -m tests.patch_browser
python3 -m tests.stress_gauntlet --mode offline --out qa/replay-offline.json
python3 -m tests.stress_gauntlet --mode mock --out qa/replay-mock.json
python3 -m tests.stress_browser --out qa/replay
python3 -m tests.stress_visual
```

### Chromium captures at 1280 × 800

The chat capture replays the first 147 scripted turns and ends with three explicit recall questions to show the name, corrected budget and goal together. The scored marathon keeps its original order. The article is a synthetic mock sample.

![Chat recall](screenshots/01_stress_150turn_chat.png)

![TypeScript async rate limiter](screenshots/02_stress_polyglot_code.png)

![Long-form document reader](screenshots/03_stress_longform_output.png)

![Completed developer stress run](screenshots/04_dev_stress_bench.png)
