"""Build local assets and standalone native engines."""

from pathlib import Path
import argparse, subprocess

ROOT = Path(__file__).resolve().parent


def web(ci=False):
    folder = ROOT / "frontend"
    if ci or not (folder / "node_modules/typescript").exists():
        subprocess.run(["npm", "ci", "--no-audit", "--no-fund"], cwd=folder, check=True)
    subprocess.run(["npm", "run", "build"], cwd=folder, check=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for x in ("strict", "web-only", "ci"):
        p.add_argument("--" + x, action="store_true")
    args = p.parse_args()
    if not args.web_only:
        for sub, cmd in [
            ("core_rust", ["cargo", "build", "--release", "--locked"]),
            ("engines_cpp", ["make", "all"]),
        ]:
            try:
                subprocess.run(cmd, cwd=ROOT / sub, check=True)
            except (OSError, subprocess.CalledProcessError):
                if args.strict:
                    raise
                print(
                    sub, "build unavailable. The Python adapter will be used if needed."
                )
    web(args.ci)
