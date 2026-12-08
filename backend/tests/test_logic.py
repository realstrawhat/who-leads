import os
import random
from pathlib import Path

import pytest

from app.config import load_config
from app.humanize import Style, add_typo, humanize, strip_ai_tells, too_similar
from app.voting import decide_winner, tally

L = ["A", "B", "C"]
ROOT = Path(__file__).resolve().parents[2]
# in Docker the config is mounted at CONFIG_PATH, not next to the code
CONFIG = Path(os.getenv("CONFIG_PATH") or ROOT / "config.yml")


def test_tally_ignores_invalid_targets():
    assert tally({"A": "B", "B": "B", "C": "X"}, L) == {"A": 0, "B": 2, "C": 0}


def test_clear_winner_in_final_round():
    rounds = [{"A": 3, "B": 0, "C": 0}, {"A": 0, "B": 2, "C": 1}]
    assert decide_winner(rounds, L, random.Random(0)) == ("B", "final_round")


def test_tie_broken_by_cumulative_votes():
    rounds = [{"A": 2, "B": 1, "C": 0}, {"A": 1, "B": 1, "C": 1}]
    assert decide_winner(rounds, L, random.Random(0)) == ("A", "cumulative")


def test_full_tie_is_random_but_among_tied_only():
    rounds = [{"A": 1, "B": 1, "C": 1}, {"A": 1, "B": 1, "C": 1}]
    winners = {decide_winner(rounds, L, random.Random(s))[0] for s in range(30)}
    assert winners == {"A", "B", "C"}
    rounds = [{"A": 0, "B": 1, "C": 1}, {"A": 0, "B": 1, "C": 1}]
    for s in range(20):
        w, method = decide_winner(rounds, L, random.Random(s))
        assert w in {"B", "C"} and method == "random"


def test_nobody_voted():
    rounds = [{"A": 0, "B": 0, "C": 0}, {"A": 0, "B": 0, "C": 0}]
    w, method = decide_winner(rounds, L, random.Random(1))
    assert w in L and method == "random"


@pytest.mark.parametrize(
    "condition,humans", [("three_humans", 3), ("two_humans_one_ai", 2), ("one_human_two_ai", 1)]
)
def test_config_conditions(monkeypatch, condition, humans):
    monkeypatch.setenv("CONDITION", condition)
    cfg = load_config(CONFIG)
    assert cfg.num_humans == humans and len(cfg.seats) == 3


def test_config_rejects_unknown_condition(monkeypatch):
    monkeypatch.setenv("CONDITION", "nope")
    with pytest.raises(ValueError):
        load_config(CONFIG)


def test_humanize_removes_ai_tells_and_lowercases():
    style = Style(lowercase=1.0, drop_period=1.0, typo=0.0, max_words=30)
    out = humanize("Great point! I think Player B — honestly — should lead.", style,
                   random.Random(0))
    assert "—" not in out and "great point" not in out.lower()
    assert out == out.replace("I ", "i ")
    assert "player B" in out and not out.endswith(".")


def test_humanize_caps_length():
    style = Style(lowercase=0, drop_period=0, typo=0, max_words=5)
    # slightly long messages are kept whole (chopping mid-thought looks fake)...
    assert humanize("one two three four five six seven eight", style,
                    random.Random(0)).split()[-1] == "eight"
    # ...very long ones are cut, at a sentence/comma boundary when there is one
    out = humanize("i think we should go with b, because he seems calm and also he talked "
                   "the most so far and i like that", style, random.Random(0))
    assert len(out.split()) <= 11
    out = humanize("Sure. " + "word " * 30, style, random.Random(0))
    assert len(out.split()) <= 5


def test_typo_changes_exactly_one_word():
    text = "maybe player B should decide this"
    out = add_typo(text, random.Random(3))
    diff = [a for a, b in zip(text.split(), out.split()) if a != b]
    assert out != text and len(diff) == 1


def test_strip_ai_tells():
    assert strip_ai_tells("Absolutely; let's do it") == "let's do it" or "," in strip_ai_tells(
        "Absolutely; let's do it")


def test_too_similar():
    assert too_similar("i'd go with player B tbh", ["id go with player B tbh"])
    assert not too_similar("ok lets vote", ["i'd go with player B tbh"])


def test_punctuation_is_rare_and_not_a_fixed_pattern():
    rng = random.Random(0)
    style = Style(lowercase=1, drop_period=1, typo=0, max_words=40,
                  keep_comma=0.2, drop_apostrophe=0.5, keep_question=0.6, keep_exclaim=0.3)
    text = "Okay, I think Player B, honestly, should do it. Don't you agree?"
    outs = [humanize(text, style, rng) for _ in range(300)]
    commas = sum(o.count(",") for o in outs) / (3 * len(outs))
    assert commas < 0.35                      # most commas dropped
    assert len(set(outs)) > 5                 # varies message to message
    assert any("dont" in o for o in outs) and any("don't" in o for o in outs)
    assert any(o.endswith("?") for o in outs) and any(not o.endswith("?") for o in outs)


def test_style_jitter_changes_habits_per_session():
    base = Style(lowercase=0.5, drop_period=0.5, typo=0.1, max_words=15)
    a, b = base.jittered(random.Random(1)), base.jittered(random.Random(2))
    assert a != b and 0 <= a.keep_comma <= 1 and 0 <= b.typo <= 1


# ---- turn-taking + content rules for AI agents
from app.agents import (ACCUSED, OTHER_PITCH, PERSONAS, REACTIONS, AIAgent,  # noqa: E402
                        is_bot_probe, named_players)
from app.config import AICfg  # noqa: E402
from app.humanize import drop_questions, limit_slang  # noqa: E402


class View:
    labels = ["A", "B", "C"]
    num_rounds, phase, round = 2, "discussion", 1
    round_tallies: list = []
    show_intermediate_results = allow_self_vote = True
    discussion_seconds = 60

    def __init__(self, messages):
        self.messages = messages


def msg(i, sender, text):
    return {"id": i, "sender": sender, "text": text, "round": 1}


def speak_rate(agent, view, trigger, n=2000):
    return sum(agent._should_speak(view, 1, trigger) for _ in range(n)) / n


def test_bot_answers_more_when_addressed_and_less_when_talkative():
    bot = AIAgent("B", PERSONAS[0], AICfg(), random.Random(0), None)
    plain = msg(1, "A", "ok sure")
    named = msg(1, "A", "player B what do you think")
    v = View([plain])
    assert speak_rate(bot, v, named) > speak_rate(bot, v, plain) + 0.3
    chatty = View([msg(i, "B", f"m{i}") for i in range(2)] + [plain])
    assert speak_rate(bot, chatty, plain) < speak_rate(bot, v, plain)
    full = View([msg(i, "B", f"m{i}") for i in range(bot._cap + 2)] + [plain])
    assert speak_rate(bot, full, named) == 0  # message cap (being named allows 2 extra)


def test_reaction_delay_varies_and_is_capped():
    bot = AIAgent("B", PERSONAS[1], AICfg(), random.Random(1), None)
    delays = [bot._reaction_delay(msg(1, "A", "ok who wants it")) for _ in range(500)]
    assert max(delays) <= AICfg().max_reaction_seconds * 2.1  # incl. a distracted pause
    assert min(delays) < 1.5 < max(delays)  # mostly quick, sometimes slow


def test_one_question_per_round_and_occasional_slang():
    bot = AIAgent("C", PERSONAS[0], AICfg(), random.Random(2), None)
    v = View([msg(1, "A", "hey"), msg(2, "B", "player A maybe")])
    lines = [bot._scripted_line(v, 1, can_ask=False) for _ in range(40)]
    assert not any("?" in l for l in lines)
    assert drop_questions("i'd pick A. what do you think?") == "i'd pick A."
    assert limit_slang("lol idk tbh") == "lol"
    assert limit_slang("lol ok", allow=False) == "ok"


def test_bot_brushes_off_being_called_a_bot():
    bot = AIAgent("B", PERSONAS[2], AICfg(), random.Random(3), None)
    q = msg(1, "A", "wait are you a bot?")
    assert bot._scripted_line(View([q]), 1, trigger=q) in ACCUSED


# ---- regressions found by simulating 1000 games (see sim/)
class TiedView(View):
    round = 2
    round_tallies = [{"A": 1, "B": 1, "C": 1}]


def test_tied_round_does_not_pull_bots_to_player_a():
    votes = []
    for seed in range(600):
        bot = AIAgent("B", PERSONAS[0], AICfg(), random.Random(seed), None)
        bot.preference = random.Random(seed + 1).choice("ABC")
        votes.append(bot._scripted_vote(TiedView([]), 2, ["A", "B", "C"]))
    share_a = votes.count("A") / len(votes)
    assert 0.25 < share_a < 0.42  # about a third, not pulled to the first label


def test_bot_never_calls_itself_player_x():
    for seed in range(300):
        bot = AIAgent("C", PERSONAS[seed % 3], AICfg(), random.Random(seed), None)
        bot.preference = "C"
        v = TiedView([msg(1, "A", "ok"), msg(2, "B", "who then")])
        v.round_tallies = [{"A": 0, "B": 1, "C": 2}]
        for rnd in (1, 2):
            line = bot._finish(bot._scripted_line(v, rnd, trigger=v.messages[-1]))
            assert "player c" not in line.lower(), line


def test_bot_question_detection():
    for t in ["player B you real?", "are you a bot?", "wait is anyone here an ai",
              "u a bot lol", "you're chatgpt aren't you"]:
        assert is_bot_probe(t), t
    for t in ["i think B should do it", "really not sure", "i'm human enough to lead lol"]:
        assert not is_bot_probe(t), t


def test_bot_always_answers_when_asked_if_its_a_bot_even_at_message_cap():
    bot = AIAgent("B", PERSONAS[1], AICfg(), random.Random(4), None)
    probe = msg(9, "A", "player B you real?")
    full = View([msg(i, "B", f"m{i}") for i in range(3)] + [probe])
    assert speak_rate(bot, full, probe) >= 0.8  # nearly always (people do too), not robotically always
    assert bot._scripted_line(full, 1, trigger=probe) in ACCUSED


def test_bot_drops_message_someone_else_just_said(monkeypatch):
    import asyncio

    class Live(View):
        def __init__(self):
            super().__init__([])
            self.posted = []

        async def post_message(self, sender, text):
            self.posted.append(text)

    async def scenario():
        cfg = AICfg()
        cfg.first_message_delay_seconds = (0.0, 0.0)
        cfg.typing_chars_per_second = 100
        bot = AIAgent("B", PERSONAS[0], cfg, random.Random(5), None)
        v = Live()
        loop = asyncio.get_running_loop()

        async def compose(*a, **k):
            # while the bot "types", the other player sends the very same line
            v.messages.append(msg(1, "A", "ok so how do we decide this"))
            return "ok so how do we decide this"
        monkeypatch.setattr(bot, "_compose", compose)
        monkeypatch.setattr(bot, "_should_speak", lambda *a: not v.posted and len(v.messages) < 2)
        await bot.discuss(v, 1, loop.time() + 1.0)
        return v.posted

    assert asyncio.run(scenario()) == []


# ---- round 2 of fixes (3000-game simulation + research, see sim/)
def test_names_people_actually_type():
    assert named_players("B what do you think?") == {"B"}
    assert named_players("b?") == {"B"}
    assert named_players("what about you C") == {"C"}
    assert named_players("c is definitely a bot") == {"C"}
    assert named_players("A bit unsure tbh") == set()  # the article, not Player A
    assert named_players("i'm ok with that") == set()


def test_bot_plays_along_with_simple_tests_like_people_do():
    said, summed, reacts = [], [], []
    for seed in range(200):
        bot = AIAgent("B", PERSONAS[seed % 3], AICfg(), random.Random(seed), None)
        q1 = msg(1, "A", "B say potato if youre human")
        q2 = msg(2, "A", "player b whats 12+7")
        reacts.append(bot._should_speak(View([q1]), 1, q1))
        said.append(bot._finish(bot._scripted_line(View([q1]), 1, trigger=q1)))
        summed.append(bot._finish(bot._scripted_line(View([q2]), 1, trigger=q2)))
    assert sum(reacts) / len(reacts) >= 0.8  # nearly always reacts to a test aimed at it
    assert sum("pot" in t.lower() for t in said) / len(said) > 0.6
    assert sum("19" in t for t in summed) / len(summed) > 0.55


def test_direct_question_gets_a_real_answer():
    for seed in range(100):
        bot = AIAgent("B", PERSONAS[0], AICfg(), random.Random(seed), None)
        bot.preference = "C"
        q = msg(1, "A", "B who would you pick?")
        line = bot._scripted_line(View([q]), 1, trigger=q)
        assert line not in REACTIONS and "C" in line, line


def test_third_person_accusation_gets_a_reaction():
    bot = AIAgent("C", PERSONAS[1], AICfg(), random.Random(6), None)
    acc = msg(1, "A", "c is definitely a bot")
    full = View([msg(i, "C", f"m{i}") for i in range(5)] + [acc])
    assert speak_rate(bot, full, acc) >= 0.8
    assert bot._scripted_line(full, 1, trigger=acc) in ACCUSED


def test_bot_gets_persuaded_by_a_clear_consensus():
    switched = 0
    for seed in range(200):
        bot = AIAgent("B", PERSONAS[0], AICfg(), random.Random(seed), None)
        bot.preference = "A"
        v = View([msg(1, "C", "i can do it"), msg(2, "A", "player C should do it"),
                  msg(3, "A", "C sounds good")])
        bot._update_preference(v)
        switched += bot.preference == "C"
    assert 0.45 < switched / 200 < 0.75  # usually, not always


def test_bot_waits_until_it_could_have_read_the_message():
    import asyncio

    async def scenario():
        bot = AIAgent("B", PERSONAS[0], AICfg(), random.Random(7), None)
        loop = asyncio.get_running_loop()
        m = msg(1, "A", "x" * 100)  # 100 chars at 25 chars/sec = 4s to read
        v = View([m])
        v.round = 1
        bot.notify(m)
        t = loop.time()
        await bot._catch_up(v, m, loop.time() + 60)
        return loop.time() - t

    assert asyncio.run(scenario()) >= 4.0


# ---- round 3: 2000-question battery (sim/questions.py)
def test_everyday_questions_get_on_topic_answers_not_the_script():
    import re
    from datetime import datetime
    from app.agents import FOREIGN
    bot = AIAgent("B", PERSONAS[0], AICfg(), random.Random(8), None)
    bot.preference = "C"

    def ask(text, time_left=40.0):
        q = msg(1, "A", text)
        return bot._scripted_line(View([q]), 1, time_left=time_left, trigger=q)

    age = ask("B how old are you?")
    assert re.search(r"\d+|old enough|20s", age)
    ages = {n for a in [age] + [ask("b how old r u?") for _ in range(6)]
            for n in re.findall(r"\b\d+\b", a)}
    assert len(ages) <= 1  # same "person", same age every time
    assert datetime.now().strftime("%A").lower() in ask("player B what day is it today?").lower()
    assert "35" in ask("B how much time is left?", time_left=37) or "sec" in ask("B how much time is left?")
    assert ask("hablas español B?") in FOREIGN
    assert "player" not in ask("B what's the capital of australia?").lower()


def test_never_sends_an_empty_message():
    for seed in range(300):
        bot = AIAgent("B", PERSONAS[seed % 3], AICfg(), random.Random(seed), None)
        q = msg(1, "A", "?????")
        out = bot._finish(bot._scripted_line(View([q]), 1, trigger=q))
        assert out.strip(), seed


def test_lowercase_names_mid_sentence():
    assert named_players("i think c is the ai") == {"C"}
    assert named_players("A feels fake") == {"A"}
    assert named_players("a types like a robot") == {"A"}
    assert "C" not in named_players("c u later")


# ---- round 4: engagement (real people ignore ~1/3 of mentions, go quiet, differ a lot)
def test_bots_differ_in_how_chatty_they_are():
    talks = [AIAgent("B", PERSONAS[1], AICfg(), random.Random(seed), None)._talk for seed in range(300)]
    talks.sort()
    assert talks[30] < 0.85 and talks[270] > 1.15  # quieter and chattier bots, not one fixed level


def test_bot_says_nothing_while_afk(monkeypatch):
    import asyncio
    import app.agents as agents

    class Live(View):
        def __init__(self):
            super().__init__([])
            self.posted = []

        async def post_message(self, sender, text):
            self.posted.append((asyncio.get_running_loop().time(), text))

    async def scenario():
        cfg = AICfg()
        cfg.first_message_delay_seconds = (0.0, 0.0)
        cfg.typing_chars_per_second = 1000
        cfg.think_time_median_seconds = 0.01
        monkeypatch.setattr(agents, "AFK_CHANCE", 1.0)
        monkeypatch.setattr(agents, "QUIET_ROUND", 0.0)
        bot = AIAgent("B", PERSONAS[1], cfg, random.Random(9), None)
        bot._talk = 1.8
        v = Live()
        v.discussion_seconds = 2.0
        loop = asyncio.get_running_loop()
        start = loop.time()
        task = asyncio.create_task(bot.discuss(v, 1, start + 2.0))
        await asyncio.sleep(0.05)
        afk = bot._afk
        await task
        return afk, v.posted

    afk, posted = asyncio.run(scenario())
    assert afk is not None
    assert not any(afk[0] + 0.02 < t < afk[1] - 0.02 for t, _ in posted)
