import type { ReactNode } from "react";
import { PLAYBACK_LABELS as L, UI_LABELS } from "../../labels";
import { IconBack, IconForward, IconFrameNext, IconFramePrev, IconPause, IconPlay } from "../../ui/icons";
import type { Clock, ClockSnapshot } from "../../player/clock";
import { formatClock } from "../../player/clock";
import type { Layers } from "../../player/draw";
import { frameAt } from "../../player/geometry";

const RATES = [0.25, 0.5, 1, 2];
/** Seconds the arrow keys and the skip buttons move (Shift: 1 s), v2 Bölüm 5. */
export const SKIP_S = 5;
const LAYER_KEYS: { key: keyof Layers; shortcut: string }[] = [
  { key: "skeleton", shortcut: "S" },
  { key: "strikes", shortcut: "E" },
  { key: "distance", shortcut: "D" },
];

export function PlaybackBar({ clock, snap, layers, onLayers, disabled, layerKeys, extra, syncNote = null }: {
  clock: Clock;
  snap: ClockSnapshot;
  layers: Layers;
  onLayers: (next: Layers) => void;
  disabled: boolean;
  /** Layers this data can show (default: all). */
  layerKeys?: (keyof Layers)[];
  extra?: ReactNode;
  /** Shown when the overlay cannot follow presented frames exactly (fallback sync). */
  syncNote?: string | null;
}) {
  const frame = frameAt(snap.time, clock.fps, Math.round(clock.duration * clock.fps));
  return (
    <div className="pbar" aria-label={L.region}>
      <div className="pbar__group">
        <button type="button" className="btn btn--icon" disabled={disabled} onClick={() => clock.skip(-SKIP_S)}
                aria-label={L.back} title={L.backTitle}><IconBack /></button>
        <button type="button" className="btn btn--icon" disabled={disabled} onClick={() => clock.stepFrames(-1)}
                aria-label={L.prevFrame} title={L.prevFrameTitle}><IconFramePrev /></button>
        <button type="button" className="btn btn--play" disabled={disabled} onClick={() => clock.toggle()}
                aria-label={snap.playing ? L.pause : L.play} title={L.playTitle}>
          {snap.playing ? <IconPause size={20} /> : <IconPlay size={20} />}
        </button>
        <button type="button" className="btn btn--icon" disabled={disabled} onClick={() => clock.stepFrames(1)}
                aria-label={L.nextFrame} title={L.nextFrameTitle}><IconFrameNext /></button>
        <button type="button" className="btn btn--icon" disabled={disabled} onClick={() => clock.skip(SKIP_S)}
                aria-label={L.forward} title={L.forwardTitle}><IconForward /></button>
        <span className="pbar__time num" aria-live="off">
          {formatClock(snap.time, true)} <span className="pbar__dur">/ {formatClock(clock.duration, true)}</span>
        </span>
        <span className="pbar__frame num">{L.frame} {disabled ? UI_LABELS.noValue : frame.toLocaleString("tr-TR")}</span>
        {syncNote && <span className="tag tag--amber" title={syncNote}>{L.fallbackSync}</span>}
        <label className="pbar__rate">
          <span className="sr-only">{L.rate}</span>
          <select value={snap.rate} disabled={disabled} onChange={(e) => clock.setRate(Number(e.target.value))}>
            {RATES.map((r) => <option key={r} value={r}>{r.toLocaleString("tr-TR")}×</option>)}
          </select>
        </label>
      </div>
      <div className="pbar__group pbar__layers" role="group" aria-label={L.layers}>
        {LAYER_KEYS.filter(({ key }) => !layerKeys || layerKeys.includes(key)).map(({ key, shortcut }) => (
          <button key={key} type="button" className="toggle" aria-pressed={layers[key]} disabled={disabled}
                  title={L.layerTitle(L.layer[key], shortcut)}
                  onClick={() => onLayers({ ...layers, [key]: !layers[key] })}>
            <span className="toggle__dot" aria-hidden="true" />{L.layer[key]}
          </button>
        ))}
        {extra}
      </div>
    </div>
  );
}
