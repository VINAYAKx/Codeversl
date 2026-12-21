"""Public language boundary. Optional original classes are loaded per installation."""

import re
from app.kernel import norm


# Keep code literals intact. Strip diagnostic envelopes, including standalone
# JSON events, before separating Markdown and conversational prose.
LEAK = re.compile(
    r"""(?ix)
    \[(?:dev|telemetry|scheduler|chemistry)\][^\n]*
    | \b(?:scheduler\.(?:ready|cancel)|tests\.case|/api/dev/)[^\n]*
    | (?:/api/dev/|(?:amygdala|dopamine|cortisol|self-grade|skill-active|scheduler|thalamus|chemistry|privateMarker|telemetry)\s*[:=])[^\n]*
    | [(\[]\s*(?:amygdala|skill-active|skill-error|self-grade|thalamus|dopamine|telemetry|scheduler|chemistry|matrix|dev)\b[^\n)\]]*[\])]
    | ^[ \t]*(?:data:\s*)?\{[^\n]*(?:"(?:privateMarker|jobId|chemistry|scheduler|dopamine|self_thoughts)"\s*:|"seq"\s*:\s*\d+\s*,\s*"kind")[^\n]*$
""",
    re.M,
)
DUPLICATE = re.compile(r"(?i)\b([^\W\d_]+(?:[ \t]+[^\W\d_]+){0,5})\b(?:[ \t]+\1\b)+")


def clean(text, turns=()):
    text = text.strip()
    chunks = re.split(r"(```[\s\S]*?(?:```|\Z)|`[^`\n]+`)", text)
    for i in range(1, len(chunks), 2):
        # Suppress event envelopes even when a model wraps them in Markdown.
        if re.search(
            r'(?im)(?:^\s*\{.*"(?:privateMarker|jobId|seq|chemistry|self_thoughts)"\s*:|/api/dev/|\[DEV\]|scheduler\.ready)',
            chunks[i],
        ):
            chunks[i] = ""
    for i in range(0, len(chunks), 2):
        # Long articles and data exports can contain intentionally repeated
        # words and lines. Keep their contents apart from event redaction.
        if len(text) > 6000:
            chunks[i] = LEAK.sub("", chunks[i])
            continue
        prose = re.sub(
            r"(?i)^\s*(?:as an ai (?:language )?model,?\s*|certainly[!.]\s*|of course[!.]\s*)",
            "",
            LEAK.sub("", chunks[i]),
        )
        prose = DUPLICATE.sub(r"\1", prose)
        lines = []
        for sentence in re.split(r"(?<=[.!?])(?=\s)", prose):
            if not lines or sentence.strip().casefold() != lines[-1].strip().casefold():
                lines.append(sentence)
        chunks[i] = "".join(lines)
    reply = "".join(chunks).strip() or "Could you rephrase that?"
    if len(text) > 6000:
        return reply
    last = previous(turns)
    if reply == last and reply.count("```") == 2:
        # Preserve program bytes and verification when a request is repeated.
        _, block, footer = reply.split("```", 2)
        return "Here’s the complete example again.\n\n```" + block + "```" + footer
    if reply == last and re.search(r"[A-Za-z]{3}", reply):
        return "Which part would you like to look at more closely?"
    return reply


def previous(turns):
    return next((value for role, value in reversed(turns) if role == "assistant"), "")


def choose(ctx, *choices):
    recent = [value for role, value in ctx["turns"] if role == "assistant"]
    return min(
        choices,
        key=lambda option: next(
            (i + 1 for i, x in reversed(list(enumerate(recent))) if option in x), 0
        ),
    )


GREET = r"(?:(?:hi+|hello+|he+y+|yo+|hiya|howdy|good (?:morning|evening|afternoon))(?: (?:there|bro|buddy|friend|man|again|guys|mate))?(?: |$))?"
SMALL = r"(?:(?:how|hw) (?:are|r) (?:you|u)(?: doing| feeling)?|how (?:s|is) it going|what s up|whats up|wassup|sup)(?: today| bro| now)?"
ACK = {
    "ok",
    "okay",
    "k",
    "cool",
    "great",
    "nice",
    "got it",
    "alright",
    "sure",
    "yes",
    "no",
    "thanks",
    "thank you",
    "sounds good",
    "awesome",
    "interesting",
    "i see",
}
MORE = {
    "why",
    "why is that",
    "how so",
    "explain",
    "explain that",
    "explain more",
    "explain it",
    "explain that again",
    "what do you mean",
    "tell me more",
    "more",
    "continue",
    "how",
    "go on",
    "example",
    "give an example",
    "give me an example",
    "show me an example",
    "give me another example",
    "simplify that",
    "simplify",
    "simpler",
    "in simple terms",
    "what else",
    "and then",
    "what about that",
    "what s the time complexity",
    "time complexity",
    "space complexity",
    "why does that work",
    "how does it work",
    "how does that work",
    "what about the complexity",
    "can you explain more",
    "can you simplify that",
    "can you give an example",
    "do it",
    "and",
    "what",
    "huh",
}
STOP = set(
    "what which who where how why is are does do did it the explain a an of to for with that this tell me something about please define can you could would describe give definition some in on work works s and know".split()
)


def classify(words):
    if words in ACK:
        return "acknowledgment"
    if words in MORE or not words:
        return "follow_up"
    if re.search(
        r"\b(?:i m feeling (?:fine|good|great|happy)|i feel (?:good|great|happy))\b",
        words,
    ):
        return "small_talk"
    if re.search(
        r"\b(?:you (?:have |ve )?(?:learned|learnt|read|discovered)|you learn|recent (?:learning|discoveries|thoughts)|latest (?:thought|discovery|reading)|learn anything|new in your memory|your (?:recent )?thoughts)\b",
        words,
    ):
        return "recent"
    if re.search(
        r"\b(?:who are you|what are you(?: exactly)?$|what can you (?:actually |really )?do|what do you know(?: right now)?$|your (?:name|capabilities|memory)|how many (?:things|facts|skills)|introduce yourself|tell me about yourself)\b",
        words,
    ):
        return "identity"
    if re.search(
        r"\b(?:tired|stressed|exhausted|i m feeling|i am feeling|burnt out|burned out|burnout|anxious|worried|overwhelmed|lonely|sad|feeling (?:a bit |really )?(?:low|down|bad|awful|lost|blue|upset)|can t (?:sleep|focus|concentrate)|cant focus|cannot focus|any advice|need advice|give me advice|exams?|finals|rough day|bad day|i m struggling|i feel|i m under pressure)\b",
        words,
    ):
        return "support"
    if re.fullmatch(GREET + f"(?:{SMALL})?", words):
        return "greeting"
    if re.fullmatch(
        r"(?:i m |i am |doing )?(?:fine|good|great|pretty good|not bad|happy|well)(?: thanks)?|how about you|and you|let s chat|talk to me",
        words,
    ):
        return "small_talk"
    if re.match(
        r"^(?:please )?(?:who|what|why|where|when|how|which|describe|define|explain|tell me about|can you explain|do you know about|could you explain|give me a definition of)\b",
        words,
    ):
        return "knowledge"
    return "clarify"


def support(words, ctx):
    if re.search(r"\b(exams?|finals)\b", words):
        return choose(
            ctx,
            "Exams can really wear you out. Take ten minutes away from your notes, get some water, then try one practice question. If you’re still struggling to stay awake, sleep may help more than another hour of revision.",
            "That’s a lot to carry during exams. Which exam is coming up first? We can pick one small topic to review and leave the rest for later.",
            "Try closing your notes and writing down three things you remember. Check just the gaps, then give yourself a real break.",
        )
    if "focus" in words or "concentrate" in words:
        return choose(
            ctx,
            "It’s hard to get started when your attention keeps drifting. Put your phone out of reach and set a five-minute timer for one small task. What are you trying to get done?",
            "Try writing down the next tiny step, like opening the book to one page. Give yourself permission to stop after that step.",
        )
    if any(
        x in words
        for x in ["tired", "exhausted", "sleep", "burnt out", "burned out", "burnout"]
    ):
        return choose(
            ctx,
            "It sounds like you’re running low on energy. Could you set one task aside and take a proper break? If you’re short on sleep, an earlier night might help.",
            "What could wait until tomorrow? Even a short rest without your phone can give you a little breathing room.",
        )
    if re.search(r"\b(?:sad|lonely|low|down|awful|upset|bad|blue)\b", words):
        return choose(
            ctx,
            "I’m sorry today feels so heavy. If you can, send someone you trust a quick message asking for a little company. Want to tell me what’s been happening?",
            "You don’t have to sort it all out at once. Would it help to talk through the hardest part of today?",
        )
    if "advice" in words and not re.search(r"stress|overwhelm|anxious|worried", words):
        return choose(
            ctx,
            "What’s the situation? Tell me what you’re weighing up and I’ll help you think it through.",
            "What’s the main decision you’re trying to make?",
        )
    return choose(
        ctx,
        "That sounds like a lot at once. Take a slow breath and write down just one thing that needs attention today. What’s weighing on you most?",
        "Let’s make this smaller. What can wait, and what would feel like a manageable first step?",
    )


def follow(ctx, words):
    last = previous(ctx["turns"])
    anchor = ctx.get("anchor", "")
    if words in ACK:
        if words in ("thank you", "thanks"):
            return choose(ctx, "You’re welcome!", "Happy to help.")
        if anchor == "support":
            return choose(
                ctx,
                "Take it one step at a time. I’m here if you want to talk it through.",
                "Go easy on yourself today.",
                "We can come back to this whenever you’re ready.",
            )
        if anchor == "coding":
            return choose(
                ctx,
                "Want to walk through a test case?",
                "We can try a different input whenever you’re ready.",
            )
        return choose(
            ctx, "Glad that helped.", "What would you like to try next?", "Sounds good."
        )
    if anchor == "math":
        expr = ctx.get("math", "")
        if expr.lower().startswith("differentiate"):
            return "I used SymPy to differentiate each term with respect to x. For a power of x, multiply by its exponent and reduce that exponent by one."
        if "=" in expr:
            return "I moved both sides to one side, then used SymPy to find the values of x that make the difference zero."
        return choose(
            ctx,
            "I kept the numbers as exact fractions and checked the result independently with SymPy. That avoids floating-point rounding.",
            "For example, 0.1 is exactly 1/10. Adding 2/10 gives 3/10. SymPy checks that fraction.",
        )
    if anchor == "support":
        if "exam" in ctx["topic"] or "final" in ctx["topic"]:
            if "simpl" in words:
                return (
                    "Rest first. Then try one question without looking at your notes."
                )
            if "example" in words:
                return "For example, put your notes away for ten minutes. Then answer one past exam question from memory and check only the part you missed."
            return choose(
                ctx,
                "When you’re tired, rereading can feel productive even if little sticks. One practice question shows what you can recall and where to focus your next study session.",
                "For example, put your notes away for ten minutes. Then answer one past exam question from memory and check only the part you missed.",
                "Rest first. Then try one question without looking at your notes.",
            )
        return choose(
            ctx,
            "A small first step takes less energy than planning everything at once. You can decide what comes next after a short pause.",
            "For example, give yourself five quiet minutes, then pick one thing you’d like help with.",
        )
    if anchor == "identity":
        return choose(
            ctx,
            "Try asking me to check whether a number is prime. I’ll show the Python function and run examples before answering.",
            "Try `/teach orbit is a path around another body`, then ask me to define orbit.",
        )
    if anchor in ("knowledge", "recent", "definition"):
        subject = ctx.get("subject", "")
        examples = {
            "rain shadows": "Picture a mountain range. Rain falls on the windward slope. On the far side, descending air warms and the land stays drier.",
            "feedback control": "A thermostat compares the room temperature with your target. If the room is too cold, it turns on the heat.",
            "prosodic stress": "Say “I wanted tea” twice. Emphasize “I” to highlight who wanted it, then “tea” to highlight the drink.",
            "spacing effect": "Try reviewing a topic for ten minutes today and again tomorrow instead of doing both reviews in one sitting.",
        }
        if norm(subject) in examples and examples[norm(subject)] != last:
            return examples[norm(subject)]
        if subject:
            return f"Which part of {subject} would you like to unpack? I only have a short local entry for it."
    if anchor in ("greeting", "small_talk"):
        return choose(
            ctx,
            "I’m here to chat or help with a task. What’s on your mind?",
            "How has your day been so far?",
        )
    return choose(
        ctx,
        "Which part would you like me to explain?",
        "Could you share the topic or a specific example?",
    )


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
