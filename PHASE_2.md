# Phase 2 · Persistence and native compute

See START_HERE.md to install the private inputs from your original ZIP. From this directory run the following on Linux with Python 3.12, rustup, Make, g++ and the GMP development package.

```sh
(cd core_rust && cargo build --release --locked && cargo test --locked)
make -C engines_cpp test
python3 -m unittest -v tests.test_core
python3 -m app.migrate
```

The last command creates or reopens the default profile and prints counts. Only one process can own a profile. Both adapters start the private database process automatically. Set `BRAIN_DISABLE_RUST=1` or `BRAIN_DISABLE_CPP=1` to disable an engine. The integration test switches these flags itself. This is a core development checkpoint. Use Phase 5 for the runnable browser application.

The reconstructed core passed four Rust tests, the C++ test executable and both Python tests with the original import. The four engine pairings selected the same 15 unique topics across 12 domains. All five-pick windows met the frequency bound. We observed 283 facts, four quarantined facts, 406 private episodes, 2,598 words and 11 inert skills. The recovery archive remains unchanged.
