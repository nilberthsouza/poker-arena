import { useCallback, useEffect, useRef, useState } from "react";
import type { TableConfig, TableState } from "./types";

/** Uma conexão por mesa: entra ao montar e sai ao desmontar. */
export function useTable({ players, level, session }: TableConfig) {
  const socket = useRef<WebSocket | null>(null);
  const [state, setState] = useState<TableState | null>(null);
  const [error, setError] = useState<string | null>(null);

  const send = useCallback((message: object) => {
    setError(null);
    socket.current?.send(JSON.stringify(message));
  }, []);

  useEffect(() => {
    const scheme = location.protocol === "https:" ? "wss" : "ws";
    const ws = new WebSocket(`${scheme}://${location.host}/ws`);
    socket.current = ws;
    ws.onopen = () => ws.send(JSON.stringify({ type: "create", players, level, session }));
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
    return () => {
      socket.current = null;
      ws.close();
    };
  }, [players, level, session]);

  return { state, error, send };
}
