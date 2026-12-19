import { useCallback, useEffect, useRef, useState } from "react";
import type { TableState } from "./types";

export function useTable() {
  const socket = useRef<WebSocket | null>(null);
  const [state, setState] = useState<TableState | null>(null);
  const [error, setError] = useState<string | null>(null);

  const send = useCallback((message: object) => {
    setError(null);
    socket.current?.send(JSON.stringify(message));
  }, []);

  const leave = useCallback(() => {
    socket.current?.close();
    socket.current = null;
    setState(null);
    setError(null);
  }, []);

  const join = useCallback(
    (players: number, level: string) => {
      leave();
      const scheme = location.protocol === "https:" ? "wss" : "ws";
      const ws = new WebSocket(`${scheme}://${location.host}/ws`);
      socket.current = ws;
      ws.onopen = () => ws.send(JSON.stringify({ type: "create", players, level }));
      ws.onmessage = (event) => {
        if (socket.current !== ws) return;
        const message = JSON.parse(event.data);
        if (message.type === "created") ws.send(JSON.stringify({ type: "sit" }));
        else if (message.type === "state") setState(message);
        else if (message.type === "error") setError(message.message);
      };
      ws.onclose = () => {
        if (socket.current === ws) setError("Conexão com o servidor perdida.");
      };
    },
    [leave],
  );

  useEffect(() => leave, [leave]);

  return { state, error, join, send, leave };
}
