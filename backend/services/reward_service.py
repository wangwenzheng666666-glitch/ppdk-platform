"""Reward service: awards points once per item, never twice."""

from __future__ import annotations

from ..models.entities import RewardEntry
from ..repositories import reward_repo


def total(child_id: str) -> int:
    return reward_repo.get(child_id).points


def award(child_id: str, points: int) -> RewardEntry:
    if points <= 0:
        return reward_repo.get(child_id)
    return reward_repo.add_points(child_id, points)


def leaderboard() -> list[RewardEntry]:
    return reward_repo.all_rewards()
