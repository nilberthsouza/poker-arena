"""Arena simples heads-up, com mãos duplicadas para reduzir a variância."""

import random
from dataclasses import dataclass
from math import sqrt
from statistics import mean, stdev

from bots import Bot, observe, safe_decide
from engine import Hand, shuffled_deck

STACK = 10_000
BIG_BLIND = 100


@dataclass(frozen=True)
class MatchResult:
    hands: int
    bb_per_100: float
    """Ganho do primeiro bot."""
    ci95: float


def _play(bots: list[Bot], button: int, deck: list[int]) -> int:
    hand = Hand([STACK, STACK], button, BIG_BLIND // 2, BIG_BLIND, deck=deck)
    while not hand.is_over:
        hand.apply(safe_decide(bots[hand.actor], observe(hand)))
    return hand.stacks[0] - STACK


def play_match(first: Bot, second: Bot, deals: int, seed: int = 0) -> MatchResult:
    """Cada baralho é jogado duas vezes, com os bots trocando de assento."""
    if deals < 2:
        raise ValueError("são necessários ao menos 2 baralhos")
    rng = random.Random(seed)
    results = []
    for deal in range(deals):
        deck = shuffled_deck(rng)
        button = deal % 2
        won = _play([first, second], button, deck) - _play([second, first], button, deck)
        results.append(won / 2 / BIG_BLIND * 100)
    return MatchResult(2 * deals, mean(results), 1.96 * stdev(results) / sqrt(deals))


if __name__ == "__main__":
    from bots import create_bot

    result = play_match(
        create_bot("medio", random.Random(1)), create_bot("facil", random.Random(2)), deals=1000
    )
    print(
        f"médio x fácil: {result.bb_per_100:+.1f} ± {result.ci95:.1f} bb/100 ({result.hands} mãos)"
    )
