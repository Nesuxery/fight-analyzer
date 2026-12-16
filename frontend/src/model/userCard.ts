// "Kendi kartın" (v2 Bölüm 5.6): the user's own score of every round next to the AI judges. The
// user scores a round as a judge does (10-10, 10-9, 10-8 or 10-7); the referee's deductions the user
// entered come off it like on the AI cards (a point taken from the winner of a 10-9 makes it 9-9).
// Stored by fighter id (it stays with the person when the corners are swapped). The exports follow
// the same rules (backend export/cards.py). No texts here (labels.ts); tested with node --test.
import type { Corner, JudgedRound, JudgingResult, PointDeduction, RoundScore, UserScorecard } from "../contracts/generated";
import { cornerOf, fighterOf, roundCell, stoppage } from "./judging.ts";

/** A round's score as the user picks it: the winner (null: 10-10) and the loser's points. */
export interface UserChoice {
  winner: Corner | null;
  loser: number;
}

/** The choices of a round, in the order the select lists them ("—" for none comes first). */
export const USER_CHOICES: readonly UserChoice[] = [
  { winner: "red", loser: 9 }, { winner: "red", loser: 8 }, { winner: "red", loser: 7 },
  { winner: null, loser: 10 },
  { winner: "blue", loser: 9 }, { winner: "blue", loser: 8 }, { winner: "blue", loser: 7 },
];

/** The select's value of a choice ("" for none). */
export const choiceKey = (c: UserChoice | null): string =>
  c === null ? "" : c.winner === null ? "even" : `${c.winner}-${c.loser}`;

export function parseChoice(key: string): UserChoice | null {
  return USER_CHOICES.find((c) => choiceKey(c) === key) ?? null;
}

/** The user's choice of round `n`; null when not scored. */
export function choiceOf(card: UserScorecard | null | undefined, n: number): UserChoice | null {
  const s = card?.rounds.find((r) => r.round === n);
  if (!s) return null;
  return { winner: s.winner === null ? null : cornerOf(s.winner), loser: s.loser_points };
}

/** The card with round `n` set to `choice` (removed when null), rounds in order: PUT /user-card. */
export function withChoice(card: UserScorecard | null | undefined, n: number, choice: UserChoice | null): UserScorecard {
  const rest = (card?.rounds ?? []).filter((r) => r.round !== n);
  const added: RoundScore[] = choice === null ? [] : [{
    round: n, winner: choice.winner === null ? null : fighterOf(choice.winner), winner_points: 10,
    loser_points: choice.winner === null ? 10 : choice.loser,
  }];
  return { rounds: [...rest, ...added].sort((a, b) => a.round - b.round) };
}

export interface Points {
  red: number;
  blue: number;
}

export const winnerOf = (p: Points): Corner | null => (p.red === p.blue ? null : p.red > p.blue ? "red" : "blue");
export const pointsText = (p: Points): string => `${p.red}-${p.blue}`;

/** Red and blue points of a round score. */
export function pointsOf(s: RoundScore): Points {
  if (s.winner === null) return { red: s.winner_points, blue: s.loser_points };
  return cornerOf(s.winner) === "red"
    ? { red: s.winner_points, blue: s.loser_points }
    : { red: s.loser_points, blue: s.winner_points };
}

/** The user's score of round `n` with the referee's deductions taken off; null when not scored. */
export function userRound(card: UserScorecard | null | undefined, n: number,
                          deductions: readonly PointDeduction[] = []): Points | null {
  const s = card?.rounds.find((r) => r.round === n);
  if (!s) return null;
  const p = pointsOf(s);
  const taken = (id: "fighter_a" | "fighter_b") =>
    deductions.filter((d) => d.round === n && d.fighter_id === id).reduce((sum, d) => sum + d.points, 0);
  return { red: Math.max(0, p.red - taken("fighter_a")), blue: Math.max(0, p.blue - taken("fighter_b")) };
}

/** Whether a round has a deduction (its user score shows it with deductions taken off). */
export const hasDeduction = (n: number, deductions: readonly PointDeduction[]): boolean =>
  deductions.some((d) => d.round === n);

/** The user's total over the rounds `counted` they scored; null when they scored none of them. */
export function userTotal(card: UserScorecard | null | undefined, deductions: readonly PointDeduction[],
                          counted: readonly number[]): { points: Points; rounds: number[] } | null {
  const rounds = counted.filter((n) => userRound(card, n, deductions) !== null);
  if (rounds.length === 0) return null;
  const points = rounds.reduce((t, n) => {
    const p = userRound(card, n, deductions)!;
    return { red: t.red + p.red, blue: t.blue + p.blue };
  }, { red: 0, blue: 0 });
  return { points, rounds };
}

const upTo = (n: number) => Array.from({ length: Math.max(0, n) }, (_, k) => k + 1);

/** The rounds the user's total counts. With the whole result shown, the rounds the AI totals count:
 * up to `outcome.through_round` (the rounds before a stoppage, the scored run of an incomplete
 * recording, the rounds up to a finish suggestion), or without totals the rounds the engine lists
 * (before a stoppage). While "Sonucu gizle" hides the result, every scheduled round the user scored
 * (nothing may tell where the bout ended). The exports count the same (backend export/cards.py). */
export function countedRounds(result: JudgingResult, whole: boolean): number[] {
  if (!whole) return upTo(result.scheduled_rounds);
  const through = result.outcome.through_round;
  if (through !== null) return upTo(through);
  const stop = stoppage(result);
  return result.rounds.map((r) => r.index).filter((n) => !stop || n < stop.round);
}

/** How the user's round compares with the AI panel's: "same" score, the same winner by another
 * "score", or another "winner" (one of them even). null when either did not score it (the AI
 * panel split, "Ölçülemedi", not scored or the stopped round). */
export type RoundDiff = "same" | "score" | "winner";

export function compareRound(user: Points | null, ai: JudgedRound | undefined): RoundDiff | null {
  if (!user || !ai) return null;
  const cell = roundCell(ai);
  if (cell.kind !== "score") return null;
  if (winnerOf(user) !== cell.winner) return "winner";
  return user.red === cell.red && user.blue === cell.blue ? "same" : "score";
}
