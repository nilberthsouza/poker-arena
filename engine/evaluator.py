"""Avaliador de mãos de 5 a 7 cartas."""

from collections.abc import Sequence
from enum import IntEnum

from .cards import rank_of, suit_of


class Category(IntEnum):
    HIGH_CARD = 0
    PAIR = 1
    TWO_PAIR = 2
    TRIPS = 3
    STRAIGHT = 4
    FLUSH = 5
    FULL_HOUSE = 6
    QUADS = 7
    STRAIGHT_FLUSH = 8


HandValue = tuple[int, ...]


def _straight_high(ranks: set[int]) -> int | None:
    for high in range(12, 3, -1):
        if all(r in ranks for r in range(high - 4, high + 1)):
            return high
    if {12, 0, 1, 2, 3} <= ranks:  # A-2-3-4-5: o ás vale como um
        return 3
    return None


def evaluate(cards: Sequence[int]) -> HandValue:
    """Valor da melhor mão de 5 cartas. Quanto maior a tupla, mais forte."""
    if not 5 <= len(cards) <= 7 or len(set(cards)) != len(cards):
        raise ValueError("são necessárias de 5 a 7 cartas distintas")

    counts = [0] * 13
    suits: list[list[int]] = [[], [], [], []]
    for card in cards:
        counts[rank_of(card)] += 1
        suits[suit_of(card)].append(rank_of(card))

    flush = next((sorted(s, reverse=True) for s in suits if len(s) >= 5), None)
    if flush:
        high = _straight_high(set(flush))
        if high is not None:
            return (Category.STRAIGHT_FLUSH, high)

    present = [r for r in range(12, -1, -1) if counts[r]]
    quads = [r for r in present if counts[r] == 4]
    trips = [r for r in present if counts[r] == 3]
    pairs = [r for r in present if counts[r] == 2]

    if quads:
        kicker = next(r for r in present if r != quads[0])
        return (Category.QUADS, quads[0], kicker)
    if trips and (len(trips) > 1 or pairs):
        return (Category.FULL_HOUSE, trips[0], max(trips[1:] + pairs))
    if flush:
        return (Category.FLUSH, *flush[:5])
    high = _straight_high(set(present))
    if high is not None:
        return (Category.STRAIGHT, high)
    if trips:
        kickers = [r for r in present if r != trips[0]]
        return (Category.TRIPS, trips[0], *kickers[:2])
    if len(pairs) >= 2:
        kicker = next(r for r in present if r not in pairs[:2])
        return (Category.TWO_PAIR, pairs[0], pairs[1], kicker)
    if pairs:
        kickers = [r for r in present if r != pairs[0]]
        return (Category.PAIR, pairs[0], *kickers[:3])
    return (Category.HIGH_CARD, *present[:5])
