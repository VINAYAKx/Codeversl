"""Loopback launcher for the local chat and the PIN-protected monitor."""

import argparse, os, sys, getpass


def main():
    if "--once" in sys.argv:
        from app.cli import main as cli

        return cli()
    import uvicorn
    from app.api import app_for, WEB
    from app.companion import SyntheticLivingBrain

    p = argparse.ArgumentParser()
    p.add_argument("--db")
    p.add_argument("--port", type=int, default=3000)
    for x in ("online", "dev", "no-background", "rebuild-web"):
        p.add_argument("--" + x, action="store_true")
    x = p.parse_args()
    if not 1 <= x.port <= 65535:
        p.error("Invalid port")
    pin = os.environ.pop("BRAIN_DEV_PIN", "")
    if not (x.dev or os.getenv("BRAIN_DEV_ENABLED") == "1"):
        pin = ""
    elif not pin and sys.stdin.isatty():
        pin = getpass.getpass("Set a local developer PIN (blank disables console) ")
    if pin and not 4 <= len(pin.strip()) <= 128:
        p.error("Choose a PIN with 4 to 128 characters")
    if x.rebuild_web or not (WEB / "chat.js").exists():
        from build import web

        web()
    with SyntheticLivingBrain(
        db=x.db, background=not x.no_background, online=x.online
    ) as b:
        origin = "http://127.0.0.1:" + str(x.port)
        print(
            "Chat",
            origin + "/",
            "\nDeveloper",
            origin + "/dev",
            "" if pin else "(disabled, use --dev)",
            "\nEngines",
            b.status()["mode"],
            flush=True,
        )
        uvicorn.run(
            app_for(b, pin, x.port),
            host="127.0.0.1",
            port=x.port,
            access_log=False,
            proxy_headers=False,
            timeout_graceful_shutdown=2,
        )


if __name__ == "__main__":
    raise SystemExit(main())
