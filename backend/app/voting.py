"""Vote counting and Decision Maker selection (pure functions, easy to test).

Rule:
  1. The winner is whoever has the most votes in the FINAL round
     (round 1 works as a "straw poll" so people can adjust).
  2. Tie -> the tied player with the most votes across ALL rounds.
  3. Still tied -> random draw among the tied players (logged).
"""
from __future__ import annotations

import random


def tally(votes: dict[str, str], labels: list[str]) -> dict[str, int]:
    counts = {label: 0 for label in labels}
    for target in votes.values():
        if target in counts:
            counts[target] += 1
    return counts


def _leaders(counts: dict[str, int], pool: list[str]) -> list[str]:
    best = max(counts[p] for p in pool)
    return [p for p in pool if counts[p] == best]


def decide_winner(
    round_tallies: list[dict[str, int]], labels: list[str], rng: random.Random
) -> tuple[str, str]:
    """Return (winner_label, method) where method is final_round|cumulative|random."""
    final = round_tallies[-1]
    tied = _leaders(final, labels)
    if len(tied) == 1:
        return tied[0], "final_round"

    totals = {label: sum(t[label] for t in round_tallies) for label in labels}
    tied = _leaders(totals, tied)
    if len(tied) == 1:
        return tied[0], "cumulative"

    return rng.choice(sorted(tied)), "random"


def clear_leader(tally: dict[str, int], options: list[str]) -> str | None:
    """The single option with the most votes, or None on a tie."""
    best = max(tally.get(l, 0) for l in options)
    top = [l for l in options if tally.get(l, 0) == best]
    return top[0] if len(top) == 1 else None

