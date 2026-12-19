"""Contrato dos bots: o que eles veem e o que devolvem."""

from dataclasses import dataclass
from typing import Protocol

from engine import Action, ActionType, Hand, LegalActions, Street


@dataclass(frozen=True)
class Observation:
    """Visão de um jogador. Não inclui cartas alheias nem o baralho."""

    seat: int
    hole: tuple[int, int]
    board: tuple[int, ...]
    street: Street
    button: int
    big_blind: int
    pot: int
    stacks: tuple[int, ...]
    street_bets: tuple[int, ...]
    folded: tuple[bool, ...]
    legal: LegalActions

    @property
    def opponents(self) -> int:
        """Adversários que ainda disputam o pote."""
        return sum(not f for i, f in enumerate(self.folded) if i != self.seat)


def observe(hand: Hand) -> Observation:
    """Visão de quem está na vez."""
    seat = hand.actor
    legal = hand.legal_actions()
    return Observation(
        seat=seat,
        hole=hand.holes[seat],
        board=tuple(hand.board),
        street=hand.street,
        button=hand.button,
        big_blind=hand.big_blind,
        pot=hand.pot,
        stacks=tuple(hand.stacks),
        street_bets=tuple(hand.street_bets),
        folded=tuple(hand.folded),
        legal=legal,
    )


class Bot(Protocol):
    def decide(self, obs: Observation) -> Action: ...


def fallback(legal: LegalActions) -> Action:
    return Action(ActionType.CHECK if ActionType.CHECK in legal.types else ActionType.FOLD)


def is_legal(action: Action, legal: LegalActions) -> bool:
    if not isinstance(action, Action) or action.type not in legal.types:
        return False
    if action.type in (ActionType.BET, ActionType.RAISE):
        return legal.min_raise_to <= action.amount <= legal.max_raise_to
    return True


def safe_decide(bot: Bot, obs: Observation) -> Action:
    """Decisão do bot, trocada por check/fold se ele falhar ou errar."""
    try:
        action = bot.decide(obs)
    except Exception:
        return fallback(obs.legal)
    return action if is_legal(action, obs.legal) else fallback(obs.legal)


def aggressive(obs: Observation, amount: float) -> Action:
    """Aposta ou aumento para ``amount``, limitado ao permitido."""
    legal = obs.legal
    kind = ActionType.BET if ActionType.BET in legal.types else ActionType.RAISE
    clamped = max(legal.min_raise_to, min(legal.max_raise_to, int(amount)))
    return Action(kind, clamped)
