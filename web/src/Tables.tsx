import { useCallback, useEffect, useRef, useState } from "react";
import { setSoundEnabled, soundEnabled } from "./sound";
import TablePane from "./TablePane";
import type { TableConfig } from "./types";
import { useKeys } from "./useKeys";

const MAX_TABLES = 6;

// randomUUID existe em localhost, que o navegador trata como contexto seguro.
const newSession = () => crypto.randomUUID();

export default function Tables({ visible }: { visible: boolean }) {
  const [tables, setTables] = useState<TableConfig[]>([]);
  const [players, setPlayers] = useState(6);
  const [level, setLevel] = useState("facil");
  const [focus, setFocus] = useState<number | null>(null);
  const [follow, setFollow] = useState(true);
  const [autoDeal, setAutoDeal] = useState(true);
  const [sound, setSound] = useState(soundEnabled);
  const [waiting, setWaiting] = useState<Record<number, number>>({});
  const nextId = useRef(1);
  const session = useRef(newSession());

  const onWaiting = useCallback((id: number, since: number | null) => {
    setWaiting((current) => {
      if (since === null && !(id in current)) return current;
      const next = { ...current };
      if (since === null) delete next[id];
      else next[id] = current[id] ?? since;
      return next;
    });
  }, []);

  // Fila: a mesa que espera há mais tempo vem primeiro.
  const queue = tables.filter((t) => t.id in waiting).sort((a, b) => waiting[a.id] - waiting[b.id]);

  useEffect(() => {
    if (!follow || !queue.length || (focus !== null && focus in waiting)) return;
    // Pequena pausa para um toque duplo não cair na mesa seguinte.
    const id = setTimeout(() => setFocus(queue[0].id), 300);
    return () => clearTimeout(id);
  }, [follow, focus, waiting, queue]);

  const add = () => {
    if (tables.length >= MAX_TABLES) return;
    // Sessão nova quando se senta depois de ter fechado todas as mesas.
    if (!tables.length) session.current = newSession();
    const id = nextId.current++;
    setTables([...tables, { id, players, level, session: session.current }]);
    setFocus(id);
  };

  useKeys(visible && tables.length > 1, (key) => {
    const byNumber = tables[Number(key) - 1];
    if (byNumber) setFocus(byNumber.id);
    else if (key === " " && queue.length) {
      const at = queue.findIndex((t) => t.id === focus);
      setFocus(queue[(at + 1) % queue.length].id);
    }
  });

  const single = tables.length === 1;
  return (
    <div hidden={!visible}>
      <form
        className={tables.length ? "toolbar" : "lobby"}
        onSubmit={(e) => {
          e.preventDefault();
          add();
        }}
      >
        <label>
          Jogadores
          <select value={players} onChange={(e) => setPlayers(Number(e.target.value))}>
            <option value={2}>Heads-up (você e 1 bot)</option>
            <option value={6}>6-max (você e 5 bots)</option>
          </select>
        </label>
        <label>
          Dificuldade
          <select value={level} onChange={(e) => setLevel(e.target.value)}>
            <option value="facil">Fácil</option>
            <option value="medio">Médio</option>
          </select>
        </label>
        <button className="primary" type="submit" disabled={tables.length >= MAX_TABLES}>
          {tables.length ? "Adicionar mesa" : "Sentar e jogar"}
        </button>
        {tables.length > 0 && (
          <>
            <label className="check">
              <input type="checkbox" checked={autoDeal} onChange={(e) => setAutoDeal(e.target.checked)} />
              Próxima mão automática
            </label>
            <label className="check">
              <input
                type="checkbox"
                checked={sound}
                onChange={(e) => {
                  setSoundEnabled(e.target.checked);
                  setSound(e.target.checked);
                }}
              />
              Som
            </label>
            {!single && (
              <label className="check">
                <input type="checkbox" checked={follow} onChange={(e) => setFollow(e.target.checked)} />
                Ir para a mesa que espera
              </label>
            )}
          </>
        )}
      </form>

      {tables.length > 0 && (
        <p className="shortcuts">
          <b>F</b> fold · <b>C</b> check/call · <b>R</b> apostar · <b>Q W E</b> ½, ¾, pote ·{" "}
          <b>N</b> próxima mão{!single && <> · <b>1–{tables.length}</b> escolher mesa · <b>Espaço</b> fila</>}
          {!single && queue.length > 0 && (
            <span className="queue">
              {" "}Aguardando você: {queue.map((t) => `Mesa ${tables.indexOf(t) + 1}`).join(", ")}
            </span>
          )}
        </p>
      )}

      <div className={single ? "grid one" : "grid"}>
        {tables.map((config, i) => (
          <TablePane
            key={config.id}
            config={config}
            number={i + 1}
            single={single}
            focused={visible && (single || focus === config.id)}
            autoDeal={autoDeal}
            onFocus={() => setFocus(config.id)}
            onClose={() => setTables((all) => all.filter((t) => t.id !== config.id))}
            onWaiting={onWaiting}
          />
        ))}
      </div>
    </div>
  );
}
