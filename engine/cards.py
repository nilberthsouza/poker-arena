"""Cartas como inteiros de 0 a 51: ``carta = valor * 4 + naipe``."""

import random

RANKS = "23456789TJQKA"
SUITS = "cdhs"


def rank_of(card: int) -> int:
    """Valor de 0 (dois) a 12 (ás)."""
    return card // 4


def suit_of(card: int) -> int:
    return card % 4


def parse_card(text: str) -> int:
    """Converte ``"As"`` ou ``"Td"`` em inteiro."""
    if len(text) != 2 or text[0] not in RANKS or text[1] not in SUITS:
        raise ValueError(f"carta inválida: {text!r}")
    return RANKS.index(text[0]) * 4 + SUITS.index(text[1])


def parse_cards(text: str) -> list[int]:
    """Converte ``"As Kd 7c"`` em uma lista de cartas."""
    return [parse_card(part) for part in text.split()]


def card_str(card: int) -> str:
    return RANKS[rank_of(card)] + SUITS[suit_of(card)]


def shuffled_deck(rng: random.Random | None = None) -> list[int]:
    """Baralho embaralhado. Passe um ``Random`` com semente para reproduzir."""
    deck = list(range(52))
    (rng or random.SystemRandom()).shuffle(deck)
    return deck
