import { useEffect, useState } from "react";
import ActionBar from "./ActionBar";
import { FORMAT, LEVEL } from "./format";
import History from "./History";
import Table from "./Table";
import Timer from "./Timer";
import type { TableConfig } from "./types";
import { useSounds } from "./useSounds";
import { useTable } from "./useTable";

interface Props {
  config: TableConfig;
  number: number;
  single: boolean;
  focused: boolean;
  autoDeal: boolean;
  onFocus: () => void;
  onClose: () => void;
  onWaiting: (id: number, since: number | null) => void;
}

export default function TablePane(props: Props) {
  const { config, number, single, focused, autoDeal, onFocus, onClose, onWaiting } = props;
  const { state, error, send } = useTable(config);
  const [showHistory, setShowHistory] = useState(false);
  const waiting = !!state?.legal;
  const over = !!state?.over;
  useSounds(state);

  useEffect(() => {
    onWaiting(config.id, waiting ? Date.now() : null);
    return () => onWaiting(config.id, null);
  }, [waiting, config.id, onWaiting]);

  useEffect(() => {
    if (!over || !autoDeal) return;
    const id = setTimeout(() => send({ type: "next_hand" }), 3500);
    return () => clearTimeout(id);
  }, [over, autoDeal, send, state?.hand]);

  const classes = ["pane", focused && !single && "focused", waiting && "waiting-you"];
  const history = single || showHistory;
  return (
    <section className={classes.filter(Boolean).join(" ")} onPointerDown={onFocus}>
      <div className="pane-head">
        <strong>Mesa {number}</strong>
        <span>{FORMAT[config.players]} · {LEVEL[config.level]}</span>
        {state?.clock && waiting && <Timer clock={state.clock} />}
        {!single && (
          <button onClick={() => setShowHistory(!showHistory)} aria-pressed={showHistory}>
            Histórico
          </button>
        )}
        <button onClick={onClose} aria-label={`Fechar mesa ${number}`}>✕</button>
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      {state ? (
        <div className={single && history ? "play" : undefined}>
          <div className="felt-box">
            <Table state={state} />
            <ActionBar
              key={`${state.hand}-${state.street}-${state.actor}-${state.pot}-${state.over}-${error}`}
              state={state}
              send={send}
              focused={focused}
            />
          </div>
          {history && <History hands={state.history} />}
        </div>
      ) : (
        <p className="waiting">Conectando…</p>
      )}
    </section>
  );
}
