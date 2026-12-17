import random
from itertools import combinations

import pytest

from engine import Category, evaluate, parse_cards, shuffled_deck


@pytest.mark.parametrize(
    "cards, category",
    [
        ("As Kd 9c 7h 3s", Category.HIGH_CARD),
        ("As Ad 9c 7h 3s", Category.PAIR),
        ("As Ad 9c 9h 3s", Category.TWO_PAIR),
        ("As Ad Ac 9h 3s", Category.TRIPS),
        ("Ts 9d 8c 7h 6s", Category.STRAIGHT),
        ("As 2d 3c 4h 5s", Category.STRAIGHT),
        ("As Ks 9s 7s 3s", Category.FLUSH),
        ("As Ad Ac 9h 9s", Category.FULL_HOUSE),
        ("As Ad Ac Ah 9s", Category.QUADS),
        ("5h 4h 3h 2h Ah", Category.STRAIGHT_FLUSH),
    ],
)
def test_categories(cards, category):
    assert evaluate(parse_cards(cards))[0] == category


@pytest.mark.parametrize(
    "stronger, weaker",
    [
        ("6s 5d 4c 3h 2s", "As 2d 3c 4h 5s"),  # a roda é a menor sequência
        ("As Ad Kc 7h 3s", "Ac Ah Qc 7d 3d"),  # kicker do par
        ("As Ad Kc Kh Qs", "Ac Ah Kd Ks Jd"),  # kicker de dois pares
        ("3s 3d 3c 2h 2s", "2c 2d 2h As Ad"),  # full house pela trinca
    ],
)
def test_tiebreaks(stronger, weaker):
    assert evaluate(parse_cards(stronger)) > evaluate(parse_cards(weaker))


def test_seven_cards_match_best_five():
    rng = random.Random(1)
    for _ in range(3000):
        cards = shuffled_deck(rng)[:7]
        assert evaluate(cards) == max(evaluate(c) for c in combinations(cards, 5))


def test_deck_is_reproducible():
    assert shuffled_deck(random.Random(7)) == shuffled_deck(random.Random(7))
    assert sorted(shuffled_deck()) == list(range(52))
