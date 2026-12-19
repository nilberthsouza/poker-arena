import { useState } from "react";
import ActionBar from "./ActionBar";
import History from "./History";
import Table from "./Table";
import { useTable } from "./useTable";

export default function App() {
  const { state, error, join, send, leave } = useTable();
  const [players, setPlayers] = useState(6);
  const [level, setLevel] = useState("facil");

  return (
    <main>
      <header>
        <h1>Poker Arena</h1>
        <span>Fichas fictícias</span>
        {state && <button onClick={leave}>Sair da mesa</button>}
      </header>
      {error && <p className="error" role="alert">{error}</p>}

      {!state ? (
        <form
          className="lobby"
          onSubmit={(e) => {
            e.preventDefault();
            join(players, level);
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
          <button className="primary" type="submit">Sentar e jogar</button>
        </form>
      ) : (
        <div className="play">
          <section>
            <Table state={state} />
            <ActionBar key={`${state.hand}-${state.street}-${state.actor}-${state.pot}-${state.over}`} state={state} send={send} />
          </section>
          <History hands={state.history} />
        </div>
      )}
    </main>
  );
}
