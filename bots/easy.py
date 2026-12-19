"""Bot fácil: olha só a força aparente da própria mão e erra de propósito."""

import random

from engine import Action, ActionType, Category, evaluate
from engine.cards import rank_of, suit_of

from .base import Observation, aggressive, fallback


class EasyBot:
    def __init__(self, error_rate: float = 0.2, rng: random.Random | None = None):
        if not 0 <= error_rate <= 1:
            raise ValueError("error_rate deve ficar entre 0 e 1")
        self.error_rate = error_rate
        self.rng = rng or random.Random()

    def decide(self, obs: Observation) -> Action:
        legal = obs.legal
        if self.rng.random() < self.error_rate:
            return self._blunder(obs)

        strength = self._strength(obs)
        can_raise = bool(legal.max_raise_to)
        if strength >= 2 and can_raise:
            return aggressive(obs, max(obs.street_bets) + obs.pot * 0.6)
        if ActionType.CHECK in legal.types:
            return Action(ActionType.CHECK)
        # Com mão fraca só paga barato.
        if strength >= 1 or legal.to_call <= obs.big_blind:
            return Action(ActionType.CALL)
        return fallback(legal)

    def _strength(self, obs: Observation) -> int:
        """0 fraca, 1 razoável, 2 forte."""
        high, low = sorted((rank_of(c) for c in obs.hole), reverse=True)
        if not obs.board:
            if high == low:
                return 2 if high >= 8 else 1
            suited = suit_of(obs.hole[0]) == suit_of(obs.hole[1])
            if high == 12 and low >= 9:
                return 2
            return 1 if low >= 7 or high == 12 or (suited and high - low == 1) else 0

        category = evaluate([*obs.hole, *obs.board])[0]
        if category >= Category.TWO_PAIR:
            return 2
        return 1 if category == Category.PAIR else 0

    def _blunder(self, obs: Observation) -> Action:
        kind = self.rng.choice(["passive", "call", "raise"])
        if kind == "raise" and obs.legal.max_raise_to:
            return aggressive(obs, obs.legal.min_raise_to)
        if kind == "call" and ActionType.CALL in obs.legal.types:
            return Action(ActionType.CALL)
        return fallback(obs.legal)
