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

export const FORMAT: Record<number, string> = { 2: "Heads-up", 6: "6-max" };
export const LEVEL: Record<string, string> = { facil: "Fácil", medio: "Médio" };
export const percent = (value: number | null) =>
  value === null ? "—" : `${value.toLocaleString("pt-BR")}%`;
export const signed = (value: number) => `${value > 0 ? "+" : ""}${value.toLocaleString("pt-BR")}`;
