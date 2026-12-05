"""The live round card (v2 Bölüm 5): the round at the playback moment as the cards would score it
from what is known by then. Nothing after the frame is read, and on a round's last frame the live
card is that round's card exactly (user request, 5 Dec 2026)."""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest

from fight_analyzer import features as fm
from fight_analyzer import judging
from fight_analyzer.config import FeatureSettings, JudgingSettings, MotionSettings
from fight_analyzer.contracts import (
    BoutConfig,
    DamageKind,
    DamageSignal,
    DamageType,
    DataOrigin,
    FinishMethod,
    LivePhase,
    LiveRound,
    MatchEnding,
    MatchSetup,
    PointDeduction,
    RoundStatus,
)
from fight_analyzer.judging import live as live_mod
from fight_analyzer.motion import grappling as gm
from fight_analyzer.motion import store as motion_store

from .test_judging_engine import FPS, HZ, KEYS, B, R, W, post_fight, punch, red_round_blue_knockout, segment

SETTINGS = SimpleNamespace(judging=JudgingSettings(), features=FeatureSettings(), motion=MotionSettings())
JOB = "e" * 32
ROUNDS = ((1, 0, 899, False, None), (2, 900, 1599, True, 8.0))


def analysis(events, damage=(), *, frames=2100, rounds=ROUNDS, segments=()):
    """A synthetic analysis as the API has it: the rounds in effect and `prepare(windows)`."""
    n = int(frames / FPS * HZ)
    signals = {"sample_ms": np.arange(n) * 1000 / HZ, "valid": np.ones((2, n), bool),
               "activity": np.full((2, n), 0.5, np.float32), "hand_speed": np.full((2, n), 2.0, np.float32),
               "foot_speed": np.full((2, n), 1.0, np.float32), "approach": np.zeros((2, n), np.float32),
               "movement": np.full((2, n), 2, np.int8), "posture": np.zeros((2, n), np.int8),
               "camera_known": np.ones(n, bool), "distance": np.full(n, 2.0),
               "facing_away": np.zeros((2, n), np.int8), "wrists_measured": np.ones((2, n), np.float32)}
    data = motion_store.EventsData(events=list(events), runs=[], stats=[{}, {}], camera_known_share=1.0,
                                   signals=signals, damage=list(damage),
                                   frames={"grappling": np.full(frames, gm.DISTANCE, np.int8),
                                           "clinch_by": np.full(frames, -1, np.int8)}, phases={})
    key = f"live-test-{next(KEYS)}"

    def prepare(windows):
        return fm.prepare(data, [], fps=FPS, frame_count=frames, segments=list(segments), windows=windows,
                          sample_hz=HZ, f=FeatureSettings(), events_key=key)

    segs = [segment(n_, a, b, partial=p, clock_end=c) for n_, a, b, p, c in rounds]
    return SimpleNamespace(prepare=prepare, rounds=segs, windows=[(r.index, r.start_frame, r.end_frame) for r in segs])


BOUT = BoutConfig(scheduled_rounds=3, round_length_s=30.0)


def official(a, match=None):
    return judging.judge_analysis(JOB, a.prepare(a.windows), a.rounds, BOUT, match, SETTINGS)


def live(a, frame, match=None) -> LiveRound:
    return judging.live_round(JOB, a.prepare, a.rounds, BOUT, match, SETTINGS, frame)


def card(r) -> tuple:
    """What the cards show of a round, with how each judge got there."""
    return (r.index, r.status, r.red, r.blue, r.winner, r.decided_by, r.unmeasured,
            [(j.judge_id, j.red, j.blue, j.winner, j.decided_by, j.margin, j.deducted_red, j.deducted_blue)
             for j in r.judges], [t.event_id for t in r.top_attacks],
            None if r.confidence is None else (r.confidence.p_red, r.confidence.p_ten_eight, r.confidence.level))


@pytest.mark.parametrize("match", [
    None,
    MatchSetup(deductions=[PointDeduction(round=1, fighter_id=R, points=1)]),
    MatchSetup(ending=MatchEnding(method=FinishMethod.ko_tko, winner=B, round=2)),
], ids=["as-recorded", "deduction", "confirmed-finish"])
def test_on_a_rounds_last_frame_the_live_card_is_that_rounds_card(match):
    ev, dmg = red_round_blue_knockout()
    a = analysis(ev, dmg, segments=[post_fight(1600, 2099)])
    res = official(a, match)
    for r in a.rounds:
        out = live(a, r.end_frame, match)
        assert (out.phase, out.round, out.until_frame, out.ongoing) == (LivePhase.round, r.index, r.end_frame, False)
        mine = next(x for x in res.rounds if x.index == r.index)
        assert card(out.judged) == card(mine)
        assert out.judged.fighters == mine.fighters and out.judged.reasons == mine.reasons
        assert [j.reasons for j in out.judged.judges] == [j.reasons for j in mine.judges]
    assert LiveRound.model_validate_json(out.model_dump_json()) == out  # the contract


def test_inside_a_round_nothing_after_the_frame_is_read():
    ev, dmg = red_round_blue_knockout()
    early = [e for e in ev if (e.peak_frame or e.start_frame) <= 300]
    at = 300  # R1 10 s: red has landed three, blue one
    base = live(analysis(early), at)
    assert base.ongoing and base.judged.status == RoundStatus.partial and base.until_frame == at
    # the rest of the recording (more strikes, the knockout) changes nothing at the frame
    more = live(analysis(ev, dmg, segments=[post_fight(1600, 2099)]), at)
    assert card(more.judged) == card(base.judged) and more.fight_s == base.fight_s
    # a lasting damage signal that began before the frame is known only once it ended
    lasting = DamageSignal(signal_id="retreat-280", type=DamageType.forced_retreat, kind=DamageKind.immediate,
                           frame=280, time_ms=280 * 1000 / FPS, end_ms=420 * 1000 / FPS, target_fighter=B,
                           by_fighter=R, severity=0.6, confidence=0.8, attribution_confidence=0.95,
                           data_origin=DataOrigin.measured)
    with_it = analysis(early, [lasting])
    assert card(live(with_it, at).judged) == card(base.judged)
    later = live(with_it, 430).judged
    assert later.fighters[0].damage_immediate > 0  # ended at 420: counted from then on
    assert live(analysis(early), 430).judged.fighters[0].damage_immediate == 0


def test_a_round_still_going_on_may_be_level_a_completed_one_never_is():
    a = analysis([], frames=1800, rounds=((1, 0, 899, False, None), (2, 900, 1799, False, None)))
    going = live(a, 450).judged
    assert (going.status, going.red, going.blue, going.winner) == (RoundStatus.partial, 10, 10, None)
    done = live(a, 899).judged  # its last frame: the cards' 'Puanlanamadı (veri yok)'
    assert (done.status, done.red, done.blue) == (RoundStatus.no_data, None, None)
    assert done.reasons[0].params == {"why": "no_difference"}


def test_before_between_and_after_the_rounds():
    a = analysis([punch("punch-a-1", R, 12.0)], rounds=((1, 60, 899, False, None), (2, 960, 1599, True, 8.0)))
    cases = {30: (LivePhase.before, 1), 930: (LivePhase.between, 1), 1700: (LivePhase.after, 2)}
    for frame, (phase, rnd) in cases.items():
        out = live(a, frame)
        assert (out.phase, out.round, out.judged, out.ongoing, out.until_frame) == (phase, rnd, None, False, None)
    none = live(analysis([], rounds=()), 100)
    assert (none.phase, none.round, none.judged) == (LivePhase.no_rounds, None, None)
    t = none.thresholds  # the 10-8 lines of the bars come from the weights file
    assert (t.damage_immediate, t.damage_cumulative, t.dominance, t.time_share) == (
        W.ten_eight.immediate, W.ten_eight.cumulative, W.ten_eight.dominance, W.ten_eight.dominance_time_share)


def test_a_frame_asked_again_comes_from_memory():
    ev, dmg = red_round_blue_knockout()
    a = analysis(ev, dmg)
    first = live(a, 450)
    assert live(a, 450) == first and len(live_mod._cache) >= 1
    assert live(a, 451).until_frame == 451


def test_a_signal_that_ends_with_the_cut_counts_despite_the_rounding_of_its_time():
    """An output drop of a cut round ends at the cut; its stored time is rounded to 0.1 ms and may read
    a little later than the cut (frame 451 at 30 fps): it is still known there (review, 5 Dec 2026)."""
    inp = analysis([]).prepare([(1, 0, 899)])
    end_ms = (451 + 1) * 1000 / FPS
    drop = DamageSignal(signal_id="output_drop-a-r1", type=DamageType.output_drop, kind=DamageKind.cumulative,
                        frame=300, time_ms=10000.0, end_ms=round(end_ms, 1), target_fighter=B, by_fighter=R,
                        severity=0.4, confidence=0.3, attribution_confidence=1.0, data_origin=DataOrigin.measured)
    assert round(end_ms, 1) > end_ms  # the rounding went up
    known = fm.known_by(fm.Inputs(**{**inp.__dict__, "damage": [drop]}), 451)
    assert [d.signal_id for d in known.damage] == ["output_drop-a-r1"]
    assert fm.known_by(fm.Inputs(**{**inp.__dict__, "damage": [drop]}), 440).damage == []


def test_rounds_the_cards_do_not_list_get_no_estimate():
    ev, dmg = red_round_blue_knockout()
    a = analysis(ev, dmg, segments=[post_fight(1600, 2099)])
    r1_finish = MatchSetup(ending=MatchEnding(method=FinishMethod.ko_tko, winner=R, round=1))
    out = live(a, 1200, r1_finish)  # R2 is in the recording, but the user says the bout ended in R1
    assert (out.phase, out.round, out.judged) == (LivePhase.round, 2, None)
    assert live(a, 450, r1_finish).judged is not None


def test_a_round_marked_past_the_end_of_the_video_ends_with_it():
    ev, dmg = red_round_blue_knockout()
    a = analysis(ev, dmg, frames=1600, rounds=((1, 0, 899, False, None), (2, 900, 1700, False, None)))
    res = official(a, MatchSetup(ending=MatchEnding(method=FinishMethod.decision)))
    out = live(a, 1599, MatchSetup(ending=MatchEnding(method=FinishMethod.decision)))
    assert out.ongoing is False and out.until_frame == 1599
    assert card(out.judged) == card(res.rounds[1])
