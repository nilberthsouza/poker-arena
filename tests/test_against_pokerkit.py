"""Joga mãos aleatórias no motor e no PokerKit ao mesmo tempo e compara."""

import random

import pytest

from engine import Action, ActionType, Hand, Street, card_str

pokerkit = pytest.importorskip("pokerkit")

SB, BB = 50, 100


def reference_state(stacks):
    a = pokerkit.Automation
    automations = (
        a.ANTE_POSTING,
        a.BET_COLLECTION,
        a.BLIND_OR_STRADDLE_POSTING,
        a.HOLE_CARDS_SHOWING_OR_MUCKING,
        a.HAND_KILLING,
        a.CHIPS_PUSHING,
        a.CHIPS_PULLING,
    )
    return pokerkit.NoLimitTexasHoldem.create_state(
        automations, True, 0, (SB, BB), BB, stacks, len(stacks)
    )


def random_action(rng, legal):
    kind = rng.choice(sorted(legal.types, key=lambda t: t.value))
    if kind in (ActionType.BET, ActionType.RAISE):
        low, high = legal.min_raise_to, legal.max_raise_to
        return Action(kind, rng.choice([low, high, rng.randint(low, high)]))
    return Action(kind)


def play(seed):
    rng = random.Random(seed)
    n = rng.randint(2, 9)
    button = rng.randrange(n)
    stacks = [rng.choice([rng.randint(1, 300), rng.randint(300, 20_000)]) for _ in range(n)]
    # Big blind menor que o blind fica de fora: o PokerKit cobra só a maior aposta
    # na mesa, e este motor cobra o big blind cheio (ver test_short_big_blind_*).
    big_blind_seat = (button + (1 if n == 2 else 2)) % n
    stacks[big_blind_seat] = max(stacks[big_blind_seat], BB)
    hand = Hand(stacks, button, SB, BB, rng=rng)

    # No PokerKit, o índice 0 é sempre o assento à esquerda do botão.
    seats = [(button + 1 + i) % n for i in range(n)]
    ref = reference_state([stacks[s] for s in seats])
    for seat in seats:
        ref.deal_hole("".join(map(card_str, hand.holes[seat])))

    runout = iter([hand._runout[:3], hand._runout[3:4], hand._runout[4:]])

    def deal_pending():
        while ref.can_burn_card() or ref.can_deal_board():
            if ref.can_burn_card():
                ref.burn_card("??")
            ref.deal_board("".join(map(card_str, next(runout))))

    deal_pending()
    while not hand.is_over:
        assert ref.actor_index is not None, "o PokerKit já encerrou a mão"
        assert seats[ref.actor_index] == hand.actor
        legal = hand.legal_actions()
        assert (ref.checking_or_calling_amount or 0) == legal.to_call
        can_raise = bool(legal.max_raise_to)
        # Diferença conhecida: sem aposta ou aumento cheio na rodada, o PokerKit deixa um
        # all-in curto reabrir a ação; aqui vale a regra do TDA (ver test_limper_*).
        reopens_only_there = (
            not can_raise
            and ref.completion_betting_or_raising_amount < BB
            and ref.can_complete_bet_or_raise_to()
        )
        if not reopens_only_there:
            assert ref.can_complete_bet_or_raise_to() == can_raise
        if can_raise:
            assert ref.min_completion_betting_or_raising_to_amount == legal.min_raise_to
            assert ref.max_completion_betting_or_raising_to_amount == legal.max_raise_to

        action = random_action(rng, legal)
        kind = action.type
        if kind is ActionType.FOLD:
            ref.fold()
        elif kind is ActionType.ALL_IN and can_raise:
            ref.complete_bet_or_raise_to(legal.max_raise_to)
        elif kind in (ActionType.BET, ActionType.RAISE):
            ref.complete_bet_or_raise_to(action.amount)
        else:
            ref.check_or_call()
        hand.apply(action)
        assert sum(hand.stacks) + (0 if hand.is_over else hand.pot) == sum(stacks)
        deal_pending()

    # O PokerKit ainda pede um check de quem não tem mais adversário com fichas.
    while ref.actor_index is not None:
        assert not ref.checking_or_calling_amount, "o motor encerrou a mão cedo demais"
        ref.check_or_call()
        deal_pending()

    assert hand.street is Street.COMPLETE
    # Em empates o PokerKit junta potes e dá todo o resto ao primeiro vencedor; aqui cada
    # pote é dividido à parte, uma ficha por vencedor. Só as fichas ímpares podem mudar.
    tolerance = sum(len(pot.winners) - 1 for pot in hand.pots)
    assert sum(ref.stacks) == sum(stacks)
    for seat, expected in zip(seats, ref.stacks, strict=True):
        assert abs(hand.stacks[seat] - expected) <= tolerance


@pytest.mark.parametrize("start", range(0, 20_000, 2_000))
def test_random_hands_match_pokerkit(start):
    for seed in range(start, start + 2_000):
        try:
            play(seed)
        except Exception as error:
            raise AssertionError(f"divergência na semente {seed}: {error!r}") from error
