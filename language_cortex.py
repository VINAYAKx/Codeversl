"""Public language boundary. Optional original classes are loaded per installation."""

import re
from app.kernel import norm


def clean(text):
    return re.sub(
        r"(?i)\((?:amygdala|skill-active|skill-error|self-grade|thalamus|dopamine)\b[^()\n]*\)",
        "",
        text,
    ).strip()


def mood(text):
    t = set(norm(text).split())
    if t & {"afraid", "worried", "sad", "anxious", "tired"}:
        return "concerned"
    if t & {"thanks", "happy", "great", "love"}:
        return "warm"
    return "focused" if t & {"code", "solve", "explain", "write"} else "calm"


def topic(text):
    terms = [
        w
        for w in norm(text).split()
        if len(w) > 2
        and w
        not in "can you the what tell about please write how explain does for with why are this".split()
    ]
    return " ".join(terms[:6])


def __getattr__(name):
    if name in ("WernickeArea", "BrocaArea", "AutonomousLanguageCortex", "Tagger"):
        from compatibility import language_cortex as lc

        return getattr(lc, name)
    raise AttributeError(name)


if __name__ == "__main__":
    from app.cli import main

    raise SystemExit(main())
