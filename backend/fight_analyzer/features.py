"""Round features (v2 Bölüm 3.5) for any stretch of the bout, and the round table.

    python -m fight_analyzer.features <job_id>     # round table of an analysis (FA_DATA_DIR)

What the judging engine (Bölüm 4) reads: per fighter strikes (significant ones by target
zone), the damage he caused, grappling, dominance and duration, the last-resort criteria,
how well the camera saw him, and data quality; per stretch the grappling phases and the
events of uncertain attribution, which belong to nobody. Measurements only, no scores.

Everything comes from the cached analysis with the user's corrections applied
(`prepare`: corrections.apply, then the output drops of the rounds in effect), the same
effective event list as the counts, the momentum and the scorecards. Computed at request
time, because rounds, excluded parts and corrections change without processing again.
Results are kept in memory by their inputs: a stretch whose events, damage signals,
excluded parts and frames did not change is not computed again, so a correction makes
only its round (and the whole bout) be computed anew.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
import time
from collections import OrderedDict
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field, replace

import numpy as np

from fight_analyzer import corrections as corrections_mod
from fight_analyzer.config import FeatureSettings, MotionSettings
from fight_analyzer.contracts import (
    CorrectionState,
    DamageFeatures,
    DamageKind,
    DamageSignal,
    DamageType,
    DataOrigin,
    DominanceFeatures,
    EventCorrection,
    EventType,
    EvidenceSignal,
    ExcludedSegment,
    FeatureReport,
    FighterFeatures,
    FighterId,
    FighterQuality,
    FightEvent,
    GrapplingFeatures,
    LastResortFeatures,
    PhaseTimes,
    RoundFeatures,
    ScopeKind,
    ScopeQuality,
    ScoredValue,
    StrikeFeatures,
    StrikeOutcome,
    SubmissionFeature,
    TargetZone,
    UnattributedFeatures,
    VisibilityFeatures,
    ZoneStrikes,
)
from fight_analyzer.fsutil import cache_key
from fight_analyzer.motion import damage as damage_mod
from fight_analyzer.motion import dominance as dominance_mod
from fight_analyzer.motion import grappling as grappling_mod
from fight_analyzer.motion.store import EventsData

FEATURES_VERSION = 1
FIGHTERS = (FighterId.fighter_a, FighterId.fighter_b)
STRIKES = frozenset({EventType.punch, EventType.kick, EventType.knee, EventType.elbow, EventType.ground_strike})
ZONES = (TargetZone.head, TargetZone.body, TargetZone.leg)
CACHE_SIZE = 256
_cache: OrderedDict[str, RoundFeatures] = OrderedDict()
Window = tuple[int, int, int]  # (round number, first frame, last frame)


@dataclass
class Inputs:
    """The effective analysis of one job: what every stretch is computed from."""

    events: list[FightEvent]  # corrections applied, deleted ones left out
    listed: list[FightEvent]  # the deleted ones too (to count corrections in a stretch)
    damage: list[DamageSignal]  # corrections applied, output drops of the rounds in effect
    frames: dict[str, np.ndarray]  # per-frame grappling arrays following the control corrections
    signals: dict[str, np.ndarray]
    sample_hz: float
    fps: float
    frame_count: int
    segments: list[ExcludedSegment]
    events_key: str  # the cached events the signals and frames belong to
    corrections_key: str
    states: list[CorrectionState] = field(default_factory=list)  # every correction and what it applies to


def prepare(data: EventsData, corrections: Sequence[EventCorrection], *, fps: float, frame_count: int,
            segments: Sequence[ExcludedSegment], windows: Sequence[Window], sample_hz: float, f: FeatureSettings,
            events_key: str) -> Inputs:
    """The corrections applied to the cached events, then the output drops of the rounds in effect
    (they depend on the corrected events): the one effective analysis the API, the export and the
    round table use."""
    eff = corrections_mod.apply(data.events, data.damage, corrections, fps, frame_count, data.frames)
    damage = damage_mod.with_output_drop(eff.events, eff.damage, data.signals, sample_hz, windows, segments, fps, f)
    return Inputs(events=eff.events, listed=eff.listed, damage=damage, frames=eff.frames, signals=data.signals,
                  sample_hz=sample_hz, fps=fps, frame_count=frame_count, segments=list(segments),
                  events_key=events_key, corrections_key=eff.key, states=eff.states)


def _frame(e: FightEvent) -> int:
    return e.peak_frame if e.peak_frame is not None else e.start_frame


# signal times are stored rounded to 0.1 ms: a signal that ends at the end of a stretch may read up to
# half of that later
_TIME_ROUNDING_MS = 0.05


def ended_by(d: DamageSignal, end_ms: float) -> bool:
    """The damage signal is over by `end_ms` (a lasting one, e.g. an output drop, once it ended)."""
    return (d.end_ms if d.end_ms is not None else d.time_ms) <= end_ms + _TIME_ROUNDING_MS


def known_by(inp: Inputs, last: int) -> Inputs:
    """The analysis as it is known at frame `last` (the live round card, v2 Bölüm 5): events that
    ended by then and damage signals that ended by then. A stretch of ground control counts for
    its part so far (as at the edge of any scope); the per-frame grappling states are the cached
    ones. The output drops come from `prepare`, which the live estimate calls with the round cut
    at the same frame."""
    end_ms = (last + 1) * 1000 / inp.fps

    def known(e: FightEvent) -> bool:
        return e.type == EventType.ground_control or e.end_frame <= last

    return replace(inp, events=[e for e in inp.events if known(e)], listed=[e for e in inp.listed if known(e)],
                   damage=[d for d in inp.damage if ended_by(d, end_ms)])


def live_mask(segments: Sequence[ExcludedSegment], first: int, last: int) -> np.ndarray:
    """Frames first..last (inclusive) that are fight time: outside every excluded part."""
    out = np.ones(max(0, last - first + 1), bool)
    for x in segments:
        a, b = max(first, x.start_frame), min(last, x.end_frame)
        if a <= b:
            out[a - first:b - first + 1] = False
    return out


def _share(part: float, whole: float) -> float | None:
    return round(part / whole, 3) if whole > 0 else None


def _key(inp: Inputs, kind: ScopeKind, rnd: int | None, first: int, last: int, f: FeatureSettings,
         ms: MotionSettings, known_only: bool = False) -> str:
    """Everything a stretch's features depend on: the events, damage signals and excluded parts that
    touch it, its frames, the cached signals and the settings."""
    h = hashlib.sha256()
    for e in inp.listed:
        if e.end_frame >= first and e.start_frame <= last:
            h.update(e.model_dump_json().encode())
    for d in inp.damage:
        if first <= d.frame <= last:
            h.update(d.model_dump_json().encode())
    return cache_key({"version": FEATURES_VERSION, "events_key": inp.events_key, "kind": kind.value, "round": rnd,
                      "known_only": known_only, "first": first, "last": last, "fps": inp.fps, "content": h.hexdigest(),
                      "segments": [[max(first, x.start_frame), min(last, x.end_frame)] for x in inp.segments
                                   if x.end_frame >= first and x.start_frame <= last],
                      "features": asdict(f), "motion": asdict(ms)})


def scope(inp: Inputs, kind: ScopeKind, first: int, last: int, f: FeatureSettings, ms: MotionSettings,
          rnd: int | None = None, *, known_only: bool = False) -> RoundFeatures:
    """Features of frames first..last (inclusive), from memory when nothing they depend on changed.
    `known_only`: only what is known at `last` (known_by), for a round still going on there."""
    started = time.perf_counter()
    last = min(last, inp.frame_count - 1)
    first = max(0, min(first, last))
    if known_only:
        inp = known_by(inp, last)
    key = _key(inp, kind, rnd, first, last, f, ms, known_only)
    hit = _cache.get(key)
    if hit is not None:
        _cache.move_to_end(key)
        return hit.model_copy(update={"cache_hit": True,
                                      "compute_ms": round((time.perf_counter() - started) * 1000, 2)})
    out = _compute(inp, kind, first, last, f, ms, rnd)
    out.compute_ms = round((time.perf_counter() - started) * 1000, 2)
    if known_only:  # a live card's stretch: kept by the live card's own cache, not here
        return out
    _cache[key] = out
    while len(_cache) > CACHE_SIZE:
        _cache.popitem(last=False)
    return out


def _compute(inp: Inputs, kind: ScopeKind, first: int, last: int, f: FeatureSettings, ms: MotionSettings,
             rnd: int | None) -> RoundFeatures:
    fps = inp.fps
    live = live_mask(inp.segments, first, last)
    fight_s = float(live.sum()) / fps
    end_ms = (last + 1) * 1000 / fps

    def inside(frame: int) -> bool:
        return first <= frame <= last and bool(live[frame - first])

    scoped = [e for e in inp.events if e.type != EventType.hidden_grappling and inside(_frame(e))]
    counted = [e for e in scoped if e.actor is not None and not e.attribution_uncertain]
    unattributed = [e for e in scoped if e.actor is not None and e.attribution_uncertain]
    # a lasting signal (output drop) is known once it ended: not yet at a playback moment inside it
    damage = [d for d in inp.damage if inside(d.frame) and not d.attribution_uncertain
              and (kind != ScopeKind.until or ended_by(d, end_ms))]
    dangers = {d.linked_event_id: d.severity for d in inp.damage if d.type == DamageType.submission_danger}
    doms = dominance_mod.measure(inp.events, inp.frames, inp.signals, inp.sample_hz, first, last, inp.segments, fps,
                                 f, ms)

    # per-frame helpers: measured samples (10 Hz) and the grappling states of the stretch
    t = np.arange(first, last + 1) / fps
    k = np.clip(np.floor(t * inp.sample_hz + 1e-9).astype(np.int64), 0,
                max(0, np.asarray(inp.signals["valid"]).shape[-1] - 1))
    valid = np.asarray(inp.signals["valid"], bool)[:, k] & live
    state = np.asarray(inp.frames["grappling"])[first:last + 1] if "grappling" in inp.frames else None
    clinch_by = np.asarray(inp.frames["clinch_by"])[first:last + 1] if "clinch_by" in inp.frames else None

    fighters = []
    for i, fid in enumerate(FIGHTERS):
        mine = [e for e in counted if e.actor == fid]
        strikes = [e for e in mine if e.type in STRIKES]
        landed = [e for e in strikes if e.outcome == StrikeOutcome.landed]
        sig = [e for e in strikes if e.significant]
        sig_landed = [e for e in sig if e.outcome == StrikeOutcome.landed]
        zones = [ZoneStrikes(zone=z, attempts=sum(e.target_zone == z for e in sig),
                             landed=sum(e.target_zone == z for e in sig_landed)) for z in ZONES]
        if any(e.target_zone is None for e in sig):
            zones.append(ZoneStrikes(zone=None, attempts=sum(e.target_zone is None for e in sig),
                                     landed=sum(e.target_zone is None for e in sig_landed)))
        outcomes = [e.outcome or StrikeOutcome.unknown for e in strikes]
        strike = StrikeFeatures(
            attempts=len(strikes), landed=len(landed), blocked=outcomes.count(StrikeOutcome.blocked),
            missed=outcomes.count(StrikeOutcome.missed), unknown=outcomes.count(StrikeOutcome.unknown),
            accuracy=_share(len(landed), len(strikes)), significant_attempts=len(sig),
            significant_landed=len(sig_landed), significant_accuracy=_share(len(sig_landed), len(sig)),
            significant_by_zone=zones, knockdowns=sum(e.type == EventType.knockdown for e in mine))

        dealt = [d for d in damage if d.by_fighter == fid]
        by_type: dict[str, int] = {}
        for d in dealt:
            by_type[d.type.value] = by_type.get(d.type.value, 0) + 1
        harm = DamageFeatures(
            immediate_score=round(sum(d.severity * d.confidence for d in dealt if d.kind == DamageKind.immediate), 3),
            cumulative_score=round(sum(d.severity * d.confidence for d in dealt if d.kind == DamageKind.cumulative), 3),
            by_type=by_type, signal_ids=[d.signal_id for d in dealt])

        takedowns = [e for e in mine if e.type == EventType.takedown]
        control = 0
        for e in inp.events:  # a stretch on top that began before the scope counts for its part inside
            if e.type == EventType.ground_control and e.actor == fid and not e.attribution_uncertain:
                a, b = max(first, e.start_frame), min(last, e.end_frame)
                if a <= b:
                    control += int(live[a - first:b - first + 1].sum())
        clinch = (int(((state == grappling_mod.CLINCH) & (clinch_by == i) & live).sum())
                  if state is not None and clinch_by is not None else 0)
        dom = doms[i]
        grappling = GrapplingFeatures(
            takedowns=len(takedowns), brief_takedowns=sum(bool(e.brief) for e in takedowns),
            takedown_attempts=len(takedowns) + sum(e.type == EventType.takedown_attempt for e in mine),
            control_s=round(control / fps, 2), clinch_control_s=round(clinch / fps, 2),
            active_control_s=round(dom.components.get("active_control_s", 0.0), 2),
            submission_attempts=[SubmissionFeature(event_id=e.event_id, time_s=round(_frame(e) / fps, 2),
                                                   confidence=e.confidence, danger=dangers.get(e.event_id))
                                 for e in mine if e.type == EventType.submission_attempt],
            reversals=sum(e.type == EventType.reversal for e in mine),
            get_ups=sum(e.type == EventType.get_up for e in mine))

        def scored(x: dominance_mod.Scored) -> ScoredValue:
            return ScoredValue(value=x.value, confidence=x.confidence)

        measured_s = float(valid[i].sum()) / fps
        fighters.append(FighterFeatures(
            fighter_id=fid, strikes=strike, damage=harm, grappling=grappling,
            dominance=DominanceFeatures(one_sided_s=scored(dom.one_sided_s), offensive_pace=scored(dom.offensive_pace),
                                        effective_time_share=scored(dom.effective_time_share)),
            last_resort=LastResortFeatures(aggressiveness=scored(dom.aggressiveness),
                                           area_control=scored(dom.area_control), components=dict(dom.components),
                                           not_measured=list(dom.not_measured)),
            visibility=_visibility(inp, i, k, valid[i]),
            quality=FighterQuality(
                measured_s=round(measured_s, 2), measured_share=_share(measured_s, fight_s),
                mean_event_confidence=round(float(np.mean([e.confidence for e in mine])), 3) if mine else None,
                events=len(mine), unattributed_events=sum(e.actor == fid for e in unattributed))))

    phases = None
    if state is not None:
        frame_s = np.where(live, 1.0 / fps, 0.0)
        hidden = np.asarray(inp.frames["grappling_hidden"])[first:last + 1] if "grappling_hidden" in inp.frames else None
        phases = PhaseTimes(**grappling_mod.phase_seconds(state, frame_s, hidden))
    with_actor = len(counted) + len(unattributed)
    touched = {c for e in inp.listed if inside(_frame(e)) for c in e.corrections}
    touched |= {c for d in inp.damage if inside(d.frame) for c in d.corrections}
    return RoundFeatures(
        scope=kind, round=rnd, start_frame=first, end_frame=last, fight_s=round(fight_s, 2),
        excluded_s=round(float((~live).sum()) / fps, 2), phases=phases, fighters=fighters,
        unattributed=UnattributedFeatures(
            events=len(unattributed), strikes=sum(e.type in STRIKES for e in unattributed),
            landed=sum(e.type in STRIKES and e.outcome == StrikeOutcome.landed for e in unattributed),
            inferred_only=sum(EvidenceSignal.identity_inferred in e.evidence for e in unattributed)),
        quality=ScopeQuality(
            measured_share=_share(float((valid[0] & valid[1]).sum()), float(live.sum())),
            mean_event_confidence=round(float(np.mean([e.confidence for e in counted])), 3) if counted else None,
            unattributed_share=_share(len(unattributed), with_actor)),
        corrections=len(touched), cache_hit=False, compute_ms=0.0)


def _visibility(inp: Inputs, i: int, k: np.ndarray, valid: np.ndarray) -> VisibilityFeatures:
    """Back to the camera and wrists measured, over his measured frames of the stretch."""
    sig = inp.signals
    if "facing_away" not in sig or not valid.any():
        return VisibilityFeatures(facing_away_share=None, wrists_measured_share=None)
    away = np.asarray(sig["facing_away"])[i, k][valid]
    away = away[away >= 0]
    wrists = np.asarray(sig["wrists_measured"], np.float64)[i, k][valid]
    wrists = wrists[np.isfinite(wrists)]
    return VisibilityFeatures(facing_away_share=round(float(away.mean()), 3) if away.size else None,
                              wrists_measured_share=round(float(wrists.mean()), 3) if wrists.size else None)


def report(job_id: str, inp: Inputs, rounds: Sequence[Window], f: FeatureSettings, ms: MotionSettings,
           until_frame: int | None = None) -> FeatureReport:
    """The whole bout, every round in effect and, with `until_frame`, the stretch up to it."""
    last = inp.frame_count - 1
    scopes = [scope(inp, ScopeKind.bout, 0, last, f, ms)]
    scopes += [scope(inp, ScopeKind.round, a, min(b, last), f, ms, rnd=n) for n, a, b in rounds if a <= last]
    if until_frame is not None:
        scopes.append(scope(inp, ScopeKind.until, 0, min(until_frame, last), f, ms))
    return FeatureReport(job_id=job_id, data_origin=DataOrigin.measured, features_version=FEATURES_VERSION,
                         corrections_key=inp.corrections_key, fps=inp.fps, scopes=scopes)


# ---- round table (python -m fight_analyzer.features <job_id>) ----------------------------

def table(rep: FeatureReport, names: dict[FighterId, str]) -> str:
    """Per round and fighter: significant strikes landed / attempted, knockdowns, takedowns
    landed / attempted and control time. Bölüm 6 compares it with the official statistics."""
    def clock(s: float) -> str:
        return f"{int(s // 60)}:{int(round(s % 60)):02d}"

    head = f"{'Kapsam':<10}{'Dövüşçü':<24}{'Önemli vuruş':>14}{'KD':>5}{'TD':>8}{'Kontrol':>9}{'Belirsiz':>10}"
    lines = [head, "-" * len(head)]
    for sc in rep.scopes:
        label = {ScopeKind.bout: "Tüm maç", ScopeKind.until: "Şu ana"}.get(sc.scope, f"R{sc.round}")
        for n, fx in enumerate(sc.fighters):
            s, g = fx.strikes, fx.grappling
            lines.append(f"{label if n == 0 else '':<10}{names.get(fx.fighter_id, fx.fighter_id.value)[:23]:<24}"
                         f"{f'{s.significant_landed}/{s.significant_attempts}':>14}{s.knockdowns:>5}"
                         f"{f'{g.takedowns}/{g.takedown_attempts}':>8}{clock(g.control_s):>9}"
                         f"{sc.unattributed.events if n == 0 else '':>10}")
    lines.append("")
    lines.append("Önemli vuruş: isabet / deneme (tahmini sonuç; 'belirsiz' sonuç isabet sayılmaz). KD: knockdown "
                 "(olası olanlar dahil). TD: takedown isabet / deneme. Kontrol: yerde üstte. Belirsiz: kime ait "
                 "olduğu belirsiz olaylar (hiçbir dövüşçüye sayılmaz). AI tahminidir; resmi istatistik değildir.")
    times = ", ".join(f"{'R' + str(sc.round) if sc.round else sc.scope.value} {sc.compute_ms:.0f} ms" for sc in rep.scopes)
    lines.append(f"Hesap süresi: {times}")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    from fight_analyzer.config import load_settings
    from fight_analyzer.jobs.store import JobStore
    from fight_analyzer.motion import store as motion_store
    from fight_analyzer.pipeline import scoring as scoring_stage

    parser = argparse.ArgumentParser(prog="python -m fight_analyzer.features", description=__doc__.split("\n\n")[0])
    parser.add_argument("job_id", help="analysis id (data dir: FA_DATA_DIR)")
    args = parser.parse_args(argv)
    settings = load_settings()
    store = JobStore(settings.db_path)
    store.initialize()  # the corrections table comes with the API's migration; an older data dir gets it here
    job = store.get_job(args.job_id)
    if job is None or job.outputs.events is None or job.outputs.analysis_video is None:
        print("Analiz ya da olay sonuçları bulunamadı.", file=sys.stderr)
        return 1
    data = motion_store.read_events(settings.cache_dir, job.outputs.events.cache_key)
    if data is None:
        print("Olay sonuçları önbellekte yok; analizi yeniden işleyin.", file=sys.stderr)
        return 1
    video = job.outputs.analysis_video.video
    segments = job.outputs.scoring.exclusions if job.outputs.scoring else scoring_stage.excluded_parts(job)
    windows = [(r.index, r.start_frame, r.end_frame) for r in job.rounds]
    inp = prepare(data, store.list_corrections(job.job_id), fps=video.fps, frame_count=video.frame_count,
                  segments=segments, windows=windows, sample_hz=settings.motion.sample_hz, f=settings.features,
                  events_key=job.outputs.events.cache_key)
    rep = report(job.job_id, inp, windows, settings.features, settings.motion)
    print(table(rep, {f.fighter_id: f.display_name for f in job.fighters}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
