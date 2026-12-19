import { useEffect, useState } from "react";
import Curve from "./Curve";
import { chips, FORMAT, LEVEL, percent, signed } from "./format";
import type { Breakdown, Stat, Summary } from "./types";

interface Session {
  id: string;
  startedAt: string;
  hands: number;
}

const GROUPS = { preflop: "Pré-flop", postflop: "Pós-flop", showdown: "Showdown" } as const;

function StatCard({ stat, minSample }: { stat: Stat; minSample: number }) {
  const small = stat.chances < minSample;
  let flag = null;
  if (stat.value !== null && stat.range && !small) {
    const [low, high] = stat.range;
    flag = stat.value > high ? "▲ acima" : stat.value < low ? "▼ abaixo" : "✓ na faixa";
  }
  return (
    <div className="stat" title={stat.help}>
      <span className="label">{stat.label}</span>
      <span className="value">{percent(stat.value)}</span>
      <span className="detail">
        {stat.done} de {stat.chances}
        {stat.range && ` · ref. ${stat.range[0]}–${stat.range[1]}%`}
      </span>
      <span className={`flag ${flag && !flag.startsWith("✓") ? "off" : ""}`}>
        {stat.chances === 0 ? "sem oportunidades" : small ? "amostra pequena" : flag}
      </span>
      <span className="help">{stat.help}</span>
    </div>
  );
}

function BreakdownTable({ rows, first }: { rows: Breakdown[]; first: "position" | "mode" }) {
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            <th>{first === "position" ? "Posição" : "Modalidade"}</th>
            <th>Mãos</th><th>Resultado (bb)</th><th>bb/100</th><th>VPIP</th><th>PFR</th>
            <th>3-bet</th><th>Flops vistos</th><th>C-bet</th><th>Showdown</th><th>Ganhou SD</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={`${row.players}-${row.position ?? row.level}`}>
              <th scope="row">
                {first === "position"
                  ? `${row.position} · ${FORMAT[row.players]}`
                  : `${FORMAT[row.players]} · ${LEVEL[row.level!]}`}
              </th>
              <td>{row.hands}</td>
              <td>{signed(row.bb)}</td>
              <td>{row.bbPer100 === null ? "—" : signed(row.bbPer100)}</td>
              {[row.vpip, row.pfr, row.three_bet, row.flop_seen, row.cbet_flop, row.wtsd, row.wsd].map(
                (value, i) => <td key={i}>{percent(value)}</td>,
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function Dashboard() {
  const [sessions, setSessions] = useState<Session[]>([]);
  const [session, setSession] = useState("");
  const [players, setPlayers] = useState("");
  const [level, setLevel] = useState("");
  const [summary, setSummary] = useState<Summary | null>(null);
  const [error, setError] = useState("");
  const [refresh, setRefresh] = useState(0);
  const [allLeaks, setAllLeaks] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    const query = new URLSearchParams(
      Object.entries({ session, players, level }).filter(([, value]) => value),
    );
    const get = async (url: string) => {
      const response = await fetch(url, { signal: controller.signal });
      if (!response.ok) throw new Error();
      return response.json();
    };
    Promise.all([get("/api/sessions"), get(`/api/stats?${query}`)])
      .then(([list, stats]) => {
        setSessions(list);
        setSummary(stats);
        setError("");
      })
      .catch((reason) => {
        if (reason.name !== "AbortError") setError("Não foi possível carregar as estatísticas.");
      });
    return () => controller.abort();
  }, [session, players, level, refresh]);

  return (
    <div className="dashboard">
      <div className="toolbar">
        <label>
          Sessão
          <select value={session} onChange={(e) => setSession(e.target.value)}>
            <option value="">Geral (todas)</option>
            {sessions.map((s) => (
              <option key={s.id} value={s.id}>
                {new Date(s.startedAt).toLocaleString("pt-BR")} · {s.hands} mãos
              </option>
            ))}
          </select>
        </label>
        <label>
          Modalidade
          <select value={players} onChange={(e) => setPlayers(e.target.value)}>
            <option value="">Todas</option>
            <option value="2">Heads-up</option>
            <option value="6">6-max</option>
          </select>
        </label>
        <label>
          Dificuldade
          <select value={level} onChange={(e) => setLevel(e.target.value)}>
            <option value="">Todas</option>
            <option value="facil">Fácil</option>
            <option value="medio">Médio</option>
          </select>
        </label>
        <button onClick={() => setRefresh(refresh + 1)}>Atualizar</button>
      </div>

      {error && <p className="error" role="alert">{error}</p>}
      {summary && summary.totals.hands === 0 && <p className="waiting">Nenhuma mão registrada com esses filtros.</p>}
      {summary && summary.totals.hands > 0 && (
        <>
          <div className="stats totals">
            <div className="stat"><span className="label">Mãos</span><span className="value">{chips(summary.totals.hands)}</span></div>
            <div className="stat"><span className="label">Fichas</span><span className="value">{signed(summary.totals.net)}</span></div>
            <div className="stat"><span className="label">Resultado</span><span className="value">{signed(summary.totals.bb)} bb</span></div>
            <div className="stat"><span className="label">bb/100</span><span className="value">{signed(summary.totals.bbPer100!)}</span></div>
          </div>

          <h2>Pontos de atenção</h2>
          {summary.leaks.length === 0 ? (
            <p className="waiting">
              Nada fora da faixa com pelo menos {summary.minSample} oportunidades. Com poucas mãos, muita coisa ainda não dá para avaliar.
            </p>
          ) : (
            <ol className="leaks">
              {summary.leaks.slice(0, allLeaks ? undefined : 5).map((leak) => (
                <li key={`${leak.players}-${leak.stat}`}>
                  <b>{leak.value > leak.range[1] ? "▲" : "▼"} {leak.label} · {FORMAT[leak.players]}: {percent(leak.value)}</b>
                  <span>{leak.advice}</span>
                  <small>referência {leak.range[0]}–{leak.range[1]}% · {leak.chances} oportunidades</small>
                </li>
              ))}
            </ol>
          )}
          {summary.leaks.length > 5 && (
            <button onClick={() => setAllLeaks(!allLeaks)}>
              {allLeaks ? "Mostrar só os 5 maiores" : `Ver todos os ${summary.leaks.length}`}
            </button>
          )}
          <p className="note-ref">
            As faixas são guias aproximados de jogo sólido entre humanos. Contra estes bots, desviar delas pode até dar lucro.
          </p>

          <h2>Evolução</h2>
          <Curve values={summary.curve} hands={summary.totals.hands} />

          {Object.entries(GROUPS).map(([group, title]) => (
            <section key={group}>
              <h2>{title}</h2>
              <div className="stats">
                {summary.stats.filter((s) => s.group === group).map((stat) => (
                  <StatCard key={stat.key} stat={stat} minSample={summary.minSample} />
                ))}
              </div>
            </section>
          ))}

          <h2>Por posição</h2>
          <BreakdownTable rows={summary.positions} first="position" />
          <h2>Por modalidade</h2>
          <BreakdownTable rows={summary.modes} first="mode" />
        </>
      )}
    </div>
  );
}
