/**
 * Which scope of the round features (v2 Bölüm 3.5, GET /jobs/{id}/features) the "İstatistikler"
 * tab shows, and when the playback scope is asked for again. No texts (Node unit tests import it).
 */
import type { FeatureReport, RoundFeatures } from "../contracts/generated";

export type FeaturePick = { kind: "playhead" } | { kind: "bout" } | { kind: "round"; index: number };

/** The playback moment is asked for at most once a second while playing; on pause or seek at once. */
export function untilFrameFor(frame: number, fps: number, playing: boolean): number {
  return playing ? Math.floor(Math.floor(frame / fps) * fps) : frame;
}

/** The scope of the report the tab shows (null until the report has it). */
export function scopeOf(report: FeatureReport | null, pick: FeaturePick): RoundFeatures | null {
  if (!report) return null;
  if (pick.kind === "playhead") return report.scopes.find((s) => s.scope === "until") ?? null;
  if (pick.kind === "bout") return report.scopes.find((s) => s.scope === "bout") ?? null;
  return report.scopes.find((s) => s.scope === "round" && s.round === pick.index) ?? null;
}
