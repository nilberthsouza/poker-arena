"""Estatísticas do jogador a partir das mãos registradas.

Cada estatística é uma contagem de "vezes que fez" sobre "vezes que podia".
"""

from collections import Counter

HERO = 0
POSITIONS = {2: ("BTN", "BB"), 6: ("BTN", "SB", "BB", "UTG", "HJ", "CO")}
AGGRESSIVE = ("bet", "raise")

# nome: (rótulo, grupo, explicação)
STATS = {
    "vpip": ("VPIP", "preflop", "Pôs fichas no pote por vontade própria"),
    "pfr": ("PFR", "preflop", "Aumentou antes do flop"),
    "three_bet": ("3-bet", "preflop", "Reaumentou diante de um aumento"),
    "fold_to_3bet": ("Fold ao 3-bet", "preflop", "Abriu aumentando e desistiu do reaumento"),
    "limp": ("Limp", "preflop", "Entrou só pagando o big blind"),
    "steal": ("Roubo de blinds", "preflop", "Abriu no CO, BTN ou SB quando todos desistiram"),
    "flop_seen": ("Flops vistos", "postflop", "Mãos em que chegou ao flop"),
    "cbet_flop": ("C-bet flop", "postflop", "Apostou no flop após ser o agressor"),
    "cbet_turn": ("C-bet turn", "postflop", "Seguiu apostando no turn"),
    "fold_to_cbet": ("Fold à c-bet", "postflop", "Desistiu da c-bet do adversário no flop"),
    "donk_bet": ("Donk bet", "postflop", "Apostou fora de posição antes do agressor"),
    "check_raise": ("Check-raise", "postflop", "Deu check e depois aumentou"),
    "aggression": (
        "Agressividade",
        "postflop",
        "Apostas e aumentos entre as ações com fichas ou fold",
    ),
    "wtsd": ("Foi ao showdown", "showdown", "Entre as mãos com flop"),
    "wsd": ("Ganhou no showdown", "showdown", "Entre as mãos que foram ao showdown"),
    "wwsf": ("Ganhou vendo o flop", "showdown", "Entre as mãos com flop"),
}

# Faixas de referência aproximadas (%), para apontar onde olhar primeiro.
REFERENCE = {
    6: {
        "vpip": (20, 30),
        "pfr": (15, 24),
        "three_bet": (5, 11),
        "fold_to_3bet": (45, 65),
        "limp": (0, 4),
        "steal": (28, 50),
        "cbet_flop": (50, 72),
        "cbet_turn": (38, 62),
        "fold_to_cbet": (35, 55),
        "donk_bet": (0, 10),
        "check_raise": (5, 14),
        "aggression": (38, 58),
        "wtsd": (24, 33),
        "wsd": (47, 57),
        "wwsf": (42, 53),
    },
    2: {
        "vpip": (60, 85),
        "pfr": (40, 70),
        "three_bet": (10, 22),
        "fold_to_3bet": (35, 55),
        "limp": (0, 12),
        "steal": (60, 90),
        "cbet_flop": (50, 75),
        "cbet_turn": (38, 65),
        "fold_to_cbet": (30, 50),
        "donk_bet": (0, 12),
        "check_raise": (6, 18),
        "aggression": (38, 60),
        "wtsd": (27, 38),
        "wsd": (46, 56),
        "wwsf": (44, 56),
    },
}

ADVICE = {
    "vpip": (
        "Você joga mãos demais fora dessa faixa.",
        "Você está desistindo demais antes do flop.",
    ),
    "pfr": ("Aumenta com um leque amplo demais.", "Aumenta pouco: prefira aumentar a só pagar."),
    "three_bet": ("Reaumenta demais.", "Quase não reaumenta: fica previsível."),
    "fold_to_3bet": ("Desiste fácil do 3-bet.", "Paga ou reaumenta 3-bets demais."),
    "limp": ("Muito limp: entre aumentando ou desista.", ""),
    "steal": ("Rouba blinds além do razoável.", "Deixa passar chances de roubar os blinds."),
    "cbet_flop": ("C-bet quase automática.", "Abre mão da iniciativa no flop."),
    "cbet_turn": ("Insiste demais no turn.", "Desiste da pressão no turn."),
    "fold_to_cbet": ("Desiste demais da c-bet: podem te blefar.", "Paga c-bets demais."),
    "donk_bet": ("Muitas donk bets: em geral é melhor dar check ao agressor.", ""),
    "check_raise": ("Check-raise em excesso.", "Raramente dá check-raise."),
    "aggression": (
        "Agressivo demais depois do flop.",
        "Passivo depois do flop: paga mais do que aposta.",
    ),
    "wtsd": ("Vai ao showdown com mãos fracas.", "Desiste muito antes do showdown."),
    "wsd": ("", "Perde a maioria dos showdowns: está pagando com pouco."),
    "wwsf": ("", "Ganha pouco quando vê o flop."),
}

MIN_SAMPLE = 30


def position(record: dict) -> str:
    offset = (HERO - record["button"]) % record["players"]
    return POSITIONS[record["players"]][offset]


def analyze(record: dict) -> dict[str, bool]:
    """Oportunidades desta mão: ``{estatística: o jogador aproveitou?}``."""
    result: dict[str, bool] = {}
    by_street: dict[str, list[dict]] = {}
    for action in record["actions"]:
        by_street.setdefault(action["street"], []).append(action)

    pre = by_street.get("preflop", [])
    mine = [a for a in pre if a["seat"] == HERO]
    if mine:
        result["vpip"] = any(a["kind"] in ("call", "raise") for a in mine)
        result["pfr"] = any(a["kind"] == "raise" for a in mine)

    seat_position = position(record)
    raisers: list[int] = []
    entered = False
    opened = False
    for action in pre:
        if action["seat"] == HERO:
            if not raisers and seat_position != "BB":
                if not entered:
                    result.setdefault("limp", action["kind"] == "call")
                    if seat_position in ("CO", "BTN", "SB"):
                        result.setdefault("steal", action["kind"] == "raise")
            if len(raisers) == 1 and raisers[0] != HERO:
                result.setdefault("three_bet", action["kind"] == "raise")
            if opened and len(raisers) == 2:
                result.setdefault("fold_to_3bet", action["kind"] == "fold")
        if action["kind"] == "raise":
            if action["seat"] == HERO and not raisers:
                opened = True
            raisers.append(action["seat"])
        entered = entered or action["kind"] in ("call", "raise")

    folded_preflop = any(a["kind"] == "fold" for a in mine)
    saw_flop = len(record["board"]) >= 3 and not folded_preflop
    result["flop_seen"] = saw_flop

    if saw_flop:
        result["wtsd"] = record["showdown"]
        result["wwsf"] = record["won"]
        if record["showdown"]:
            result["wsd"] = record["won"]
        _postflop(result, by_street, pre, raisers[-1] if raisers else None)
    return result


def _postflop(result: dict, by_street: dict, pre: list, aggressor: int | None) -> None:
    folded = {a["seat"] for a in pre if a["kind"] == "fold"}

    flop = by_street.get("flop", [])
    bettor = None
    hero_acted = False
    aggressor_acted = False
    for action in flop:
        seat, kind = action["seat"], action["kind"]
        if seat == HERO and not hero_acted:
            hero_acted = True
            if bettor is None and aggressor == HERO:
                result["cbet_flop"] = kind == "bet"
            elif bettor is None and aggressor is not None and not aggressor_acted:
                # Sem o agressor ter agido e ainda na mão: apostar aqui é donk.
                if aggressor not in folded:
                    result["donk_bet"] = kind == "bet"
        if seat == HERO and bettor is not None and bettor == aggressor != HERO:
            result.setdefault("fold_to_cbet", kind == "fold")
        if seat == aggressor:
            aggressor_acted = True
        if kind == "bet" and bettor is None:
            bettor = seat
        elif kind == "raise":
            bettor = seat
        if kind == "fold":
            folded.add(seat)

    turn = by_street.get("turn", [])
    if result.get("cbet_flop"):
        for action in turn:
            if action["seat"] == HERO:
                result["cbet_turn"] = action["kind"] == "bet"
                break
            if action["kind"] == "bet":
                break


def _count(records: list[dict]) -> tuple[Counter, Counter]:
    done: Counter = Counter()
    chances: Counter = Counter()
    for record in records:
        for name, did in analyze(record).items():
            chances[name] += 1
            done[name] += did
        for street in ("flop", "turn", "river"):
            checked = False
            for action in record["actions"]:
                if action["seat"] != HERO or action["street"] != street:
                    continue
                kind = action["kind"]
                if checked and kind != "check":
                    chances["check_raise"] += 1
                    done["check_raise"] += kind == "raise"
                checked = checked or kind == "check"
                if kind != "check":
                    chances["aggression"] += 1
                    done["aggression"] += kind in AGGRESSIVE
    return done, chances


def _percent(done: int, chances: int) -> float | None:
    return round(100 * done / chances, 1) if chances else None


def _totals(records: list[dict]) -> dict:
    big_blinds = sum(r["net"] / r["big_blind"] for r in records)
    return {
        "hands": len(records),
        "net": sum(r["net"] for r in records),
        "bb": round(big_blinds, 1),
        "bbPer100": round(100 * big_blinds / len(records), 1) if records else None,
    }


def _brief(records: list[dict]) -> dict:
    done, chances = _count(records)
    return _totals(records) | {
        name: _percent(done[name], chances[name])
        for name in ("vpip", "pfr", "three_bet", "flop_seen", "cbet_flop", "wtsd", "wsd")
    }


def _leaks(records: list[dict]) -> list[dict]:
    """Estatísticas fora da faixa, separadas por formato e com amostra suficiente."""
    found = []
    for players, reference in REFERENCE.items():
        done, chances = _count([r for r in records if r["players"] == players])
        for name, (low, high) in reference.items():
            if chances[name] < MIN_SAMPLE:
                continue
            value = _percent(done[name], chances[name])
            above = value > high
            if not above and value >= low:
                continue
            advice = ADVICE[name][0 if above else 1]
            if not advice:
                continue
            distance = value - high if above else low - value
            found.append(
                {
                    "stat": name,
                    "label": STATS[name][0],
                    "players": players,
                    "value": value,
                    "range": [low, high],
                    "chances": chances[name],
                    "advice": advice,
                    "severity": round(distance / max(high - low, 1), 2),
                }
            )
    return sorted(found, key=lambda leak: -leak["severity"])


def summarize(records: list[dict]) -> dict:
    done, chances = _count(records)
    formats = {r["players"] for r in records}
    # A faixa só faz sentido quando há um único formato no filtro.
    reference = REFERENCE[next(iter(formats))] if len(formats) == 1 else {}

    positions = []
    for players in sorted(formats):
        for name in POSITIONS[players]:
            subset = [r for r in records if r["players"] == players and position(r) == name]
            if subset:
                positions.append({"players": players, "position": name} | _brief(subset))

    modes = []
    for players, level in sorted({(r["players"], r["level"]) for r in records}):
        subset = [r for r in records if (r["players"], r["level"]) == (players, level)]
        modes.append({"players": players, "level": level} | _brief(subset))

    total = 0.0
    curve = []
    for record in records:
        total += record["net"] / record["big_blind"]
        curve.append(round(total, 1))
    step = max(1, len(curve) // 200)

    return {
        "totals": _totals(records),
        "stats": [
            {
                "key": name,
                "label": label,
                "group": group,
                "help": text,
                "value": _percent(done[name], chances[name]),
                "done": done[name],
                "chances": chances[name],
                "range": reference.get(name),
            }
            for name, (label, group, text) in STATS.items()
        ],
        "positions": positions,
        "modes": modes,
        "curve": curve[step - 1 :: step],
        "leaks": _leaks(records),
        "minSample": MIN_SAMPLE,
    }
