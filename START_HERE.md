# Codeversl Phase 5.2

This ZIP contains the complete patched application. Extract it into a new directory. No earlier phase is needed. See [the stress report](STRESS_TEST_REPORT.md) for the measured checks and captured replies.

1. Open a terminal in `Codeversl-main`. Use Python 3.12 and follow [README.md](README.md) to install dependencies.
2. To restore the previous memory and local compatibility modules, run `python3 import_original.py /path/to/Codeversl-main.zip` with your original, untouched upload before launching. Keep that restored folder private. Skip this step for a clean profile.
3. Run `python3 run.py --dev` and set a PIN. Open `/` for chat and `/dev` for Mind Monitor and Live Test Bench. Select Adversarial Stress Test for the new suites. Node.js 20+ is needed for the JavaScript verification checks. For all polyglot checks install the toolchains listed in README.md. The browser assets are prebuilt.
4. For native acceleration, follow the native build instructions in the README. The ZIP excludes compiled native binaries, personal JSON, databases, installed dependencies and backups.

Before changing files, you can check the extracted contents with `sha256sum -c SHA256SUMS.txt`. The separately downloadable checksum file verifies the release ZIP itself.
