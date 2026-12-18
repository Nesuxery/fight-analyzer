"""The judging engine as a whole (v2 Bölüm 4.3–4.5, the match tests of 4.7): three judges over
the rounds, the Monte Carlo confidence, the finish suggestion and the match outcome.

The outcome tables give each judge's round scores directly (CardRound); the engine tests run
a small synthetic analysis through features.report like the API does, and judge_analysis (the
API's and the export's way in, v2 Bölüm 4c) with its result cache. The weights file is the real
one (abc_2025_v1.json).
"""

from __future__ import annotations

import ast
import itertools
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from fight_analyzer import features as fm
from fight_analyzer import judging, nonfight
from fight_analyzer.config import FeatureSettings, JudgingSettings, MotionSettings
from fight_analyzer.contracts import (
    BoutConfig,
    ConfidenceBand,
    ConfidenceCap,
    Corner,
    DamageKind,
    DamageSignal,
    DamageType,
    DataOrigin,
    DecisionType,
    EventType,
    ExcludedSegment,
    ExclusionReason,
    ExclusionSignal,
    ExclusionSource,
    FINISHES,
    FighterId,
    FightEvent,
    FinishMethod,
    FinishSignal,
    JudgingResult,
    MatchEnding,
    MatchSetup,
    OutcomeType,
    PointDeduction,
    ReasonCode,
    RoundSegment,
    RoundSource,
    RoundStatus,
    StrikeOutcome,
    SuggestedFinish,
    TargetZone,
    TimeSource,
)
from fight_analyzer.judging import engine, outcome, rules
from fight_analyzer.judging.__main__ import table
from fight_analyzer.judging.montecarlo import EVEN, RoundDraws, draw_round, unseen_sigma
from fight_analyzer.judging.round_input import FighterMeasures, Item, ItemKind, RoundInput
from fight_analyzer.judging.weights import load
from fight_analyzer.motion import grappling as gm
from fight_analyzer.motion import store as motion_store

W = load("abc_2025_v1.json")
IDS = [p.judge_id for p in W.profiles]
JUDGES = [rules.judge_weights(W, j) for j in IDS]
R, B = FighterId.fighter_a, FighterId.fighter_b


# ---- the outcome from given cards ----------------------------------------------------------------------------

def card(index: int, *cards: tuple[int, int], partial=False, unmeasured=False, deducted=(0, 0),
         level=ConfidenceBand.medium) -> outcome.CardRound:
    """A scored round: one (red, blue) per judge (the same for all three when one is given); its
    Monte Carlo draws repeat the cards (the cards are certain)."""
    cards = cards if len(cards) == 3 else cards * 3
    red = np.array([[c[0] + deducted[0]] * 20 for c in cards], np.int8)
    blue = np.array([[c[1] + deducted[1]] * 20 for c in cards], np.int8)
    winners = [None if a == b else 0 if a > b else 1 for a, b in cards]
    has, value = engine._majority(winners)
    draws = RoundDraws(red=red, blue=blue,
                       winner=np.where(red > blue, 0, np.where(blue > red, 1, EVEN)).astype(np.int8))
    return outcome.CardRound(index=index, partial=partial, cards=tuple(cards), deducted=deducted, draws=draws,
                             unmeasured=unmeasured, level=level, winner=value if has else None, margin=0.2,
                             key_reason=None)


def listed(*rounds: outcome.CardRound | None, complete=True) -> list[outcome.Listed]:
    return [outcome.Listed(index=n, complete=complete and r is not None, scored=r)
            for n, r in enumerate(rounds, start=1)]


def decide(rounds, ending=None, scheduled=3, suggestion=None):
    return outcome.decide(rounds, ending or MatchEnding(), suggestion, scheduled, IDS, W)


@pytest.mark.parametrize("third, kind, winner", [
    ([(10, 9)] * 3, DecisionType.unanimous, Corner.red),  # 29-28 x3
    ([(10, 9), (10, 9), (9, 10)], DecisionType.split, Corner.red),  # 29-28, 29-28, 28-29
    ([(10, 9), (10, 9), (9, 9)], DecisionType.majority, Corner.red),  # 29-28, 29-28, 28-28
    ([(9, 9), (9, 9), (10, 9)], DecisionType.majority_draw, None),  # 28-28, 28-28, 29-28
    ([(10, 9), (9, 10), (9, 9)], DecisionType.split_draw, None),  # 29-28, 28-29, 28-28
])
def test_the_decision_types(third, kind, winner):
    o = decide(listed(card(1, (10, 9)), card(2, (9, 10)), card(3, *third)), MatchEnding(method=FinishMethod.decision))
    assert (o.type, o.decision_type, o.winner, o.withheld, o.user_confirmed) == (OutcomeType.decision, kind, winner,
                                                                                False, True)
    totals = [(t.red, t.blue) for t in o.judge_totals]
    assert totals == [(19 + a, 19 + b) for a, b in third]
    assert o.summary_reasons[0].code == (ReasonCode.draw if winner is None else ReasonCode.rounds_won)
    assert o.confidence.p_result == 1.0 and o.confidence.level == ConfidenceBand.medium  # 'high' is held off
    assert ConfidenceCap.max_level in o.confidence.caps


def test_without_an_ending_a_full_recording_is_an_assumed_decision():
    o = decide(listed(card(1, (10, 9)), card(2, (10, 9)), card(3, (9, 10))))
    assert (o.type, o.winner, o.user_confirmed) == (OutcomeType.decision, Corner.red, False)
    assert o.summary_reasons[0].code == ReasonCode.assumed_decision
    won = o.summary_reasons[1]
    assert (won.code, won.params["rounds"], won.params["other_rounds"]) == (ReasonCode.rounds_won, "1,2", "3")


def test_a_confirmed_finish_comes_before_the_cards():
    cards = listed(card(1, (10, 8)), card(2, (10, 9), unmeasured=True))
    ko = MatchEnding(method=FinishMethod.ko, winner=B, round=2, time_s=212.0)
    o = decide(cards, ko)
    assert (o.type, o.winner, o.method, o.round, o.time_s, o.user_confirmed) == (
        OutcomeType.finish, Corner.blue, FinishMethod.ko, 2, 212.0, True)
    assert not o.withheld and o.confidence is None  # the user's input, an unmeasured round changes nothing
    # shown, they decide nothing; the round the bout was stopped in is not on them (user decision 5 Dec 2026)
    assert [(t.red, t.blue) for t in o.judge_totals] == [(10, 8)] * 3
    assert o.through_round == 1


def test_an_incomplete_recording_names_no_winner():
    o = decide(listed(card(1, (10, 9)), card(2, (10, 9)), None))
    assert (o.type, o.winner, o.leader, o.through_round) == (OutcomeType.incomplete, None, Corner.red, 2)
    assert [r.code for r in o.summary_reasons] == [ReasonCode.recording_incomplete, ReasonCode.rounds_unscored]
    assert o.summary_reasons[1].params == {"rounds": "3"}
    # a last round the recording cuts off does not count either
    o = decide([*listed(card(1, (10, 9)), card(2, (9, 10))), outcome.Listed(3, False, card(3, (10, 9), partial=True))])
    assert (o.type, o.leader, o.through_round) == (OutcomeType.incomplete, None, 2)  # level after R2


def test_an_unmeasured_round_that_could_change_the_result_withholds_the_winner():
    # R1 "Ölçülemedi"; R2 and R3 split: R1 decides the bout either way -> "Kesin tahmin yok"
    o = decide(listed(card(1, (10, 9), unmeasured=True), card(2, (10, 9)), card(3, (9, 10))))
    assert (o.type, o.winner, o.withheld, o.decision_type, o.confidence) == (OutcomeType.decision, None, True, None,
                                                                            None)
    assert o.summary_reasons[-1].code == ReasonCode.unmeasured_pivotal
    assert o.summary_reasons[-1].params == {"rounds": "1"}
    # a 10-8 and a 10-9 cannot be undone by the unmeasured round: the winner is named
    o = decide(listed(card(1, (9, 10), unmeasured=True), card(2, (10, 8)), card(3, (10, 9))))
    assert (o.winner, o.withheld) == (Corner.red, False)
    # the same holds for who leads in an incomplete recording
    o = decide(listed(card(1, (10, 9), unmeasured=True), card(2, (9, 10)), None))
    assert (o.type, o.leader, o.withheld) == (OutcomeType.incomplete, None, True)


@pytest.mark.parametrize("ending", [
    MatchEnding(method=FinishMethod.submission, winner=R, round=2, time_s=95.0),
    MatchEnding(method=FinishMethod.disqualification, winner=B, round=2),
    MatchEnding(method=FinishMethod.no_contest, round=2),
    MatchEnding(method=FinishMethod.accidental_foul, round=2, time_s=40.0),  # too early: no contest
], ids=["finish", "dq", "no-contest", "foul-no-contest"])
def test_a_stoppage_leaves_its_round_off_the_totals(ending):
    rounds = listed(card(1, (10, 9)), card(2, (9, 10), partial=True))
    o = decide(rounds, ending)
    assert ([(t.red, t.blue) for t in o.judge_totals], o.through_round) == ([(10, 9)] * 3, 1)
    # stopped in R1: nothing on the cards
    o = decide(rounds[:1], ending.model_copy(update={"round": 1}))
    assert (o.judge_totals, o.through_round) == ([], None)


def test_a_stoppage_without_its_round_ends_in_the_last_listed_round():
    o = decide(listed(card(1, (10, 9)), card(2, (9, 10), partial=True)), MatchEnding(method=FinishMethod.ko_tko, winner=R))
    assert ([(t.red, t.blue) for t in o.judge_totals], o.through_round) == ([(10, 9)] * 3, 1)


def test_an_accidental_foul_is_a_technical_decision_after_enough_rounds_else_no_contest():
    rounds = listed(card(1, (10, 9)), card(2, (9, 10)), card(3, (10, 10), partial=True))
    o = decide(rounds, MatchEnding(method=FinishMethod.accidental_foul, round=3, time_s=40.0))
    assert (o.type, o.through_round, o.decision_type) == (OutcomeType.technical_decision, 3, DecisionType.unanimous_draw)
    assert o.summary_reasons[0].params == {"completed": 2, "needed": 2}  # the stopped round is scored too (10-10)
    o = decide(rounds[:2], MatchEnding(method=FinishMethod.accidental_foul, round=2))
    assert (o.type, o.winner) == (OutcomeType.no_contest, None)
    assert o.summary_reasons[0].params == {"completed": 1, "needed": 2, "accidental_foul": 1}
    o = decide(rounds, MatchEnding(method=FinishMethod.accidental_foul, round=3), scheduled=5)
    assert o.type == OutcomeType.no_contest  # 5 rounds: 3 completed are needed


def test_disqualification_and_no_contest_are_only_the_users():
    rounds = listed(card(1, (10, 9)), card(2, (10, 9)))
    o = decide(rounds, MatchEnding(method=FinishMethod.disqualification, winner=B, round=2))
    assert (o.type, o.winner, o.user_confirmed) == (OutcomeType.dq, Corner.blue, True)
    o = decide(rounds, MatchEnding(method=FinishMethod.no_contest, round=2))
    assert (o.type, o.winner) == (OutcomeType.no_contest, None)


def test_very_close_rounds_that_could_change_the_result_hold_the_confidence():
    o = decide(listed(card(1, (10, 9), level=ConfidenceBand.very_close), card(2, (10, 9)), card(3, (9, 10))))
    assert o.winner == Corner.red and o.confidence.level == ConfidenceBand.very_close
    assert ConfidenceCap.close_rounds in o.confidence.caps and o.confidence.pivotal_rounds == [1]
    o = decide(listed(card(1, (10, 9), level=ConfidenceBand.low), card(2, (10, 9)), card(3, (9, 10))))
    assert o.confidence.level == ConfidenceBand.low and ConfidenceCap.low_data_rounds in o.confidence.caps


# ---- the Monte Carlo ------------------------------------------------------------------------------------------

def measures(**kw) -> FighterMeasures:
    base = dict(active_control_s=0.0, passive_control_s=0.0, control_s=0.0, one_sided_s=0.0, pace=5.0, time_share=0.1,
                aggressiveness=0.5, aggr_parts=(0.5, 0.5, 0.5), area_control=0.5, facing_away=0.1, wrists=0.9,
                significant_landed=0, significant_attempts=10, takedowns=0, reversals=0, submission_attempts=0)
    return FighterMeasures(**{**base, **kw})


def strikes(i: int, n: int, p_land=0.8) -> list[Item]:
    return [Item(ref=f"s{i}-{k}", kind=ItemKind.strike, fighter=i, time_s=10.0 + 3 * k, p_include=0.8, p_owner=0.95,
                 p_land=p_land, outcome=StrikeOutcome.landed, significant=True) for k in range(n)]


def a_round(items, red=None, blue=None) -> RoundInput:
    return RoundInput(number=1, partial=False, fight_s=300.0, items=tuple(items), unattributed=(),
                      fighters=(red or measures(), blue or measures()), aggr_weights=(0.5, 0.25, 0.25),
                      measured_share=0.95, unknown_share=0.05, hidden_share=0.0, insufficient_data=False,
                      grappling_unmeasured=False, legacy_outcomes=False)


def test_the_monte_carlo_is_the_same_for_the_same_input_and_seed():
    r = a_round(strikes(0, 12) + strikes(1, 8))
    a, b = draw_round(r, JUDGES, W, W.monte_carlo.seed), draw_round(r, JUDGES, W, W.monte_carlo.seed)
    assert (a.red == b.red).all() and (a.blue == b.blue).all() and a.red.shape == (3, W.monte_carlo.samples)
    assert 0 < (a.panel == 0).mean() < 1  # a real spread, drawn the same way twice


def test_strikes_the_camera_missed_widen_only_the_confidence_and_most_for_the_less_visible_fighter():
    seen = measures(facing_away=0.1, wrists=0.9)
    hidden = measures(facing_away=0.5, wrists=0.6)  # blue: his back to the camera, wrists often unmeasured
    r = a_round(strikes(0, 12) + strikes(1, 8), red=seen, blue=hidden)
    t = rules.Table.of(r.items)
    s_red, s_blue = unseen_sigma(r, t, W)
    assert s_blue > s_red > 0
    off = W.model_copy(update={"unseen": W.unseen.model_copy(update={"max_sigma": 1e-9})})
    with_noise, without = draw_round(r, JUDGES, W, 7), draw_round(r, JUDGES, off, 7)
    point = [rules.score(r, jw, W) for jw in JUDGES]
    assert all(c.winner == 0 for c in point)  # the cards do not change: the point estimate has no noise
    assert (with_noise.panel == 0).mean() < (without.panel == 0).mean()


# ---- the engine on a synthetic analysis ---------------------------------------------------------------------

FPS, HZ = 30.0, 10.0
KEYS = itertools.count()  # every synthetic analysis its own events key (the features cache keys on it)


def event(eid: str, type_: EventType, actor: FighterId, at_s: float, **kw) -> FightEvent:
    f = int(at_s * FPS)
    base = dict(event_id=eid, type=type_, actor=actor, target=B if actor == R else R, start_frame=f - 3,
                end_frame=f + 3, start_ms=(f - 3) * 1000 / FPS, end_ms=(f + 3) * 1000 / FPS, peak_frame=f,
                peak_ms=f * 1000 / FPS, confidence=0.85, attribution_confidence=0.95, data_origin=DataOrigin.measured)
    return FightEvent(**{**base, **kw})


def punch(eid: str, actor: FighterId, at_s: float, outcome_=StrikeOutcome.landed) -> FightEvent:
    return event(eid, EventType.punch, actor, at_s, target_zone=TargetZone.head, outcome=outcome_, significant=True,
                 outcome_confidence=0.8)


def segment(n: int, a: int, b: int, *, partial=False, clock_end: float | None = None) -> RoundSegment:
    return RoundSegment(index=n, start_frame=a, end_frame=b, video_start_s=a / FPS, video_end_s=(b + 1) / FPS,
                        clock_start=30.0 if clock_end is not None else None, clock_end=clock_end,
                        source=RoundSource.ocr if clock_end is not None else RoundSource.manual, confidence=0.9,
                        partial=partial)


def events_data(events, damage=(), *, frames=2100, unknown=None) -> motion_store.EventsData:
    """A synthetic analysis' cached events: both fighters always measured, at distance (the
    grappling state unknown over `unknown`, a frame range)."""
    n = int(frames / FPS * HZ)
    signals = {"sample_ms": np.arange(n) * 1000 / HZ, "valid": np.ones((2, n), bool),
               "activity": np.full((2, n), 0.5, np.float32), "hand_speed": np.full((2, n), 2.0, np.float32),
               "foot_speed": np.full((2, n), 1.0, np.float32), "approach": np.zeros((2, n), np.float32),
               "movement": np.full((2, n), 2, np.int8), "posture": np.zeros((2, n), np.int8),
               "camera_known": np.ones(n, bool), "distance": np.full(n, 2.0),
               "facing_away": np.zeros((2, n), np.int8), "wrists_measured": np.ones((2, n), np.float32)}
    state = np.full(frames, gm.DISTANCE, np.int8)
    if unknown is not None:
        state[unknown[0]:unknown[1]] = gm.UNKNOWN
    return motion_store.EventsData(events=list(events), runs=[], stats=[{}, {}], camera_known_share=1.0,
                                   signals=signals, damage=list(damage),
                                   frames={"grappling": state, "clinch_by": np.full(frames, -1, np.int8)}, phases={})


def a_case(events, damage=(), *, frames=2100, rounds=((1, 0, 899, False, None), (2, 900, 1599, True, 8.0)),
           segments=(), unknown=None, ending=None, deductions=(), scheduled=3) -> engine.Case:
    data = events_data(events, damage, frames=frames, unknown=unknown)
    windows = [(n_, a, b) for n_, a, b, _, _ in rounds]
    inp = fm.prepare(data, [], fps=FPS, frame_count=frames, segments=list(segments), windows=windows, sample_hz=HZ,
                     f=FeatureSettings(), events_key=f"engine-test-{next(KEYS)}")
    rep = fm.report("f" * 32, inp, windows, FeatureSettings(), MotionSettings())
    feats = {sc.round: sc for sc in rep.scopes[1:]}
    slots = tuple(engine.RoundSlot(segment(n_, a, b, partial=p, clock_end=c), feats[n_]) for n_, a, b, p, c in rounds)
    return engine.Case(job_id="f" * 32, data_origin=DataOrigin.measured, inp=inp, rounds=slots,
                       bout=BoutConfig(scheduled_rounds=scheduled, round_length_s=30.0), ending=ending or MatchEnding(),
                       deductions=tuple(deductions))


def post_fight(a: int, b: int) -> ExcludedSegment:
    return ExcludedSegment(start_frame=a, end_frame=b, reason=ExclusionReason.post_fight, source=ExclusionSource.auto,
                           auto_id=f"post_fight-{a}-{b}", confidence=0.6, signals=[ExclusionSignal.scorebug_missing])


def red_round_blue_knockout() -> list:
    """R1: red lands six to blue's two. R2: blue drops red 8 s before the stop (52 s, R2 22 s)."""
    ev = [punch(f"punch-a-{k}", R, 3.0 + 3 * k) for k in range(6)] + [punch(f"punch-b-{k}", B, 4.5 + 6 * k)
                                                                        for k in range(2)]
    ev += [punch("punch-b-r2", B, 40.0), event("knockdown-b-1560", EventType.knockdown, B, 52.0, confidence=0.7)]
    kd = DamageSignal(signal_id="kd-1560", type=DamageType.knockdown, kind=DamageKind.immediate, frame=1560,
                      time_ms=52000.0, target_fighter=R, by_fighter=B, severity=0.8, confidence=0.7,
                      attribution_confidence=0.95, linked_event_id="knockdown-b-1560", data_origin=DataOrigin.measured)
    return [ev, [kd]]


def test_the_engine_scores_the_rounds_suggests_the_finish_and_never_applies_it_unconfirmed():
    ev, dmg = red_round_blue_knockout()
    res = engine.judge(a_case(ev, dmg, segments=[post_fight(1600, 2099)]), W, FeatureSettings())
    assert JudgingResult.model_validate_json(res.model_dump_json()) == res  # the contract
    assert (res.ruleset, res.weights_version, res.seed, res.samples) == ("abc_2025", "abc_2025_v1", 2025, 300)
    r1, r2 = res.rounds
    assert (r1.status, r1.winner, (r1.red, r1.blue)) == (RoundStatus.complete, Corner.red, (10, 9))
    assert [(j.judge_id, j.red, j.blue) for j in r1.judges] == [("A", 10, 9), ("B", 10, 9), ("C", 10, 9)]
    assert r1.confidence.p_red > 0.5 and r1.confidence.level in (ConfidenceBand.low, ConfidenceBand.medium)
    assert r2.status == RoundStatus.partial and r2.winner == Corner.blue  # stopped: 10-10 would be possible
    s = res.finish_suggestion
    assert (s.round, s.time_s, s.time_source, s.method, s.winner) == (2, 22.0, TimeSource.clock,
                                                                       SuggestedFinish.ko_tko, Corner.blue)
    assert {FinishSignal.round_short, FinishSignal.clock_stopped, FinishSignal.post_fight,
            FinishSignal.late_knockdown} <= set(s.signals) and s.evidence_event_ids == ["knockdown-b-1560"]
    o = res.outcome
    assert (o.type, o.winner, o.method, o.user_confirmed, o.round) == (OutcomeType.finish, Corner.blue, None, False, 2)
    assert ConfidenceCap.suggested in o.confidence.caps
    # confirmed by the user: the finish is the user's
    ko = MatchEnding(method=FinishMethod.tko, winner=B, round=2)
    o = engine.judge(a_case(ev, dmg, segments=[post_fight(1600, 2099)], ending=ko), W, FeatureSettings()).outcome
    assert (o.method, o.user_confirmed, o.time_s, o.time_source) == (FinishMethod.tko, True, 22.0, TimeSource.clock)


def test_a_recording_that_just_ends_is_incomplete_not_a_finish():
    ev, _ = red_round_blue_knockout()
    res = engine.judge(a_case(ev[:8], frames=1600), W, FeatureSettings())  # no knockdown, nothing after R2
    assert res.finish_suggestion is None
    o = res.outcome
    assert (o.type, o.winner, o.leader, o.through_round) == (OutcomeType.incomplete, None, Corner.red, 1)
    assert [r.status for r in res.rounds] == [RoundStatus.complete, RoundStatus.partial, RoundStatus.no_data]


def test_the_same_input_and_seed_give_the_same_result():
    ev, dmg = red_round_blue_knockout()
    case = a_case(ev, dmg, segments=[post_fight(1600, 2099)])
    a, b = engine.judge(case, W, FeatureSettings()), engine.judge(case, W, FeatureSettings())
    assert a.model_dump_json() == b.model_dump_json()


def test_momentum_is_not_read_by_the_judges():
    package = Path(engine.__file__).parent
    for path in package.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        names = [a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names]
        names += [f"{n.module}" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module]
        assert not any("momentum" in x for x in names), path.name


def test_a_round_whose_grappling_was_mostly_unseen_is_unmeasured_with_a_low_confidence():
    ev, _ = red_round_blue_knockout()
    res = engine.judge(a_case(ev[:8], frames=1600, unknown=(0, 600)), W, FeatureSettings())  # R1: 20 of 30 s unknown
    r1 = res.rounds[0]
    assert r1.unmeasured and r1.data_quality.grappling_unmeasured and r1.data_quality.unknown_share >= 0.5
    assert r1.red is not None  # the most likely score stays (in the details)
    assert r1.reasons[0].code == ReasonCode.round_unmeasured
    assert ConfidenceCap.unmeasured in r1.confidence.caps
    assert r1.confidence.level in (ConfidenceBand.very_close, ConfidenceBand.low)
    assert all(ReasonCode.grappling_unmeasured in [x.code for x in j.reasons] for j in r1.judges)


def test_a_completed_round_with_nothing_to_tell_the_fighters_apart_is_not_scored():
    res = engine.judge(a_case([], frames=1800, rounds=((1, 0, 899, False, None), (2, 900, 1799, False, None)),
                              scheduled=2, ending=MatchEnding(method=FinishMethod.decision)), W, FeatureSettings())
    assert [(r.status, r.red, r.blue) for r in res.rounds] == [(RoundStatus.no_data, None, None)] * 2
    assert res.rounds[0].reasons[0].params == {"why": "no_difference"}  # never 10-10 in a completed round
    assert (res.outcome.type, res.outcome.winner) == (OutcomeType.incomplete, None)


def test_deductions_come_off_the_cards_of_their_round():
    ev, dmg = red_round_blue_knockout()
    taken = [PointDeduction(round=1, fighter_id=R, points=1)]
    res = engine.judge(a_case(ev, dmg, segments=[post_fight(1600, 2099)], deductions=taken), W, FeatureSettings())
    r1 = res.rounds[0]
    assert (r1.red, r1.blue, r1.winner) == (9, 9, None)
    assert all((j.deducted_red, j.deducted_blue) == (1, 0) and j.reasons[1].code == ReasonCode.deduction
               for j in r1.judges)
    assert r1.confidence.p_red > 0.5  # the judges' view of the round, before the referee's deduction


def test_a_confirmed_ko_tko_is_a_finish_with_its_winner():
    """'Onayla' stores KO/TKO unless the user picks KO or TKO: a knockdown does not mean a KO."""
    assert FinishMethod.ko_tko in FINISHES
    with pytest.raises(ValueError):
        MatchEnding(method=FinishMethod.ko_tko)  # a finish needs its winner
    with pytest.raises(ValueError):
        MatchEnding(method=FinishMethod.decision, winner=R)  # decisions are computed, never entered
    with pytest.raises(ValueError):
        MatchEnding(method=FinishMethod.accidental_foul)  # needs the round it was stopped in
    ending = MatchEnding(method=FinishMethod.ko_tko, winner=B, round=2, time_s=212.0)
    o = decide(listed(card(1, (10, 9)), card(2, (9, 10))), ending)
    assert (o.type, o.winner, o.method, o.round, o.time_s, o.user_confirmed) == (
        OutcomeType.finish, Corner.blue, FinishMethod.ko_tko, 2, 212.0, True)
    assert o.summary_reasons[0].params["method"] == "ko_tko"
    # the time after the stop is not fight time, as for KO and TKO
    r1, r2 = segment(1, 0, 899), segment(2, 900, 1599, partial=True)
    (*_, after) = nonfight.from_rounds([r1, r2], 3, ending, 2100)
    assert (after.reason, after.start_frame, after.end_frame) == (ExclusionReason.post_fight, 1600, 2099)


def test_without_rounds_every_round_is_not_scored():
    """User answer of 5 Dec 2026: no round boundaries -> every round 'Puanlanamadı' (the interface
    points to Maç ayarları); the whole video is never taken for round 1."""
    res = engine.judge(a_case([punch("punch-a-1", R, 3.0)], rounds=()), W, FeatureSettings())
    assert [(r.index, r.status, r.reasons[0].params["why"]) for r in res.rounds] == [
        (n, RoundStatus.no_data, "not_recorded") for n in (1, 2, 3)]
    assert res.finish_suggestion is None
    assert (res.outcome.type, res.outcome.winner, res.outcome.through_round) == (OutcomeType.incomplete, None, None)


def test_an_analysis_is_judged_once_until_one_of_its_inputs_changes():
    ev, dmg = red_round_blue_knockout()
    case = a_case(ev, dmg, segments=[post_fight(1600, 2099)])
    rounds = [s.segment for s in case.rounds]
    settings = SimpleNamespace(judging=JudgingSettings(), features=FeatureSettings(), motion=MotionSettings())
    loads: list[int] = []

    def ident():
        loads.append(1)
        return None  # identities from before the data-quality arrays: no tracking quality

    def run(match=None, rounds_=rounds, tracking="t1"):
        return judging.judge_analysis(case.job_id, case.inp, rounds_, case.bout, match, settings,
                                      tracking_key=tracking, ident=ident)

    a = run()
    assert a == engine.judge(case, W, FeatureSettings())  # the Case the API and the export build is the engine's
    assert run() is a and run(MatchSetup()) is a and loads == [1]  # from memory: the identity arrays not read again
    ko = MatchSetup(ending=MatchEnding(method=FinishMethod.ko_tko, winner=B, round=2))
    b = run(ko)
    assert b is not a and (b.outcome.method, b.outcome.user_confirmed) == (FinishMethod.ko_tko, True)
    deducted = run(MatchSetup(deductions=[PointDeduction(round=1, fighter_id=R, points=1)]))
    assert (deducted.rounds[0].red, deducted.rounds[0].blue) == (9, 9)
    moved = run(rounds_=[rounds[0].model_copy(update={"end_frame": 880}), rounds[1]])
    assert moved is not a and moved.rounds[0].end_frame == 880
    assert run(tracking="t2") is not a  # identities made again: the tracking quality may change
    assert len(loads) == 5


def test_the_command_line_table_names_the_estimate_and_the_rounds_it_could_not_score():
    ev, dmg = red_round_blue_knockout()
    res = engine.judge(a_case(ev[:8], frames=1600), W, FeatureSettings())  # R3 not in the recording
    text = table(res, {Corner.red: "Kırmızı", Corner.blue: "Mavi"})
    assert text.startswith("AI tahmini") and "abc_2025_v1" in text
    assert "R1" in text and "Kırmızı 10-9" in text and "puanlanamadı" in text
    assert "Kartlarda önde (R1 sonunda): Kırmızı" in text
