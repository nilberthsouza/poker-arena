"""Uma mesa: o jogador no assento 0 contra bots. Sem rede, para ser testável."""

import random
from collections.abc import Callable

from bots import LEVELS, create_bot, observe, safe_decide
from bots.base import fallback
from engine import Action, ActionType, Hand, Street, card_str

HUMAN = 0
STACK = 10_000
SMALL_BLIND = 50
BIG_BLIND = 100
TABLE_SIZES = (2, 6)
HISTORY_LIMIT = 20


class TableSession:
    def __init__(
        self,
        players: int,
        level: str,
        rng: random.Random | None = None,
        on_hand: Callable[[dict], None] | None = None,
    ):
        if players not in TABLE_SIZES:
            raise ValueError("a mesa deve ter 2 ou 6 jogadores")
        if level not in LEVELS:
            raise ValueError("dificuldade desconhecida")
        self.players = players
        self.level = level
        self.rng = rng or random.Random(random.SystemRandom().random())
        self.bots = {seat: create_bot(level, self.rng) for seat in range(1, players)}
        self.names = ["Você"] + [f"Bot {seat}" for seat in range(1, players)]
        self.stacks = [STACK] * players
        self.button = players - 1
        self.number = 0
        self.hand: Hand | None = None
        self.history: list[dict] = []
        self.on_hand = on_hand

    @property
    def waiting_bot(self) -> bool:
        return bool(self.hand and not self.hand.is_over and self.hand.actor != HUMAN)

    def next_hand(self) -> None:
        if self.hand and not self.hand.is_over:
            raise ValueError("a mão atual ainda não terminou")
        # Recompra: ninguém começa com menos de um big blind.
        self.stacks = [s if s >= BIG_BLIND else STACK for s in self.stacks]
        self.button = (self.button + 1) % self.players
        self.number += 1
        self._start = list(self.stacks)
        self._actions: list[dict] = []
        deck = list(range(52))
        random.SystemRandom().shuffle(deck)
        self.hand = Hand(self.stacks, self.button, SMALL_BLIND, BIG_BLIND, deck=deck)
        self._sync()

    @property
    def decision(self) -> tuple[int, int] | None:
        """Identifica a decisão pendente do jogador, para o relógio."""
        if not self.hand or self.hand.is_over or self.hand.actor != HUMAN:
            return None
        return self.number, len(self._actions)

    def timeout(self) -> None:
        """Tempo esgotado: check se possível, senão fold."""
        if self.decision is None:
            raise ValueError("não é a sua vez")
        self._apply(fallback(self.hand.legal_actions()))

    def finish_hand(self) -> None:
        """Termina a mão em andamento quando o jogador sai, para ela ser registrada."""
        while self.hand and not self.hand.is_over:
            if self.waiting_bot:
                self.bot_step()
            else:
                self.timeout()

    def act(self, action: Action) -> None:
        if not self.hand or self.hand.is_over or self.hand.actor != HUMAN:
            raise ValueError("não é a sua vez")
        self._apply(action)

    def bot_step(self) -> None:
        if not self.waiting_bot:
            raise ValueError("nenhum bot para agir")
        seat = self.hand.actor
        self._apply(safe_decide(self.bots[seat], observe(self.hand)))

    def _apply(self, action: Action) -> None:
        hand = self.hand
        seat, street = hand.actor, hand.street
        before, bet = hand.committed[seat], hand.street_bets[seat]
        to_beat = max(hand.street_bets)
        if street is Street.PREFLOP:
            to_beat = max(to_beat, BIG_BLIND)
        hand.apply(action)
        paid = hand.committed[seat] - before
        self._actions.append(
            {
                "seat": seat,
                "name": self.names[seat],
                "street": street.name.lower(),
                "type": action.type.value,
                # O que a ação significou: um all-in pode ser call, bet ou raise.
                "kind": _kind(action.type, bet + paid, to_beat, paid),
                "amount": bet + paid if paid else 0,
            }
        )
        self._sync()

    def _sync(self) -> None:
        hand = self.hand
        self.stacks = list(hand.stacks)
        if not hand.is_over:
            return
        winners = {seat for pot in hand.pots if len(pot.eligible) > 1 for seat in pot.winners}
        winners = winners or {seat for pot in hand.pots for seat in pot.winners}
        self.history.insert(
            0,
            {
                "number": self.number,
                "board": [card_str(c) for c in hand.board],
                "actions": list(self._actions),
                "results": [
                    {
                        "seat": i,
                        "name": self.names[i],
                        "delta": self.stacks[i] - self._start[i],
                        "won": i in winners,
                    }
                    for i in range(self.players)
                ],
            },
        )
        del self.history[HISTORY_LIMIT:]
        if self.on_hand:
            self.on_hand(self._record(winners))

    def _record(self, winners: set[int]) -> dict:
        """Tudo que as estatísticas precisam sobre a mão terminada."""
        hand = self.hand
        live = [i for i in range(self.players) if not hand.folded[i]]
        return {
            "players": self.players,
            "level": self.level,
            "number": self.number,
            "button": hand.button,
            "big_blind": BIG_BLIND,
            "hole": [card_str(c) for c in hand.holes[HUMAN]],
            "board": [card_str(c) for c in hand.board],
            "actions": [
                {k: a[k] for k in ("seat", "street", "kind", "amount")} for a in self._actions
            ],
            "net": self.stacks[HUMAN] - self._start[HUMAN],
            "showdown": len(live) > 1 and HUMAN in live,
            "won": HUMAN in winners,
        }

    def state(self) -> dict:
        """Estado visto pelo jogador humano."""
        hand = self.hand
        over = hand.is_over
        showdown = over and sum(not f for f in hand.folded) > 1
        street = self._actions[-1]["street"] if over and self._actions else hand.street.name.lower()
        last = {a["seat"]: a["type"] for a in self._actions if a["street"] == street}

        seats = []
        for i in range(self.players):
            visible = i == HUMAN or (showdown and not hand.folded[i])
            seats.append(
                {
                    "name": self.names[i],
                    "stack": hand.stacks[i],
                    "bet": 0 if over else hand.street_bets[i],
                    "folded": hand.folded[i],
                    "cards": [card_str(c) for c in hand.holes[i]] if visible else None,
                    "lastAction": last.get(i),
                }
            )

        legal = None
        if not over and hand.actor == HUMAN:
            allowed = hand.legal_actions()
            legal = {
                "types": sorted(t.value for t in allowed.types),
                "toCall": allowed.to_call,
                "minRaiseTo": allowed.min_raise_to,
                "maxRaiseTo": allowed.max_raise_to,
                "currentBet": max(hand.street_bets),
            }

        return {
            "type": "state",
            "hand": self.number,
            "street": hand.street.name.lower(),
            "over": over,
            "button": hand.button,
            "actor": hand.actor,
            "board": [card_str(c) for c in hand.board],
            "pot": hand.pot,
            "seats": seats,
            "legal": legal,
            "results": self.history[0]["results"] if over else None,
            "history": self.history,
        }


def _kind(action: ActionType, total: int, to_beat: int, paid: int) -> str:
    if action in (ActionType.FOLD, ActionType.CHECK):
        return action.value
    if not paid or total <= to_beat:
        return "call"
    return "bet" if to_beat == 0 else "raise"


def parse_action(message: dict) -> Action:
    try:
        kind = ActionType(message.get("action"))
    except ValueError:
        raise ValueError("ação desconhecida") from None
    amount = message.get("amount", 0)
    if type(amount) is not int:
        raise ValueError("valor inválido")
    return Action(kind, amount)
