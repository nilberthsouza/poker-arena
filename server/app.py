"""API WebSocket das mesas e entrega da interface compilada."""

import asyncio
import json
import os
import uuid
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles

from .session import TableSession, parse_action

WEB_DIST = Path(__file__).resolve().parent.parent / "web" / "dist"
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


def create_app(bot_delay: float | None = None) -> FastAPI:
    delay = float(os.environ.get("BOT_DELAY", "0.7")) if bot_delay is None else bot_delay
    app = FastAPI(title="Poker Arena")

    @app.websocket("/ws")
    async def table_socket(socket: WebSocket) -> None:
        # Só aceita páginas servidas pela própria máquina.
        origin = socket.headers.get("origin")
        if origin and urlsplit(origin).hostname not in LOCAL_HOSTS:
            await socket.close(code=1008)
            return
        await socket.accept()
        table: TableSession | None = None
        try:
            while True:
                text = await socket.receive_text()
                try:
                    message = json.loads(text)
                    if not isinstance(message, dict):
                        raise ValueError("mensagem inválida")
                    kind = message.get("type")
                    if kind == "create":
                        table = TableSession(message.get("players"), str(message.get("level")))
                        await socket.send_json({"type": "created", "tableId": uuid.uuid4().hex})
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
                    else:
                        raise ValueError("mensagem desconhecida")
                except ValueError as error:
                    await socket.send_json({"type": "error", "message": str(error)})
                    continue

                await socket.send_json(table.state())
                while table.waiting_bot:
                    await asyncio.sleep(delay)
                    await asyncio.to_thread(table.bot_step)
                    await socket.send_json(table.state())
        except WebSocketDisconnect:
            pass

    if WEB_DIST.is_dir():
        app.mount("/", StaticFiles(directory=WEB_DIST, html=True), name="web")
    return app
