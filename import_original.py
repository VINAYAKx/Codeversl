"""Restore the original upload locally without sending it over the network."""

import hashlib
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EXPECTED = "ad708adba4e50c16d275dea98a00e644c8a7e2c753d548e3555e4a8ba08299c3"


def install(source):
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != EXPECTED:
        raise ValueError(
            "Select the original unmodified Codeversl-main.zip supplied for this project"
        )
    out = {
        ROOT / "backups/phase-1/Codeversl-main.zip": raw,
        ROOT / "backups/phase-1/archive.sha256": (
            EXPECTED + "  Codeversl-main.zip\n"
        ).encode(),
    }
    hashes = []
    with zipfile.ZipFile(source) as z:
        for name in sorted(z.namelist()):
            if name.endswith("/"):
                continue
            item = z.read(name)
            hashes.append(hashlib.sha256(item).hexdigest() + "  " + name + "\n")
            base = Path(name).name
            if base in ("brain_memory_state.json", "dynamic_skills.json", "LICENSE"):
                if base.startswith("dynamic") and (ROOT / "app").is_dir():
                    skills = json.loads(item)
                    for version in ("v2", "v7"):
                        skills["curiosity_ranker_" + version]["status"] = "deprecated"
                    item = (
                        json.dumps(skills, indent=2, ensure_ascii=False) + "\n"
                    ).encode()
                out[ROOT / base] = item
            elif base.endswith(".py"):
                if not (ROOT / "app/companion.py").exists():
                    out[ROOT / base] = item
                else:
                    # Retain library code without the old installation and terminal hooks.
                    stop = {
                        "synthetic_living_brain.py": 2246,
                        "language_cortex.py": 4619,
                        "reasoning_and_research_cortex.py": 16272,
                    }[base]
                    text = "".join(item.decode().splitlines(keepends=True)[:stop])
                    text = text.replace(
                        "import synthetic_living_brain as slb",
                        "from compatibility import synthetic_living_brain as slb",
                    ).replace(
                        "import language_cortex as lc",
                        "from compatibility import language_cortex as lc",
                    )
                    if base == "synthetic_living_brain.py":
                        text += "\n# The application owns rendering.\ndef show(*args, **kwargs):\n    return None\n"
                    compile(text, base, "exec")
                    out[ROOT / "compatibility" / base] = text.encode()
                    out[ROOT / "compatibility/__init__.py"] = b""
    out[ROOT / "backups/phase-1/files.sha256"] = ("\n".join(hashes) + "\n").encode()
    for p, b in out.items():
        if p.exists() and p.read_bytes() != b:
            raise FileExistsError(f"Refusing to overwrite {p}. Use a clean extraction.")
    for p, b in out.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        if not p.exists():
            with p.open("xb") as f:
                f.write(b)
    print("Original ZIP verified. Your data and recovery files were installed locally.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("python3 import_original.py /path/to/Codeversl-main.zip")
    install(Path(sys.argv[1]))
