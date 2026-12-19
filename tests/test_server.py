import random

import pytest
from fastapi.testclient import TestClient

from engine import Action, ActionType
from server.app import create_app
from server.session import HUMAN, TableSession, parse_action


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


def test_websocket_plays_a_hand():
    with TestClient(create_app(bot_delay=0)).websocket_connect("/ws") as socket:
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


def test_foreign_origin_is_refused():
    client = TestClient(create_app(bot_delay=0))
    with pytest.raises(Exception):  # noqa: B017
        with client.websocket_connect("/ws", headers={"origin": "https://example.com"}):
            pass
