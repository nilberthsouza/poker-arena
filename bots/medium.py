"""Bot médio: equity por Monte Carlo, pot odds e posição."""

import random
from collections.abc import Sequence

from engine import Action, ActionType, evaluate

from .base import Observation, aggressive, fallback


def estimate_equity(
    hole: Sequence[int],
    board: Sequence[int],
    opponents: int,
    iterations: int,
    rng: random.Random,
) -> float:
    """Fração do pote ganha, em média, contra mãos adversárias aleatórias."""
    known = {*hole, *board}
    unseen = [c for c in range(52) if c not in known]
    missing = 5 - len(board)
    won = 0.0
    for _ in range(iterations):
        drawn = rng.sample(unseen, missing + 2 * opponents)
        runout = [*board, *drawn[:missing]]
        mine = evaluate([*hole, *runout])
        best_other = max(
            evaluate([*drawn[i : i + 2], *runout]) for i in range(missing, len(drawn), 2)
        )
        if mine > best_other:
            won += 1
        elif mine == best_other:
            won += 0.5
    return won / iterations


class MediumBot:
    def __init__(self, iterations: int = 300, rng: random.Random | None = None):
        self.iterations = iterations
        self.rng = rng or random.Random()

    def decide(self, obs: Observation) -> Action:
        legal = obs.legal
        opponents = max(1, obs.opponents)
        equity = estimate_equity(obs.hole, obs.board, opponents, self.iterations, self.rng)

        # Equity relativa a uma divisão igual: 1.0 é a mão média nesta disputa.
        relative = equity * (opponents + 1)
        n = len(obs.stacks)
        # 1.0 no botão, perto de 0 logo à esquerda dele.
        position = 1 - ((obs.button - obs.seat) % n) / n
        value_line = 1.3 - 0.15 * position
        price = legal.to_call / (obs.pot + legal.to_call) if legal.to_call else 0.0

        big_bet = legal.to_call > obs.pot / 2
        if legal.max_raise_to and relative > value_line and (not big_bet or equity > 0.75):
            size = 0.75 if equity > 0.7 else 0.5
            return aggressive(obs, max(obs.street_bets) + (obs.pot + legal.to_call) * size)
        if ActionType.CHECK in legal.types:
            return Action(ActionType.CHECK)
        # Apostas grandes indicam mãos melhores que aleatórias: exige mais folga.
        margin = 0.15 * min(1.0, legal.to_call / max(1, obs.pot))
        if equity >= price + margin:
            return Action(ActionType.CALL)
        return fallback(legal)
