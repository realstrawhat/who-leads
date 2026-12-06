"""FastAPI app: one WebSocket for participants + a small researcher API."""
from __future__ import annotations

import logging
import os
import random
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect

from .agents import AIAgent, LLMClient
from .config import load_config
from .engine import Connection, Lobby
from .store import MemoryStore, MongoStore

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("app")

ADMIN_KEY = os.getenv("ADMIN_KEY", "admin")


def _setup(app: FastAPI) -> None:
    """Build config, store and lobby once per process."""
    if getattr(app.state, "lobby", None) is not None:
        return
    cfg = load_config()
    mongo_url = os.getenv("MONGO_URL") or None
    store = MongoStore(mongo_url) if mongo_url else MemoryStore()
    llm = LLMClient(cfg.ai) if cfg.ai.api_key else None
    rng = random.Random(os.getenv("SEED") or None)  # set SEED for reproducible runs

    def make_agent(label, persona, rng_):
        return AIAgent(label, persona, cfg.ai, rng_, llm)

    app.state.cfg = cfg
    app.state.store = store
    app.state.lobby = Lobby(cfg, store, make_agent, rng)
    log.info(
        "condition=%s seats=%s ai=%s store=%s", cfg.condition, cfg.seats,
        cfg.ai.model if llm else "scripted-fallback", type(store).__name__,
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    _setup(app)
    yield


app = FastAPI(title="Human-AI Group Decision Experiment", lifespan=lifespan)


@app.get("/api/health")
async def health():
    return {"ok": True}


# ---- researcher endpoints (reveal human/AI, so they need the admin key)
def _check(key: str) -> None:
    if key != ADMIN_KEY:
        raise HTTPException(status_code=403, detail="bad admin key")


@app.get("/api/admin/config")
async def admin_config(key: str = Query("")):
    _check(key)
    _setup(app)
    cfg = app.state.cfg
    return {"condition": cfg.condition, "seats": cfg.seats,
            "ai_backend": cfg.ai.model if cfg.ai.api_key else "scripted-fallback"}


@app.get("/api/admin/sessions")
async def admin_sessions(key: str = Query("")):
    _check(key)
    _setup(app)
    return await app.state.store.list_sessions()


@app.get("/api/admin/sessions/{session_id}")
async def admin_session(session_id: str, key: str = Query("")):
    _check(key)
    _setup(app)
    doc = await app.state.store.get_session(session_id)
    if not doc:
        raise HTTPException(status_code=404)
    return doc


# ---- participants
@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    await ws.accept()
    conn = Connection(ws.send_json)
    _setup(app)  # hosts like Vercel may skip the ASGI lifespan
    lobby: Lobby = app.state.lobby
    session = label = None
    try:
        first = await ws.receive_json()
        if first.get("type") != "join":
            await ws.close(code=1008)
            return
        session, label = await lobby.join(conn, first.get("token"))
        while True:
            msg = await ws.receive_json()
            kind = msg.get("type")
            if kind == "chat":
                await session.handle_chat(label, msg.get("text", ""))
            elif kind == "vote":
                await session.handle_vote(label, msg.get("target", ""))
    except (WebSocketDisconnect, RuntimeError):
        pass
    except Exception:  # noqa: BLE001
        log.exception("websocket error")
    finally:
        conn.alive = False
        if session is not None:
            lobby.disconnect(session, label, conn)
