import random

import pytest
from fastapi.testclient import TestClient

from engine import Action, ActionType
from server.app import create_app
from server.clock import Clock
from server.session import HUMAN, TableSession, parse_action
from server.store import HandStore


def passive(session):
    types = session.hand.legal_actions().types
    return Action(ActionType.CHECK if ActionType.CHECK in types else ActionType.CALL)


@pytest.mark.parametrize("players", [2, 6])
def test_session_hides_cards_until_showdown(players):
    session = TableSession(players, "facil", random.Random(1))
    for _ in range(40):
        session.next_hand()
        while not session.hand.is_over:
            state = session.state()
            assert all(seat["cards"] is None for seat in state["seats"][1:])
            if session.waiting_bot:
                session.bot_step()
            else:
                session.act(passive(session))
        state = session.state()
        live = [i for i, seat in enumerate(state["seats"]) if not seat["folded"]]
        for i, seat in enumerate(state["seats"]):
            shown = i == HUMAN or (len(live) > 1 and i in live)
            assert (seat["cards"] is not None) == shown
        assert sum(r["delta"] for r in state["results"]) == 0
    assert len(session.history) == 20


@pytest.mark.parametrize(
    "message",
    [
        {"action": "dance"},
        {"action": "raise", "amount": "300"},
        {"action": "raise", "amount": True},
    ],
)
def test_bad_action_messages_are_rejected(message):
    with pytest.raises(ValueError):
        parse_action(message)


def read_until_my_turn(socket):
    while True:
        state = socket.receive_json()
        if state["over"] or state["actor"] == HUMAN:
            return state


def test_websocket_plays_a_hand(tmp_path):
    app = create_app(bot_delay=0, store=HandStore(tmp_path / "hands.db"))
    with TestClient(app).websocket_connect("/ws") as socket:
        socket.send_json({"type": "sit"})
        assert socket.receive_json()["type"] == "error"
        socket.send_text("isto não é json")
        assert socket.receive_json()["type"] == "error"
        socket.send_json({"type": "create", "players": 2, "level": "facil"})
        assert socket.receive_json()["type"] == "created"
        socket.send_json({"type": "sit"})
        state = read_until_my_turn(socket)
        while not state["over"]:
            assert state["seats"][1]["cards"] is None
            kind = "check" if "check" in state["legal"]["types"] else "call"
            socket.send_json({"type": "action", "action": kind, "hand": state["hand"]})
            state = read_until_my_turn(socket)
        socket.send_json({"type": "next_hand"})
        assert socket.receive_json()["hand"] == 2


def test_foreign_origin_is_refused(tmp_path):
    client = TestClient(create_app(bot_delay=0, store=HandStore(tmp_path / "hands.db")))
    with pytest.raises(Exception):  # noqa: B017
        with client.websocket_connect("/ws", headers={"origin": "https://example.com"}):
            pass


def test_hands_are_stored_and_filtered(tmp_path):
    store = HandStore(tmp_path / "hands.db")
    for players, name in ((2, "a"), (6, "b")):
        table = TableSession(
            players, "facil", random.Random(1), on_hand=lambda r, s=name: store.add(s, r)
        )
        for _ in range(5):
            table.next_hand()
            table.finish_hand()
    assert len(store.hands()) == 10
    assert len(store.hands(players=6)) == len(store.hands(session="b")) == 5
    assert [s["id"] for s in store.sessions()] == ["b", "a"]
    client = TestClient(create_app(bot_delay=0, store=store))
    assert client.get("/api/stats?players=2").json()["totals"]["hands"] == 5
    assert len(client.get("/api/sessions").json()) == 2


def test_two_tables_and_leaving_mid_hand(tmp_path):
    store = HandStore(tmp_path / "hands.db")
    client = TestClient(create_app(bot_delay=0, store=store))
    with client:
        with client.websocket_connect("/ws") as first, client.websocket_connect("/ws") as second:
            for socket in (first, second):
                socket.send_json(
                    {"type": "create", "players": 6, "level": "facil", "session": "s1"}
                )
                socket.receive_json()
            # A segunda mesa anda enquanto a primeira está parada.
            first.send_json({"type": "sit"})
            read_until_my_turn(first)
            second.send_json({"type": "sit"})
            assert read_until_my_turn(second)["hand"] == 1
    assert len(store.hands(session="s1")) == 2


def test_clock_folds_or_checks_when_time_runs_out(tmp_path):
    store = HandStore(tmp_path / "hands.db")
    app = create_app(bot_delay=0, store=store, action_seconds=0.05, bank_seconds=0)
    with TestClient(app).websocket_connect("/ws") as socket:
        socket.send_json({"type": "create", "players": 2, "level": "facil"})
        socket.receive_json()
        socket.send_json({"type": "sit"})
        state = socket.receive_json()
        while not state["over"]:
            state = socket.receive_json()
    assert len(store.hands()) == 1


def test_clock_uses_the_time_bank():
    clock = Clock(action_seconds=10, bank_seconds=30)
    clock.start("a", now=0)
    clock.start("a", now=8)
    assert clock.remaining(now=15) == 25
    clock.stop(now=15)
    assert clock.bank == 26
