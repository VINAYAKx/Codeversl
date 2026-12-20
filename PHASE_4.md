# Phase 4 · Local interface

From Python 3.12 in this directory, run `python3 -m pip install -r requirements.txt`. Follow START_HERE.md to restore your private ZIP if desired. Start `python3 run.py --dev` and enter a private 4–128 character PIN. Open the two URLs printed by the launcher. The developer console is disabled unless explicitly enabled with a PIN. The server binds to 127.0.0.1. For a second process, choose both a separate --db file and a separate port.

- Chat supports history, math, highlighted code, Python execution, file text, regeneration, interruption, appearance settings and provider selection. The avatar uses local canvas animation.
- Select Microphone to dictate or hold it to talk after consenting. Auto voice reads new answers. Voice call resumes after each response. Mute and End call control recognition. Headphones improve barge-in. Speech services may transmit audio even when the model is offline.
- The monitor requires a PIN and a 30-minute session. It receives live private events and can inspect context, adjust the interval and domain, run individual steps and reverse fact deletions. Use Lock before leaving the machine.
- The browser assets are bundled. `python3 build.py --strict --ci` rebuilds native and web code. See PHASE_2.md for native dependencies and install Node 20+ with npm. Use `python3 build.py --web-only` to compile just the frontend.

On Linux, install Playwright and Chromium for `python3 -m tests.browser`. Headless Chromium passed chat, PIN, regeneration, sandbox, live stream, four tracks, hygiene and four viewport checks. Speech callbacks were simulated. The test used disposable profiles.
