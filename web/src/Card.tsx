const SUITS: Record<string, string> = { c: "♣", d: "♦", h: "♥", s: "♠" };

export default function Card({ card }: { card: string | null }) {
  if (!card) return <span className="card back" aria-label="carta virada" />;
  const rank = card[0] === "T" ? "10" : card[0];
  const suit = card[1];
  return (
    <span className={`card suit-${suit}`} aria-label={`${rank}${SUITS[suit]}`}>
      <b>{rank}</b>
      <i>{SUITS[suit]}</i>
    </span>
  );
}
