"""Finish suggestion (v2 Bölüm 4.5): what the recording says about how the bout ended.

A suggestion is never applied as fact: the interface asks "Bitiş tespit edildi: R2 3:32, KO/TKO.
Onayla / Düzelt" and only the user's answer (MatchEnding) is a finish. Built from signals that
exist (the result graphic is not read; OCR of it is future work):

- the last round in the recording ended before its length and no round follows, or a complete
  round is the last one although the scheduled rounds are not done (stopped between rounds);
- the broadcast shows no fight afterwards (post-fight part with the scorebug gone or the clock
  stopped), the video goes on long enough without fighting, the scorebug clock was read stopped
  with time left;
- shortly before the stop: a (possible) knockdown, heavy head strikes or a wobble (KO/TKO), a
  submission attempt or submission danger (submission). These also name the winner; without
  them the way it ended and the winner stay unknown.

The time comes from the scorebug clock (round length - seconds left), otherwise from the round's
fight time in the video. Events of uncertain attribution never name a winner.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from fight_analyzer import features as features_mod
from fight_analyzer.contracts import (
    BoutConfig,
    Corner,
    DamageType,
    EventType,
    ExclusionReason,
    ExclusionSignal,
    FighterId,
    FinishSignal,
    FinishSuggestion,
    RoundSegment,
    RoundSource,
    SuggestedFinish,
    TimeSource,
)

from . import levels
from .weights import Weights

FIGHTERS = (FighterId.fighter_a, FighterId.fighter_b)
CORNERS = (Corner.red, Corner.blue)
BROADCAST_END = frozenset({ExclusionSignal.scorebug_missing, ExclusionSignal.clock_stopped})
HEAVY = frozenset({DamageType.heavy_head_strike, DamageType.wobble})

# method found shortly before the stop, strongest first
KNOCKDOWN, SUBMISSION, DAMAGE = 0, 1, 2


def _post_fight(inp: features_mod.Inputs, last: RoundSegment) -> bool:
    """The broadcast shows no fight right after the round (not just 'outside the rounds')."""
    near = last.end_frame + max(1, round(inp.fps))
    return any(s.reason == ExclusionReason.post_fight and s.start_frame <= near and s.end_frame > last.end_frame
               and BROADCAST_END & set(s.signals) for s in inp.segments)


def _late(inp: features_mod.Inputs, last: RoundSegment, w: Weights) -> tuple[int, int, str] | None:
    """(method, fighter, evidence id) of the strongest sign shortly before the stop."""
    f = w.finish
    lo = last.end_frame - round(f.late_s * inp.fps)
    found: list[tuple[int, int, int, str]] = []  # (method, -frame, fighter, id): strongest, then latest first
    for d in inp.damage:
        if d.attribution_uncertain or not lo <= d.frame <= last.end_frame:
            continue
        i = FIGHTERS.index(d.by_fighter)
        ref = d.linked_event_id or d.signal_id
        if d.type == DamageType.knockdown and (d.user_added or d.confidence >= f.knockdown_min_confidence):
            found.append((KNOCKDOWN, -d.frame, i, ref))
        elif d.type == DamageType.submission_danger:
            found.append((SUBMISSION, -d.frame, i, ref))
        elif d.type in HEAVY and d.severity >= f.damage_min_severity:
            found.append((DAMAGE, -d.frame, i, ref))
    for e in inp.events:
        frame = e.peak_frame if e.peak_frame is not None else e.start_frame
        if e.type == EventType.submission_attempt and e.actor is not None and not e.attribution_uncertain \
                and lo <= frame <= last.end_frame:
            found.append((SUBMISSION, -frame, FIGHTERS.index(e.actor), e.event_id))
    if not found:
        return None
    method, _, fighter, ref = min(found)
    return method, fighter, ref


def suggest(rounds: Sequence[RoundSegment], fight_s: Mapping[int, float], bout: BoutConfig,
            inp: features_mod.Inputs, w: Weights) -> FinishSuggestion | None:
    """The finish the recording points to, or None (it went the distance, or nothing says so)."""
    if not rounds:
        return None
    f = w.finish
    last = max(rounds, key=lambda r: r.index)
    if last.index > bout.scheduled_rounds:
        return None
    signals: list[FinishSignal] = []
    if last.partial:
        signals.append(FinishSignal.round_short)
    elif last.index < bout.scheduled_rounds:
        signals.append(FinishSignal.between_rounds)
    else:
        return None  # the scheduled distance: the cards decide
    clock = (last.partial and last.source == RoundSource.ocr and last.clock_end is not None and last.clock_end > 0)
    post = _post_fight(inp, last)
    continues = (inp.frame_count - 1 - last.end_frame) / inp.fps >= f.continues_s
    late = _late(inp, last, w) if last.partial else None
    if clock:
        signals.append(FinishSignal.clock_stopped)
    if post:
        signals.append(FinishSignal.post_fight)
    if continues:
        signals.append(FinishSignal.recording_continues)
    if not (post or continues or late):
        return None  # the recording just ends: incomplete, not a finish
    confidence = f.base + f.post_fight * post + f.continues * continues + f.clock * clock
    method, winner, evidence = SuggestedFinish.unknown, None, []
    if late is not None:
        kind, fighter, ref = late
        signals.append({KNOCKDOWN: FinishSignal.late_knockdown, SUBMISSION: FinishSignal.late_submission,
                        DAMAGE: FinishSignal.late_damage}[kind])
        method = SuggestedFinish.submission if kind == SUBMISSION else SuggestedFinish.ko_tko
        winner, evidence = CORNERS[fighter], [ref]
        confidence += {KNOCKDOWN: f.knockdown, SUBMISSION: f.submission, DAMAGE: f.damage}[kind]
    if not last.partial:
        time_s, source = bout.round_length_s, TimeSource.round_end
    elif clock:
        time_s, source = bout.round_length_s - float(last.clock_end), TimeSource.clock
    else:
        time_s, source = fight_s.get(last.index, (last.end_frame + 1 - last.start_frame) / inp.fps), TimeSource.video
    confidence = round(min(f.max_confidence, confidence), 3)
    lvl, _ = levels.level(confidence, (), w)
    return FinishSuggestion(round=last.index, time_s=round(max(0.0, time_s), 1), time_source=source, method=method,
                            winner=winner, confidence=confidence, level=lvl, signals=signals,
                            evidence_event_ids=evidence)
