import { useState } from "react";
import { signed } from "./format";

const W = 800;
const H = 200;

/** Resultado acumulado em big blinds: uma única série. */
export default function Curve({ values, hands }: { values: number[]; hands: number }) {
  const [hover, setHover] = useState<number | null>(null);
  if (values.length < 2) return <p className="waiting">Jogue mais mãos para ver a evolução.</p>;

  const points = [0, ...values];
  const low = Math.min(...points);
  const high = Math.max(...points);
  const x = (i: number) => (i / (points.length - 1)) * W;
  const y = (v: number) => H - ((v - low) / (high - low || 1)) * H;
  // A curva vem amostrada: cada ponto representa um bloco de mãos.
  const handAt = (i: number) => Math.round((i / (points.length - 1)) * hands);
  const shown = hover ?? points.length - 1;

  return (
    <figure className="curve">
      <figcaption>
        Mão {handAt(shown)}: <b>{signed(points[shown])} bb</b>
      </figcaption>
      <svg
        viewBox={`0 -6 ${W} ${H + 12}`}
        preserveAspectRatio="none"
        role="img"
        aria-label={`Resultado acumulado: ${signed(points[points.length - 1])} big blinds em ${hands} mãos`}
        onPointerMove={(e) => {
          const box = e.currentTarget.getBoundingClientRect();
          const ratio = (e.clientX - box.left) / box.width;
          setHover(Math.max(0, Math.min(points.length - 1, Math.round(ratio * (points.length - 1)))));
        }}
        onPointerLeave={() => setHover(null)}
      >
        <line className="zero" x1="0" x2={W} y1={y(0)} y2={y(0)} />
        {hover !== null && <line className="cross" x1={x(hover)} x2={x(hover)} y1="0" y2={H} />}
        <polyline points={points.map((v, i) => `${x(i)},${y(v)}`).join(" ")} />
      </svg>
      <div className="scale">
        <span>mín. {signed(low)} bb</span>
        <span>linha tracejada: zero</span>
        <span>máx. {signed(high)} bb</span>
      </div>
    </figure>
  );
}
