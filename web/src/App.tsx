import { useState } from "react";
import Dashboard from "./Dashboard";
import Tables from "./Tables";

export default function App() {
  const [view, setView] = useState<"tables" | "stats">("tables");

  return (
    <main>
      <header>
        <h1>Poker Arena</h1>
        <span>Fichas fictícias</span>
        <nav>
          <button aria-pressed={view === "tables"} onClick={() => setView("tables")}>Mesas</button>
          <button aria-pressed={view === "stats"} onClick={() => setView("stats")}>Estatísticas</button>
        </nav>
      </header>
      {/* As mesas continuam abertas enquanto se olham as estatísticas. */}
      <Tables visible={view === "tables"} />
      {view === "stats" && <Dashboard />}
    </main>
  );
}
