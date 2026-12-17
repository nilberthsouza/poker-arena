import pytest

from engine import Action, ActionType, Hand, IllegalAction, Street, parse_cards

FOLD = Action(ActionType.FOLD)
CHECK = Action(ActionType.CHECK)
CALL = Action(ActionType.CALL)
ALL_IN = Action(ActionType.ALL_IN)


def raise_to(amount):
    return Action(ActionType.RAISE, amount)


def deck(holes: str, board: str) -> list[int]:
    return parse_cards(holes) + parse_cards(board)


def test_heads_up_order():
    hand = Hand([1000, 1000], button=0)
    assert (hand.small_blind_seat, hand.actor) == (0, 0)
    hand.apply(CALL)
    assert hand.actor == 1  # o big blind tem a opção
    hand.apply(CHECK)
    assert (hand.street, hand.actor, len(hand.board)) == (Street.FLOP, 1, 3)


def test_six_max_order():
    hand = Hand([1000] * 6, button=0)
    assert (hand.small_blind_seat, hand.big_blind_seat, hand.actor) == (1, 2, 3)
    for _ in range(5):
        hand.apply(CALL)
    hand.apply(CHECK)
    assert (hand.street, hand.actor) == (Street.FLOP, 1)


def test_minimum_raise():
    hand = Hand([10_000] * 3)
    assert hand.legal_actions().min_raise_to == 200
    with pytest.raises(IllegalAction):
        hand.apply(raise_to(150))
    hand.apply(raise_to(350))
    assert hand.legal_actions().min_raise_to == 600


def test_short_all_in_does_not_reopen_action():
    hand = Hand([10_000, 10_000, 450], button=0)  # assento 2 é o big blind
    hand.apply(raise_to(300))  # assento 0
    hand.apply(CALL)  # assento 1
    hand.apply(ALL_IN)  # 450: menos que o aumento completo
    legal = hand.legal_actions()
    assert hand.actor == 0 and legal.to_call == 150
    assert ActionType.RAISE not in legal.types


def test_limper_facing_short_all_in_cannot_raise():
    hand = Hand([150, 10_000, 10_000, 10_000], button=0)
    hand.apply(CALL)  # assento 3 paga o big blind
    hand.apply(ALL_IN)  # assento 0: all-in de 150, menos que um aumento completo
    hand.apply(FOLD)
    hand.apply(CALL)
    assert hand.actor == 3 and hand.legal_actions().to_call == 50
    assert ActionType.RAISE not in hand.legal_actions().types


def test_fold_gives_pot_and_returns_uncalled_bet():
    hand = Hand([1000, 1000])
    hand.apply(raise_to(500))
    hand.apply(FOLD)
    assert hand.is_over and hand.stacks == [1100, 900] and hand.board == []


def test_side_pots():
    # Assento 0 tem a melhor mão e o menor stack.
    cards = deck("As Ad Ks Kd Qs Qd", "2c 7d 9h Jc 3s")
    hand = Hand([100, 500, 1000], deck=cards)
    hand.apply(ALL_IN)
    hand.apply(ALL_IN)
    hand.apply(CALL)
    assert hand.is_over
    assert [(p.amount, p.winners) for p in hand.pots] == [(300, (0,)), (800, (1,))]
    assert hand.stacks == [300, 800, 500]


def test_split_pot_odd_chip_goes_left_of_button():
    cards = deck("2c 3d 4c 5d 2h 3s", "As Ks Qs Js Ts")
    hand = Hand([1000] * 3, button=0, small_blind=1, big_blind=2, deck=cards)
    hand.apply(CALL)
    hand.apply(FOLD)  # o small blind deixa 1 ficha no pote de 5
    while not hand.is_over:
        hand.apply(CHECK)
    assert hand.stacks == [1000, 999, 1001]


def test_short_big_blind_needs_no_decision():
    hand = Hand([1000, 30])
    assert hand.is_over and sum(hand.stacks) == 1030 and len(hand.board) == 5


def test_short_big_blind_still_costs_a_full_big_blind_to_call():
    hand = Hand([1000, 1000, 30], button=0)
    assert hand.actor == 0 and hand.legal_actions().to_call == 100


def test_no_raise_when_nobody_can_respond():
    hand = Hand([1000, 300], button=0)
    hand.apply(CALL)
    hand.apply(ALL_IN)
    assert hand.legal_actions().types == {ActionType.FOLD, ActionType.CALL}


def test_no_action_after_the_end():
    hand = Hand([1000, 1000])
    hand.apply(FOLD)
    with pytest.raises(IllegalAction):
        hand.apply(CHECK)
