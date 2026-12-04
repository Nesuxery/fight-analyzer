"""What one round gives the judges (v2 Bölüm 4.2): its counted actions and damage signs, each
with its probabilities, and the measured dominance, last-resort, visibility and data quality.

Built from the effective analysis (features.Inputs: the cached events with the user's
corrections applied, the damage signals with the round's output drops) and the round's
RoundFeatures, so the judges read exactly what the statistics show.

Every counted item carries three probabilities: that it happened (`p_include`, the detector's
confidence), that it is the fighter's it is credited to (`p_owner`, the attribution
confidence; otherwise it was the opponent's) and, for a strike, that it landed (`p_land`). A
strike whose outcome could not be told is not zero: it lands with a prior that depends on what
was seen (weights file, `strikes`). The point estimate uses the expectations, the Monte Carlo
of the confidence (Bölüm 4.4) draws them.

Left out, as everywhere: excluded parts, deleted events, the hidden-opponent estimate
(`hidden_grappling`), clinches and stance changes. Events of uncertain attribution ("Kime ait
belirsiz") are kept apart (`unattributed`): they never add to anyone's score, they only show
whether they could change the result. Strikes seen only by inferring the opponent's identity
("Kimlik çıkarımı") are not even that: they are never evidence (user decision, 25 Nov 2026).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import IntEnum

from fight_analyzer import features as features_mod
from fight_analyzer.config import FeatureSettings
from fight_analyzer.contracts import (
    DamageKind,
    DamageSignal,
    DamageType,
    EventType,
    EvidenceSignal,
    FighterId,
    FightEvent,
    RoundFeatures,
    StrikeOutcome,
    TargetZone,
)

from .weights import Weights

FIGHTERS = (FighterId.fighter_a, FighterId.fighter_b)
STRIKES = features_mod.STRIKES


class ItemKind(IntEnum):
    strike = 0
    immediate = 1  # damage sign: knockdown, heavy head strike, wobble, forced retreat, submission danger
    cumulative = 2  # damage sign: output drop, visible injury
    takedown = 3
    brief_takedown = 4
    reversal = 5
    submission_attempt = 6


ACTIONS = (ItemKind.takedown, ItemKind.brief_takedown, ItemKind.reversal, ItemKind.submission_attempt)


@dataclass(frozen=True)
class Item:
    """A counted strike, damage sign or grappling action of one fighter in the round."""

    ref: str  # event id, or the signal id of a damage sign
    kind: ItemKind
    fighter: int  # 0 red, 1 blue: who it is credited to (for an unattributed one: who it was detected as)
    time_s: float
    p_include: float  # it happened (detector confidence)
    p_owner: float  # it is this fighter's (attribution confidence), else the opponent's
    value: float = 1.0  # strike: significance x target zone weight; damage: the type weight
    severity: float = 1.0  # damage signs: severity 0..1
    p_land: float = 1.0  # strikes: the chance that it landed
    outcome: StrikeOutcome | None = None  # strikes
    unknown: bool = False  # strikes whose outcome could not be told (or analysed before outcomes existed)
    significant: bool = False  # strikes
    damage_type: DamageType | None = None
    qualifies: bool = False  # a knockdown that is significant damage by itself (confident or set by the user)
    linked: str | None = None  # the event a damage sign comes from

    @property
    def evidence_id(self) -> str:
        """The event to show as evidence (a damage sign points at its strike or knockdown)."""
        return self.linked or self.ref

    @property
    def expected(self) -> float:
        """Expected weight for the credited fighter: happened x his x landed x value x severity."""
        return self.p_include * self.p_owner * self.p_land * self.value * self.severity


@dataclass(frozen=True)
class FighterMeasures:
    """Measured values of one fighter in the round (RoundFeatures), not items."""

    active_control_s: float
    passive_control_s: float  # on top or controlling in the clinch without strikes or threats
    control_s: float  # on top on the ground
    one_sided_s: float
    pace: float | None  # offensive actions per measured minute (None: not measurable)
    time_share: float  # effective time share (0 when not measurable)
    aggressiveness: float | None
    aggr_parts: tuple[float, float, float]  # attempts, combinations, closing: each 0..1 against its reference
    area_control: float | None
    facing_away: float | None
    wrists: float | None
    significant_landed: int
    significant_attempts: int
    takedowns: int
    reversals: int
    submission_attempts: int


@dataclass(frozen=True)
class RoundInput:
    number: int
    partial: bool  # the round did not run its course (a finish, or the recording ends): 10-10 is possible
    fight_s: float
    items: tuple[Item, ...]
    unattributed: tuple[Item, ...]
    fighters: tuple[FighterMeasures, FighterMeasures]
    aggr_weights: tuple[float, float, float]
    measured_share: float | None  # both fighters measured
    unknown_share: float | None  # grappling state unknown (None: analysed before the states existed)
    hidden_share: float | None  # estimated tied up while one fighter was not measured (part of unknown)
    insufficient_data: bool
    grappling_unmeasured: bool
    legacy_outcomes: bool  # strikes without an estimated outcome (analysed before schema 1.11.0)

    def with_items(self, items: tuple[Item, ...]) -> RoundInput:
        return replace(self, items=items)

    def with_fighter(self, i: int, m: FighterMeasures) -> RoundInput:
        fighters = (m, self.fighters[1]) if i == 0 else (self.fighters[0], m)
        return replace(self, fighters=fighters)


def strike_land_chance(e: FightEvent, w: Weights) -> tuple[float, bool]:
    """(chance that the strike landed, outcome unknown)."""
    s = w.strikes
    if e.outcome is None:
        return s.unknown_legacy, True
    if e.outcome == StrikeOutcome.landed:
        return (e.outcome_confidence if e.outcome_confidence is not None else s.landed_confidence), False
    if e.outcome == StrikeOutcome.blocked:
        conf = e.outcome_confidence if e.outcome_confidence is not None else 0.5
        return (1.0 - conf) * s.blocked_leak, False
    if e.outcome == StrikeOutcome.missed:
        return 0.0, False
    if EvidenceSignal.zone_contact in e.evidence:
        return s.unknown_zone_contact, True
    if EvidenceSignal.target_unmeasured in e.evidence:
        return s.unknown_unmeasured, True
    return s.unknown_near, True


def strike_value(e: FightEvent, w: Weights) -> float:
    s = w.strikes
    sig = s.minor_weight if e.significant is False else s.significant_weight
    zone = {TargetZone.head: s.zone_weights.head, TargetZone.body: s.zone_weights.body,
            TargetZone.leg: s.zone_weights.leg}.get(e.target_zone, s.zone_weights.unknown)
    return sig * zone


def _owner(conf: float | None) -> float:
    return 1.0 if conf is None else float(conf)


def event_item(e: FightEvent, w: Weights, fps: float) -> Item | None:
    """The item of a counted (or unattributed) event; None for events the judges do not read
    as items (knockdowns come as their damage sign, control as measured time)."""
    fighter = FIGHTERS.index(e.actor)
    frame = e.peak_frame if e.peak_frame is not None else e.start_frame
    base = dict(ref=e.event_id, fighter=fighter, time_s=round(frame / fps, 2), p_include=float(e.confidence),
                p_owner=_owner(e.attribution_confidence))
    if e.type in STRIKES:
        p_land, unknown = strike_land_chance(e, w)
        if p_land <= 0:
            return None
        return Item(kind=ItemKind.strike, value=strike_value(e, w), p_land=p_land, outcome=e.outcome, unknown=unknown,
                    significant=e.significant is not False, **base)
    if e.type == EventType.takedown:
        return Item(kind=ItemKind.brief_takedown if e.brief else ItemKind.takedown, **base)
    if e.type == EventType.reversal:
        return Item(kind=ItemKind.reversal, **base)
    if e.type == EventType.submission_attempt:
        return Item(kind=ItemKind.submission_attempt, **base)
    return None


def damage_item(d: DamageSignal, w: Weights, fps: float) -> Item:
    kd = d.type == DamageType.knockdown
    return Item(ref=d.signal_id, kind=ItemKind.immediate if d.kind == DamageKind.immediate else ItemKind.cumulative,
                fighter=FIGHTERS.index(d.by_fighter), time_s=round(d.frame / fps, 2), p_include=float(d.confidence),
                p_owner=_owner(d.attribution_confidence), value=w.damage.type_weights[d.type.value],
                severity=float(d.severity), damage_type=d.type, linked=d.linked_event_id,
                qualifies=kd and (d.user_added or d.confidence >= w.ten_eight.knockdown_min_confidence))


def _share(part: float, whole: float) -> float | None:
    return round(part / whole, 4) if whole > 0 else None


def build(inp: features_mod.Inputs, rf: RoundFeatures, w: Weights, f: FeatureSettings, *, partial: bool) -> RoundInput:
    """The round of `rf` (a round scope of features.report) as the judges read it."""
    first, last, fps = rf.start_frame, rf.end_frame, inp.fps
    live = features_mod.live_mask(inp.segments, first, last)

    def inside(frame: int) -> bool:
        return first <= frame <= last and bool(live[frame - first])

    items: list[Item] = []
    unattributed: list[Item] = []
    legacy = False
    for e in inp.events:
        frame = e.peak_frame if e.peak_frame is not None else e.start_frame
        if e.actor is None or e.type == EventType.hidden_grappling or not inside(frame):
            continue
        if e.attribution_uncertain and EvidenceSignal.identity_inferred in e.evidence:
            continue  # "Kimlik çıkarımı": never evidence, not even of uncertainty
        it = event_item(e, w, fps)
        if it is None:
            continue
        legacy |= it.kind == ItemKind.strike and it.outcome is None
        (unattributed if e.attribution_uncertain else items).append(it)
    for d in inp.damage:
        if inside(d.frame):
            (unattributed if d.attribution_uncertain else items).append(damage_item(d, w, fps))

    fighters = []
    for fx in rf.fighters:
        g, dom, last_resort = fx.grappling, fx.dominance, fx.last_resort
        comp = last_resort.components
        active = g.active_control_s
        fighters.append(FighterMeasures(
            active_control_s=active, passive_control_s=max(0.0, g.control_s + g.clinch_control_s - active),
            control_s=g.control_s, one_sided_s=dom.one_sided_s.value or 0.0, pace=dom.offensive_pace.value,
            time_share=dom.effective_time_share.value or 0.0, aggressiveness=last_resort.aggressiveness.value,
            aggr_parts=(comp.get("aggr_attempts", 0.0), comp.get("aggr_combinations", 0.0),
                        comp.get("aggr_closing", 0.0)),
            area_control=last_resort.area_control.value, facing_away=fx.visibility.facing_away_share,
            wrists=fx.visibility.wrists_measured_share, significant_landed=fx.strikes.significant_landed,
            significant_attempts=fx.strikes.significant_attempts, takedowns=g.takedowns, reversals=g.reversals,
            submission_attempts=len(g.submission_attempts)))

    measured = rf.quality.measured_share
    unknown = _share(rf.phases.unknown_s, rf.fight_s) if rf.phases is not None else None
    hidden = _share(rf.phases.hidden_s, rf.fight_s) if rf.phases is not None else None
    el = w.eligibility
    return RoundInput(
        number=rf.round or 1, partial=partial, fight_s=rf.fight_s, items=tuple(items), unattributed=tuple(unattributed),
        fighters=(fighters[0], fighters[1]), aggr_weights=tuple(f.aggressiveness_weights),
        measured_share=measured, unknown_share=unknown, hidden_share=hidden,
        insufficient_data=measured is None or measured < el.min_measured_share,
        grappling_unmeasured=((unknown or 0.0) >= el.grappling_unknown_share
                              or (hidden or 0.0) >= el.grappling_hidden_share),
        legacy_outcomes=legacy)
