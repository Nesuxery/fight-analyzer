// "Sonucu gizle" (v2 Bölüm 5.3): while it is on, the AI result shows only what was watched. A
// round's cards appear once its end was shown; the whole result (totals, decision, finish, the
// stopped round and the rounds after it) once the moment it is known was shown: a confirmed
// stoppage's moment (the end of the round it ended in), else the video's last frame. "Watched"
// is the furthest frame shown, played or sought to: going there is the user's own step, and the
// live round card never shows more than the frame on screen. The timeline, the events, the
// momentum and the statistics stay whole (user decision 1-A, 5 Dec 2026). The preference and the
// furthest frame are kept per analysis (browser storage, hooks/useReveal.ts). No texts here;
// tested with node --test.
import type { JudgingResult } from "../contracts/generated";
import { stoppage } from "./judging.ts";
import type { StripCell } from "./strip.ts";
import type { RoundSpan } from "./scope";

export interface Reveal {
  /** "Sonucu gizle" is on (the default for every analysis). */
  hide: boolean;
  /** The furthest frame shown. */
  watched: number;
  /** The frame the whole result is known from, as last computed (read by the history list). */
  end: number | null;
}

export const DEFAULT_REVEAL: Reveal = { hide: true, watched: 0, end: null };
export const REVEAL_PREFIX = "fight-analyzer.reveal.";
export const revealKey = (id: string): string => `${REVEAL_PREFIX}${id}`;

const frameOrNull = (v: unknown): number | null =>
  typeof v === "number" && Number.isInteger(v) && v >= 0 ? v : null;

/** A stored preference; anything unreadable is the default (hidden, nothing watched). */
export function parseReveal(raw: string | null | undefined): Reveal {
  if (!raw) return DEFAULT_REVEAL;
  try {
    const v = JSON.parse(raw) as Partial<Record<keyof Reveal, unknown>>;
    return { hide: typeof v.hide === "boolean" ? v.hide : true, watched: frameOrNull(v.watched) ?? 0,
             end: frameOrNull(v.end) };
  } catch {
    return DEFAULT_REVEAL;
  }
}

export const serializeReveal = (r: Reveal): string => JSON.stringify(r);

/** The frame from which the whole result is known: the end of the round a confirmed stoppage ended
 * the bout in, else the end of the video (its last `tail` frames count as the end: a video may stop
 * a frame short of its stated length). */
export function endFrame(result: JudgingResult | null, rounds: readonly RoundSpan[], lastFrame: number, tail = 0): number {
  const stop = result ? stoppage(result) : null;
  const round = stop ? rounds.find((r) => r.index === stop.round) : undefined;
  return round ? Math.min(round.end_frame, lastFrame) : Math.max(0, lastFrame - tail);
}

/** The whole result may be shown. */
export const shownWhole = (r: Reveal, end: number): boolean => !r.hide || r.watched >= end;

/** A round's cards may be shown: its end was watched, or the whole result is shown. A round the
 * bout never reached, or one without boundaries, waits for the whole result. */
export function roundShown(index: number, rounds: readonly RoundSpan[], r: Reveal, end: number): boolean {
  if (shownWhole(r, end)) return true;
  const round = rounds.find((x) => x.index === index);
  return round !== undefined && round.end_frame < end && round.end_frame <= r.watched;
}

/** The strip's cells as "Sonucu gizle" shows them: an unwatched round's cell is hidden. */
export function gateCells(cells: readonly StripCell[], rounds: readonly RoundSpan[], r: Reveal, end: number): StripCell[] {
  return cells.map((c) => (c.kind === "pending" || roundShown(c.index, rounds, r, end) ? c : { index: c.index, kind: "hidden" }));
}

/** The frames whose showing changes what may be shown: the round ends and the result's moment. */
export function revealSteps(rounds: readonly RoundSpan[], end: number): number[] {
  return [...new Set([...rounds.map((r) => r.end_frame).filter((f) => f < end), end])].sort((a, b) => a - b);
}

/** After showing `frame`: the furthest frame, and whether that passed a step (a new round's cards
 * or the whole result may be shown now). */
export function watch(r: Reveal, frame: number, steps: readonly number[]): { reveal: Reveal; stepped: boolean } {
  if (frame <= r.watched) return { reveal: r, stepped: false };
  return { reveal: { ...r, watched: frame }, stepped: steps.some((s) => s > r.watched && s <= frame) };
}

/** "Sonucu gizle" again: nothing counts as watched until the playhead moves. */
export const rehide = (r: Reveal): Reveal => ({ ...r, hide: true, watched: 0 });

/** The start of the round the whole result opens in (the last round starting by the result's
 * moment: a stoppage's round, else the last round); the video's start without rounds. */
export function revealRoundStart(rounds: readonly RoundSpan[], end: number): number {
  return rounds.filter((r) => r.start_frame <= end)
    .reduce((m, r) => Math.max(m, r.start_frame), 0);
}

/** "Sonucu gizle" again with the playhead at `frame`: nothing counts as watched, and past the
 * result's moment the playback goes back to the start of the round the result opens in, so the
 * result opens again only when it is played through (user decision, 16 Dec 2026). `rewind`: the
 * frame to go to, null when the playhead stays. */
export function rehideAt(r: Reveal, frame: number, rounds: readonly RoundSpan[], end: number):
  { reveal: Reveal; rewind: number | null } {
  return { reveal: rehide(r), rewind: frame >= end ? revealRoundStart(rounds, end) : null };
}

/** After a rewind, a frame at or past `guard` (the result's moment) is not watched until the
 * playback has been back before it: the video may still present a frame from before the rewind.
 * Once a frame before the moment is shown the guard is gone, and going past it counts again. */
export function passGuard(guard: number | null, frame: number): { guard: number | null; counts: boolean } {
  if (guard === null) return { guard: null, counts: true };
  return frame >= guard ? { guard, counts: false } : { guard: null, counts: true };
}

/** Whether the history list may show an analysis' result: off, or watched up to the end that its
 * result screen last computed (an analysis never opened stays hidden). */
export const storedWhole = (r: Reveal): boolean => !r.hide || (r.end !== null && r.watched >= r.end);

/** Whether another screen may show how a round ended ("kısmi", time left on the clock), from the
 * stored preference: as `roundShown` with the end its result screen last computed. */
export function storedRoundShown(r: Reveal, round: RoundSpan): boolean {
  if (storedWhole(r)) return true;
  return r.end !== null && round.end_frame < r.end && round.end_frame <= r.watched;
}

export interface StorageLike {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
}

/** The stored preference of an analysis; the default when there is none or storage throws. */
export function readReveal(storage: () => StorageLike | null | undefined, id: string): Reveal {
  try {
    return parseReveal(storage()?.getItem(revealKey(id)));
  } catch {
    return DEFAULT_REVEAL;
  }
}

/** Stores it; false when storage is missing or throws (it then lasts until the page is left). */
export function writeReveal(storage: () => StorageLike | null | undefined, id: string, r: Reveal): boolean {
  try {
    const s = storage();
    if (!s) return false;
    s.setItem(revealKey(id), serializeReveal(r));
    return true;
  } catch {
    return false;
  }
}
