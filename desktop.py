"""Ponto de entrada do executável: sobe o servidor local e abre o navegador."""

import os
import socket
import threading
import webbrowser

import uvicorn

from server.app import create_app


def free_port(preferred: int) -> int:
    for port in (preferred, 0):
        with socket.socket() as probe:
            try:
                probe.bind(("127.0.0.1", port))
            except OSError:
                continue
            return probe.getsockname()[1]
    raise OSError("nenhuma porta livre")


def main() -> None:
    port = free_port(int(os.environ.get("PORT", "8000")))
    url = f"http://localhost:{port}"
    print(f"Poker Arena em {url}\nFeche esta janela para encerrar.")
    if not os.environ.get("NO_BROWSER"):
        threading.Timer(1.5, webbrowser.open, [url]).start()
    uvicorn.run(create_app(), host="127.0.0.1", port=port, log_level="warning")


if __name__ == "__main__":
    main()
