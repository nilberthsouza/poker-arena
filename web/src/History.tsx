import Card from "./Card";
import { ACTION_LABEL, chips } from "./format";
import type { HandRecord } from "./types";

const STREETS: Record<string, string> = { preflop: "Pré-flop", flop: "Flop", turn: "Turn", river: "River" };

export default function History({ hands }: { hands: HandRecord[] }) {
  return (
    <aside className="history">
      <h2>Últimas mãos</h2>
      {hands.length === 0 && <p>Nenhuma mão terminada.</p>}
      {hands.map((hand) => (
        <details key={hand.number}>
          <summary>
            Mão {hand.number}: {hand.results.filter((r) => r.won).map((r) => r.name).join(", ")}
          </summary>
          <div className="board small">
            {hand.board.map((card) => <Card key={card} card={card} />)}
          </div>
          {Object.entries(STREETS).map(([key, label]) => {
            const actions = hand.actions.filter((a) => a.street === key);
            if (!actions.length) return null;
            return (
              <p key={key}>
                <b>{label}:</b>{" "}
                {actions
                  .map((a) => `${a.name} ${ACTION_LABEL[a.type]}${a.amount ? ` ${chips(a.amount)}` : ""}`)
                  .join(" · ")}
              </p>
            );
          })}
          <p>
            {hand.results
              .filter((r) => r.delta !== 0)
              .map((r) => `${r.name} ${r.delta > 0 ? "+" : ""}${chips(r.delta)}`)
              .join(" · ")}
          </p>
        </details>
      ))}
    </aside>
  );
}
