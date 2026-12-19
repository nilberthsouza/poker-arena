import Card from "./Card";
import { ACTION_LABEL, chips } from "./format";
import type { TableState } from "./types";

// Posições (x, y em %) no sentido horário a partir do jogador, embaixo.
const LAYOUT: Record<number, [number, number][]> = {
  2: [[50, 86], [50, 14]],
  6: [[50, 86], [13, 70], [13, 30], [50, 14], [87, 30], [87, 70]],
};

export default function Table({ state }: { state: TableState }) {
  const positions = LAYOUT[state.seats.length];
  return (
    <div className="table">
      <div className="felt" />
      <div className="center">
        <div className="pot">{state.over ? " " : `Pote ${chips(state.pot)}`}</div>
        <div className="board">
          {state.board.map((card) => (
            <Card key={`${state.hand}-${card}`} card={card} />
          ))}
        </div>
      </div>

      {state.seats.map((seat, i) => {
        const [x, y] = positions[i];
        const result = state.results?.[i];
        const classes = ["seat", state.actor === i && "acting", seat.folded && "folded", result?.won && "won"];
        return (
          <div key={i}>
            <div className={classes.filter(Boolean).join(" ")} style={{ left: `${x}%`, top: `${y}%` }}>
              <div className="cards">
                {(seat.cards ?? [null, null]).map((card, n) => (
                  <Card key={`${state.hand}-${card ?? n}`} card={card} />
                ))}
              </div>
              <div className="plate">
                <span className="name">
                  {seat.name}
                  {state.button === i && <span className="dealer" title="Botão do dealer">D</span>}
                </span>
                <span className="stack">{chips(seat.stack)}</span>
              </div>
              <div className="note">
                {result && result.delta !== 0
                  ? `${result.delta > 0 ? "+" : ""}${chips(result.delta)}`
                  : seat.lastAction && ACTION_LABEL[seat.lastAction]}
              </div>
            </div>
            {seat.bet > 0 && (
              // A aposta fica entre o assento e o centro da mesa.
              <div
                key={`${state.hand}-${state.street}-${seat.bet}`}
                className="bet"
                style={{ left: `${x + (50 - x) * 0.38}%`, top: `${y + (50 - y) * (x === 50 ? 0.54 : 0.3)}%` }}
              >
                {chips(seat.bet)}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
