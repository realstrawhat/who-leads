"""End-to-end game runs with fake browsers and fast timers (no FastAPI/Mongo needed)."""
import asyncio
import os
import random
from pathlib import Path

import pytest

from app.agents import AIAgent
from app.config import load_config
from app.engine import Connection, Lobby
from app.store import MemoryStore

ROOT = Path(__file__).resolve().parents[2]
# in Docker the config is mounted at CONFIG_PATH, not next to the code
CONFIG = Path(os.getenv("CONFIG_PATH") or ROOT / "config.yml")


def fast_config(monkeypatch, condition):
    monkeypatch.setenv("CONDITION", condition)
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    cfg = load_config(CONFIG)
    e = cfg.experiment
    e.discussion_seconds, e.voting_seconds, e.round_feedback_seconds = 1.2, 0.6, 0.1
    a = cfg.ai
    a.first_message_delay_seconds = (0.05, 0.15)
    a.think_time_median_seconds = 0.03
    a.reading_chars_per_second = 5000
    a.quiet_gap_seconds = (0.1, 0.2)
    a.vote_delay_seconds = (0.01, 0.05)
    a.typing_chars_per_second = 2000
    return cfg


class FakeBrowser:
    """Joins, says one thing per round, votes for a fixed target."""

    def __init__(self, target=None, vote=True):
        self.inbox: list[dict] = []
        self.conn = Connection(self._receive)
        self.target = target
        self.do_vote = vote
        self.session = self.label = None
        self._acted: set = set()

    async def _receive(self, msg):
        self.inbox.append(msg)
        if msg["type"] != "state" or self.session is None:
            return
        key = (msg["phase"], msg["round"])
        if key in self._acted:
            return
        self._acted.add(key)
        if msg["phase"] == "discussion":
            asyncio.create_task(self.session.handle_chat(self.label, f"hi from {self.label}"))
        elif msg["phase"] == "voting" and self.do_vote:
            target = self.target or self.label
            asyncio.create_task(self.session.handle_vote(self.label, target))

    def states(self):
        return [m for m in self.inbox if m["type"] == "state"]


async def play(cfg, browsers):
    store = MemoryStore()
    lobby = Lobby(cfg, store, lambda l, p, r: AIAgent(l, p, cfg.ai, r, None), random.Random(7))
    for b in browsers:
        b.session, b.label = await lobby.join(b.conn)
    session = browsers[0].session
    assert session.task is not None, "session should start once human seats are full"
    await asyncio.wait_for(session.task, timeout=15)
    return session, store


@pytest.mark.parametrize(
    "condition,humans", [("three_humans", 3), ("two_humans_one_ai", 2), ("one_human_two_ai", 1)]
)
def test_full_game_all_conditions(monkeypatch, condition, humans):
    cfg = fast_config(monkeypatch, condition)
    browsers = [FakeBrowser() for _ in range(humans)]
    session, store = asyncio.run(play(cfg, browsers))

    assert session.phase == "finished"
    assert len(session.round_tallies) == 2
    assert session.result["winner"] in session.labels
    # every seat voted every round (humans + AIs)
    assert all(len(v) == 3 for v in session.votes)
    # AIs actually chatted
    ai_labels = {s.label for s in session.seats.values() if s.kind == "ai"}
    assert ai_labels <= {m["sender"] for m in session.messages}
    # all humans saw the final result
    for b in browsers:
        assert b.states()[-1]["phase"] == "finished"
        assert b.states()[-1]["result"]["winner"] == session.result["winner"]
    # data was stored
    doc = store.sessions[session.id]
    assert doc["status"] == "finished" and len(doc["rounds"]) == 2
    assert len(store.votes) == 6


def test_blind_condition_nothing_leaks(monkeypatch):
    cfg = fast_config(monkeypatch, "one_human_two_ai")
    b = FakeBrowser()
    asyncio.run(play(cfg, [b]))
    blob = repr(b.inbox).lower()
    for leak in ("'kind'", "human", "'ai'", "persona", "bot"):
        assert leak not in blob, f"client received {leak!r}"


def test_waiting_room_holds_until_full(monkeypatch):
    cfg = fast_config(monkeypatch, "three_humans")

    async def scenario():
        lobby = Lobby(cfg, MemoryStore(), lambda *a: None, random.Random(1))
        b1, b2 = FakeBrowser(), FakeBrowser()
        s1, l1 = await lobby.join(b1.conn)
        await lobby.join(b2.conn)
        assert s1.phase == "waiting" and s1.task is None
        lobby.disconnect(s1, l1, b1.conn)  # someone leaves the waiting room
        assert len(s1.free_human_labels()) == 2
        b3, b4 = FakeBrowser(), FakeBrowser()
        await lobby.join(b3.conn)
        s4, _ = await lobby.join(b4.conn)
        assert s4 is s1 and s1.task is not None  # full -> started
        s1.task.cancel()

    asyncio.run(scenario())


def test_votes_validated_and_humans_who_dont_vote_abstain(monkeypatch):
    cfg = fast_config(monkeypatch, "two_humans_one_ai")
    cfg.experiment.allow_self_vote = False
    good, lazy = FakeBrowser(), FakeBrowser(vote=False)

    async def scenario():
        session, _ = await play(cfg, [good, lazy])
        return session

    session = asyncio.run(scenario())
    for votes in session.votes:
        assert good.label not in votes  # self-vote rejected
        assert lazy.label not in votes  # abstained
        assert all(voter != target for voter, target in votes.items())


def test_reconnect_with_token_keeps_seat(monkeypatch):
    cfg = fast_config(monkeypatch, "one_human_two_ai")

    async def scenario():
        lobby = Lobby(cfg, MemoryStore(), lambda l, p, r: AIAgent(l, p, cfg.ai, r, None),
                      random.Random(2))
        b = FakeBrowser()
        s, label = await lobby.join(b.conn)
        token = b.inbox[0]["token"]
        lobby.disconnect(s, label, b.conn)
        b2 = FakeBrowser()
        s2, label2 = await lobby.join(b2.conn, token)
        s.task.cancel()
        await asyncio.gather(s.task, return_exceptions=True)
        return s is s2 and label == label2

    assert asyncio.run(scenario())


class FakeLLM:
    """Returns very 'AI-sounding' text to check it gets humanized."""

    def __init__(self):
        self.calls = 0

    async def chat(self, system, user, max_tokens=80):
        self.calls += 1
        if max_tokens <= 5:
            return "B"
        return "Great point! I believe Player B — given their calm approach — should lead."


def test_llm_output_is_humanized_and_votes_parsed(monkeypatch):
    cfg = fast_config(monkeypatch, "one_human_two_ai")
    llm = FakeLLM()

    async def scenario():
        lobby = Lobby(cfg, MemoryStore(), lambda l, p, r: AIAgent(l, p, cfg.ai, r, llm),
                      random.Random(5))
        b = FakeBrowser()
        b.session, b.label = await lobby.join(b.conn)
        await asyncio.wait_for(b.session.task, 15)
        return b.session

    session = asyncio.run(scenario())
    assert llm.calls > 0
    ai_msgs = [m["text"] for m in session.messages
               if session.seats[m["sender"]].kind == "ai"]
    assert ai_msgs
    for text in ai_msgs:
        assert "—" not in text and "great point" not in text.lower()
    # repeated identical LLM output falls back to scripted lines instead of repeating
    for label in {m["sender"] for m in session.messages if session.seats[m["sender"]].kind == "ai"}:
        own = [m["text"] for m in session.messages if m["sender"] == label]
        assert len(own) == len(set(own)) or len(own) <= 1
    ai_votes = [t for v in session.votes for voter, t in v.items()
                if session.seats[voter].kind == "ai"]
    assert ai_votes and all(t == "B" for t in ai_votes)


def test_chat_rate_limit_stops_spam(monkeypatch):
    cfg = fast_config(monkeypatch, "three_humans")

    async def scenario():
        lobby = Lobby(cfg, MemoryStore(), lambda *a: None, random.Random(3))
        bs = [FakeBrowser() for _ in range(3)]
        for b in bs:
            b.session, b.label = await lobby.join(b.conn)
        s = bs[0].session
        while s.phase != "discussion":
            await asyncio.sleep(0.01)
        for i in range(12):
            await s.handle_chat("A", f"spam {i}")
        sent = sum(1 for m in s.messages if m["sender"] == "A")  # incl. its own "hi"
        s.task.cancel()
        await asyncio.gather(s.task, return_exceptions=True)
        return sent

    assert asyncio.run(scenario()) == 5


def test_everyone_sees_who_voted_but_not_for_whom(monkeypatch):
    cfg = fast_config(monkeypatch, "two_humans_one_ai")
    a, b = FakeBrowser(), FakeBrowser()
    session, _ = asyncio.run(play(cfg, [a, b]))
    voting = [m for m in a.states() if m["phase"] == "voting"]
    seen = set().union(*(set(m["voted"]) for m in voting))
    # a saw other players' votes come in (the very last one ends the phase at once)
    assert len(seen - {a.label}) >= 1
    for m in voting:
        assert set(m["voted"]) <= set(session.labels)
        # only your own choice is ever sent to you
        assert m["my_vote"] in (None, a.target or a.label)


def test_telemetry_events_are_logged_server_side_only(monkeypatch):
    cfg = fast_config(monkeypatch, "two_humans_one_ai")
    a, b = FakeBrowser(), FakeBrowser()
    session, store = asyncio.run(play(cfg, [a, b]))
    kinds = [e["type"] for e in store.events]
    assert kinds.count("join") == 2
    phases = [e["phase"] for e in store.events if e["type"] == "phase_start"]
    assert phases[:3] == ["discussion", "voting", "round_result"] and phases[-1] == "finished"
    assert kinds.count("vote") == 6 and kinds.count("message") == len(session.messages)
    msg_events = [e for e in store.events if e["type"] == "message"]
    assert all(e["since_phase_ms"] is not None for e in msg_events)
    assert all("sender_kind" in e for e in msg_events)
    # telemetry (which includes human/AI) never reaches the browser
    assert "sender_kind" not in repr(a.inbox) and "voter_kind" not in repr(a.inbox)
