# Codeversl · Phase 1 reconstruction

The earlier checkpoint archives were absent on the replacement Cloud machine. This series was rebuilt from the verified upload, with the original request and prior session notes as specifications. Earlier checksums and test results apply only to the earlier release.

## Recovery and baseline

The sibling folder `backups/phase-1` includes the original upload and SHA-256 manifests for the archive and all nine original files. Its archive digest is `ad708adba4e50c16d275dea98a00e644c8a7e2c753d548e3555e4a8ba08299c3`. To recover, verify `sha256sum -c archive.sha256` from that folder and extract the original archive into a new, private directory. From that new directory run `sha256sum -c /absolute/path/to/files.sha256`. Do not overwrite a working profile. Both the source and backup contain private data.

The replacement Linux x86-64 host initially had Python 3.12.14, GCC 14.2.0, Node v24.22.3 and npm 11.19.1. Rust, Cargo, Clang++, CMake and tsc were absent from PATH. The build uses Rust 1.90.0 with Cargo, GNU Make with C++20 and GMP, and npm-local TypeScript. No GPU toolchain is required.

## Findings

The original `synthetic_living_brain.py` has 5,454 lines. Its daydream, pick and idle routines start at lines 2559, 4628 and 5257. Replacing the idle printer with a separate process and a private event sink avoids mixing background output into conversation. The v2 and v7 curiosity skills should remain inert. The old workflow requests write access and should be replaced with a bounded, read-only check. The original language module has 5,002 lines. Keep Wernicke and Broca but remove class-wide installation hooks. Of the 17,426 lines in the reasoning module, retain the calculation, synthesis, verifier, model bridge and original BM25 comparison method. Remove startup patch chains and route execution to a resource-limited child.

## Contracts and migration

- The sole writer is a local stdio process. Exchange one JSON request and response per line. Use request IDs, transactional SQL batches, fixed-point chemical ticks, a seeded curiosity ranker and scheduler events. Rust owns SQLite in WAL mode. A Python subprocess implements the same operations if the binary cannot start. Neither protocol is an HTTP surface.
- Map world knowledge to 283 facts with visible, pinned, quarantined and deleted states. Index active facts with FTS5. Keep 406 private episodes separate, retain 2,598 lexicon entries, preserve raw section data for lossless recovery and import 11 skills as data. Tie the import to source digests and keep restarts idempotent. Store messages, settings, summary events, domain history and hypotheses in their own tables.
- Use a C ABI for a sealed concept index, similarity, shortest paths, ranking and exact arithmetic. Python owns all result buffers and opaque index lifetimes. Fall back independently to Python. Use token and trigram Jaccard at 0.45, a maximum of two picks per five, and at least six domains in fifteen free selections. Skip ineligible work.
- Run four tracks under the core clock. Cancel pending work on chat. Keep twelve exchanges per conversation. Restrict Python execution and check arithmetic against SymPy. Host the chat and developer clients on loopback with distinct routes. Chat replies carry IDs, text, status and a coarse presence. Browser speech requires a user gesture. Developer controls and event streaming require a private session.
- Rebuild milestones 2 through 5 cumulatively. Check native/fallback parity, unrelated topic coverage, event isolation, contention, numeric and sandbox limits, browser operation and distribution integrity. Benchmark synthetic data without exposing personal episodes.

