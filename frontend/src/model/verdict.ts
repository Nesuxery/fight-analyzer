// The decision card over the video (v2 Bölüm 5.4): what it shows of the match outcome. A winner
// badge only for a named winner (finish, decision, technical decision, disqualification); a draw,
// a no contest, an incomplete recording, a withheld result and a finish not confirmed yet get a
// neutral card. A stoppage the user entered shows the finish, and the cards only "up to the end of
// R1" (the stopped round is not scored). No texts (labels.ts); tested with node --test.
import type { Corner, JudgingResult } from "../contracts/generated";
import { judgeIds, outcomeKind, stoppage } from "./judging.ts";
import type { OutcomeKind, Stoppage } from "./judging.ts";

export interface VerdictTotal {
  id: string;
  red: number;
  blue: number;
}

export interface Verdict {
  kind: OutcomeKind;
  /** The winner's corner; null: a neutral card without the "KAZANAN" badge. */
  winner: Corner | null;
  /** Every judge's total is a draw. */
  draw: boolean;
  /** The judges' totals in card order. */
  totals: VerdictTotal[];
  /** The totals stop at the end of this round (a stoppage, a short recording); null: all rounds. */
  through: number | null;
  /** A stoppage the user entered (its round and time). */
  stop: Stoppage | null;
}

const WINNING: readonly OutcomeKind[] = ["finish", "decision", "technical_decision", "dq"];

export function verdictOf(result: JudgingResult): Verdict {
  const o = result.outcome;
  const kind = outcomeKind(o);
  const winner = o.winner && WINNING.includes(kind) ? o.winner : null;
  const totals: VerdictTotal[] = [];
  for (const id of judgeIds(result)) {
    const t = o.judge_totals.find((x) => x.judge_id === id);
    if (t) totals.push({ id, red: t.red, blue: t.blue });
  }
  const draw = (kind === "decision" || kind === "technical_decision") && winner === null
    && (o.decision_type?.endsWith("_draw") ?? false);
  const through = o.through_round !== null && o.through_round < result.scheduled_rounds ? o.through_round : null;
  return { kind, winner, draw, totals, through, stop: stoppage(result) };
}

/** Where the replay starts: a stoppage is watched again from a little before it (`lead` frames,
 * not before its round's start); anything else from the first round's start (the video's start
 * without rounds). */
export function replayFrame(rounds: readonly { index: number; start_frame: number; end_frame: number }[],
                            stop: Stoppage | null, lead: number): number {
  const first = rounds.reduce<number | null>((m, r) => (m === null ? r.start_frame : Math.min(m, r.start_frame)), null);
  const stopped = stop ? rounds.find((r) => r.index === stop.round) : undefined;
  if (stopped) return Math.max(stopped.start_frame, stopped.end_frame - lead);
  return first ?? 0;
}
