import random

import pytest

from bots import EasyBot, MediumBot, estimate_equity, observe, safe_decide
from bots.base import is_legal
from engine import Action, ActionType, Hand, parse_cards
from eval.arena import play_match


def test_observation_hides_other_cards():
    hand = Hand([1000] * 3, rng=random.Random(1))
    obs = observe(hand)
    assert obs.hole == hand.holes[hand.actor]
    assert not hasattr(obs, "holes") and not hasattr(obs, "deck")
    assert obs.board == ()


@pytest.mark.parametrize("broken", [None, Action(ActionType.CHECK), Action(ActionType.RAISE, 1)])
def test_invalid_decision_becomes_check_or_fold(broken):
    class Broken:
        def decide(self, obs):
            if broken is None:
                raise RuntimeError("falhou")
            return broken

    hand = Hand([1000, 1000])
    assert safe_decide(Broken(), observe(hand)) == Action(ActionType.FOLD)


@pytest.mark.parametrize("bot_type, hands", [(EasyBot, 400), (MediumBot, 40)])
def test_bots_play_full_hands_with_legal_actions(bot_type, hands):
    rng = random.Random(3)
    bot = bot_type(rng=rng)
    for _ in range(hands):
        n = rng.randint(2, 6)
        hand = Hand([rng.randint(100, 5000) for _ in range(n)], rng.randrange(n), rng=rng)
        while not hand.is_over:
            obs = observe(hand)
            action = bot.decide(obs)
            assert is_legal(action, obs.legal)
            hand.apply(action)


def test_error_rate_is_configurable():
    with pytest.raises(ValueError):
        EasyBot(error_rate=1.5)
    assert EasyBot(error_rate=0).error_rate == 0


def test_equity():
    rng = random.Random(5)
    aces = estimate_equity(parse_cards("As Ad"), [], 1, 2000, rng)
    trash = estimate_equity(parse_cards("7c 2d"), [], 1, 2000, rng)
    assert 0.80 < aces < 0.90
    assert 0.30 < trash < 0.40


def test_medium_beats_easy():
    medium = MediumBot(iterations=80, rng=random.Random(1))
    easy = EasyBot(rng=random.Random(2))
    result = play_match(medium, easy, deals=300, seed=4)
    assert result.bb_per_100 - result.ci95 > 0
