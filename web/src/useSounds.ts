import { useEffect, useRef } from "react";
import { play } from "./sound";
import type { TableState } from "./types";

/** Compara o estado novo com o anterior e toca o que aconteceu na mesa. */
export function useSounds(state: TableState | null) {
  const previous = useRef<TableState | null>(null);
  const hadAllIn = useRef(false);

  useEffect(() => {
    const before = previous.current;
    previous.current = state;
    if (!state || state === before) return;

    const sameHand = before?.hand === state.hand;
    if (!sameHand) {
      hadAllIn.current = false;
      play("deal");
    }

    const allIn = state.seats.some((seat, i) => {
      const old = sameHand ? before.seats[i] : null;
      const announced = seat.lastAction === "all_in" && old?.lastAction !== "all_in";
      // Quem paga com tudo aparece como call: a pista é o stack zerado.
      const emptied = seat.stack === 0 && (old ? old.stack > 0 : true);
      return announced || emptied;
    });
    if (allIn && !hadAllIn.current) play("allIn");
    else if (sameHand && state.pot > before.pot) play("chips");
    hadAllIn.current ||= allIn;

    if (sameHand && state.board.length > before.board.length) play("card", 0.25);

    if (state.over && !(sameHand && before.over) && (state.results?.[0].delta ?? 0) > 0) {
      play(hadAllIn.current ? "allInWin" : "win", 0.5);
    }
  }, [state]);
}
