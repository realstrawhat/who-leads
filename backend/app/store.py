"""Persistence. MongoStore for real runs, MemoryStore for tests/local dev.

Collections:
  sessions  - one doc per session (condition, seats incl. human/ai, rounds, result)
  messages  - every chat message
  votes     - every vote
  events    - telemetry: phase changes, messages, votes, joins and disconnects with
              server timestamps and latencies (time since phase start / last message)
Writes never crash the game: errors are logged and the session continues.
"""
from __future__ import annotations

import logging
from typing import Any

log = logging.getLogger(__name__)


class MemoryStore:
    def __init__(self) -> None:
        self.sessions: dict[str, dict] = {}
        self.messages: list[dict] = []
        self.votes: list[dict] = []
        self.events: list[dict] = []

    async def create_session(self, doc: dict) -> None:
        self.sessions[doc["_id"]] = dict(doc)

    async def update_session(self, session_id: str, fields: dict) -> None:
        self.sessions.setdefault(session_id, {"_id": session_id}).update(fields)

    async def add_message(self, doc: dict) -> None:
        self.messages.append(doc)

    async def add_vote(self, doc: dict) -> None:
        self.votes.append(doc)

    async def add_event(self, doc: dict) -> None:
        self.events.append(doc)

    async def list_sessions(self, limit: int = 50) -> list[dict]:
        return list(self.sessions.values())[-limit:]

    async def get_session(self, session_id: str) -> dict[str, Any] | None:
        s = self.sessions.get(session_id)
        if not s:
            return None
        return {
            **s,
            "messages": [m for m in self.messages if m["session_id"] == session_id],
            "votes": [v for v in self.votes if v["session_id"] == session_id],
            "events": [e for e in self.events if e["session_id"] == session_id],
        }


class MongoStore:
    def __init__(self, url: str, db_name: str = "experiment") -> None:
        from pymongo import AsyncMongoClient  # PyMongo's native async API (Motor is deprecated)

        self.client = AsyncMongoClient(url)
        self.db = self.client[db_name]

    async def _safe(self, coro) -> None:
        try:
            await coro
        except Exception:  # noqa: BLE001 - never let logging kill a live session
            log.exception("MongoDB write failed")

    async def create_session(self, doc: dict) -> None:
        await self._safe(self.db.sessions.insert_one(dict(doc)))

    async def update_session(self, session_id: str, fields: dict) -> None:
        await self._safe(self.db.sessions.update_one({"_id": session_id}, {"$set": fields}))

    async def add_message(self, doc: dict) -> None:
        await self._safe(self.db.messages.insert_one(dict(doc)))

    async def add_vote(self, doc: dict) -> None:
        await self._safe(self.db.votes.insert_one(dict(doc)))

    async def add_event(self, doc: dict) -> None:
        await self._safe(self.db.events.insert_one(dict(doc)))

    async def list_sessions(self, limit: int = 50) -> list[dict]:
        cursor = self.db.sessions.find().sort("created_at", -1).limit(limit)
        return [doc async for doc in cursor]

    async def get_session(self, session_id: str) -> dict[str, Any] | None:
        s = await self.db.sessions.find_one({"_id": session_id})
        if not s:
            return None
        s["messages"] = [
            {k: v for k, v in m.items() if k != "_id"}
            async for m in self.db.messages.find({"session_id": session_id}).sort("ts", 1)
        ]
        s["votes"] = [
            {k: v for k, v in m.items() if k != "_id"}
            async for m in self.db.votes.find({"session_id": session_id}).sort("ts", 1)
        ]
        s["events"] = [
            {k: v for k, v in m.items() if k != "_id"}
            async for m in self.db.events.find({"session_id": session_id}).sort("t", 1)
        ]
        return s
