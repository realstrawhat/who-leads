"""Make AI chat text look typed by a person, not generated.

Common giveaways of bots in chat (and what we do about them):
  * perfect grammar / punctuation  -> lowercase, commas mostly dropped, apostrophes
                                      sometimes dropped ("dont"), "?" not always typed,
                                      inner full stops merged, "!" rare
  * never a typo                   -> occasional adjacent-key typo
  * long, complete answers         -> length cap, first sentence(s) only
  * polished "AI" phrasing         -> strip em dashes, semicolons, stock phrases
  * repeating itself               -> similarity check against own earlier messages
  * the same habits every game     -> every rule is a probability, rolled per message,
                                      and each bot's style is re-randomised per session
                                      (jittered()), so there is no fixed pattern to learn
All randomness goes through the session RNG so runs are reproducible with SEED.
"""
from __future__ import annotations

import difflib
import random
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Style:
    lowercase: float           # chance the whole message is lowercased
    drop_period: float         # chance a final "." is removed
    typo: float                # chance of one keyboard typo in a message
    max_words: int             # hard cap on message length
    keep_comma: float = 0.2    # chance EACH comma survives (people rarely type them)
    drop_apostrophe: float = 0.4  # chance a message is typed "dont/im/thats"
    keep_question: float = 0.7    # chance a "?" is actually typed
    keep_exclaim: float = 0.3     # chance a "!" survives

    def jittered(self, rng: random.Random) -> "Style":
        """Same persona, slightly different habits each session (no learnable pattern)."""
        def j(x: float, spread: float = 0.15) -> float:
            return min(1.0, max(0.0, x + rng.uniform(-spread, spread)))

        return Style(
            lowercase=j(self.lowercase), drop_period=j(self.drop_period),
            typo=j(self.typo, 0.08), max_words=self.max_words + rng.randint(-3, 3),
            keep_comma=j(self.keep_comma), drop_apostrophe=j(self.drop_apostrophe, 0.25),
            keep_question=j(self.keep_question, 0.2), keep_exclaim=j(self.keep_exclaim),
        )


# Keys next to each other on a QWERTY/QWERTZ keyboard (letters only).
NEIGHBOURS = {
    "a": "sq", "b": "vn", "c": "xv", "d": "sf", "e": "wr", "f": "dg", "g": "fh",
    "h": "gj", "i": "uo", "j": "hk", "k": "jl", "l": "k", "m": "n", "n": "bm",
    "o": "ip", "p": "o", "r": "et", "s": "ad", "t": "ry", "u": "yi", "v": "cb",
    "w": "qe", "y": "tu",
}

AI_TELLS = [
    (r"\s*—\s*", ", "),           # em dash
    (r"\s*–\s*", ", "),           # en dash
    (r";", ","),
    (r"\b(Great|Good|Excellent) (point|idea)[!.,]?\s*", ""),
    (r"\b(Absolutely|Certainly|Indeed)[!,.]?\s*", ""),
    (r"\bI (completely|totally) agree\b", "agree"),
]


def strip_ai_tells(text: str) -> str:
    for pattern, repl in AI_TELLS:
        text = re.sub(pattern, repl, text, flags=re.I)
    return re.sub(r"\s{2,}", " ", text).strip(" ,")


def add_typo(text: str, rng: random.Random) -> str:
    words = text.split(" ")
    candidates = [i for i, w in enumerate(words) if len(w) >= 4 and w.isalpha()
                  and not w.lower().startswith("player")]
    if not candidates:
        return text
    i = rng.choice(candidates)
    w = words[i]
    pos = rng.randrange(1, len(w) - 1)
    kind = rng.random()
    if kind < 0.5 and w[pos].lower() in NEIGHBOURS:      # hit the key next to it
        w = w[:pos] + rng.choice(NEIGHBOURS[w[pos].lower()]) + w[pos + 1:]
    elif kind < 0.8:                                        # swap two letters
        w = w[:pos] + w[pos + 1] + w[pos] + w[pos + 2:]
    else:                                                   # drop a letter
        w = w[:pos] + w[pos + 1:]
    words[i] = w
    return " ".join(words)


def shorten(text: str, max_words: int) -> str:
    """Keep whole sentences/clauses that fit; never stop mid-thought if avoidable."""
    words = text.split()
    if len(words) <= max_words:
        return text
    # cut points: end of a sentence or a comma, as long as something meaningful remains
    best = None
    for m in re.finditer(r"[.!?,]", text):
        if len(text[: m.end()].split()) <= max_words and m.end() > 12:
            best = m.end()
    if best:
        return text[:best].rstrip(",")
    if len(words) <= max_words + 6:  # slightly long is more natural than chopped
        return text
    return " ".join(words[:max_words])


def loosen_punctuation(text: str, style: Style, rng: random.Random) -> str:
    """Quick typing: few commas, optional apostrophes, "?" and "!" not always typed."""
    # commas: each one rolled separately, most disappear
    text = re.sub(r",\s*", lambda m: m.group(0) if rng.random() < style.keep_comma else " ", text)
    # apostrophes: all-or-nothing per message ("i don't" or "i dont"), like real habits
    if rng.random() < style.drop_apostrophe:
        text = re.sub(r"(?<=[A-Za-z])'(?=(t|m|s|re|ll|ve|d)\b)", "", text)

    # punctuation between two sentences: often just run them together, lowercasing
    # the next word so it doesn't leave "okay Lets go" behind
    def join(m: re.Match) -> str:
        mark, nxt = m.group(1), m.group(3)
        keep = {"?": style.keep_question, "!": style.keep_exclaim}.get(mark[0], 0.4)
        if rng.random() < keep:
            return mark[0] + m.group(2) + nxt
        return " " + (nxt if nxt in "ABC" and m.string[m.end():m.end() + 1] in " ,.?!" else nxt.lower())

    text = re.sub(r"([.!?]+)(\s+)([A-Za-z])", join, text)
    # punctuation at the very end
    text = re.sub(r"\?+$", lambda m: "?" if rng.random() < style.keep_question else "", text)
    text = re.sub(r"!+$", lambda m: "!" if rng.random() < style.keep_exclaim else "", text)
    return re.sub(r"\s{2,}", " ", text).strip()


def humanize(text: str, style: Style, rng: random.Random) -> str:
    text = strip_ai_tells(text.strip().strip('"').strip())
    text = shorten(text, style.max_words)
    text = loosen_punctuation(text, style, rng)
    if rng.random() < style.lowercase:
        # "Player B, I think" -> "player B, i think" (labels A/B/C stay uppercase)
        text = re.sub(r"\b([A-Z])(?=[a-z'])", lambda m: m.group(1).lower(), text)
        text = re.sub(r"\bI\b", "i", text)
    else:
        # the rest start with a capital like autocorrect does: in real group chats
        # about half of messages start lowercase, not all of them (LLMafia, 2378
        # human messages; our bots were 98% lowercase)
        text = text[:1].upper() + text[1:]
        text = re.sub(r"\bi\b", "I", text)
    if text.endswith(".") and not text.endswith("..") and rng.random() < style.drop_period:
        text = text[:-1]
    if rng.random() < style.typo:
        text = add_typo(text, rng)
    return text


SLANG = re.compile(r"\b(lol|lmao|tbh|idk|haha+|ngl)\b", re.I)


def limit_slang(text: str, allow: bool = True) -> str:
    """At most one slang word per message, none if not allowed. Overused slang is
    one of the main reasons people flagged bots as fake (Jones & Bergen, 2023)."""
    seen = []

    def keep(m: re.Match) -> str:
        if allow and not seen:
            seen.append(m.group(0))
            return m.group(0)
        return ""

    out = re.sub(r"\s{2,}", " ", SLANG.sub(keep, text)).strip(" ,")
    return out if len(out) >= 2 else text


def drop_questions(text: str) -> str:
    """Keep only the non-question sentences (used once a bot hit its question limit)."""
    parts = [p for p in re.split(r"(?<=[.!?])\s+", text) if not p.strip().endswith("?")]
    return " ".join(parts).strip()


def too_similar(text: str, previous: list[str], threshold: float = 0.72) -> bool:
    t = text.lower()
    return any(difflib.SequenceMatcher(None, t, p.lower()).ratio() > threshold for p in previous)
