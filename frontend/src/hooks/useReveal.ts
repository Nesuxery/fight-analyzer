import { useCallback, useEffect, useRef, useState } from "react";
import { passGuard, readReveal, rehideAt, shownWhole, watch, writeReveal } from "../model/reveal";
import type { Reveal, StorageLike } from "../model/reveal";
import type { RoundSpan } from "../model/scope";

const local = (): StorageLike | null => (typeof window === "undefined" ? null : window.localStorage);
/** While playing the furthest frame is stored at most this often (and when the screen is left). */
const SAVE_MS = 1000;

/**
 * "Sonucu gizle" of one analysis (model/reveal.ts) wired to the playhead and the browser storage.
 * Every frame shown moves the furthest watched frame; the state changes only when that passes a
 * step (a round's end, the result's moment), so playing does not render the screen twice per frame.
 * Hiding again forgets what was watched; past the result's moment `hide` returns the frame the
 * screen sends the playback back to (the start of the round the result opens in), and frames at or
 * past the moment do not count until the playback has been back before it.
 */
export function useReveal(id: string, frame: number, steps: readonly number[], end: number,
                          rounds: readonly RoundSpan[]) {
  const [reveal, setReveal] = useState<Reveal>(() => readReveal(local, id));
  const [forId, setForId] = useState(id);
  const furthest = useRef(reveal.watched);
  const lastFrame = useRef<number | null>(null);
  const guard = useRef<number | null>(null);
  const latest = useRef(reveal);
  latest.current = reveal;
  if (id !== forId) {
    // another analysis on the same screen: its own preference
    const next = readReveal(local, id);
    setForId(id);
    setReveal(next);
    furthest.current = next.watched;
    lastFrame.current = null;
    guard.current = null;
  }

  const save = useCallback(() => {
    const r = latest.current;
    writeReveal(local, id, { ...r, watched: Math.max(r.watched, furthest.current) });
  }, [id]);
  const timer = useRef<number | null>(null);

  useEffect(() => {
    if (lastFrame.current !== frame) {
      lastFrame.current = frame;
      const g = passGuard(guard.current, frame);
      guard.current = g.guard;
      if (g.counts && frame > furthest.current) {
        furthest.current = frame;
        if (timer.current === null) {
          timer.current = window.setTimeout(() => {
            timer.current = null;
            save();
          }, SAVE_MS);
        }
      }
    }
    // the state follows only when a step was passed (also when the steps change, e.g. a new result)
    setReveal((r) => {
      const w = watch(r, furthest.current, steps);
      return w.stepped ? w.reveal : r;
    });
  }, [frame, steps, save]);

  useEffect(() => {
    setReveal((r) => (r.end === end ? r : { ...r, end }));
  }, [end]);

  // a change of the preference (or a step) is stored at once; the rest when the screen is left
  useEffect(save, [reveal, save]);
  useEffect(() => () => {
    if (timer.current !== null) window.clearTimeout(timer.current);
    timer.current = null;
    save();
  }, [save]);

  const show = useCallback(() => setReveal((r) => ({ ...r, hide: false })), []);
  const hide = useCallback((): number | null => {
    const { reveal: next, rewind } = rehideAt(latest.current, lastFrame.current ?? 0, rounds, end);
    furthest.current = 0;
    guard.current = rewind === null ? null : end;
    setReveal(next);
    return rewind;
  }, [rounds, end]);
  return { reveal, whole: shownWhole(reveal, end), show, hide };
}
