// The "Hakem kartları (AI)" tab per round (v2 Bölüm 5.5): the mirror statistics (red on the left,
// blue on the right) from the round's features, the phase split bar, and the frame of a key
// moment. Keys only; the labels are in labels.ts (FEATURE_LABELS.rows, JUDGING_LABELS.tab).
// Tested with node --test.
import type { FighterFeatures, PhaseTimes, RoundFeatures } from "../contracts/generated";

export type MirrorKey =
  | "sigLanded" | "sigAttempts" | "head" | "body" | "leg" | "knockdowns" | "takedowns" | "takedownAttempts"
  | "control" | "activeControl" | "submissions"
  // the Demo's hand-written script has only these
  | "strikeAttempts" | "kicks" | "majorEvents" | "controlEstimate";

export interface MirrorRow {
  key: MirrorKey;
  red: number | null;
  blue: number | null;
  /** Shown as a duration. */
  seconds?: boolean;
  /** An estimate with a low confidence (shown as such). */
  uncertain?: boolean;
}

const zone = (z: "head" | "body" | "leg") => (f: FighterFeatures) =>
  f.strikes.significant_by_zone.find((x) => x.zone === z)?.landed ?? 0;

const ROWS: { key: MirrorKey; get: (f: FighterFeatures) => number; seconds?: boolean; uncertain?: boolean }[] = [
  { key: "sigLanded", get: (f) => f.strikes.significant_landed },
  { key: "sigAttempts", get: (f) => f.strikes.significant_attempts },
  { key: "head", get: zone("head") },
  { key: "body", get: zone("body") },
  { key: "leg", get: zone("leg") },
  { key: "knockdowns", get: (f) => f.strikes.knockdowns },
  { key: "takedowns", get: (f) => f.grappling.takedowns },
  { key: "takedownAttempts", get: (f) => f.grappling.takedown_attempts },
  { key: "control", get: (f) => f.grappling.control_s, seconds: true },
  { key: "activeControl", get: (f) => f.grappling.active_control_s, seconds: true },
  { key: "submissions", get: (f) => f.grappling.submission_attempts.length, uncertain: true },
];

/** The mirror rows of a round's features (red first, as the features list them). */
export function mirrorOf(scope: RoundFeatures): MirrorRow[] {
  const [red, blue] = scope.fighters;
  return ROWS.map(({ key, get, seconds, uncertain }) => ({
    key, red: red ? get(red) : null, blue: blue ? get(blue) : null,
    ...(seconds ? { seconds } : {}), ...(uncertain ? { uncertain } : {}),
  }));
}

/** The round's features in a report (GET /features); null when the report has no such round. */
export function roundScope(scopes: readonly RoundFeatures[], index: number): RoundFeatures | null {
  return scopes.find((s) => s.scope === "round" && s.round === index) ?? null;
}

export type PhaseKey = "distance" | "clinch" | "ground" | "scramble" | "unknown";

export interface PhaseShare {
  key: PhaseKey;
  seconds: number;
  share: number;
}

/** The phase split bar: distance, clinch, ground, scramble and unknown as shares of their sum
 * ("hidden" is a part of "unknown", not a phase of its own). Empty without any time. */
export function phaseShares(p: PhaseTimes | null | undefined): PhaseShare[] {
  if (!p) return [];
  const parts: [PhaseKey, number][] = [["distance", p.distance_s], ["clinch", p.clinch_s], ["ground", p.ground_s],
                                       ["scramble", p.scramble_s], ["unknown", p.unknown_s]];
  const total = parts.reduce((s, [, v]) => s + Math.max(0, v), 0);
  if (total <= 0) return [];
  return parts.filter(([, v]) => v > 0).map(([key, v]) => ({ key, seconds: v, share: v / total }));
}
