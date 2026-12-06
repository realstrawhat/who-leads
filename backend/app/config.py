"""Load config.yml and resolve which condition (seat types) to run."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml

VALID_TYPES = {"human", "ai"}
LABELS = ["A", "B", "C"]


@dataclass
class ExperimentCfg:
    num_rounds: int = 2
    discussion_seconds: float = 60
    voting_seconds: float = 20
    round_feedback_seconds: float = 6
    show_intermediate_results: bool = True
    allow_self_vote: bool = True
    shuffle_labels: bool = True
    max_message_length: int = 280


@dataclass
class AICfg:
    base_url: str = "https://api.openai.com/v1"
    model: str = "gpt-4o-mini"
    temperature: float = 0.9
    request_timeout_seconds: float = 8
    max_messages_per_round: int = 3
    first_message_delay_seconds: tuple[float, float] = (4, 12)
    think_time_median_seconds: float = 2.0   # log-normal "thinking" before a reply
    reading_chars_per_second: float = 25     # time to read the message being answered
    max_reaction_seconds: float = 10         # cap on reading + thinking
    quiet_gap_seconds: tuple[float, float] = (12, 20)
    typing_chars_per_second: float = 5.5     # ~1 word/sec (Time to Talk, Eckhaus et al. 2025)
    vote_delay_seconds: tuple[float, float] = (2, 12)
    api_key: str | None = None


@dataclass
class Config:
    condition: str
    seats: list[str]
    experiment: ExperimentCfg = field(default_factory=ExperimentCfg)
    ai: AICfg = field(default_factory=AICfg)

    @property
    def num_humans(self) -> int:
        return self.seats.count("human")


def load_config(path: str | Path | None = None) -> Config:
    path = Path(path or os.getenv("CONFIG_PATH", "config.yml"))
    raw = yaml.safe_load(path.read_text()) or {}

    conditions = raw.get("conditions", {})
    condition = os.getenv("CONDITION") or raw.get("condition")
    if condition not in conditions:
        raise ValueError(f"Unknown condition {condition!r}. Options: {list(conditions)}")

    seats = [str(s).lower() for s in conditions[condition]]
    if len(seats) != 3 or not set(seats) <= VALID_TYPES:
        raise ValueError(f"Condition {condition!r} must list 3 seats of human/ai, got {seats}")
    if "human" not in seats:
        raise ValueError("At least one seat must be human")

    exp = ExperimentCfg(**(raw.get("experiment") or {}))
    ai_raw = dict(raw.get("ai") or {})
    for key in (
        "first_message_delay_seconds",
        "quiet_gap_seconds",
        "vote_delay_seconds",
    ):
        if key in ai_raw:
            ai_raw[key] = tuple(ai_raw[key])
    ai = AICfg(**ai_raw)
    ai.api_key = os.getenv("LLM_API_KEY") or None
    ai.base_url = os.getenv("LLM_BASE_URL") or ai.base_url
    ai.model = os.getenv("LLM_MODEL") or ai.model

    return Config(condition=condition, seats=seats, experiment=exp, ai=ai)
