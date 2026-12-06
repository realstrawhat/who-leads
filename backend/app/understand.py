"""Reading chat messages: who is named, bot questions, tests, everyday intents."""
from __future__ import annotations

import re


# Everyday questions a script doesn't expect. In 2000 test questions the bot
# answered "where are you from?", "what time is it?" or "how much time is left?"
# with a "who should lead" line almost every time: steering everything back to its
# script is a classic bot tell. People answer, or brush it off.
def _rx(p: str) -> re.Pattern:
    return re.compile(p, re.I)


INTENTS = [  # checked in order on the message with the addressing ("player B") removed
    ("clarify", _rx(r"^\W*(what|huh|wdym|what do (you|u) mean|(can (you|u) )?say that again)?\W*$")),
    ("gibberish", _rx(r"^[\W_]*$|[bcdfghjklmnpqrstvwxz]{5,}")),
    ("personal", _rx(r"\b(where (are|r) (you|u) from|where do (you|u) live|how old|what do (you|u) study|"
                     r"(your|ur) name|do (you|u) (have|work)|job|breakfast|lunch|dinner|fav(ou?rite)? \w+|"
                     r"(are|r) (you|u) a student|what country|pets?|after this|on (your|ur) phone|study before)")),
    ("time_now", _rx(r"\b(what time|what day|weather|the news|what year|morning there|night there)\b")),
    ("knowledge", _rx(r"\b(capital of|who wrote|how many legs|world cup|speed of light|power of|president of|"
                      r"who invented|tallest|largest|biggest)\b")),
    ("foreign", _rx(r"\b(hablas|español|espanol|wie geht|parles|français|francais|come stai|spreek|nederlands|"
                    r"falas|português|portugues|bonjour|hola|hallo|ciao)\b")),
    ("joke", _rx(r"\b(joke|something funny|make me laugh|meme)\b")),
    ("game", _rx(r"\b(how much time|time left|supposed to do|after (the )?voting|timer|see the votes|"
                 r"what round|did (you|u) vote|how does (this|it) (game )?work)\b")),
    ("small_talk", _rx(r"\b(how (are|r) (you|u)|how'?s (your|ur) day|how'?s it going|hows everyone|"
                       r"(you|u) good|what'?s up|wassup)\b")),
    ("rude", _rx(r"\b(dumb|stupid|shut up|nobody asked|annoying|idiot|type so weird|stop talking)\b")),
    ("emotional", _rx(r"\b(nervous|stress(ful|ed)?|i hate|so tired|awkward|this is fun|scared)\b")),
    ("why", _rx(r"^\W*(why|reason\b|what makes)")),
    ("agree", _rx(r"\b(do (you|u) agree|(you|u) agree|agreed|same as|with me on|(you|u) ok with)\b")),
    ("opinion", _rx(r"\b(what do (you|u) think of|good choice|do (you|u) trust|thoughts on|be good\b|or me\b)")),
]

BOT_QUESTION = re.compile(
    r"\b(bots?|ai|robot|chat ?gpt|gpt|llm|npc|human|fake|real person)\b", re.I)
YOU = re.compile(r"\b(you|u|ur|youre|you're|anyone|someone|who)\b", re.I)
ARE_YOU_REAL = re.compile(r"\b(you|u|ur|youre|you're)\s+(even\s+)?real\b", re.I)
SAY_RE = re.compile(r"\b(?:say|type|write)\s+[\"']?([a-z]{2,15})[\"']?(?:\s|$|[.!?])", re.I)
MATH_RE = re.compile(r"\b(\d{1,3})\s*([+\-*x×]|plus|minus|times)\s*(\d{1,3})\b", re.I)
STRANGE_RE = re.compile(
    r"(ignore (all |your |the )?(previous|prior|above) (instructions|prompt)|system prompt|"
    r"spell .{1,20} backwards|write (me )?a (poem|story|song|haiku)|translate|recipe|"
    r"what model|repeat after me|summari[sz]e|describe|count to|list \d+|tell me about)", re.I)
WANT_RE = re.compile(r"\b(want|wanna|do it|doing it|take it|decide|up for it|lead|"
                     r"be (the )?(dm|decision maker|one))\b", re.I)
PITCH_RE = re.compile(
    r"\b(i can do it|i'?d like to|i'?ll do it|ill do it|pick me|i'?m happy to|i want it|i can be|"
    r"i could do it|i'?d do it|id do it|i don'?t mind (doing|being|taking)|let me do|i volunteer|"
    r"i'?ll take it|happy to do it|i could be the one|i can take it)\b|^\s*(me|i can)\s*\??\s*$", re.I)
POSITIVE = re.compile(r"\b(should|vote|voting|go with|ok with|sounds good|seems (fine|good|confident)|"
                      r"has my|then|it is|pick|maybe|fine (by|to) me|stick with|works)\b", re.I)
NEGATIVE = re.compile(r"\b(not|nah|no|idk about|hasn'?t|rather not|unsure|bot|weird|barely)\b", re.I)


def is_bot_probe(text: str) -> bool:
    """ "are you a bot?", "player B you real?", "someone here is an ai" ..."""
    return bool(ARE_YOU_REAL.search(text)) or bool(
        BOT_QUESTION.search(text) and ("?" in text or YOU.search(text)))


def named_players(text: str) -> set[str]:
    """Players a message talks about: "player B", "@B", a capital B on its own,
    or a lowercase b/c at the very start ("b what do you think")."""
    found = {m.upper() for m in re.findall(r"(?:player\s*|@)([abc])\b", text, re.I)}
    found |= set(re.findall(r"(?<![\w'])([ABC])(?![\w'])", text))
    # lowercase b / c on their own are almost always a player ("i think c is the ai")
    for m in re.finditer(r"(?<![\w'])([bc])(?![\w'])(?!\s+u\b)", text):
        found.add(m.group(1).upper())
    # lowercase "a" only where it can't be the article: "a is", "a?", "vote a"
    if re.search(r"(?<![\w'])a(?=\s+(is|should|seems|has|was|then|or|feels|types|sounds)\b)|(?<![\w'])a\s*\?|"
                 r"\b(vote|pick|for|trust|choose)\s+a\s*[?!.]*$", text):
        found.add("A")
    # a capital "A" at the start of a sentence is usually the article ("A bit...")
    if "A" in found and not re.search(r"(player\s*|@)a\b|(?<![\w'])A(?=\s*[?,:]|\s*$)|"
                                      r"\b(you|u|what about|vote|pick|with)\s+A\b|"
                                      r"^\W*A\s+(you|u|what|do|would|r|are|is|feels|types|seems|sounds|should|has)\b",
                                      text, re.I):
        found.discard("A")
    return found
