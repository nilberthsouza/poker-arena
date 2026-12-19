import type { ActionType } from "./types";

export const chips = (value: number) => value.toLocaleString("pt-BR");

export const ACTION_LABEL: Record<ActionType, string> = {
  fold: "Fold",
  check: "Check",
  call: "Call",
  bet: "Bet",
  raise: "Raise",
  all_in: "All-in",
};
