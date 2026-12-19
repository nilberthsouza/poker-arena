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
  history: HandRecord[];
}
