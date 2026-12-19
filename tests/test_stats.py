from server.stats import analyze, position, summarize


def record(actions, button=0, players=6, board=3, **extra):
    """``actions`` no formato "rua:assento:tipo", separadas por espaço."""
    parsed = []
    for item in actions.split():
        street, seat, kind = item.split(":")
        parsed.append({"street": street, "seat": int(seat), "kind": kind, "amount": 0})
    base = {
        "players": players,
        "level": "facil",
        "button": button,
        "big_blind": 100,
        "actions": parsed,
        "board": ["As"] * board,
        "net": 0,
        "showdown": False,
        "won": False,
    }
    return base | extra


def test_positions():
    assert position(record("", button=0)) == "BTN"
    assert position(record("", button=5)) == "SB"
    assert position(record("", button=1)) == "CO"
    assert position(record("", button=1, players=2)) == "BB"


def test_open_raise_then_cbet_flop_and_turn():
    stats = analyze(
        record(
            "preflop:0:raise preflop:2:call flop:2:check flop:0:bet flop:2:call "
            "turn:2:check turn:0:check",
            board=4,
        )
    )
    assert stats["vpip"] and stats["pfr"] and stats["steal"]
    assert stats["limp"] is False
    assert stats["cbet_flop"] is True and stats["cbet_turn"] is False
    assert "donk_bet" not in stats


def test_donk_bet_needs_to_act_before_the_aggressor():
    donk = analyze(record("preflop:3:raise preflop:0:call flop:0:bet", button=1))
    assert donk["donk_bet"] is True
    in_position = analyze(record("preflop:3:raise preflop:0:call flop:3:check flop:0:bet"))
    assert "donk_bet" not in in_position


def test_fold_to_cbet_and_three_bet_spot():
    stats = analyze(record("preflop:3:raise preflop:0:call flop:3:bet flop:0:fold", board=3))
    assert stats["three_bet"] is False
    assert stats["fold_to_cbet"] is True


def test_fold_to_three_bet():
    stats = analyze(record("preflop:0:raise preflop:1:raise preflop:0:fold", board=0))
    assert stats["fold_to_3bet"] is True
    assert stats["flop_seen"] is False and "wtsd" not in stats


def test_summary_counts_and_leaks():
    limp = record("preflop:0:call", board=0, net=-100)
    summary = summarize([limp] * 40)
    values = {s["key"]: s for s in summary["stats"]}
    assert summary["totals"] == {"hands": 40, "net": -4000, "bb": -40.0, "bbPer100": -100.0}
    assert values["limp"]["value"] == 100 and values["limp"]["chances"] == 40
    assert {"limp", "vpip", "pfr", "steal"} <= {leak["stat"] for leak in summary["leaks"]}
    assert summary["positions"][0]["position"] == "BTN"
    assert summarize([limp] * 5)["leaks"] == []


def test_empty_summary():
    summary = summarize([])
    assert summary["totals"]["hands"] == 0 and summary["leaks"] == []
