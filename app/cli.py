import argparse
from app.companion import SyntheticLivingBrain
from app.mind import TRACKS


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--once", action="store_true")
    p.add_argument("--db")
    p.add_argument("--track", choices=TRACKS, default="explore")
    p.add_argument("--no-background", action="store_true")
    p.add_argument("--online", action="store_true")
    a = p.parse_args()
    with SyntheticLivingBrain(
        db=a.db, background=not (a.no_background or a.once), online=a.online
    ) as b:
        if a.once:
            out = b.autonomy.step(a.track)
            print(a.track, out["outcome"])
            return int(out["outcome"] != "ok")
        while True:
            try:
                s = input("> ").strip()
            except (KeyboardInterrupt, EOFError):
                break
            if s in ("/quit", "/exit"):
                break
            if s in ("/practice", "/sleep", "/dream", "/explore"):
                try:
                    r = b.autonomy.step("thought" if s == "/dream" else s[1:])
                    print("Done." if r["outcome"] == "ok" else "No eligible result.")
                except RuntimeError:
                    print("Try again after this turn.")
            elif s:
                print(b.hear(s))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
