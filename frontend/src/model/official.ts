// "Resmi sonuç" (v2 Bölüm 5.6): the official result the user entered, kept apart from the AI cards,
// and how the AI estimate agrees with it (winner, method, round by round, totals). "Bitişi resmi
// sonuçtan uygula" copies its ending into the match details when none is entered. Stored by fighter
// id. No texts here (labels.ts); tested with node --test.
import type {
  Corner,
  DecisionType,
  FinishMethod,
  JudgingResult,
  MatchEnding,
  OfficialJudge,
  OfficialResult,
  RoundScore,
} from "../contracts/generated";
import { cornerOf, fighterOf, roundCell, stoppage } from "./judging.ts";
import { pointsOf, winnerOf } from "./userCard.ts";
import type { Points } from "./userCard.ts";

/** Finishes: they name the winner. */
export const OFFICIAL_FINISHES: readonly FinishMethod[] = ["ko", "tko", "ko_tko", "submission", "referee_stoppage",
                                                           "disqualification"];
/** The methods offered, in the order the select lists them. */
export const OFFICIAL_METHODS: readonly FinishMethod[] = ["decision", ...OFFICIAL_FINISHES, "accidental_foul",
                                                          "no_contest"];
export const DRAW_TYPES: readonly DecisionType[] = ["unanimous_draw", "majority_draw", "split_draw"];

/** "10-9" (red first) as points; "empty" for a blank field; null when it is not a score a judge gives
 * a round: 10-10, 10-9, 10-8, 10-7 or the reverse (user decision, 16 Dec 2026; the server checks the
 * same, contracts/judging.py OfficialJudge). */
export function parseScore(text: string): Points | "empty" | null {
  const t = text.trim();
  if (t === "") return "empty";
  const m = /^(\d{1,2})\s*[-–:]\s*(\d{1,2})$/.exec(t);
  if (!m) return null;
  const red = Number(m[1]);
  const blue = Number(m[2]);
  const low = Math.min(red, blue);
  if (Math.max(red, blue) !== 10 || low < 7) return null;
  return { red, blue };
}

/** A round score from red and blue points (stored by fighter id). */
export function scoreOf(round: number, p: Points): RoundScore {
  const w = winnerOf(p);
  if (w === null) return { round, winner: null, winner_points: p.red, loser_points: p.blue };
  return { round, winner: fighterOf(w), winner_points: Math.max(p.red, p.blue), loser_points: Math.min(p.red, p.blue) };
}

/** A judge's total over the rounds entered; null without any. */
export function judgeTotal(j: OfficialJudge): Points | null {
  if (j.rounds.length === 0) return null;
  return j.rounds.reduce((t, s) => {
    const p = pointsOf(s);
    return { red: t.red + p.red, blue: t.blue + p.blue };
  }, { red: 0, blue: 0 });
}

/** The official panel of round `n`: the winner most of the judges who scored it gave (null: even, or
 * no majority); undefined when no judge's card has the round. */
export function officialRound(o: OfficialResult, n: number): Corner | null | undefined {
  const winners = o.judges.flatMap((j) => j.rounds.filter((s) => s.round === n)).map((s) => winnerOf(pointsOf(s)));
  if (winners.length === 0) return undefined;
  for (const w of ["red", "blue", null] as const) {
    if (winners.filter((x) => x === w).length * 2 > winners.length) return w;
  }
  return null;
}

/** The official winner as a corner (null: draw or no contest). */
export const officialWinner = (o: OfficialResult): Corner | null => (o.winner === null ? null : cornerOf(o.winner));

export type MethodGroup = "ko_tko" | "submission" | "decision" | "dq" | "no_contest" | "technical";

export function methodGroup(m: FinishMethod): MethodGroup | null {
  switch (m) {
    case "ko": case "tko": case "ko_tko": case "referee_stoppage": return "ko_tko";
    case "submission": return "submission";
    case "decision": return "decision";
    case "disqualification": return "dq";
    case "no_contest": return "no_contest";
    case "accidental_foul": return "technical";
    default: return null;
  }
}

/** "same" / "different"; "none": the AI names none (no estimate, "Kesin tahmin yok", the recording
 * is incomplete); "input": the AI's ending is the user's own input, not an estimate. */
export type Match = "same" | "different" | "none" | "input";

export interface RoundAgreement {
  index: number;
  official: Corner | null;
  ai: Corner | null;
  same: boolean;
}

export interface Agreement {
  winner: Match;
  method: Match;
  /** The rounds both the official cards and the AI panel scored (the stopped round is not). */
  rounds: RoundAgreement[];
  /** The totals compare like with like: every judge's card over these rounds only (those of `rounds`). */
  totalsRounds: number[];
  officialTotals: { name: string | null; total: Points }[];
  /** The AI judges A, B, C over the same rounds. */
  aiTotals: Points[];
}

function sum(ps: readonly Points[]): Points | null {
  return ps.length === 0 ? null : ps.reduce((t, p) => ({ red: t.red + p.red, blue: t.blue + p.blue }), { red: 0, blue: 0 });
}

/** How the AI estimate agrees with the official result. */
export function agreement(o: OfficialResult, result: JudgingResult): Agreement {
  const out = result.outcome;
  // a finish found in the recording may name no winner: the AI then gives no result to compare
  const decided = !out.withheld && out.type !== "incomplete" && !(out.type === "finish" && out.winner === null);
  // an ending the user entered or confirmed is input; a decision's winner still comes from the cards
  const entered = out.user_confirmed && out.type !== "decision" && out.type !== "technical_decision";
  const aiGroup: MethodGroup | null = !decided ? null
    : out.type === "finish" ? (out.method ? methodGroup(out.method)
      : result.finish_suggestion?.method === "submission" ? "submission"
        : result.finish_suggestion?.method === "ko_tko" ? "ko_tko" : null)
      : out.type === "decision" ? "decision" : out.type === "technical_decision" ? "technical"
        : out.type === "dq" ? "dq" : out.type === "no_contest" ? "no_contest" : null;
  const offGroup = methodGroup(o.method);
  const winner: Match = entered ? "input" : !decided ? "none"
    : out.winner === officialWinner(o) ? "same" : "different";
  const method: Match = out.user_confirmed ? "input" : aiGroup === null ? "none"
    : aiGroup === offGroup ? "same" : "different";
  const stop = stoppage(result);
  const rounds: RoundAgreement[] = [];
  for (const r of result.rounds) {
    if (stop && r.index >= stop.round) continue;
    const official = officialRound(o, r.index);
    const cell = roundCell(r);
    if (official === undefined || cell.kind !== "score") continue;
    rounds.push({ index: r.index, official, ai: cell.winner, same: official === cell.winner });
  }
  const totalsRounds = rounds.map((r) => r.index);
  const officialTotals = o.judges.flatMap((j) => {
    const total = sum(j.rounds.filter((s) => totalsRounds.includes(s.round)).map(pointsOf));
    return total ? [{ name: j.name, total }] : [];
  });
  const scored = result.rounds.filter((r) => totalsRounds.includes(r.index));
  const ids = scored[0]?.judges.map((j) => j.judge_id) ?? [];
  const aiTotals = ids.flatMap((id) => {
    const total = sum(scored.flatMap((r) => r.judges.filter((j) => j.judge_id === id && j.red !== null && j.blue !== null)
      .map((j) => ({ red: j.red!, blue: j.blue! }))));
    return total ? [total] : [];
  });
  return { winner, method, rounds, totalsRounds, officialTotals, aiTotals };
}

/** The ending "Bitişi resmi sonuçtan uygula" stores (PUT /match): a decision names no winner (the
 * cards decide), a finish its winner, round and time. */
export function endingOf(o: OfficialResult): MatchEnding {
  if (o.method === "decision") return { method: "decision", winner: null, round: null, time_s: null };
  const finish = OFFICIAL_FINISHES.includes(o.method);
  return { method: o.method, winner: finish ? o.winner : null, round: o.round, time_s: o.time_s };
}

/** "Bitişi resmi sonuçtan uygula" is offered only while no ending is entered. */
export function canApply(ending: MatchEnding | null | undefined, o: OfficialResult | null | undefined): boolean {
  return !!o && (ending?.method ?? "unknown") === "unknown";
}

/** What the form needs before it can be saved; null when it can. */
export type OfficialProblem = "winner" | "round" | "draw" | "scores";

export function officialProblem(o: OfficialResult, badScores: boolean): OfficialProblem | null {
  if (badScores) return "scores";
  if (OFFICIAL_FINISHES.includes(o.method) && o.winner === null) return "winner";
  if (o.method === "accidental_foul" && o.round === null) return "round";
  if (o.decision_type !== null && DRAW_TYPES.includes(o.decision_type) !== (o.winner === null)) return "draw";
  return null;
}

/** The form's value with the fields the method does not use cleared (the server rejects them). */
export function normalized(o: OfficialResult): OfficialResult {
  const finish = OFFICIAL_FINISHES.includes(o.method);
  const nc = o.method === "no_contest";
  return {
    ...o,
    winner: nc ? null : o.winner,
    decision_type: finish || nc ? null : o.decision_type,
    round: o.method === "decision" ? null : o.round,
    time_s: o.method === "decision" ? null : o.time_s,
  };
}
