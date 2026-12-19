"""API das mesas e das estatísticas, e entrega da interface compilada."""

import asyncio
import json
import os
import re
import uuid
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles

from .clock import Clock
from .session import TableSession, parse_action
from .stats import summarize
from .store import HandStore

WEB_DIST = Path(__file__).resolve().parent.parent / "web" / "dist"
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
SESSION_ID = re.compile(r"[A-Za-z0-9-]{1,64}")


def create_app(
    bot_delay: float | None = None,
    store: HandStore | None = None,
    action_seconds: float = 20,
    bank_seconds: float = 60,
) -> FastAPI:
    delay = float(os.environ.get("BOT_DELAY", "0.7")) if bot_delay is None else bot_delay
    hands = store or HandStore()
    app = FastAPI(title="Poker Arena")

    @app.get("/api/sessions")
    def sessions() -> list[dict]:
        return hands.sessions()

    @app.get("/api/stats")
    def stats(session: str | None = None, players: int | None = None, level: str | None = None):
        return summarize(hands.hands(session, players, level))

    @app.websocket("/ws")
    async def table_socket(socket: WebSocket) -> None:
        # Só aceita páginas servidas pela própria máquina.
        origin = socket.headers.get("origin")
        if origin and urlsplit(origin).hostname not in LOCAL_HOSTS:
            await socket.close(code=1008)
            return
        await socket.accept()
        # Uma conexão é uma mesa: cada uma tem seu estado e seu relógio.
        table: TableSession | None = None
        clock = Clock(action_seconds, bank_seconds)
        loop = asyncio.get_running_loop()

        async def send_state() -> None:
            state = table.state()
            if table.decision:
                clock.start(table.decision, loop.time())
                state["clock"] = clock.view(loop.time())
            await socket.send_json(state)

        async def play_bots() -> None:
            await send_state()
            while table.waiting_bot:
                await asyncio.sleep(delay)
                await asyncio.to_thread(table.bot_step)
                await send_state()

        try:
            while True:
                limit = clock.remaining(loop.time()) if table and table.decision else None
                try:
                    text = await asyncio.wait_for(socket.receive_text(), limit)
                except TimeoutError:
                    clock.stop(loop.time())
                    table.timeout()
                    await play_bots()
                    continue
                try:
                    message = json.loads(text)
                    if not isinstance(message, dict):
                        raise ValueError("mensagem inválida")
                    kind = message.get("type")
                    if kind == "create":
                        if table:
                            raise ValueError("esta conexão já tem uma mesa")
                        session = str(message.get("session") or uuid.uuid4().hex)
                        if not SESSION_ID.fullmatch(session):
                            raise ValueError("sessão inválida")
                        table = TableSession(
                            message.get("players"),
                            str(message.get("level")),
                            on_hand=lambda record, s=session: hands.add(s, record),
                        )
                        await socket.send_json({"type": "created", "session": session})
                        continue
                    if table is None:
                        raise ValueError("crie uma mesa primeiro")
                    if kind == "sit":
                        if table.hand:
                            raise ValueError("você já está sentado")
                        table.next_hand()
                    elif kind == "next_hand" and table.hand:
                        table.next_hand()
                    elif kind == "action" and table.hand:
                        if message.get("hand") != table.number:
                            raise ValueError("essa mão já terminou")
                        table.act(parse_action(message))
                        clock.stop(loop.time())
                    else:
                        raise ValueError("mensagem desconhecida")
                except ValueError as error:
                    await socket.send_json({"type": "error", "message": str(error)})
                    continue

                await play_bots()
        except WebSocketDisconnect:
            pass
        finally:
            # Sair no meio da mão não a apaga das estatísticas.
            if table:
                table.finish_hand()

    if WEB_DIST.is_dir():
        app.mount("/", StaticFiles(directory=WEB_DIST, html=True), name="web")
    return app
