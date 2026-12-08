"""Game engine: waiting room (Lobby) + one 3-seat session (GameSession).

Framework-free (plain asyncio) so it can be tested without FastAPI/Mongo.
The server is the single source of truth: it owns phases and timers and
pushes state to browsers over WebSocket.

Phases per session:
  waiting -> starting -> [discussion -> voting -> round_result] x rounds -> finished
(the last round goes straight from voting to finished)

Blind condition: seat types (human/ai) never leave the server. Clients only
see neutral labels A/B/C, and the waiting room shows no head-count.
"""
from __future__ import annotations

import asyncio
import logging
import random
import secrets
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable

from .agents import PERSONAS, AIAgent, Persona
from .config import LABELS, Config
from .voting import decide_winner, tally

CHAT_BURST, CHAT_WINDOW = 5, 5.0  # max messages per player per window (seconds)

log = logging.getLogger(__name__)
SendFn = Callable[[dict], Awaitable[None]]
AgentFactory = Callable[[str, Persona, random.Random], AIAgent]


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class Connection:
    """Wraps a websocket send; serialises concurrent sends, drops dead sockets."""

    def __init__(self, send: SendFn) -> None:
        self._send = send
        self._lock = asyncio.Lock()
        self.alive = True

    async def send(self, msg: dict) -> None:
        if not self.alive:
            return
        async with self._lock:
            try:
                await self._send(msg)
            except Exception:  # noqa: BLE001
                self.alive = False


@dataclass
class Seat:
    label: str
    kind: str  # "human" | "ai" (server-side only)
    token: str | None = None
    conn: Connection | None = None
    agent: AIAgent | None = None
    persona: Persona | None = None


class GameSession:
    def __init__(self, cfg: Config, store: Any, agent_factory: AgentFactory, rng: random.Random):
        self.id = uuid.uuid4().hex[:12]
        self.cfg = cfg
        self.store = store
        self.rng = rng
        self.labels = list(LABELS)

        kinds = list(cfg.seats)
        if cfg.experiment.shuffle_labels:
            rng.shuffle(kinds)
        self.seats = {l: Seat(l, k) for l, k in zip(self.labels, kinds)}
        ai_seats = [s for s in self.seats.values() if s.kind == "ai"]
        for seat, persona in zip(ai_seats, rng.sample(PERSONAS, len(ai_seats))):
            seat.persona = persona
            seat.agent = agent_factory(seat.label, persona, rng)

        self.phase = "waiting"
        self.round = 0
        self.phase_ends_at: float | None = None
        self.messages: list[dict] = []
        self.votes: list[dict[str, str]] = []  # one dict per round: voter -> target
        self.round_tallies: list[dict[str, int]] = []
        self.result: dict | None = None
        self.task: asyncio.Task | None = None
        self._all_voted = asyncio.Event()
        self._t0: float | None = None
        self._chat_times: dict[str, list[float]] = {}  # per player, for the rate limit
        self._phase_started: float | None = None

    # ---- properties the agents read
    @property
    def num_rounds(self) -> int:
        return self.cfg.experiment.num_rounds

    @property
    def show_intermediate_results(self) -> bool:
        return self.cfg.experiment.show_intermediate_results

    @property
    def allow_self_vote(self) -> bool:
        return self.cfg.experiment.allow_self_vote

    @property
    def discussion_seconds(self) -> float:
        return self.cfg.experiment.discussion_seconds

    # ---- waiting room
    def free_human_labels(self) -> list[str]:
        return [s.label for s in self.seats.values() if s.kind == "human" and s.token is None]

    @property
    def is_full(self) -> bool:
        return not self.free_human_labels()

    def add_human(self, conn: Connection) -> Seat:
        free = self.free_human_labels()
        seat = self.seats[self.rng.choice(free)]
        seat.token = secrets.token_urlsafe(16)
        seat.conn = conn
        return seat

    def release_seat(self, label: str) -> None:
        seat = self.seats[label]
        seat.token, seat.conn = None, None

    # ---- outgoing messages
    def snapshot(self, label: str) -> dict:
        loop = asyncio.get_running_loop()
        ends_in = None
        if self.phase_ends_at is not None:
            ends_in = max(0, int((self.phase_ends_at - loop.time()) * 1000))
        my_vote = None
        voted: list[str] = []
        if self.phase == "voting" and self.votes:
            my_vote = self.votes[-1].get(label)
            voted = sorted(self.votes[-1])
        rounds = []
        if self.show_intermediate_results or self.phase == "finished":
            rounds = [{"round": i + 1, "tally": t} for i, t in enumerate(self.round_tallies)]
        return {
            "type": "state",
            "session_id": self.id,
            "you": label,
            "players": self.labels,
            "phase": self.phase,
            "round": self.round,
            "num_rounds": self.num_rounds,
            "ends_in_ms": ends_in,
            "allow_self_vote": self.allow_self_vote,
            "messages": self.messages,
            "my_vote": my_vote,
            "voted": voted,
            "round_results": rounds,
            "result": self.result,
        }

    async def log_event(self, kind: str, **data) -> None:
        """Telemetry for analysis (server-side only, never sent to browsers):
        what happened, when, and how long after the phase started."""
        loop = asyncio.get_running_loop()
        now = loop.time()
        await self.store.add_event({
            "session_id": self.id, "type": kind, "phase": self.phase, "round": self.round,
            "t": round(now - (self._t0 or now), 3),
            "since_phase_ms": int((now - self._phase_started) * 1000) if self._phase_started else None,
            "ts": now_iso(), **data,
        })

    async def broadcast_state(self) -> None:
        await asyncio.gather(
            *(s.conn.send(self.snapshot(s.label)) for s in self.seats.values() if s.conn)
        )

    async def _broadcast(self, msg: dict) -> None:
        await asyncio.gather(*(s.conn.send(msg) for s in self.seats.values() if s.conn))

    # ---- incoming actions
    async def handle_chat(self, label: str, text: str) -> None:
        if self.phase != "discussion" or not isinstance(text, str):
            return
        text = text.strip()[: self.cfg.experiment.max_message_length]
        if not text:
            return
        # anti-spam: at most CHAT_BURST messages per CHAT_WINDOW seconds per player.
        # In simulation one player could flood a round with 20+ messages.
        now = asyncio.get_running_loop().time()
        recent = [t for t in self._chat_times.get(label, []) if now - t < CHAT_WINDOW]
        if len(recent) >= CHAT_BURST:
            return
        self._chat_times[label] = recent + [now]
        await self.post_message(label, text)

    async def post_message(self, sender: str, text: str) -> None:
        loop = asyncio.get_running_loop()
        msg = {
            "id": len(self.messages) + 1,
            "sender": sender,
            "text": text,
            "round": self.round,
            "t": round(loop.time() - (self._t0 or loop.time()), 2),
        }
        prev = self.messages[-1] if self.messages else None
        self.messages.append(msg)
        await self._broadcast({"type": "chat", "message": msg})
        await self.log_event(
            "message", sender=sender, sender_kind=self.seats[sender].kind, chars=len(text),
            since_prev_message_ms=int((msg["t"] - prev["t"]) * 1000) if prev else None)
        for seat in self.seats.values():
            if seat.agent:
                seat.agent.notify(msg)
        await self.store.add_message({**msg, "session_id": self.id, "ts": now_iso()})

    async def handle_vote(self, label: str, target: str) -> None:
        if self.phase != "voting" or label in self.votes[-1]:
            return
        if target not in self.labels or (target == label and not self.allow_self_vote):
            return
        await self._record_vote(label, target)

    async def _record_vote(self, voter: str, target: str) -> None:
        if self.phase != "voting" or voter in self.votes[-1]:
            return
        self.votes[-1][voter] = target
        await self.log_event("vote", voter=voter, voter_kind=self.seats[voter].kind, target=target)
        await self.store.add_vote(
            {"session_id": self.id, "round": self.round, "voter": voter, "target": target,
             "voter_kind": self.seats[voter].kind, "ts": now_iso()}
        )
        expected = [
            s.label for s in self.seats.values()
            if s.kind == "ai" or (s.conn is not None and s.conn.alive)
        ]
        if all(l in self.votes[-1] for l in expected):
            self._all_voted.set()
        # everyone sees *that* a player voted (not for whom), like the "I voted"
        # stamps in Among Us meetings; it builds tension and shows who's left
        await self.broadcast_state()

    # ---- main loop
    async def run(self) -> None:
        try:
            await self._run()
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001
            log.exception("session %s crashed", self.id)

    async def _run(self) -> None:
        loop = asyncio.get_running_loop()
        self._t0 = loop.time()
        await self.store.create_session({
            "_id": self.id,
            "condition": self.cfg.condition,
            "seats": [
                {"label": s.label, "kind": s.kind,
                 "persona": s.persona.description if s.persona else None}
                for s in self.seats.values()
            ],
            "experiment": asdict(self.cfg.experiment),
            "ai_backend": (self.cfg.ai.model if self.cfg.ai.api_key else "scripted-fallback"),
            "status": "running",
            "started_at": now_iso(),
        })
        exp = self.cfg.experiment
        for r in range(1, exp.num_rounds + 1):
            self.round = r
            await self._discussion(r)
            await self._voting(r)
            if r < exp.num_rounds and exp.show_intermediate_results:
                await self._set_phase("round_result", exp.round_feedback_seconds)
                await asyncio.sleep(exp.round_feedback_seconds)
        await self._finish()

    async def _set_phase(self, phase: str, seconds: float | None) -> None:
        loop = asyncio.get_running_loop()
        self.phase = phase
        self.phase_ends_at = loop.time() + seconds if seconds else None
        self._phase_started = loop.time()
        await self.log_event("phase_start", duration_s=seconds)
        await self.broadcast_state()

    async def _discussion(self, r: int) -> None:
        loop = asyncio.get_running_loop()
        secs = self.cfg.experiment.discussion_seconds
        await self._set_phase("discussion", secs)
        ends_at = loop.time() + secs
        tasks = [
            asyncio.create_task(s.agent.discuss(self, r, ends_at))
            for s in self.seats.values() if s.agent
        ]
        await asyncio.sleep(secs)
        await _cancel(tasks)

    async def _voting(self, r: int) -> None:
        self.votes.append({})
        self._all_voted.clear()
        await self._set_phase("voting", self.cfg.experiment.voting_seconds)

        async def ai_vote(seat: Seat) -> None:
            target = await seat.agent.vote(self, r)
            await self._record_vote(seat.label, target)

        tasks = [asyncio.create_task(ai_vote(s)) for s in self.seats.values() if s.agent]
        try:
            await asyncio.wait_for(self._all_voted.wait(), self.cfg.experiment.voting_seconds)
        except asyncio.TimeoutError:
            pass  # humans who did not vote abstain
        await _cancel(tasks)
        t = tally(self.votes[-1], self.labels)
        self.round_tallies.append(t)
        await self.store.update_session(self.id, {
            "rounds": [
                {"round": i + 1, "votes": v, "tally": tt}
                for i, (v, tt) in enumerate(zip(self.votes, self.round_tallies))
            ]
        })

    async def _finish(self) -> None:
        winner, method = decide_winner(self.round_tallies, self.labels, self.rng)
        totals = {l: sum(t[l] for t in self.round_tallies) for l in self.labels}
        self.result = {"winner": winner, "method": method, "totals": totals}
        await self._set_phase("finished", None)
        await self.store.update_session(
            self.id, {"status": "finished", "result": self.result, "finished_at": now_iso()}
        )


async def _cancel(tasks: list[asyncio.Task]) -> None:
    for t in tasks:
        t.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)


class Lobby:
    """Fills sessions with humans; starts a session once its human seats are taken."""

    def __init__(self, cfg: Config, store: Any, agent_factory: AgentFactory,
                 rng: random.Random | None = None) -> None:
        self.cfg = cfg
        self.store = store
        self.agent_factory = agent_factory
        self.rng = rng or random.Random()
        self.sessions: dict[str, GameSession] = {}
        self.tokens: dict[str, tuple[GameSession, str]] = {}
        self.waiting: GameSession | None = None
        self._lock = asyncio.Lock()

    async def join(self, conn: Connection, token: str | None = None) -> tuple[GameSession, str]:
        async with self._lock:
            if token and token in self.tokens:  # reconnect (e.g. page reload)
                session, label = self.tokens[token]
                session.seats[label].conn = conn
                await session.log_event("reconnect", player=label)
            else:
                if self.waiting is None:
                    self.waiting = GameSession(self.cfg, self.store, self.agent_factory, self.rng)
                    self.sessions[self.waiting.id] = self.waiting
                session = self.waiting
                seat = session.add_human(conn)
                token, label = seat.token, seat.label
                self.tokens[token] = (session, label)
                await session.log_event("join", player=label)
                if session.is_full:
                    self.waiting = None
                    session.phase = "starting"  # seats are now locked
                    session.task = asyncio.create_task(session.run())
        await conn.send({"type": "joined", "token": token, "session_id": session.id})
        await conn.send(session.snapshot(label))
        return session, label

    def disconnect(self, session: GameSession, label: str, conn: Connection) -> None:
        seat = session.seats[label]
        if seat.conn is not conn:
            return  # already replaced by a newer connection
        seat.conn = None
        asyncio.get_running_loop().create_task(session.log_event("disconnect", player=label))
        if session.phase == "waiting":  # free the slot for someone else
            self.tokens.pop(seat.token, None)
            session.release_seat(label)
