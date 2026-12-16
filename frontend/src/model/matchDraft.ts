// The match details the user edits ("Maç bilgileri": how the bout ended, point deductions) and the
// other places that store into them (the finish suggestion's "Onayla", "Kesinti ekle" on the round
// card, "Bitişi resmi sonuçtan uygula"). Every PUT /match sends the whole MatchSetup, validated as it
// arrives, so a setup made from nothing takes the bout's round count (a deduction in R4 of a 5-round
// bout is refused against a default of 3 rounds). No texts here; tested with node --test.
import type { MatchEnding, MatchSetup, PointDeduction } from "../contracts/generated";

export interface BoutShape {
  scheduled_rounds: number;
  round_length_s: number;
}

export const NO_ENDING: MatchEnding = { method: "unknown", winner: null, round: null, time_s: null };

/** Match details with nothing entered yet, for the bout's format. */
export function emptySetup(bout: BoutShape): MatchSetup {
  return { scheduled_rounds: bout.scheduled_rounds, round_length_s: bout.round_length_s, rounds: [], cleared_rounds: [],
           deductions: [], ending: NO_ENDING };
}

/** The stored match details (or none yet) in the bout's format: what a PUT /match starts from. */
export function baseSetup(saved: MatchSetup | null | undefined, bout: BoutShape): MatchSetup {
  return saved ? { ...saved, scheduled_rounds: bout.scheduled_rounds, round_length_s: bout.round_length_s }
    : emptySetup(bout);
}

/** The match details with another ending (rounds and deductions kept). */
export function withEnding(saved: MatchSetup | null | undefined, ending: MatchEnding, bout: BoutShape): MatchSetup {
  return { ...baseSetup(saved, bout), ending };
}

/** The match details with one more deduction (the rest kept). */
export function withDeduction(saved: MatchSetup | null | undefined, d: PointDeduction, bout: BoutShape): MatchSetup {
  const base = baseSetup(saved, bout);
  return { ...base, deductions: [...base.deductions, d] };
}

/** The part of the match details "Maç bilgileri" edits. */
export type MatchDraft = Pick<MatchSetup, "ending" | "deductions">;

export const draftOf = (m: MatchSetup | null | undefined): MatchDraft =>
  ({ ending: m?.ending ?? NO_ENDING, deductions: m?.deductions ?? [] });

const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b);

/** The form after the stored details changed elsewhere (a deduction from the round card, an ending
 * applied from the official result): a field the user did not touch takes the stored value, a field
 * they edited keeps their edit. `conflict`: they edited a field that also changed elsewhere (saving
 * would overwrite it), so the form says so. */
export function rebase(before: MatchDraft, stored: MatchDraft, draft: MatchDraft): { draft: MatchDraft; conflict: boolean } {
  const field = <K extends keyof MatchDraft>(k: K): { value: MatchDraft[K]; conflict: boolean } =>
    same(draft[k], before[k]) ? { value: stored[k], conflict: false }
      : { value: draft[k], conflict: !same(stored[k], before[k]) };
  const ending = field("ending");
  const deductions = field("deductions");
  return { draft: { ending: ending.value, deductions: deductions.value }, conflict: ending.conflict || deductions.conflict };
}
