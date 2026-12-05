// The time left in the round on the live round card (v2 Bölüm 5.2): read off the broadcast's
// scorebug clock where it was read, else counted down from the round's start with the excluded
// parts left out (an estimate, shown with "≈"). No texts; tested with node --test.

/** The fight clock as the OCR read it (GET /broadcast), one sample per `sample_hz`. */
export interface ClockSamples {
  sample_hz: number;
  t_s: number[];
  round: (number | null)[];
  remaining_s: (number | null)[];
}

export interface ClockRound {
  index: number;
  video_start_s: number;
  video_end_s: number;
  /** Seconds left on the clock when the round starts in the video (null: not read). */
  clock_start: number | null;
}

export interface ClockReading {
  leftS: number;
  source: "scorebug" | "derived";
}

/** Seconds of [a, b) that are not inside any excluded part ([start, end) seconds). */
export function fightSeconds(a: number, b: number, excluded: readonly (readonly [number, number])[]): number {
  if (b <= a) return 0;
  let out = b - a;
  for (const [s, e] of excluded) {
    const lo = Math.max(a, s);
    const hi = Math.min(b, e);
    if (hi > lo) out -= hi - lo;
  }
  return Math.max(0, out);
}

function lastSample(t_s: readonly number[], t: number): number {
  let lo = 0;
  let hi = t_s.length - 1;
  let found = -1;
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    if (t_s[mid]! <= t) {
      found = mid;
      lo = mid + 1;
    } else hi = mid - 1;
  }
  return found;
}

/** Time left in `round` at media time `t`; null outside the round. */
export function roundClockAt(t: number, round: ClockRound, roundLengthS: number,
                             excluded: readonly (readonly [number, number])[], samples: ClockSamples | null = null
): ClockReading | null {
  if (t < round.video_start_s || t >= round.video_end_s) return null;
  if (samples && samples.t_s.length > 0 && samples.sample_hz > 0) {
    const i = lastSample(samples.t_s, t);
    const left = i >= 0 ? samples.remaining_s[i] : null;
    const rnd = i >= 0 ? samples.round[i] : null;
    // a read at most one and a half samples old, of this round (the clock may show no round number)
    if (left !== null && left !== undefined && t - samples.t_s[i]! <= 1.5 / samples.sample_hz
        && (rnd === null || rnd === undefined || rnd === round.index)) {
      return { leftS: Math.max(0, left), source: "scorebug" };
    }
  }
  const start = round.clock_start ?? roundLengthS;
  return { leftS: Math.max(0, start - fightSeconds(round.video_start_s, t, excluded)), source: "derived" };
}
