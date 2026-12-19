import { useState } from "react";
import { chips } from "./format";
import { useKeys } from "./useKeys";
import type { ActionType, TableState } from "./types";

interface Props {
  state: TableState;
  send: (message: object) => void;
  /** Só a mesa em foco responde ao teclado. */
  focused: boolean;
}

export default function ActionBar({ state, send, focused }: Props) {
  const legal = state.legal;
  // O componente é recriado a cada decisão (ver a key em App).
  const [amount, setAmount] = useState(legal?.minRaiseTo ?? 0);
  const [sent, setSent] = useState(false);

  const can = (type: ActionType) => !!legal?.types.includes(type);
  const act = (action: ActionType, value = 0) => {
    setSent(true);
    send({ type: "action", action, amount: value, hand: state.hand });
  };
  const raise: ActionType | null = can("bet") ? "bet" : can("raise") ? "raise" : null;
  const clamp = (value: number) =>
    Math.min(legal!.maxRaiseTo, Math.max(legal!.minRaiseTo, Math.round(value)));
  const potSized = (fraction: number) =>
    clamp(legal!.currentBet + (state.pot + legal!.toCall) * fraction);
  const valid = !!legal && amount >= legal.minRaiseTo && amount <= legal.maxRaiseTo;

  useKeys(focused, (key) => {
    if (state.over) {
      if (key === "n") send({ type: "next_hand" });
      return;
    }
    if (!legal || sent) return;
    if (key === "f" && can("fold")) act("fold");
    else if (key === "c") act(can("check") ? "check" : "call");
    else if (key === "r" && raise && valid) act(raise, amount);
    else if (raise && key === "q") setAmount(potSized(0.5));
    else if (raise && key === "w") setAmount(potSized(0.75));
    else if (raise && key === "e") setAmount(potSized(1));
  });

  if (state.over) {
    const winners = state.results?.filter((r) => r.won).map((r) => r.name) ?? [];
    return (
      <div className="actions">
        <strong>{winners.length > 1 ? "Pote dividido: " : "Venceu: "}{winners.join(", ")}</strong>
        <button className="primary" onClick={() => send({ type: "next_hand" })}>
          Próxima mão
        </button>
      </div>
    );
  }
  if (!legal) return <div className="actions"><span className="waiting">Aguardando os adversários…</span></div>;

  return (
    <div className="actions">
      {raise && (
        <div className="sizing">
          <input
            type="range"
            aria-label="Valor da aposta"
            min={legal.minRaiseTo}
            max={legal.maxRaiseTo}
            value={clamp(amount)}
            onChange={(e) => setAmount(Number(e.target.value))}
          />
          <input
            type="number"
            aria-label="Valor exato"
            min={legal.minRaiseTo}
            max={legal.maxRaiseTo}
            value={amount}
            onChange={(e) => setAmount(Math.floor(Number(e.target.value)))}
          />
          <button onClick={() => setAmount(potSized(0.5))}>½ pote</button>
          <button onClick={() => setAmount(potSized(0.75))}>¾ pote</button>
          <button onClick={() => setAmount(potSized(1))}>Pote</button>
        </div>
      )}
      <div className="buttons">
        {can("fold") && <button className="fold" disabled={sent} onClick={() => act("fold")}>Fold</button>}
        {can("check") && <button disabled={sent} onClick={() => act("check")}>Check</button>}
        {can("call") && <button disabled={sent} onClick={() => act("call")}>Call {chips(legal.toCall)}</button>}
        {raise && (
          <button className="primary" disabled={sent || !valid} onClick={() => act(raise, amount)}>
            {raise === "bet" ? "Bet" : "Raise para"} {chips(amount)}
          </button>
        )}
        {can("all_in") && <button disabled={sent} onClick={() => act("all_in")}>All-in</button>}
      </div>
    </div>
  );
}
