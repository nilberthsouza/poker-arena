"""Bots em vários níveis de dificuldade."""

import random

from .base import Bot, Observation, observe, safe_decide
from .easy import EasyBot
from .medium import MediumBot, estimate_equity

LEVELS = {"facil": EasyBot, "medio": MediumBot}


def create_bot(level: str, rng: random.Random | None = None) -> Bot:
    return LEVELS[level](rng=rng)


__all__ = [
    "LEVELS",
    "Bot",
    "EasyBot",
    "MediumBot",
    "Observation",
    "create_bot",
    "estimate_equity",
    "observe",
    "safe_decide",
]
