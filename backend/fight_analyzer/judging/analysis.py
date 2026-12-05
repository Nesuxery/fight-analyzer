"""The judging engine on an analysis: the one place that builds its Case (the API, the export
and the command line alike) and the in-memory result cache of GET /jobs/{id}/judging.

The engine reads the effective analysis (features.prepare: the user's corrections applied, the
excluded parts in effect), the rounds in effect (Job.rounds) with their round features, the bout
format, the user's ending and point deductions, and the tracking quality of every round. The
result depends on nothing else, so it is cached by those inputs: the events and corrections keys,
the features and engine versions, the rounds, bout, ending, deductions and excluded parts, the
tracking key, the weights (version, seed, every value) and the settings. A bout takes well under a
second from the cached round features (60-90 ms on the sample recordings); a cache hit reads no
identity arrays at all.
"""

from __future__ import annotations

from collections import OrderedDict
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict

import numpy as np

from fight_analyzer import features as features_mod
from fight_analyzer.config import FeatureSettings, MotionSettings, Settings
from fight_analyzer.contracts import (
    BoutConfig,
    DataOrigin,
    FeatureReport,
    JudgingResult,
    MatchEnding,
    MatchSetup,
    RoundSegment,
    ScopeKind,
    TrackQuality,
)
from fight_analyzer.fsutil import cache_key
from fight_analyzer.tracking import quality as quality_mod

from . import weights as weights_mod
from .engine import ENGINE_VERSION, Case, RoundSlot, judge
from .weights import Weights

CACHE_SIZE = 32
_cache: OrderedDict[str, JudgingResult] = OrderedDict()
IdentArrays = Mapping[str, np.ndarray]


def windows(rounds: Sequence[RoundSegment]) -> list[features_mod.Window]:
    return [(r.index, r.start_frame, r.end_frame) for r in rounds]


def track_by_round(ident: IdentArrays | None, rounds: Sequence[RoundSegment], inp: features_mod.Inputs
                   ) -> dict[int, list[TrackQuality]]:
    """Tracking quality of both fighters in every round (fight time only), as GET
    /tracking/quality gives it; empty for identities made before the data-quality arrays."""
    if ident is None or "quality" not in ident or "change" not in ident:
        return {}
    n = int(ident["state"].shape[0])
    excluded = quality_mod.excluded_mask(inp.segments, n)
    return {r.index: quality_mod.summarize(ident["state"], ident["quality"], ident["change"], r.start_frame,
                                           min(r.end_frame, n - 1), inp.fps, excluded)
            for r in rounds if r.start_frame < n}


def case_of(job_id: str, inp: features_mod.Inputs, rounds: Sequence[RoundSegment], bout: BoutConfig,
            match: MatchSetup | None, f: FeatureSettings, ms: MotionSettings, *,
            report: FeatureReport | None = None, track: Mapping[int, Sequence[TrackQuality]] | None = None) -> Case:
    """The engine's Case: every round in effect with its features (from `report` when the caller
    already has it, else from features.report, which keeps them in memory), the ending and the
    deductions the user entered."""
    rep = report if report is not None else features_mod.report(job_id, inp, windows(rounds), f, ms)
    feats = {sc.round: sc for sc in rep.scopes if sc.scope == ScopeKind.round}
    slots = tuple(RoundSlot(r, feats[r.index]) for r in rounds if r.index in feats)
    return Case(job_id=job_id, data_origin=DataOrigin.measured, inp=inp, rounds=slots, bout=bout,
                ending=match.ending if match is not None else MatchEnding(),
                deductions=tuple(match.deductions) if match is not None else (), track=dict(track or {}))


def result_key(job_id: str, inp: features_mod.Inputs, rounds: Sequence[RoundSegment], bout: BoutConfig,
               match: MatchSetup | None, tracking_key: str | None, w: Weights, f: FeatureSettings,
               ms: MotionSettings) -> str:
    """Everything the result depends on (names are not: the result names corners only)."""
    ending = match.ending if match is not None else MatchEnding()
    return cache_key({
        "engine": ENGINE_VERSION, "features": features_mod.FEATURES_VERSION, "job": job_id,
        "events_key": inp.events_key, "corrections_key": inp.corrections_key, "fps": inp.fps,
        "frames": inp.frame_count, "rounds": [r.model_dump(mode="json") for r in rounds],
        "bout": bout.model_dump(mode="json", exclude={"names"}), "ending": ending.model_dump(mode="json"),
        "deductions": [d.model_dump(mode="json") for d in (match.deductions if match is not None else [])],
        "segments": [x.model_dump(mode="json") for x in inp.segments], "tracking": tracking_key,
        "weights": w.model_dump(mode="json"), "settings": {"features": asdict(f), "motion": asdict(ms)}})


def judge_analysis(job_id: str, inp: features_mod.Inputs, rounds: Sequence[RoundSegment], bout: BoutConfig,
                   match: MatchSetup | None, settings: Settings, *, tracking_key: str | None = None,
                   ident: Callable[[], IdentArrays | None] | None = None,
                   report: FeatureReport | None = None) -> JudgingResult:
    """The judging result of an analysis, from memory when none of its inputs changed. `ident`
    loads the identity arrays (tracking quality per round) only when the result is computed."""
    w = weights_mod.load(settings.judging.weights_file)
    key = result_key(job_id, inp, rounds, bout, match, tracking_key, w, settings.features, settings.motion)
    hit = _cache.get(key)
    if hit is not None:
        _cache.move_to_end(key)
        return hit
    track = track_by_round(ident() if ident is not None else None, rounds, inp)
    case = case_of(job_id, inp, rounds, bout, match, settings.features, settings.motion, report=report, track=track)
    result = judge(case, w, settings.features)
    _cache[key] = result
    while len(_cache) > CACHE_SIZE:
        _cache.popitem(last=False)
    return result
