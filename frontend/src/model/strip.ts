// The score strip on top of the result screen (v2 Bölüm 5.1): one cell per scheduled round with
// the three judges' scores and the round's winner, the judges' totals and the round being played.
// No texts (labels.ts); tested with node --test.
import type { Corner, JudgingResult } from "../contracts/generated";
import { judgeIds, roundCell } from "./judging.ts";
import type { NotScoredWhy } from "./judging.ts";
import type { RoundSpan } from "./scope";

export interface JudgeScore {
  id: string;
  red: number | null;
  blue: number | null;
}

export type StripCell =
  | { index: number; kind: "score"; judges: JudgeScore[]; winner: Corner | null; red: number; blue: number }
  /** "Ölçülemedi": the most likely scores only as a hint. */
  | { index: number; kind: "unmeasured"; judges: JudgeScore[]; winner: Corner | null }
  /** The three judges gave three different results. */
  | { index: number; kind: "split"; judges: JudgeScore[] }
  | { index: number; kind: "not_scored"; why: NotScoredWhy }
  /** Beyond the round the bout was stopped in: the round was never fought. */
  | { index: number; kind: "not_fought" }
  /** No result yet. */
  | { index: number; kind: "pending" };

export interface StripTotal {
  id: string;
  red: number;
  blue: number;
  winner: Corner | null;
}

/** One cell per scheduled round (R1, R2, ...), in order. */
export function stripCells(result: JudgingResult | null, scheduled: number): StripCell[] {
  const n = Math.max(1, result?.scheduled_rounds ?? scheduled);
  const ids = result ? judgeIds(result) : [];
  return Array.from({ length: n }, (_, k): StripCell => {
    const index = k + 1;
    if (!result) return { index, kind: "pending" };
    const round = result.rounds.find((r) => r.index === index);
    if (!round) return { index, kind: "not_fought" };
    const judges = ids.map((id) => {
      const j = round.judges.find((x) => x.judge_id === id);
      return { id, red: j?.red ?? null, blue: j?.blue ?? null };
    });
    const cell = roundCell(round);
    switch (cell.kind) {
      case "score":
        return { index, kind: "score", judges, winner: cell.winner, red: cell.red, blue: cell.blue };
      case "unmeasured":
        return { index, kind: "unmeasured", judges, winner: cell.winner };
      case "split":
        return { index, kind: "split", judges };
      case "not_scored":
        return { index, kind: "not_scored", why: cell.why };
    }
  });
}

/** The judges' totals in card order and the round they count up to (null: every scheduled round). */
export function stripTotals(result: JudgingResult | null): { totals: StripTotal[]; through: number | null } {
  if (!result) return { totals: [], through: null };
  const o = result.outcome;
  const totals: StripTotal[] = [];
  for (const id of judgeIds(result)) {
    const t = o.judge_totals.find((x) => x.judge_id === id);
    if (t) totals.push({ id, red: t.red, blue: t.blue, winner: t.winner });
  }
  const through = o.through_round !== null && o.through_round < result.scheduled_rounds ? o.through_round : null;
  return { totals, through };
}

/** The round the frame lies in; null outside every round (before, between, after). */
export function roundAt(rounds: readonly RoundSpan[], frame: number): number | null {
  return rounds.find((r) => r.start_frame <= frame && frame <= r.end_frame)?.index ?? null;
}

/** "10-9" for a judge's score; null when the judge could not score the round. */
export function scoreText(s: { red: number | null; blue: number | null }): string | null {
  return s.red === null || s.blue === null ? null : `${s.red}-${s.blue}`;
}
