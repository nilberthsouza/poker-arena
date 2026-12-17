"""Uma mão de Texas Hold'em No-Limit, do pagamento dos blinds ao showdown."""

import random
from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum

from .cards import shuffled_deck
from .evaluator import evaluate


class Street(Enum):
    PREFLOP = 0
    FLOP = 1
    TURN = 2
    RIVER = 3
    COMPLETE = 4


class ActionType(Enum):
    FOLD = "fold"
    CHECK = "check"
    CALL = "call"
    BET = "bet"
    RAISE = "raise"
    ALL_IN = "all_in"


@dataclass(frozen=True)
class Action:
    type: ActionType
    amount: int = 0
    """Só para BET e RAISE: total apostado na rodada ("aumentar para")."""


@dataclass(frozen=True)
class LegalActions:
    types: frozenset[ActionType]
    to_call: int
    min_raise_to: int = 0
    max_raise_to: int = 0


@dataclass(frozen=True)
class Pot:
    amount: int
    eligible: tuple[int, ...]
    winners: tuple[int, ...]


class IllegalAction(ValueError):
    pass


_BOARD_SIZE = {Street.PREFLOP: 0, Street.FLOP: 3, Street.TURN: 4, Street.RIVER: 5}


class Hand:
    """Estado de uma mão. Os assentos vão de 0 a n-1, no sentido horário.

    ``deck`` é consumido na ordem: duas cartas para cada assento, a partir do
    0, e depois as cinco cartas comunitárias (sem cartas queimadas).
    """

    def __init__(
        self,
        stacks: Sequence[int],
        button: int = 0,
        small_blind: int = 50,
        big_blind: int = 100,
        deck: Sequence[int] | None = None,
        rng: random.Random | None = None,
    ):
        n = len(stacks)
        if not 2 <= n <= 10:
            raise ValueError("a mesa precisa de 2 a 10 jogadores")
        if any(s <= 0 for s in stacks):
            raise ValueError("todos os jogadores precisam ter fichas")
        if not 0 < small_blind <= big_blind:
            raise ValueError("blinds inválidos")
        if not 0 <= button < n:
            raise ValueError("botão fora da mesa")

        cards = list(deck) if deck is not None else shuffled_deck(rng)
        needed = 2 * n + 5
        if len(cards) < needed or len(set(cards)) != len(cards):
            raise ValueError("baralho incompleto ou com cartas repetidas")

        self.n = n
        self.button = button
        self.big_blind = big_blind
        self.stacks = list(stacks)
        self.holes = [(cards[2 * i], cards[2 * i + 1]) for i in range(n)]
        self._runout = cards[2 * n : needed]
        self.street = Street.PREFLOP
        self.folded = [False] * n
        self.committed = [0] * n  # total na mão
        self.street_bets = [0] * n  # total na rodada atual
        self.pots: list[Pot] = []
        self.actor: int | None = None
        self.history: list[tuple[Street, int, Action]] = []

        # Heads-up: o botão paga o small blind.
        self.small_blind_seat = button if n == 2 else (button + 1) % n
        self.big_blind_seat = (self.small_blind_seat + 1) % n
        self._put(self.small_blind_seat, small_blind)
        self._put(self.big_blind_seat, big_blind)

        self._current_bet = big_blind
        self._last_raise = big_blind
        # Aposta que cada um enfrentava na última vez em que agiu nesta rodada.
        self._acted_at: list[int | None] = [None] * n
        self._advance(self.big_blind_seat)

    # --- consultas ---------------------------------------------------------

    @property
    def is_over(self) -> bool:
        return self.street is Street.COMPLETE

    @property
    def board(self) -> list[int]:
        if self.is_over:
            if sum(not f for f in self.folded) == 1:
                return self._runout[: _BOARD_SIZE[self._ended_on]]
            return list(self._runout)
        return self._runout[: _BOARD_SIZE[self.street]]

    @property
    def pot(self) -> int:
        """Fichas em disputa enquanto a mão está em andamento."""
        return sum(self.committed)

    def legal_actions(self) -> LegalActions:
        if self.actor is None:
            raise IllegalAction("a mão já terminou")
        seat = self.actor
        stack = self.stacks[seat]
        owed = max(0, self._target(seat) - self.street_bets[seat])
        to_call = min(owed, stack)
        types = {ActionType.FOLD, ActionType.CALL} if to_call else {ActionType.CHECK}

        max_raise_to = self.street_bets[seat] + stack
        acted_at = self._acted_at[seat]
        # All-in menor que um aumento completo não reabre a ação para quem já agiu.
        reopened = acted_at is None or self._current_bet - acted_at >= self._last_raise
        can_raise = (
            reopened
            and max_raise_to > self._current_bet
            # Só há aumento se algum adversário puder pôr mais que a aposta atual.
            and any(
                self._can_act(i) and self.street_bets[i] + self.stacks[i] > self._current_bet
                for i in range(self.n)
                if i != seat
            )
        )
        if can_raise:
            types.add(ActionType.RAISE if self._current_bet else ActionType.BET)
        if can_raise or (to_call and to_call == stack):
            types.add(ActionType.ALL_IN)

        if not can_raise:
            return LegalActions(frozenset(types), to_call)
        min_raise_to = min(self._current_bet + self._last_raise, max_raise_to)
        return LegalActions(frozenset(types), to_call, min_raise_to, max_raise_to)

    # --- ações -------------------------------------------------------------

    def apply(self, action: Action) -> None:
        legal = self.legal_actions()
        seat = self.actor
        assert seat is not None
        kind = action.type
        if kind not in legal.types:
            raise IllegalAction(f"{kind.value} não é permitido agora")

        amount = action.amount
        if kind is ActionType.ALL_IN:
            if legal.max_raise_to:
                kind = ActionType.RAISE if self._current_bet else ActionType.BET
                amount = legal.max_raise_to
            else:
                kind = ActionType.CALL
        if kind in (ActionType.BET, ActionType.RAISE):
            if not legal.min_raise_to <= amount <= legal.max_raise_to:
                raise IllegalAction(
                    f"valor deve ficar entre {legal.min_raise_to} e {legal.max_raise_to}"
                )

        self.history.append((self.street, seat, action))
        if kind is ActionType.FOLD:
            self.folded[seat] = True
        elif kind is ActionType.CALL:
            self._put(seat, legal.to_call)
        elif kind in (ActionType.BET, ActionType.RAISE):
            size = amount - self._current_bet
            if size >= self._last_raise:
                self._last_raise = size
            self._current_bet = amount
            self._put(seat, amount - self.street_bets[seat])
        self._acted_at[seat] = self._current_bet
        self._advance(seat)

    # --- interno -----------------------------------------------------------

    def _put(self, seat: int, amount: int) -> None:
        amount = min(amount, self.stacks[seat])
        self.stacks[seat] -= amount
        self.street_bets[seat] += amount
        self.committed[seat] += amount

    def _can_act(self, seat: int) -> bool:
        return not self.folded[seat] and self.stacks[seat] > 0

    def _target(self, seat: int) -> int:
        """Quanto o assento precisa ter apostado na rodada para continuar."""
        others = [i for i in range(self.n) if i != seat and not self.folded[i]]
        if any(self.stacks[i] > 0 for i in others):
            return self._current_bet
        # Todos os outros estão all-in: basta cobrir a maior aposta deles.
        return max((self.street_bets[i] for i in others), default=0)

    def _needs_action(self, seat: int) -> bool:
        if not self._can_act(seat):
            return False
        if self.street_bets[seat] < self._target(seat):
            return True
        someone_else = any(self._can_act(i) for i in range(self.n) if i != seat)
        return someone_else and self._acted_at[seat] is None

    def _next_actor(self, after: int) -> int | None:
        for step in range(1, self.n + 1):
            seat = (after + step) % self.n
            if self._needs_action(seat):
                return seat
        return None

    def _advance(self, after: int) -> None:
        """Passa a vez, abre a próxima rodada ou encerra a mão."""
        while True:
            if sum(not f for f in self.folded) == 1:
                self._finish()
                return
            self.actor = self._next_actor(after)
            if self.actor is not None:
                return
            if self.street is Street.RIVER:
                self._finish()
                return
            self.street = Street(self.street.value + 1)
            self.street_bets = [0] * self.n
            self._acted_at = [None] * self.n
            self._current_bet = 0
            self._last_raise = self.big_blind
            after = self.button

    def _finish(self) -> None:
        self._ended_on = self.street
        self.street = Street.COMPLETE
        self.actor = None
        committed = list(self.committed)

        # Devolve a parte da maior aposta que ninguém cobriu.
        top, second = sorted(range(self.n), key=committed.__getitem__, reverse=True)[:2]
        uncalled = committed[top] - committed[second]
        committed[top] -= uncalled
        self.stacks[top] += uncalled

        live = [i for i in range(self.n) if not self.folded[i]]
        values = (
            {i: evaluate([*self.holes[i], *self._runout]) for i in live} if len(live) > 1 else {}
        )

        levels = sorted({committed[i] for i in live})
        previous = 0
        for index, level in enumerate(levels):
            last = index == len(levels) - 1
            amount = sum(
                (c if last else min(c, level)) - min(c, previous) for c in committed
            )
            previous = level
            if not amount:
                continue
            eligible = [i for i in live if committed[i] >= level]
            if len(eligible) == 1:
                winners = eligible
            else:
                best = max(values[i] for i in eligible)
                winners = [i for i in eligible if values[i] == best]
            # Fichas ímpares vão uma a uma, a partir da esquerda do botão.
            winners = sorted(winners, key=lambda i: (i - self.button - 1) % self.n)
            share, odd = divmod(amount, len(winners))
            for order, seat in enumerate(winners):
                self.stacks[seat] += share + (order < odd)
            self.pots.append(Pot(amount, tuple(eligible), tuple(winners)))
