"""The live round card (v2 Bölüm 5): the round at the playback moment as the cards would score it
from what is known by then.

    live_round(job_id, inputs, rounds, bout, match, settings, frame) -> LiveRound

Inside a round the round is cut at the frame and scored as a round still going on ('partial':
level is possible, as for a round that did not run its course). Nothing after the frame is read:
the analysis is prepared with the round cut there (the output drop compares only the part so
far), and only events and damage signals that ended by the frame count (features.known_by). On
deductions, the Monte Carlo seed are those of GET /judging, so the cards and their confidence are
that round's exactly (its data quality carries no tracking summary: the "Veri kalitesi" tab has it).
A round the cards do not list (after the round a finish was entered for, or beyond the scheduled
rounds) gets no estimate. Between rounds there is nothing to estimate; the card of the round that
ended is in GET /judging.

The same engine, weights and settings as the cards; one round takes some tens of milliseconds
(the analysis prepared again, one round's features, the three judges and the Monte Carlo). Kept
in memory by its inputs and the frame. Momentum is not read.
"""

from __future__ import annotations

from collections import OrderedDict
from collections.abc import Callable, Sequence

from fight_analyzer import features as features_mod
from fight_analyzer.config import Settings
from fight_analyzer.contracts import (
    FINISHES,
    BoutConfig,
    DataOrigin,
    FinishMethod,
    LivePhase,
    LiveRound,
    LiveThresholds,
    MatchEnding,
    MatchSetup,
    RoundSegment,
    RoundStatus,
    ScopeKind,
)

from . import weights as weights_mod
from .analysis import result_key
from .engine import Case, RoundSlot, judge_round, round_status
from .weights import Weights

CACHE_SIZE = 64
_cache: OrderedDict[str, LiveRound] = OrderedDict()
Prepare = Callable[[Sequence[features_mod.Window]], features_mod.Inputs]


def thresholds(w: Weights) -> LiveThresholds:
    t = w.ten_eight
    return LiveThresholds(damage_immediate=t.immediate, damage_cumulative=t.cumulative, dominance=t.dominance,
                          time_share=t.dominance_time_share)


def locate(rounds: Sequence[RoundSegment], frame: int) -> tuple[LivePhase, RoundSegment | None]:
    """Where `frame` is: inside a round, before the first, between two, after the last."""
    ordered = sorted(rounds, key=lambda r: r.start_frame)
    if not ordered:
        return LivePhase.no_rounds, None
    for r in ordered:
        if r.start_frame <= frame <= r.end_frame:
            return LivePhase.round, r
    if frame < ordered[0].start_frame:
        return LivePhase.before, ordered[0]
    ended = [r for r in ordered if r.end_frame < frame]
    later = any(r.start_frame > frame for r in ordered)
    return (LivePhase.between if later else LivePhase.after), ended[-1]


def live_round(job_id: str, prepare: Prepare, rounds: Sequence[RoundSegment], bout: BoutConfig,
               match: MatchSetup | None, settings: Settings, frame: int) -> LiveRound:
    """The round at `frame` (see the module). `prepare(windows)` gives the effective analysis
    (features.prepare) with the output drops of those round windows."""
    w = weights_mod.load(settings.judging.weights_file)
    f, ms = settings.features, settings.motion
    phase, seg = locate(rounds, frame)
    base = dict(job_id=job_id, data_origin=DataOrigin.measured, frame=frame, phase=phase, thresholds=thresholds(w))
    if phase != LivePhase.round or seg is None:
        return LiveRound(**base, round=seg.index if seg else None, start_frame=seg.start_frame if seg else None,
                         end_frame=seg.end_frame if seg else None, until_frame=None, ongoing=False, fight_s=None,
                         judged=None)

    ending = match.ending if match is not None else MatchEnding()
    stopped = (ending.method in FINISHES or ending.method in (FinishMethod.no_contest, FinishMethod.accidental_foul)) \
        and ending.round is not None and seg.index > ending.round
    if seg.index > bout.scheduled_rounds or stopped:  # not on the cards (engine.judge lists rounds up to the stop)
        return LiveRound(**base, round=seg.index, start_frame=seg.start_frame, end_frame=seg.end_frame,
                         until_frame=None, ongoing=False, fight_s=None, judged=None)
    until = min(frame, seg.end_frame)
    inp = prepare([(seg.index, seg.start_frame, until)])
    # a round marked past the end of the video ends with the video, as the cards score it
    ongoing = until < min(seg.end_frame, inp.frame_count - 1)
    key = result_key(job_id, inp, rounds, bout, match, None, w, f, ms) + f":live:{seg.index}:{until}"
    hit = _cache.get(key)
    if hit is not None:
        _cache.move_to_end(key)
        return hit.model_copy(update={"frame": frame})

    rf = features_mod.scope(inp, ScopeKind.round, seg.start_frame, until, f, ms, rnd=seg.index, known_only=ongoing)
    cut = seg.model_copy(update={"end_frame": until, "video_end_s": (until + 1) / inp.fps}) if ongoing else seg
    slot = RoundSlot(cut, rf)
    case = Case(job_id=job_id, data_origin=DataOrigin.measured,
                inp=features_mod.known_by(inp, until) if ongoing else inp, rounds=(slot,), bout=bout, ending=ending,
                deductions=tuple(match.deductions) if match is not None else ())
    status = round_status(slot, {r.index for r in rounds}, ending)
    if ongoing and status != RoundStatus.excluded:
        status = RoundStatus.partial  # still going on: what is known so far, level possible
    judged = judge_round(case, slot, w, f, status=status)
    out = LiveRound(**base, round=seg.index, start_frame=seg.start_frame, end_frame=seg.end_frame, until_frame=until,
                    ongoing=ongoing, fight_s=rf.fight_s, judged=judged)
    _cache[key] = out
    while len(_cache) > CACHE_SIZE:
        _cache.popitem(last=False)
    return out
