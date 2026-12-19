"""The user's corrections applied on top of the detected events: the one place where the
effective event list is made (v2 Bölüm 3.6).

The counts (side panels, MP4 and CSV), the round features, the AI scorecards, the momentum
and the exports all read `apply(...).events`; the event list shows `apply(...).listed`,
which also keeps the deleted events (with `deleted`). The cached detection is never
changed: corrections live in their own table (jobs/store.py) and are applied each time,
which takes a few milliseconds.

Rules:
- A correction finds its event by id; when the id is gone (the analysis was processed
  again) by the same type and fighter within `MATCH_TOLERANCE_S` of its frame. Without a
  match it is kept as "unmatched" and changes nothing.
- delete: the event is counted nowhere. Damage signals that come from it go with it.
- owner: actor = the user's fighter, target = the other one, attribution certain. An
  event of uncertain attribution ("Kime ait belirsiz") is counted for that fighter from
  then on. Damage signals that come from it follow the new owner.
- outcome: a strike's outcome and / or target zone. Damage signals that need a landed
  strike (heavy head strike, wobble, forced retreat) go when it is no longer landed; a
  strike set to landed gets none (no measured reaction behind it).
- add: a new event at the user's frame, confidence 1, `user_added` ("Kullanıcı ekledi"). An added
  knockdown also gets its knockdown damage signal.
- visible_injury: a cumulative damage signal on the injured fighter (never detected).
- Control on the ground follows the corrected ground-control events in the per-frame
  grappling states too (dominance, area and active control read them).
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np

from fight_analyzer.config import CorrectionSettings
from fight_analyzer.contracts import (
    CorrectionKind,
    CorrectionState,
    CorrectionStatus,
    DamageKind,
    DamageSignal,
    DamageType,
    DataOrigin,
    DetectedValues,
    EventCorrection,
    EventRef,
    EventType,
    FightEvent,
    FighterId,
    FightPhase,
    StrikeOutcome,
)
from fight_analyzer.contracts.corrections import STRIKE_TYPES
from fight_analyzer.contracts.fighters import other_fighter, swap_fighter_ids
from fight_analyzer.motion import grappling as grappling_mod

MATCH_TOLERANCE_S = 0.35  # a corrected event found again after processing: same type and fighter, this close
_SEVERITY = CorrectionSettings()  # config.py; the same values as before (v2 Bölüm 6)
INJURY_SEVERITY = _SEVERITY.visible_injury_severity
KNOCKDOWN_SEVERITY = _SEVERITY.knockdown_severity
NEEDS_LANDED = frozenset({DamageType.heavy_head_strike, DamageType.wobble, DamageType.forced_retreat})


@dataclass
class Effective:
    events: list[FightEvent]  # counted and scored: the deleted ones left out, time order
    listed: list[FightEvent]  # for the event list: the deleted ones too
    damage: list[DamageSignal]
    frames: dict[str, np.ndarray]  # per-frame arrays with the grappling states following the control corrections
    states: list[CorrectionState] = field(default_factory=list)
    key: str = ""


def event_frame(e: FightEvent) -> int:
    return e.peak_frame if e.peak_frame is not None else e.start_frame


def ref_of(e: FightEvent) -> EventRef:
    """The reference a correction keeps of a detected event (its detected owner)."""
    actor = e.detected.actor if e.detected is not None else e.actor
    return EventRef(event_id=e.event_id, type=e.type, actor=actor, frame=event_frame(e))


def digest(corrections: Sequence[EventCorrection]) -> str:
    """Key of the corrections in the order they apply ('' for none): part of the cache keys."""
    if not corrections:
        return ""
    canonical = json.dumps([c.model_dump(mode="json") for c in corrections], sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()[:24]


def ordered(corrections: Sequence[EventCorrection]) -> list[EventCorrection]:
    return sorted(corrections, key=lambda c: (c.created_at, c.correction_id))


def find(ref: EventRef, events: Sequence[FightEvent], fps: float) -> FightEvent | None:
    """The detected event of a reference: by id, else the same type and fighter nearest its frame."""
    for e in events:
        if e.event_id == ref.event_id and e.type == ref.type:
            return e
    tolerance = MATCH_TOLERANCE_S * fps
    best, gap = None, None
    for e in events:
        if e.type != ref.type or e.actor != ref.actor:
            continue
        d = abs(event_frame(e) - ref.frame)
        if d <= tolerance and (gap is None or d < gap):
            best, gap = e, d
    return best


def _ms(frame: int, fps: float) -> float:
    return round(frame * 1000 / fps, 1)


def _phase(frames: dict[str, np.ndarray], frame: int) -> FightPhase | None:
    state = frames.get("grappling")
    if state is None or not 0 <= frame < state.size:
        return None
    return grappling_mod.phase(int(state[frame]))


def _clip(frame: int, frame_count: int | None) -> int:
    return frame if frame_count is None else min(frame, max(0, frame_count - 1))


def _added_event(c: EventCorrection, fps: float, frame_count: int | None,
                 frames: dict[str, np.ndarray]) -> FightEvent:
    a = _clip(c.frame, frame_count)
    b = _clip(c.end_frame, frame_count) if c.end_frame is not None else a
    strike = c.type in STRIKE_TYPES
    span = c.type == EventType.ground_control
    phase = _phase(frames, a) if strike else None
    significant = c.significant if c.significant is not None else (
        phase in (None, FightPhase.distance) if strike else None)
    return FightEvent(
        event_id=f"user-{c.correction_id}", type=c.type, actor=c.actor, target=other_fighter(c.actor),
        start_frame=a, end_frame=b, start_ms=_ms(a, fps), end_ms=_ms(b, fps),
        peak_frame=None if span else a, peak_ms=None if span else _ms(a, fps),
        measures={"seconds": round((b - a + 1) / fps, 2)} if span else {},
        confidence=1.0, attribution_confidence=1.0, attribution_uncertain=False,
        target_zone=c.target_zone if strike else None,
        outcome=(c.outcome or StrikeOutcome.unknown) if strike else None,
        outcome_confidence=1.0 if strike and c.outcome not in (None, StrikeOutcome.unknown) else None,
        significant=significant, phase=phase, data_origin=DataOrigin.measured,
        note=c.note, user_added=True, corrections=[c.correction_id])


def _knockdown_signal(e: FightEvent, cid: str) -> DamageSignal:
    return DamageSignal(
        signal_id=f"user-knockdown-{cid}", type=DamageType.knockdown, kind=DamageKind.immediate,
        frame=event_frame(e), time_ms=e.peak_ms if e.peak_ms is not None else e.start_ms,
        target_fighter=e.target, by_fighter=e.actor, severity=KNOCKDOWN_SEVERITY, confidence=1.0,
        attribution_confidence=1.0, linked_event_id=e.event_id, data_origin=DataOrigin.measured,
        user_added=True, corrections=[cid])


def _injury_signal(c: EventCorrection, fps: float, frame_count: int | None) -> DamageSignal:
    frame = _clip(c.frame, frame_count)
    return DamageSignal(
        signal_id=f"user-{c.correction_id}", type=DamageType.visible_injury, kind=DamageKind.cumulative,
        frame=frame, time_ms=_ms(frame, fps), target_fighter=c.target, by_fighter=other_fighter(c.target),
        severity=INJURY_SEVERITY, confidence=1.0, attribution_confidence=1.0, data_origin=DataOrigin.measured,
        note=c.note, user_added=True, corrections=[c.correction_id])


def _detected(e: FightEvent) -> DetectedValues:
    return e.detected or DetectedValues(actor=e.actor, target=e.target, outcome=e.outcome, target_zone=e.target_zone,
                                        attribution_confidence=e.attribution_confidence,
                                        attribution_uncertain=e.attribution_uncertain)


def _control_frames(frames: dict[str, np.ndarray], before: dict[str, FightEvent], after: dict[str, FightEvent],
                    added: list[FightEvent]) -> dict[str, np.ndarray]:
    """Grappling states following the corrected ground-control events: a deleted stretch is not
    known any more, an owner change moves the top, an added stretch puts its fighter on top."""
    state = frames.get("grappling")
    changed = [(before[i], after.get(i)) for i in before
               if before[i].type == EventType.ground_control
               and (after.get(i) is None or after[i].deleted or after[i].actor != before[i].actor)]
    spans = [e for e in added if e.type == EventType.ground_control]
    if state is None or not (changed or spans):
        return frames
    state = np.array(state, copy=True)
    tops = grappling_mod.TOP

    def top_of(fid: FighterId | None) -> int | None:
        return tops[0] if fid == FighterId.fighter_a else tops[1] if fid == FighterId.fighter_b else None

    for raw, now in changed:
        part = state[raw.start_frame:raw.end_frame + 1]
        old = top_of(raw.actor)
        mask = part == old if old is not None else np.zeros(part.size, bool)
        new = None if now is None or now.deleted else top_of(now.actor)
        part[mask] = grappling_mod.UNKNOWN if new is None else new
    for e in spans:
        state[e.start_frame:e.end_frame + 1] = top_of(e.actor)
    return {**frames, "grappling": state.astype(np.int8)}


def apply(events: Sequence[FightEvent], damage: Sequence[DamageSignal], corrections: Sequence[EventCorrection],
          fps: float, frame_count: int | None = None, frames: dict[str, np.ndarray] | None = None) -> Effective:
    """The detected events and damage signals with the corrections applied (see the module text).
    `frame_count` keeps added events inside the video (the API checks it when they are stored)."""
    frames = dict(frames or {})
    corrections = ordered(corrections)
    if not corrections:
        listed = list(events)
        return Effective(events=list(listed), listed=listed, damage=list(damage), frames=frames)
    by_id: dict[str, FightEvent] = {e.event_id: e for e in events}
    now: dict[str, FightEvent] = {}  # copies of the events a correction changed
    added: list[FightEvent] = []
    extra_damage: list[DamageSignal] = []
    states: list[CorrectionState] = []
    owned: set[str] = set()  # events whose owner the user set

    def edit(e: FightEvent) -> FightEvent:
        if e.event_id not in now:
            now[e.event_id] = e.model_copy(deep=True)
        return now[e.event_id]

    for c in corrections:
        if c.kind == CorrectionKind.add:
            e = _added_event(c, fps, frame_count, frames)
            added.append(e)
            if e.type == EventType.knockdown:
                extra_damage.append(_knockdown_signal(e, c.correction_id))
            states.append(CorrectionState(correction=c, status=CorrectionStatus.applied, event_id=e.event_id))
            continue
        if c.kind == CorrectionKind.visible_injury:
            d = _injury_signal(c, fps, frame_count)
            extra_damage.append(d)
            states.append(CorrectionState(correction=c, status=CorrectionStatus.applied, event_id=d.signal_id))
            continue
        raw = find(c.ref, events, fps)
        if raw is None:
            states.append(CorrectionState(correction=c, status=CorrectionStatus.unmatched))
            continue
        e = edit(raw)
        e.corrections.append(c.correction_id)
        if c.kind == CorrectionKind.delete:
            e.deleted = True
        elif c.kind == CorrectionKind.owner:
            e.detected = _detected(e)
            e.actor, e.target = c.actor, other_fighter(c.actor)
            e.attribution_confidence, e.attribution_uncertain = 1.0, False
            owned.add(e.event_id)
        elif c.kind == CorrectionKind.outcome:
            e.detected = _detected(e)
            if c.outcome is not None:
                e.outcome = c.outcome
                e.outcome_confidence = None if c.outcome == StrikeOutcome.unknown else 1.0
            if c.target_zone is not None:
                e.target_zone = c.target_zone
        states.append(CorrectionState(correction=c, status=CorrectionStatus.applied, event_id=e.event_id))

    listed = sorted([now.get(e.event_id, e) for e in events] + added, key=lambda e: (e.start_ms, e.event_id))
    effective = {e.event_id: e for e in listed}
    out_damage: list[DamageSignal] = []
    for d in damage:
        src = effective.get(d.linked_event_id) if d.linked_event_id else None
        if src is None or src.event_id not in now:
            out_damage.append(d)
            continue
        if src.deleted:
            continue  # it came from an event that was not one
        if d.type in NEEDS_LANDED and src.type in STRIKE_TYPES and src.outcome != StrikeOutcome.landed:
            continue  # it needs a landed strike
        if src.event_id in owned and src.actor is not None:
            d = d.model_copy(update={"by_fighter": src.actor, "target_fighter": other_fighter(src.actor),
                                     "attribution_confidence": 1.0, "attribution_uncertain": False,
                                     "corrections": [*d.corrections, *src.corrections]})
        out_damage.append(d)
    out_damage = sorted(out_damage + extra_damage, key=lambda d: (d.time_ms, d.signal_id))
    return Effective(events=[e for e in listed if not e.deleted], listed=listed, damage=out_damage,
                     frames=_control_frames(frames, by_id, now, added), states=states, key=digest(corrections))


# ---- swapping the corners --------------------------------------------------------------

def _swap_event_id(event_id: str) -> str:
    """Detected ids are type-fighter-frame[-n] with fighter a / b (motion/events.py): after the
    corners are swapped the same detection carries the other letter."""
    parts = event_id.split("-")
    if len(parts) >= 3 and parts[1] in ("a", "b"):
        parts[1] = "b" if parts[1] == "a" else "a"
    return "-".join(parts)


def swapped(c: EventCorrection) -> EventCorrection:
    """The correction after "Tarafları değiştir": it stays with the person (every fighter id
    swapped, the reference id too)."""
    out = swap_fighter_ids(c)
    if out.ref is not None:
        out = out.model_copy(update={"ref": out.ref.model_copy(update={"event_id": _swap_event_id(out.ref.event_id)})})
    return out
