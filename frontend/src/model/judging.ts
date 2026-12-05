// The judging result (v2 Bölüm 4) as the "Hakem kartları (AI)" tab shows it: what a round's card
// and the result line say, and the ending a confirmed finish suggestion stores. No texts here
// (they are templates in labels.ts); this module is tested with node --test.
import type {
  Corner,
  FighterId,
  FinishMethod,
  FinishSuggestion,
  JudgedRound,
  JudgingReason,
  JudgingResult,
  MatchEnding,
  MatchOutcome,
} from "../contracts/generated";

export type ReasonParams = JudgingReason["params"];

/** What a round's card shows. */
export type RoundCell =
  | { kind: "score"; red: number; blue: number; winner: Corner | null }
  /** "Ölçülemedi": most of the grappling unseen; the most likely score only in the details. */
  | { kind: "unmeasured"; red: number | null; blue: number | null; winner: Corner | null }
  /** The three judges gave three different results: no panel score. */
  | { kind: "split" }
  /** "Puanlanamadı": not in the recording, all of it excluded, or nothing told the fighters apart. */
  | { kind: "not_scored"; why: NotScoredWhy };

export type NotScoredWhy = "not_recorded" | "excluded" | "no_difference";

export function notScoredWhy(round: JudgedRound): NotScoredWhy {
  const why = round.reasons.find((r) => r.code === "no_data")?.params.why;
  if (why === "excluded" || round.status === "excluded") return "excluded";
  return why === "no_difference" ? "no_difference" : "not_recorded";
}

export function roundCell(round: JudgedRound): RoundCell {
  if (round.status === "no_data" || round.status === "excluded" || round.judges.length === 0) {
    return { kind: "not_scored", why: notScoredWhy(round) };
  }
  if (round.unmeasured) return { kind: "unmeasured", red: round.red, blue: round.blue, winner: round.winner };
  if (round.red === null || round.blue === null) return { kind: "split" };
  return { kind: "score", red: round.red, blue: round.blue, winner: round.winner };
}

/** A stoppage the user entered or confirmed (finish, disqualification, no contest): the round it
 * ended the bout in is not scored (its place shows the method and the time) and the rounds after it
 * were not fought; the totals count the rounds before it (the engine, user decision 5 Dec 2026). A
 * technical decision scores the stopped round: not a stoppage here. */
export interface Stoppage {
  round: number;
  /** "no_contest" also for a no contest by an accidental foul. */
  method: FinishMethod;
  winner: Corner | null;
  time_s: number | null;
}

export function stoppage(result: JudgingResult): Stoppage | null {
  const o = result.outcome;
  if (!o.user_confirmed || !(o.type === "finish" || o.type === "dq" || o.type === "no_contest")) return null;
  // the engine lists the rounds up to the one the bout was stopped in (the entered round, else the last)
  const round = o.round ?? result.rounds.at(-1)?.index ?? null;
  if (round === null) return null;
  return { round, method: o.method ?? "no_contest", winner: o.winner, time_s: o.time_s };
}

/** The judge ids in card order (A, B, C), from the first scored round or the match totals. */
export function judgeIds(result: JudgingResult): string[] {
  const scored = result.rounds.find((r) => r.judges.length > 0);
  if (scored) return scored.judges.map((j) => j.judge_id);
  if (result.outcome.judge_totals.length > 0) return result.outcome.judge_totals.map((t) => t.judge_id);
  return ["A", "B", "C"];
}

/** Which result line the decision card shows. */
export type OutcomeKind =
  | "finish" // entered or confirmed by the user
  | "finish_suggested" // found in the recording, not confirmed yet
  | "decision"
  | "technical_decision"
  | "no_contest"
  | "dq"
  | "incomplete" // "Kayıt tamamlanmadı"
  | "withheld"; // "Kesin tahmin yok"

export function outcomeKind(o: MatchOutcome): OutcomeKind {
  if (o.withheld) return "withheld";
  if (o.type === "finish") return o.user_confirmed ? "finish" : "finish_suggested";
  return o.type;
}

/** The rounds named in a "rounds" parameter ("1,3" -> [1, 3]). */
export function roundList(value: string | number | null | undefined): number[] {
  if (value === null || value === undefined || value === "") return [];
  return String(value).split(",").map(Number).filter((n) => Number.isInteger(n) && n > 0);
}

export const fighterOf = (corner: Corner): FighterId => (corner === "red" ? "fighter_a" : "fighter_b");
export const cornerOf = (fighter: FighterId): Corner => (fighter === "fighter_a" ? "red" : "blue");

/** The finish suggestion asks "Onayla / Düzelt" only while the ending is not entered. */
export function asksToConfirm(ending: MatchEnding | null | undefined, suggestion: FinishSuggestion | null): boolean {
  return suggestion !== null && (ending?.method ?? "unknown") === "unknown";
}

/** Methods offered when a suggestion is confirmed. KO/TKO is not told apart from the video. */
export const CONFIRM_METHODS = ["ko_tko", "ko", "tko", "submission"] as const satisfies readonly FinishMethod[];
export type ConfirmMethod = (typeof CONFIRM_METHODS)[number];

/** Preselected method: KO/TKO (a knockdown does not mean a KO), submission when that was found. */
export function defaultConfirmMethod(s: FinishSuggestion): ConfirmMethod {
  return s.method === "submission" ? "submission" : "ko_tko";
}

/** The ending a confirmed suggestion stores; null while the user has not picked a winner. */
export function confirmedEnding(s: FinishSuggestion, method: ConfirmMethod, winner: Corner | null): MatchEnding | null {
  if (winner === null) return null;
  return { method, winner: fighterOf(winner), round: s.round, time_s: s.time_s };
}

/** "3:32" from seconds into the round (whole seconds elapsed, as a fight clock counts them). */
export function roundClock(seconds: number | null | undefined): string {
  if (seconds === null || seconds === undefined || !Number.isFinite(seconds)) return "—";
  const s = Math.max(0, Math.floor(seconds + 1e-6));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

export const percent = (p: number): number => Math.round(p * 100);

/** The per-judge totals as "29-28" strings in card order. */
export function totalsText(o: MatchOutcome): string[] {
  return o.judge_totals.map((t) => `${t.red}-${t.blue}`);
}
