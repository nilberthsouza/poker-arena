import { useEffect, useState } from "react";

export default function Timer({ clock }: { clock: { action: number; bank: number } }) {
  const [elapsed, setElapsed] = useState(0);

  useEffect(() => {
    const start = performance.now();
    setElapsed(0);
    const id = setInterval(() => setElapsed((performance.now() - start) / 1000), 200);
    return () => clearInterval(id);
  }, [clock]);

  const action = Math.max(0, clock.action - elapsed);
  const bank = Math.max(0, clock.bank - Math.max(0, elapsed - clock.action));
  return (
    <span className={`timer ${action === 0 ? "banking" : ""}`} role="timer">
      ⏱ {Math.ceil(action)}s <small>banco {Math.ceil(bank)}s</small>
    </span>
  );
}
