// The three two-sided bars of the live round card (v2 Bölüm 5.2): damage, dominance and duration
// of both fighters, each measured against its 10-8 line from the weights file. No texts; tested
// with node --test.
import type { FighterRound, JudgedRound, LiveThresholds } from "../contracts/generated";

export type BarKey = "damage" | "dominance" | "duration";

export interface BarSide {
  /** The fighter's value as a share of the 10-8 line (1 = at the line). */
  level: number;
  /** How much of the half bar is filled, 0..1. */
  fill: number;
}

export interface LiveBar {
  key: BarKey;
  red: BarSide;
  blue: BarSide;
}

/** A half bar is this many times its 10-8 line long: the line sits at 1 / BAR_MAX of it. */
export const BAR_MAX = 1.5;
export const MARK = 1 / BAR_MAX;

function side(level: number): BarSide {
  const v = Number.isFinite(level) ? Math.max(0, level) : 0;
  return { level: v, fill: Math.min(v / BAR_MAX, 1) };
}

/** Damage counts against whichever line is nearer (immediate or cumulative); significant damage
 * (a qualifying knockdown, too) reaches the line. */
function damageLevel(f: FighterRound, t: LiveThresholds): number {
  const raw = Math.max(f.damage_immediate / t.damage_immediate, f.damage_cumulative / t.damage_cumulative);
  return f.significant_damage ? Math.max(1, raw) : raw;
}

/** The bars of a judged round; null when it was not scored (no fighters). */
export function liveBars(round: JudgedRound | null, t: LiveThresholds): LiveBar[] | null {
  if (!round || round.fighters.length < 2) return null;
  const red = round.fighters.find((f) => f.corner === "red") ?? round.fighters[0]!;
  const blue = round.fighters.find((f) => f.corner === "blue") ?? round.fighters[1]!;
  return [
    { key: "damage", red: side(damageLevel(red, t)), blue: side(damageLevel(blue, t)) },
    { key: "dominance", red: side(red.dominance / t.dominance), blue: side(blue.dominance / t.dominance) },
    { key: "duration", red: side(red.effective_time_share / t.time_share),
      blue: side(blue.effective_time_share / t.time_share) },
  ];
}
