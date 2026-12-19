export type ActionType = "fold" | "check" | "call" | "bet" | "raise" | "all_in";

export interface Seat {
  name: string;
  stack: number;
  bet: number;
  folded: boolean;
  cards: string[] | null;
  lastAction: ActionType | null;
}

export interface Legal {
  types: ActionType[];
  toCall: number;
  minRaiseTo: number;
  maxRaiseTo: number;
  currentBet: number;
}

export interface Result {
  seat: number;
  name: string;
  delta: number;
  won: boolean;
}

export interface HandRecord {
  number: number;
  board: string[];
  actions: { seat: number; name: string; street: string; type: ActionType; amount: number }[];
  results: Result[];
}

export interface TableState {
  hand: number;
  street: string;
  over: boolean;
  button: number;
  actor: number | null;
  board: string[];
  pot: number;
  seats: Seat[];
  legal: Legal | null;
  results: Result[] | null;
  clock?: { action: number; bank: number };
  history: HandRecord[];
}

export interface TableConfig {
  id: number;
  players: number;
  level: string;
  session: string;
}

export interface Totals {
  hands: number;
  net: number;
  bb: number;
  bbPer100: number | null;
}

export interface Stat {
  key: string;
  label: string;
  group: "preflop" | "postflop" | "showdown";
  help: string;
  value: number | null;
  done: number;
  chances: number;
  range: [number, number] | null;
}

export interface Breakdown extends Totals {
  players: number;
  position?: string;
  level?: string;
  vpip: number | null;
  pfr: number | null;
  three_bet: number | null;
  flop_seen: number | null;
  cbet_flop: number | null;
  wtsd: number | null;
  wsd: number | null;
}

export interface Leak {
  stat: string;
  label: string;
  players: number;
  value: number;
  range: [number, number];
  chances: number;
  advice: string;
}

export interface Summary {
  totals: Totals;
  stats: Stat[];
  positions: Breakdown[];
  modes: Breakdown[];
  curve: number[];
  leaks: Leak[];
  minSample: number;
}
