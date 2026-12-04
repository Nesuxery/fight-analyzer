"""ABC 2025 round scoring by one virtual judge (v2 Bölüm 4.2, tests of 4.7 for a round).

Table based: a round is described by its counted items (strikes, damage signs, grappling
actions, each with its probabilities) and the measured dominance / last-resort values, and
every judge profile must score it as the rules say. The weights file is the real one
(abc_2025_v1.json): the cases stay far enough from its thresholds that calibration
(Bölüm 6) of the numbers does not turn them, while the rules themselves (10-8 needs damage,
no 10-10 in a completed round, no order between the last-resort criteria) are fixed.
"""

from __future__ import annotations

import json
from dataclasses import replace

import numpy as np
import pytest
from pydantic import ValidationError

from fight_analyzer import features as fm
from fight_analyzer.config import FeatureSettings, MotionSettings
from fight_analyzer.contracts import (
    DamageKind,
    DamageSignal,
    DamageType,
    DataOrigin,
    DecidedBy,
    DominanceLevel,
    EdgeStrength,
    EventType,
    EvidenceSignal,
    FighterId,
    FightEvent,
    ReasonCode,
    StrikeOutcome,
    TargetZone,
)
from fight_analyzer.judging import round_input as ri_mod
from fight_analyzer.judging import rules
from fight_analyzer.judging.round_input import FighterMeasures, Item, ItemKind, RoundInput
from fight_analyzer.judging.weights import WEIGHTS_DIR, Weights, load
from fight_analyzer.motion import grappling as gm
from fight_analyzer.motion import store as motion_store

W = load("abc_2025_v1.json")
JUDGES = [rules.judge_weights(W, p.judge_id) for p in W.profiles]
A = JUDGES[0]
RED, BLUE = 0, 1


# ---- building rounds ----------------------------------------------------------------------------------------

def measures(**kw) -> FighterMeasures:
    base = dict(active_control_s=0.0, passive_control_s=0.0, control_s=0.0, one_sided_s=0.0, pace=5.0, time_share=0.1,
                aggressiveness=0.5, aggr_parts=(0.5, 0.5, 0.5), area_control=0.5, facing_away=None, wrists=None,
                significant_landed=0, significant_attempts=10, takedowns=0, reversals=0, submission_attempts=0)
    return FighterMeasures(**{**base, **kw})


def strikes(i: int, n: int, outcome=StrikeOutcome.landed, *, p_land=0.8, t0=10.0, tag="s", unknown=False,
            p_owner=0.95) -> list[Item]:
    return [Item(ref=f"{tag}{i}-{k}", kind=ItemKind.strike, fighter=i, time_s=t0 + 3 * k, p_include=0.8,
                 p_owner=p_owner, p_land=p_land, outcome=outcome, unknown=unknown, significant=True)
            for k in range(n)]


def unknown_strikes(i: int, n: int, t0=10.0) -> list[Item]:
    return strikes(i, n, StrikeOutcome.unknown, p_land=W.strikes.unknown_zone_contact, t0=t0, tag="u", unknown=True)


def sign(i: int, type_: DamageType, severity=0.6, confidence=0.6, *, t=60.0, linked: str | None = None,
         kind=ItemKind.immediate) -> Item:
    qualifies = type_ == DamageType.knockdown and confidence >= W.ten_eight.knockdown_min_confidence
    return Item(ref=f"{type_.value}-{i}-{t}", kind=kind, fighter=i, time_s=t, p_include=confidence, p_owner=0.95,
                severity=severity, damage_type=type_, qualifies=qualifies, linked=linked)


def action(i: int, kind: ItemKind, t=30.0) -> Item:
    return Item(ref=f"{kind.name}-{i}-{t}", kind=kind, fighter=i, time_s=t, p_include=0.7, p_owner=0.95)


def round_(items=(), red=None, blue=None, *, partial=False, unattributed=(), measured=0.95, unknown=0.05,
           hidden=0.0) -> RoundInput:
    el = W.eligibility
    return RoundInput(number=1, partial=partial, fight_s=300.0, items=tuple(items), unattributed=tuple(unattributed),
                      fighters=(red or measures(), blue or measures()), aggr_weights=(0.5, 0.25, 0.25),
                      measured_share=measured, unknown_share=unknown, hidden_share=hidden,
                      insufficient_data=measured is None or measured < el.min_measured_share,
                      grappling_unmeasured=unknown >= el.grappling_unknown_share or hidden >= el.grappling_hidden_share,
                      legacy_outcomes=False)


def calls(r: RoundInput) -> list[rules.Call]:
    return [rules.score(r, jw, W) for jw in JUDGES]


def scores(r: RoundInput) -> list[tuple[int, int]]:
    return [(c.red, c.blue) for c in calls(r)]


def codes(c: rules.Call) -> list[ReasonCode]:
    return [x.code for x in c.reasons]


# ---- the weights file -----------------------------------------------------------------------------------------

def test_the_weights_file_keeps_the_rules():
    assert (W.ruleset, W.version) == ("abc_2025", "abc_2025_v1")
    assert [p.judge_id for p in W.profiles] == ["A", "B", "C"]
    for jw in JUDGES:
        assert jw.w1 > jw.w2 > jw.w3 > 0
    b, c = JUDGES[1], JUDGES[2]  # B damage first (w1 +20 %, w2 -10 %), C volume and control (w1 -10 %, w2/w3 +15 %)
    assert (round(b.w1, 3), round(b.w2, 3), round(b.w3, 3)) == (1.2, 0.54, 0.35)
    assert (round(c.w1, 3), round(c.w2, 3), round(c.w3, 4)) == (0.9, 0.69, 0.4025)
    assert W.ten_eight.damage_margin == 0.25  # user decision, 4 Dec 2026: path (a) needs this round margin
    assert W.eligibility.unmeasured_unknown_share == 0.5  # user decision, 4 Dec 2026: "Ölçülemedi" from 50 %
    assert W.confidence.max_level == "medium"  # 'Yüksek' stays off until the Bölüm 6 validation
    assert W.monte_carlo.samples == 300  # Bölüm 4.4
    td = W.outcome.technical_decision_min_completed
    assert (td["3"], td["5"]) == (2, 3)  # an accidental foul: 2 of 3, 3 of 5 rounds completed


def test_a_broken_weights_file_is_refused():
    raw = json.loads((WEIGHTS_DIR / "abc_2025_v1.json").read_text(encoding="utf-8"))
    bad = []
    x = json.loads(json.dumps(raw)); x["effectiveness"]["w2"] = 1.5; bad.append(x)  # noqa: E702
    x = json.loads(json.dumps(raw)); x["profiles"][1]["w2"] = 2.0; bad.append(x)  # noqa: E702 - judge B: w2 > w1
    x = json.loads(json.dumps(raw)); del x["damage"]["type_weights"]["wobble"]; bad.append(x)  # noqa: E702
    x = json.loads(json.dumps(raw)); x["dominance"]["passive_control_per_min"] = 1.0; bad.append(x)  # noqa: E702
    x = json.loads(json.dumps(raw)); x["decision"]["unknown_key"] = 1; bad.append(x)  # noqa: E702
    x = json.loads(json.dumps(raw)); x["eligibility"]["unmeasured_unknown_share"] = 0.2; bad.append(x)  # noqa: E702
    x = json.loads(json.dumps(raw)); del x["outcome"]["technical_decision_min_completed"]["4"]; bad.append(x)  # noqa: E702
    x = json.loads(json.dumps(raw)); x["confidence"]["medium"] = 0.95; bad.append(x)  # noqa: E702
    for body in bad:
        with pytest.raises(ValidationError):
            Weights.model_validate(body)
    with pytest.raises(ValueError):
        load("../config.json")


# ---- 4.7: the size of the win ------------------------------------------------------------------------------------

def test_a_clear_striking_edge_without_damage_signs_is_10_9_for_every_judge():
    r = round_(strikes(RED, 12) + strikes(BLUE, 3))
    for c in calls(r):
        assert (c.red, c.blue, c.decided_by) == (10, 9, DecidedBy.effective_techniques)
        assert c.significant_damage == (False, False)
        assert codes(c)[:2] == [ReasonCode.effective_techniques, ReasonCode.strikes]
        assert 2 <= len(c.reasons) <= 4


def test_a_knockdown_and_clear_damage_is_10_8():
    kd = sign(RED, DamageType.knockdown, severity=0.9, confidence=0.8, t=100.0, linked="s0-2")
    heavy = sign(RED, DamageType.heavy_head_strike, t=40.0, linked="s0-1")
    r = round_([*strikes(RED, 8), kd, heavy, *strikes(BLUE, 2)])
    for c in calls(r):
        assert (c.red, c.blue) == (10, 8)
        assert c.significant_damage == (True, False) and c.effects[RED].knockdown
        assert ReasonCode.ten_eight_damage in codes(c)
        damage = next(x for x in c.reasons if x.code == ReasonCode.damage)
        assert damage.params["red_knockdown"] == 1 and damage.params["red_heavy_head_strike"] == 1
        assert "blue_knockdown" not in damage.params and damage.evidence == ("s0-1", "s0-2")


def test_a_knockdown_below_the_confidence_floor_is_not_significant_damage_by_itself():
    kd = sign(RED, DamageType.knockdown, severity=0.8, confidence=0.4)  # the sample's inferred knockdown
    r = round_([*strikes(RED, 6), kd, *strikes(BLUE, 2)])
    c = rules.score(r, A, W)
    assert not kd.qualifies and not c.effects[RED].knockdown
    assert (c.red, c.blue) == (10, 9) and c.effects[RED].d_imm == pytest.approx(0.8 * 0.4 * 0.95)


def test_significant_damage_needs_the_round_margin_for_10_8():
    # a knockdown, but the loser took the rest of the round almost even: 10-9, the margin is short
    kd = sign(RED, DamageType.knockdown, severity=0.8, confidence=0.9)
    r = round_([kd, *strikes(RED, 10), *strikes(BLUE, 30)],
               blue=measures(one_sided_s=60.0, time_share=0.3))
    c = rules.score(r, A, W)
    assert c.winner == RED and c.significant_damage[RED] and abs(c.margin) < W.ten_eight.damage_margin
    assert (c.red, c.blue) == (10, 9) and ReasonCode.ten_eight_margin_short in codes(c)


def test_long_top_control_without_damage_is_never_10_8():
    passive = round_([action(RED, ItemKind.takedown)],
                     red=measures(control_s=240.0, passive_control_s=240.0, time_share=0.1),
                     blue=measures(pace=0.5, aggressiveness=0.1, significant_attempts=1))
    assert scores(passive) == [(10, 9)] * 3
    # even serious, active dominance over most of the round is no 10-8 without damage
    active = round_([action(RED, ItemKind.takedown), *strikes(RED, 6, StrikeOutcome.blocked, p_land=0.0)],
                    red=measures(control_s=240.0, active_control_s=200.0, passive_control_s=40.0, one_sided_s=220.0,
                                 time_share=0.8),
                    blue=measures(pace=0.5))
    for c in calls(active):
        assert (c.red, c.blue) == (10, 9)
        assert c.dominance_level[RED] in (DominanceLevel.serious, DominanceLevel.overwhelming)
        assert c.effects[RED].d_imm == c.effects[RED].d_cum == 0
        assert ReasonCode.no_ten_eight_without_damage in codes(c)


def dominant_round(**kw) -> RoundInput:
    """Serious dominance over much of the round, some damage (ground strikes), the loser almost
    without offense."""
    return round_([action(RED, ItemKind.takedown), *strikes(RED, 4)],
                  red=measures(control_s=200.0, active_control_s=180.0, passive_control_s=20.0, one_sided_s=200.0,
                               time_share=0.7),
                  blue=measures(pace=1.0, aggressiveness=0.1), **kw)


def test_serious_dominance_some_damage_and_almost_no_offense_back_is_10_8():
    for c in calls(dominant_round()):
        assert (c.red, c.blue) == (10, 8) and not c.significant_damage[RED]
        assert ReasonCode.ten_eight_dominance in codes(c)


def test_that_path_is_closed_when_the_grappling_was_unmeasured():
    r = dominant_round(unknown=0.6, hidden=0.3)
    assert r.grappling_unmeasured
    for c in calls(r):
        assert (c.red, c.blue) == (10, 9)
        assert ReasonCode.grappling_unmeasured in codes(c)


def test_overwhelming_damage_and_dominance_over_70_percent_is_10_7():
    def make(time_share: float) -> RoundInput:
        return round_([sign(RED, DamageType.knockdown, severity=1.0, confidence=0.9),
                       sign(RED, DamageType.heavy_head_strike, t=80.0), sign(RED, DamageType.heavy_head_strike, t=90.0),
                       action(RED, ItemKind.takedown), *strikes(RED, 15)],
                      red=measures(control_s=220.0, active_control_s=200.0, passive_control_s=20.0, one_sided_s=220.0,
                                   time_share=time_share),
                      blue=measures(pace=0.5, aggressiveness=0.05))
    for c in calls(make(0.8)):
        assert (c.red, c.blue) == (10, 7) and ReasonCode.ten_seven in codes(c)
        assert c.dominance_level[RED] == DominanceLevel.overwhelming
    assert scores(make(0.65)) == [(10, 8)] * 3  # not over 70 % of the round: 10-8


# ---- 4.7: the last resort and no 10-10 in a completed round --------------------------------------------------------

def test_the_larger_last_resort_difference_decides_without_an_order():
    even = dict(pace=5.0, significant_landed=0)
    aggr = round_(red=measures(aggressiveness=0.7, area_control=0.4, **even),
                  blue=measures(aggressiveness=0.5, area_control=0.5, **even))
    area = round_(red=measures(aggressiveness=0.6, area_control=0.3, **even),
                  blue=measures(aggressiveness=0.5, area_control=0.6, **even))
    for c in calls(aggr):
        assert (c.red, c.blue, c.decided_by) == (10, 9, DecidedBy.aggressiveness)
        assert c.reasons[0].code == ReasonCode.aggressiveness and c.reasons[0].params == {"red": 0.7, "blue": 0.5}
    for c in calls(area):
        assert (c.red, c.blue, c.decided_by) == (9, 10, DecidedBy.area_control)


def test_a_completed_round_is_never_10_10():
    # a sliver of effectiveness, last resort even: the first difference however small decides, "very close"
    sliver = round_(strikes(RED, 3) + strikes(BLUE, 3)[:2] + [replace(strikes(BLUE, 3)[2], p_land=0.75)])
    for c in calls(sliver):
        assert c.decided_by == DecidedBy.tie_break and c.close and (c.red, c.blue) == (10, 9)
        assert c.reasons[0].params["by"] == "effective"
    # nothing effective, last resort even: significant strikes landed decide
    landed = round_(red=measures(significant_landed=2), blue=measures(significant_landed=1))
    c = rules.score(landed, A, W)
    assert (c.red, c.blue, c.close, c.reasons[0].params["by"]) == (10, 9, True, "landed")
    # nothing at all tells them apart: the score cannot be told and says so (never silently 10-10)
    blank = rules.score(round_(), A, W)
    assert (blank.red, blank.blue, blank.decided_by, blank.close) == (10, 10, DecidedBy.even, True)
    assert blank.reasons[0].code == ReasonCode.tie_unbroken


def test_a_round_that_did_not_run_its_course_can_be_10_10():
    c = rules.score(round_(strikes(RED, 3) + strikes(BLUE, 3), partial=True), A, W)
    assert (c.red, c.blue, c.decided_by) == (10, 10, DecidedBy.even) and c.reasons[0].code == ReasonCode.even_partial
    # with an advantage it is scored as usual
    assert rules.score(round_(strikes(RED, 8) + strikes(BLUE, 1), partial=True), A, W).red == 10


# ---- 4.7: point deductions -------------------------------------------------------------------------------------------

def test_a_deduction_from_the_winner_makes_9_9_and_from_the_loser_10_8():
    c = rules.score(round_(strikes(RED, 12) + strikes(BLUE, 3)), A, W)
    taken_winner = rules.with_deductions(c, (1, 0))
    assert (taken_winner.red, taken_winner.blue, taken_winner.winner) == (9, 9, None)
    taken_loser = rules.with_deductions(c, (0, 1))
    assert (taken_loser.red, taken_loser.blue, taken_loser.winner) == (10, 8, RED)
    assert taken_loser.reasons[1].code == ReasonCode.deduction and len(taken_loser.reasons) <= 4
    assert rules.with_deductions(c, (0, 0)) is c


# ---- uncertain strikes, uncertain owners and what the camera saw (confidence only) -----------------------------------

def test_a_strike_of_unknown_outcome_counts_with_its_prior_never_as_zero_or_landed():
    r = round_(unknown_strikes(RED, 10))
    c = rules.score(r, A, W)
    assert c.winner == RED and c.effects[RED].unknown_landed == c.effects[RED].landed > 0
    landed = rules.score(round_(strikes(RED, 10)), A, W)
    assert c.effects[RED].landed < landed.effects[RED].landed


def test_a_round_won_on_unknown_outcomes_is_flagged_but_keeps_its_score():
    r = round_(unknown_strikes(RED, 10) + strikes(BLUE, 2))
    c = rules.score(r, A, W)
    assert c.winner == RED
    assert rules.sensitivity(r, A, W, c) == {rules.Sensitivity.unknown_outcomes}
    assert rules.score(r, A, W) == c


def test_events_of_uncertain_attribution_add_to_nobody_but_show_when_they_could_turn_the_round():
    lead = strikes(RED, 4) + strikes(BLUE, 3)
    doubt = strikes(BLUE, 5, tag="x", p_owner=0.4)
    c = rules.score(round_(lead, unattributed=doubt), A, W)
    assert c == rules.score(round_(lead), A, W)  # nobody's
    assert rules.sensitivity(round_(lead, unattributed=doubt), A, W, c) == {rules.Sensitivity.unattributed}
    assert rules.sensitivity(round_(strikes(RED, 20) + strikes(BLUE, 1), unattributed=doubt[:1]), A, W,
                             rules.score(round_(strikes(RED, 20) + strikes(BLUE, 1)), A, W)) == frozenset()


def visibility_round(blue_attempt_scale: float = 1.0) -> RoundInput:
    """Like the sample's R1: the camera sees red (Volkanovski) from the front and blue (Topuria)
    mostly from behind, so blue's strikes are caught less; red is ahead on volume only."""
    red = measures(facing_away=0.17, wrists=0.86, pace=9.0, aggressiveness=0.6, aggr_parts=(0.6, 0.6, 0.6),
                   significant_attempts=45, significant_landed=2)
    blue = measures(facing_away=0.35, wrists=0.72, pace=4.2 * blue_attempt_scale, aggressiveness=0.4,
                    aggr_parts=(0.4, 0.4, 0.4), significant_attempts=21, significant_landed=1)
    return round_(strikes(RED, 2) + unknown_strikes(RED, 20, t0=20.0) + strikes(BLUE, 1)
                  + unknown_strikes(BLUE, 14, t0=21.0), red=red, blue=blue)


def test_a_round_that_turns_with_the_catch_gap_is_flagged_without_changing_the_score():
    r = visibility_round()
    low, factor = rules.visibility_gap(r, W)
    assert low == BLUE and 1.5 < factor < 1.7  # (1 - 0.17) x 0.86 / ((1 - 0.35) x 0.72)
    c = rules.score(r, A, W)
    assert c.winner == RED
    assert rules.Sensitivity.visibility in rules.sensitivity(r, A, W, c)
    assert rules.score(r, A, W) == c  # the check never changes the score
    # the same round with fighters seen alike: no visibility check
    alike = replace(r, fighters=(replace(r.fighters[0], facing_away=0.3, wrists=0.8),
                                 replace(r.fighters[1], facing_away=0.3, wrists=0.8)))
    assert rules.visibility_gap(alike, W) is None
    assert rules.Sensitivity.visibility not in rules.sensitivity(alike, A, W, rules.score(alike, A, W))


# ---- the round as a whole --------------------------------------------------------------------------------------------

def test_edges_and_the_most_effective_attacks():
    kd = sign(RED, DamageType.knockdown, severity=0.9, confidence=0.8, t=100.0, linked="s0-2")
    r = round_([*strikes(RED, 8), kd, *strikes(BLUE, 2), action(BLUE, ItemKind.takedown)],
               blue=measures(control_s=30.0, active_control_s=10.0, passive_control_s=20.0))
    c = rules.score(r, A, W)
    damage, grappling = rules.edges(r, c, W)
    assert (damage.side, damage.strength) == (RED, EdgeStrength.large)
    assert grappling.side == BLUE and grappling.strength != EdgeStrength.none
    top = rules.top_attacks(r, c, W)
    assert top[0][:2] == ("s0-2", RED)  # the knockdown and the strike that caused it are one attack
    assert len(top) == 5 and [eid for eid, _, _ in top].count("s0-2") == 1
    unseen = replace(r, grappling_unmeasured=True)
    assert rules.edges(unseen, rules.score(unseen, A, W), W)[1].strength == EdgeStrength.unmeasured


def test_defense_is_not_scored():
    # blue only defends: red's blocked strikes give blue nothing (owners certain here: an uncertain owner
    # would hand blue the expected share of strikes that may have been his)
    r = round_(strikes(RED, 10, StrikeOutcome.blocked, p_land=0.0, p_owner=1.0)
               + strikes(RED, 4, StrikeOutcome.landed, p_owner=1.0))
    c = rules.score(r, A, W)
    assert c.effects[BLUE].e == 0 and c.winner == RED


# ---- from the effective analysis (features) --------------------------------------------------------------------------

FPS, HZ, FRAMES = 30.0, 10.0, 1800
R, B = FighterId.fighter_a, FighterId.fighter_b


def event(eid: str, type_: EventType, actor: FighterId, at_s: float, **kw) -> FightEvent:
    f = int(at_s * FPS)
    base = dict(event_id=eid, type=type_, actor=actor, target=B if actor == R else R, start_frame=f - 3,
                end_frame=f + 3, start_ms=(f - 3) * 1000 / FPS, end_ms=(f + 3) * 1000 / FPS, peak_frame=f,
                peak_ms=f * 1000 / FPS, confidence=0.8, attribution_confidence=0.9, data_origin=DataOrigin.measured)
    return FightEvent(**{**base, **kw})


def strike_event(eid, actor, at_s, outcome, **kw) -> FightEvent:
    return event(eid, EventType.punch, actor, at_s, target_zone=TargetZone.head, outcome=outcome, significant=True,
                 **kw)


def analysis() -> fm.Inputs:
    events = [
        strike_event("punch-a-60", R, 2.0, StrikeOutcome.landed, outcome_confidence=0.7),
        strike_event("punch-b-150", B, 5.0, StrikeOutcome.blocked, outcome_confidence=0.65),
        strike_event("punch-a-240", R, 8.0, StrikeOutcome.unknown, evidence=[EvidenceSignal.zone_contact]),
        strike_event("punch-a-270", R, 9.0, StrikeOutcome.missed, outcome_confidence=0.7),
        strike_event("punch-b-300", B, 10.0, StrikeOutcome.unknown, attribution_confidence=0.3,
                     attribution_uncertain=True),  # "Kime ait belirsiz"
        strike_event("punch-b-330", B, 11.0, StrikeOutcome.unknown, attribution_confidence=0.35,
                     attribution_uncertain=True, evidence=[EvidenceSignal.identity_inferred]),  # "Kimlik çıkarımı"
        event("takedown-a-360", EventType.takedown, R, 12.0, brief=True),
        event("hidden_grappling-a-450", EventType.hidden_grappling, R, 15.0, confidence=0.3,
              evidence=[EvidenceSignal.opponent_hidden]),
        strike_event("punch-a-1200", R, 40.0, StrikeOutcome.landed, outcome_confidence=0.8),  # round 2
    ]
    damage = [DamageSignal(signal_id="knockdown-b-90", type=DamageType.knockdown, kind=DamageKind.immediate, frame=90,
                           time_ms=3000.0, target_fighter=B, by_fighter=R, severity=0.8, confidence=0.4,
                           attribution_confidence=0.9, linked_event_id="knockdown-a-90", data_origin=DataOrigin.measured)]
    n = int(FRAMES / FPS * HZ)
    signals = {"sample_ms": np.arange(n) * 1000 / HZ, "valid": np.ones((2, n), bool),
               "activity": np.full((2, n), 0.5, np.float32), "hand_speed": np.full((2, n), 2.0, np.float32),
               "foot_speed": np.full((2, n), 1.0, np.float32), "approach": np.zeros((2, n), np.float32),
               "movement": np.full((2, n), 2, np.int8), "posture": np.zeros((2, n), np.int8),
               "camera_known": np.ones(n, bool), "distance": np.full(n, 2.0),
               "facing_away": np.zeros((2, n), np.int8), "wrists_measured": np.ones((2, n), np.float32)}
    state = np.full(FRAMES, gm.DISTANCE, np.int8)
    state[450:900] = gm.UNKNOWN  # 15 of round 1's 30 s: a fighter not measured ...
    hidden = np.full(FRAMES, gm.UNKNOWN, np.int8)
    hidden[450:700] = gm.TIED_UP  # ... and part of it estimated tied up (hidden opponent)
    frames = {"grappling": state, "clinch_by": np.full(FRAMES, -1, np.int8), "grappling_hidden": hidden}
    data = motion_store.EventsData(events=events, runs=[], stats=[{}, {}], camera_known_share=1.0, signals=signals,
                                   damage=damage, frames=frames, phases={})
    return fm.prepare(data, [], fps=FPS, frame_count=FRAMES, segments=[], windows=[(1, 0, 899), (2, 900, 1799)],
                      sample_hz=HZ, f=FeatureSettings(), events_key="ek")


def built(inp: fm.Inputs | None = None) -> RoundInput:
    inp = inp or analysis()
    rep = fm.report("f" * 32, inp, [(1, 0, 899), (2, 900, 1799)], FeatureSettings(), MotionSettings())
    return ri_mod.build(inp, rep.scopes[1], W, FeatureSettings(), partial=False)


def test_the_round_input_reads_the_effective_analysis():
    r = built()
    by_ref = {it.ref: it for it in r.items}
    assert set(by_ref) == {"punch-a-60", "punch-b-150", "punch-a-240", "takedown-a-360", "knockdown-b-90"}
    assert by_ref["punch-a-60"].p_land == 0.7 and not by_ref["punch-a-60"].unknown
    assert by_ref["punch-b-150"].p_land == pytest.approx(0.35 * W.strikes.blocked_leak)
    assert by_ref["punch-a-240"].p_land == W.strikes.unknown_zone_contact and by_ref["punch-a-240"].unknown
    assert by_ref["takedown-a-360"].kind == ItemKind.brief_takedown
    kd = by_ref["knockdown-b-90"]  # by red on blue, confidence 0.4: weighs, but is not significant by itself
    assert (kd.fighter, kd.kind, kd.qualifies, kd.evidence_id) == (RED, ItemKind.immediate, False, "knockdown-a-90")
    # the missed strike is no item; the uncertain one is apart; the inferred one and the estimate are nowhere
    assert [u.ref for u in r.unattributed] == ["punch-b-300"]
    assert (r.number, r.partial, r.legacy_outcomes, r.measured_share) == (1, False, False, 1.0)
    assert r.unknown_share == pytest.approx(0.5, abs=0.01) and r.hidden_share == pytest.approx(0.278, abs=0.01)
    assert r.grappling_unmeasured and not r.insufficient_data


def test_the_hidden_opponent_estimate_and_who_was_seen_credit_nobody():
    inp = analysis()
    without = replace(inp, events=[e for e in inp.events if e.type != EventType.hidden_grappling],
                      frames={**inp.frames, "grappling_hidden": np.full(FRAMES, gm.UNKNOWN, np.int8)})
    a, b = built(inp), built(without)
    assert a.items == b.items and a.fighters == b.fighters
    for jw in JUDGES:
        ca, cb = rules.score(a, jw, W), rules.score(b, jw, W)
        assert (ca.red, ca.blue, ca.effects) == (cb.red, cb.blue, cb.effects)
        assert ReasonCode.grappling_unmeasured in codes(ca)
