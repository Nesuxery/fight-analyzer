"""The ABC 2025 judging engine (v2 Bölüm 4): every round of the bout as far as it went, scored by
three virtual judges, with its confidence, and the match outcome. An AI estimate, never an
official result.

    judge(case, weights, feature_settings) -> JudgingResult
    judge_round(case, slot, weights, feature_settings, status=...) -> JudgedRound   # one round (live card)

Rounds:
- listed up to the round the bout was stopped in (a finish the user entered, or else the one the
  recording suggests), otherwise up to the scheduled rounds;
- 'complete' when it ran its course (a later round is in the recording, it has its full length,
  or the user says the bout went the distance), 'partial' when it was stopped or the recording
  ends inside it (only there 10-10 is possible), 'excluded' when all of it is excluded,
  'no_data' when it is not in the recording or nothing at all told the fighters apart
  ("Puanlanamadı (veri yok)": a completed round is never 10-10, user decision 4 Dec 2026);
- 'Ölçülemedi' when most of its grappling could not be seen: the cards show that, the most likely
  score stays in the details with a low confidence (outcome.py decides whether it may change
  the result).

The cards are the deterministic point estimate (rules.py); the Monte Carlo (montecarlo.py) only
gives their probability. Momentum is not read anywhere.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field

from fight_analyzer import features as features_mod
from fight_analyzer.config import FeatureSettings
from fight_analyzer.contracts import (
    BoutConfig,
    ConfidenceCap,
    Corner,
    DataOrigin,
    DecidedBy,
    FighterId,
    FighterRound,
    FINISHES,
    FinishMethod,
    JudgedRound,
    JudgeRound,
    JudgingEdge,
    JudgingReason,
    JudgingResult,
    MatchEnding,
    PointDeduction,
    ReasonCode,
    RoundConfidence,
    RoundDataQuality,
    RoundFeatures,
    RoundSegment,
    RoundStatus,
    Sensitivity,
    TopAttack,
    TrackQuality,
)

from . import data_quality
from . import finish as finish_mod
from . import levels, outcome, rules
from . import round_input as round_input_mod
from .montecarlo import EVEN, SPLIT, RoundDraws, draw_round, unseen_sigma
from .round_input import ItemKind, RoundInput
from .weights import Weights

# 2: a stoppage's round is left off the totals; 3: the data quality badge (both 5 Dec 2026);
# 4: the result names that round (JudgingResult.stopped_round, 16 Dec 2026)
ENGINE_VERSION = 4
FIGHTERS = (FighterId.fighter_a, FighterId.fighter_b)
CORNERS = (Corner.red, Corner.blue)
KEY_REASONS = (ReasonCode.ten_seven, ReasonCode.ten_eight_damage, ReasonCode.ten_eight_dominance, ReasonCode.damage,
               ReasonCode.strikes, ReasonCode.dominance)
SENSITIVITY_CAP = {Sensitivity.visibility: ConfidenceCap.visibility,
                   Sensitivity.unknown_outcomes: ConfidenceCap.unknown_outcomes,
                   Sensitivity.unattributed: ConfidenceCap.unattributed}


@dataclass(frozen=True)
class RoundSlot:
    """A round in effect (Job.rounds) with its features (a round scope of features.report)."""

    segment: RoundSegment
    features: RoundFeatures


@dataclass(frozen=True)
class Case:
    """Everything the engine reads about one analysis."""

    job_id: str
    data_origin: DataOrigin
    inp: features_mod.Inputs
    rounds: tuple[RoundSlot, ...]
    bout: BoutConfig
    ending: MatchEnding = field(default_factory=MatchEnding)
    deductions: tuple[PointDeduction, ...] = ()
    track: Mapping[int, Sequence[TrackQuality]] = field(default_factory=dict)


def _reason(r: rules.Reason) -> JudgingReason:
    return JudgingReason(code=r.code, params=dict(r.params), evidence_event_ids=list(r.evidence))


def _corner(i: int | None) -> Corner | None:
    return None if i is None else CORNERS[i]


def _majority(winners: Sequence[int | None]) -> tuple[bool, int | None]:
    """(a majority exists, its winner) among the judges' winners (None: 10-10 or level)."""
    value, n = Counter(winners).most_common(1)[0]
    return n * 2 > len(winners), value


def _stop_round(case: Case, suggestion) -> int | None:
    e = case.ending
    if e.method in FINISHES or e.method in (FinishMethod.no_contest, FinishMethod.accidental_foul):
        if e.round is not None:
            return e.round
        if suggestion is not None:
            return suggestion.round
        return max((s.segment.index for s in case.rounds), default=None)
    if e.method == FinishMethod.unknown and suggestion is not None:
        return suggestion.round
    return None


def _not_scored(n: int, status: RoundStatus, why: str, slot: RoundSlot | None = None) -> JudgedRound:
    seg = slot.segment if slot is not None else None
    return JudgedRound(index=n, status=status, unmeasured=False, start_frame=seg.start_frame if seg else None,
                       end_frame=seg.end_frame if seg else None,
                       phase_split=slot.features.phases if slot is not None else None, red=None, blue=None,
                       winner=None, decided_by=None, margin=None, fighters=[], damage_edge=None, grappling_edge=None,
                       top_attacks=[], judges=[], reasons=[JudgingReason(code=ReasonCode.no_data, params={"why": why})],
                       confidence=None, data_quality=None)


def _edge(e: rules.Edge) -> JudgingEdge:
    return JudgingEdge(side=_corner(e.side), strength=e.strength, red=e.red, blue=e.blue)


def _quality(case: Case, slot: RoundSlot, ri: RoundInput, t: rules.Table, w: Weights,
             unmeasured: bool) -> RoundDataQuality:
    seg, rf = slot.segment, slot.features
    sigma = unseen_sigma(ri, t, w)
    catch = [rules.catch_estimate(m, w) for m in ri.fighters]
    return data_quality.graded(RoundDataQuality(
        recorded_s=round((seg.end_frame + 1 - seg.start_frame) / case.inp.fps, 2), fight_s=round(rf.fight_s, 2),
        measured_share=ri.measured_share, unknown_share=ri.unknown_share, hidden_share=ri.hidden_share,
        grappling_unmeasured=ri.grappling_unmeasured, insufficient_data=ri.insufficient_data,
        unattributed_events=len(ri.unattributed),
        unknown_outcome_strikes=sum(1 for it in ri.items if it.kind == ItemKind.strike and it.unknown),
        legacy_outcomes=ri.legacy_outcomes, catch_red=None if catch[0] is None else round(catch[0], 3),
        catch_blue=None if catch[1] is None else round(catch[1], 3), volume_uncertainty_red=round(sigma[0], 3),
        volume_uncertainty_blue=round(sigma[1], 3), track=list(case.track.get(seg.index, []))), unmeasured, w)


def _confidence(ri: RoundInput, raw: Sequence[rules.Call], sens: Sequence[frozenset[Sensitivity]],
                draws: RoundDraws, unmeasured: bool, w: Weights) -> RoundConfidence:
    has, value = _majority([c.winner for c in raw])
    point = (EVEN if value is None else value) if has else SPLIT
    panel = draws.panel
    caps: list[ConfidenceCap] = []
    if any(c.close for c in raw):
        caps.append(ConfidenceCap.close)
    if len({c.winner for c in raw}) > 1:
        caps.append(ConfidenceCap.judges_split)
    caps += [SENSITIVITY_CAP[s] for s in sorted(set().union(*sens))]
    for flag, cap in ((ri.grappling_unmeasured, ConfidenceCap.grappling_unmeasured),
                      (ri.insufficient_data, ConfidenceCap.insufficient_data), (unmeasured, ConfidenceCap.unmeasured),
                      (ri.legacy_outcomes, ConfidenceCap.legacy_outcomes)):
        if flag:
            caps.append(cap)
    p_result = float((panel == point).mean())
    lvl, applied = levels.level(p_result, caps, w)
    return RoundConfidence(p_red=round(float((panel == 0).mean()), 3), p_blue=round(float((panel == 1).mean()), 3),
                           p_ten_eight=round(float(draws.ten_eight.mean()), 3), p_result=round(p_result, 3),
                           level=lvl, caps=applied)


def _key_reason(call: rules.Call) -> JudgingReason | None:
    for r in call.reasons:
        if r.code in KEY_REASONS:
            return _reason(r)
    return _reason(call.reasons[0]) if call.reasons else None


def _round(case: Case, slot: RoundSlot, status: RoundStatus, w: Weights, f: FeatureSettings,
           jws: Sequence[rules.JudgeWeights]) -> tuple[JudgedRound, outcome.CardRound | None]:
    n = slot.segment.index
    ri = round_input_mod.build(case.inp, slot.features, w, f, partial=status == RoundStatus.partial)
    t = rules.Table.of(ri.items)
    raw = [rules.score(ri, jw, w, table=t) for jw in jws]
    if any(c.decided_by == DecidedBy.even and not ri.partial for c in raw):
        return _not_scored(n, RoundStatus.no_data, "no_difference", slot), None
    taken = [0, 0]
    for d in case.deductions:
        if d.round == n:
            taken[FIGHTERS.index(d.fighter_id)] += d.points
    calls = [rules.with_deductions(c, (taken[0], taken[1])) for c in raw]
    sens = [rules.sensitivity(ri, jw, w, c) for jw, c in zip(jws, raw)]
    draws = draw_round(ri, jws, w, w.monte_carlo.seed, table=t)
    unknown = ri.unknown_share
    unmeasured = unknown is not None and unknown >= w.eligibility.unmeasured_unknown_share
    conf = _confidence(ri, raw, sens, draws, unmeasured, w)

    has_raw, raw_winner = _majority([c.winner for c in raw])
    lead = next((c for c in raw if has_raw and c.winner == raw_winner), raw[0])
    has, winner = _majority([c.winner for c in calls])
    score = Counter((c.red, c.blue) for c in calls if c.winner == winner).most_common(1)[0][0] if has else None
    a = raw[0]
    damage, grappling = rules.edges(ri, a, w)
    judges = [JudgeRound(judge_id=c.judge_id, red=c.red, blue=c.blue, winner=_corner(c.winner),
                         decided_by=c.decided_by, margin=round(c.margin, 4), effectiveness_red=round(c.effects[0].e, 4),
                         effectiveness_blue=round(c.effects[1].e, 4), close=c.close, sensitivity=sorted(s),
                         deducted_red=c.deductions[0], deducted_blue=c.deductions[1],
                         reasons=[_reason(r) for r in c.reasons]) for c, s in zip(calls, sens)]
    fighters = [FighterRound(corner=CORNERS[i], significant_damage=a.significant_damage[i],
                             dominance_level=a.dominance_level[i], effective_time_share=ri.fighters[i].time_share,
                             damage_immediate=round(a.effects[i].d_imm, 4), damage_cumulative=round(a.effects[i].d_cum, 4),
                             dominance=round(a.effects[i].dom, 4), landed=round(a.effects[i].landed, 3))
                for i in (0, 1)]
    reasons = []
    if unmeasured:
        reasons.append(JudgingReason(code=ReasonCode.round_unmeasured, params={
            "unknown_share": round(unknown, 2), "threshold": w.eligibility.unmeasured_unknown_share,
            "hidden_share": None if ri.hidden_share is None else round(ri.hidden_share, 2)}))
    judged = JudgedRound(
        index=n, status=status, unmeasured=unmeasured, start_frame=slot.segment.start_frame,
        end_frame=slot.segment.end_frame, phase_split=slot.features.phases,
        red=score[0] if score else None, blue=score[1] if score else None, winner=_corner(winner) if has else None,
        decided_by=lead.decided_by, margin=round(lead.margin, 4), fighters=fighters, damage_edge=_edge(damage),
        grappling_edge=_edge(grappling),
        top_attacks=[TopAttack(event_id=eid, corner=CORNERS[i], contribution=v) for eid, i, v in rules.top_attacks(ri, a, w)],
        judges=judges, reasons=reasons, confidence=conf, data_quality=_quality(case, slot, ri, t, w, unmeasured))
    card = outcome.CardRound(index=n, partial=ri.partial, cards=tuple((c.red, c.blue) for c in calls),
                             deducted=(taken[0], taken[1]), draws=draws, unmeasured=unmeasured, level=conf.level,
                             winner=winner if has else None, margin=lead.margin, key_reason=_key_reason(lead))
    return judged, card


def round_status(slot: RoundSlot, recorded: Collection[int], ending: MatchEnding) -> RoundStatus:
    """How the cards list a recorded round: 'excluded' when none of it is fight time, 'complete'
    when it ran its course (a later round is in the recording, it has its full length, or the user
    says the bout went the distance), else 'partial'. `recorded`: the numbers of the rounds in
    effect."""
    if slot.features.fight_s <= 0:
        return RoundStatus.excluded
    n = slot.segment.index
    complete = any(i > n for i in recorded) or not slot.segment.partial or ending.method == FinishMethod.decision
    return RoundStatus.complete if complete else RoundStatus.partial


def judge_round(case: Case, slot: RoundSlot, w: Weights, f: FeatureSettings, *,
                status: RoundStatus | None = None) -> JudgedRound:
    """One round as the cards score it (status: as `judge` lists it, unless given). The live round
    card (judging/live.py) scores a round still going on as 'partial' from what is known so far;
    on its last frame it is this very round of `judge`."""
    status = status or round_status(slot, {s.segment.index for s in case.rounds}, case.ending)
    if status == RoundStatus.excluded:
        return _not_scored(slot.segment.index, RoundStatus.excluded, "excluded", slot)
    jws = [rules.judge_weights(w, p.judge_id) for p in w.profiles]
    return _round(case, slot, status, w, f, jws)[0]


def judge(case: Case, w: Weights, f: FeatureSettings) -> JudgingResult:
    jws = [rules.judge_weights(w, p.judge_id) for p in w.profiles]
    ids = [jw.judge_id for jw in jws]
    segments = [s.segment for s in case.rounds]
    suggestion = finish_mod.suggest(segments, {s.segment.index: s.features.fight_s for s in case.rounds},
                                    case.bout, case.inp, w)
    stop = _stop_round(case, suggestion)
    scheduled = case.bout.scheduled_rounds
    last = min(stop, scheduled) if stop is not None else scheduled
    by_index = {s.segment.index: s for s in case.rounds}
    judged: list[JudgedRound] = []
    listed: list[outcome.Listed] = []
    for n in range(1, last + 1):
        slot = by_index.get(n)
        if slot is None:
            judged.append(_not_scored(n, RoundStatus.no_data, "not_recorded"))
            listed.append(outcome.Listed(index=n, complete=False, scored=None))
            continue
        status = round_status(slot, by_index.keys(), case.ending)
        if status == RoundStatus.excluded:
            judged.append(_not_scored(n, RoundStatus.excluded, "excluded", slot))
            listed.append(outcome.Listed(index=n, complete=False, scored=None))
            continue
        jr, card = _round(case, slot, status, w, f, jws)
        judged.append(jr)
        listed.append(outcome.Listed(index=n, complete=status == RoundStatus.complete and card is not None,
                                     scored=card))
    result = outcome.decide(listed, case.ending, suggestion, scheduled, ids, w)
    stop = outcome.stoppage_of(result, [r.index for r in judged])
    return JudgingResult(job_id=case.job_id, data_origin=case.data_origin, ruleset=w.ruleset,
                         engine_version=ENGINE_VERSION, weights_version=w.version, seed=w.monte_carlo.seed,
                         samples=w.monte_carlo.samples, scheduled_rounds=scheduled,
                         round_length_s=case.bout.round_length_s, rounds=judged, outcome=result,
                         finish_suggestion=suggestion, stopped_round=stop.round if stop else None)
