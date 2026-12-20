"""The evaluation end to end on a synthetic analysis (eval/dataset.py judge_job, eval/compare.py,
eval/report.py): the two runs, round by round in the file's corners (also when the analysis has
them the other way round), the outcome the engine finds by itself, and a deterministic report."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from fight_analyzer.contracts import (
    BoutConfig,
    Corner,
    Fighter,
    FighterId,
    MatchOutcome,
    OutcomeType,
    RoundStatus,
)
from fight_analyzer.contracts.calibration import CalibrationFight, EvalReport
from fight_analyzer.eval import compare, dataset, report

from .test_judging_engine import FPS, KEYS, W, events_data, post_fight, red_round_blue_knockout, segment


def a_job(red="Red Fighter", blue="Blue Fighter", rounds=3):
    """An analysis as the evaluation reads it: R1 frames 0-899, R2 900-1599 (stopped), post-fight after."""
    return SimpleNamespace(
        job_id="e" * 32, official=None, exclusions=[], auto_exclusions=[],
        rounds=[segment(1, 0, 899), segment(2, 900, 1599, partial=True, clock_end=8.0)],
        bout=BoutConfig(scheduled_rounds=rounds, round_length_s=30.0),
        fighters=[Fighter(fighter_id=FighterId.fighter_a, display_name=red, color="#d62828"),
                  Fighter(fighter_id=FighterId.fighter_b, display_name=blue, color="#1d4ed8")],
        outputs=SimpleNamespace(events=SimpleNamespace(cache_key=f"eval-test-{next(KEYS)}"),
                                analysis_video=SimpleNamespace(video=SimpleNamespace(fps=FPS, frame_count=2100)),
                                scoring=SimpleNamespace(exclusions=[post_fight(1600, 2099)]), tracking=None))


def line(kd=0, sig="0 of 0"):
    return {"kd": kd, "sig": sig, "td": "0 of 0", "ctrl": "0:00", "sub_att": 0}


def a_fight(swap=False) -> CalibrationFight:
    """The same bout, optionally written with the corners the other way round: Blue Fighter wins R2 by
    KO at 0:22 (the analysis' 52 s), all three judges gave R1 to Red Fighter."""
    red, blue = ("Red Fighter", "Blue Fighter")
    r1, r2 = (line(sig="6 of 8"), line(sig="2 of 4")), (line(sig="0 of 1"), line(kd=1, sig="1 of 2"))
    cards = [{"name": f"Judge {k}", "red": [10], "blue": [9]} for k in range(3)]
    winner = "blue"
    if swap:
        red, blue, winner = blue, red, "red"
        r1, r2 = r1[::-1], r2[::-1]
        cards = [{"name": c["name"], "red": c["blue"], "blue": c["red"]} for c in cards]
    return CalibrationFight.model_validate({
        "id": "synthetic", "event": "Test", "date": "2024-01-01", "scheduled_rounds": 3, "round_length_s": 30,
        "video": {"filename": "x.mp4"}, "red": red, "blue": blue,
        "official": {"method": "ko_tko", "winner": winner, "round": 2, "time": "0:22", "judges": cards},
        "stats": [{"round": 1, "red": r1[0], "blue": r1[1]}, {"round": 2, "red": r2[0], "blue": r2[1]}],
        "media": [{"source": "Somewhere", "name": "Scorer", "red": [10] if not swap else [9],
                   "blue": [9] if not swap else [10]}],
        "verified": True})


def evaluated(fight: CalibrationFight, settings, job=None) -> dataset.Evaluated:
    ev, dmg = red_round_blue_knockout()
    job = job or a_job()
    return dataset.judge_job(fight, job, events_data(ev, dmg), [], None, settings, W, [])


def test_rounds_are_compared_in_the_files_corners(settings):
    fe = compare.fight_eval(evaluated(a_fight(), settings), settings.evaluation, settings.features)
    assert (fe.corners_swapped, fe.profile) == (False, ["finish", "striking"])
    r1, r2 = fe.rounds
    assert (r1.official_winner, r1.ai_winner, r1.compared, r1.stopped) == (Corner.red, Corner.red, True, False)
    assert [(c.red, c.blue) for c in r1.official_cards] == [(10, 9)] * 3 and len(r1.ai_cards) == 3
    assert r1.p_red > 0.5 and r1.coverage == 1.0 and r1.source == "manual"
    red, blue = r1.fighters
    assert (red.official.sig_landed, red.detected.sig_landed, blue.detected.sig_landed) == (6, 6, 2)
    assert 0 < red.detected.expected_landed < 6  # the engine's credit: happened x landed x his
    assert (r2.stopped, r2.compared, r2.official_cards) == (True, False, [])  # the stopped round is on no card
    assert r2.status == RoundStatus.partial and r2.fighters[1].detected.kd == 1
    assert [m.score.red for m in r1.media] == [10]
    o = fe.outcome
    assert (o.ai_type, o.ai_winner, o.ai_method, o.ai_round) == (OutcomeType.finish, Corner.blue, "ko_tko", 2)
    assert (o.winner_same, o.method_same, o.round_same, o.time_error_s) == (True, True, True, 0.0)
    assert o.cards_winner is None and o.decision_type_same is None


def test_the_analysis_may_have_the_corners_the_other_way_round(settings):
    straight = compare.fight_eval(evaluated(a_fight(), settings), settings.evaluation, settings.features)
    turned = compare.fight_eval(evaluated(a_fight(swap=True), settings), settings.evaluation, settings.features)
    assert turned.corners_swapped and any("ters" in n for n in turned.notes)
    s1, t1 = straight.rounds[0], turned.rounds[0]
    assert (t1.official_winner, t1.ai_winner) == (Corner.blue, Corner.blue)  # the file's blue is the analysis' red
    assert (t1.p_red, t1.p_blue) == (s1.p_blue, s1.p_red)
    assert [(c.red, c.blue) for c in t1.ai_cards] == [(c.blue, c.red) for c in s1.ai_cards]
    assert t1.fighters[0].detected == s1.fighters[1].detected and t1.fighters[0].name == "Blue Fighter"
    assert turned.outcome.ai_winner == Corner.red and turned.outcome.winner_same


def test_a_different_bout_format_is_noted_and_the_files_is_used(settings):
    ev = evaluated(a_fight(), settings, job=a_job(rounds=5))
    assert ev.result.scheduled_rounds == 3
    assert any("maç biçimi 5" in n for n in ev.notes)


def test_the_report_is_deterministic_and_labelled(settings):
    fights = [compare.fight_eval(evaluated(a_fight(), settings), settings.evaluation, settings.features)]
    a = report.build(fights, ["broken.json: x"], W, settings.evaluation)
    b = report.build(fights, ["broken.json: x"], W, settings.evaluation)
    assert a == b and EvalReport.model_validate_json(a.model_dump_json()) == a
    assert (a.ai_estimate, a.weights_version, a.verified_fights, a.max_level.value) == (True, "abc_2025_v1", 1, "medium")
    assert a.scoring.rounds_with_cards == 1 and a.scoring.winner.k == 1 and a.scoring.winner.indicative
    assert a.detection.fighter_rounds == 4 and a.detection.knockdowns.official == 1
    assert a.outcome.winner.k == 1 and a.media.rounds == 1
    text = report.markdown(a)
    assert text == report.markdown(b)
    assert "AI tahmini — resmi sonuç değildir" in text and "gösterge" in text and "broken.json: x" in text
    assert "Test: Red Fighter – Blue Fighter" in text


def test_the_evaluation_only_reads_the_caches(settings, store):
    from fight_analyzer.motion import store as motion_store
    ev, dmg = red_round_blue_knockout()
    job = a_job()
    motion_store.write_events(settings.cache_dir, job.outputs.events.cache_key, {"test": 1}, events_data(ev, dmg))
    before = {p: p.read_bytes() for p in settings.cache_dir.rglob("*") if p.is_file()}
    result = dataset.evaluate(a_fight(), job, store, settings, W, [])
    assert result.result.rounds[0].winner == Corner.red
    after = {p: p.read_bytes() for p in settings.cache_dir.rglob("*") if p.is_file()}
    assert after == before
    missing = a_job()
    with pytest.raises(dataset.EvalError, match="önbellekte yok"):
        dataset.evaluate(a_fight(), missing, store, settings, W, [])


def an_outcome(**kw) -> MatchOutcome:
    base = {"type": "decision", "winner": None, "withheld": False, "method": None, "round": None, "time_s": None,
            "time_source": None, "user_confirmed": False, "decision_type": None, "judge_totals": [],
            "through_round": None, "leader": None, "summary_reasons": [], "confidence": None}
    return MatchOutcome.model_validate({**base, **kw})


def outcome_of(official: dict, found: MatchOutcome, result: MatchOutcome | None = None):
    fight = CalibrationFight.model_validate({
        "id": "outcome", "event": "Test", "date": "2024-01-01", "scheduled_rounds": 3, "video": {"filename": "x.mp4"},
        "red": "Red Fighter", "blue": "Blue Fighter", "official": official,
        "stats": [{"round": 1, "red": line(), "blue": line()}]})
    ev = SimpleNamespace(fight=fight, swapped=False, found=SimpleNamespace(outcome=found, finish_suggestion=None),
                         result=SimpleNamespace(outcome=result or found))
    return compare.outcome_eval(ev)


def test_a_finish_in_another_round_is_a_whole_round_off():
    official = {"method": "submission", "winner": "red", "round": 3, "time": "2:06"}
    o = outcome_of(official, an_outcome(type="finish", winner="red", method="submission", round=2, time_s=130.0))
    assert (o.round_same, o.time_error_s) == (False, 296.0)  # 2:10 into R2 against 2:06 into R3 of 5-minute rounds
    o = outcome_of(official, an_outcome(type="finish", winner="red", method="submission", round=3, time_s=130.0))
    assert (o.round_same, o.time_error_s) == (True, 4.0)


def test_a_result_the_ai_did_not_give_matches_nothing():
    split = {"method": "decision", "winner": "red", "decision_type": "split"}
    o = outcome_of(split, an_outcome(type="decision", withheld=True))  # 'Kesin tahmin yok'
    assert (o.winner_same, o.method_same, o.decision_type_same) == (False, False, False)
    draw = {"method": "decision", "winner": None, "decision_type": "split_draw"}
    o = outcome_of(draw, an_outcome(type="incomplete"), result=an_outcome(type="incomplete"))
    assert (o.cards_winner, o.cards_same, o.winner_same) == (None, False, False)  # no result is no draw
    o = outcome_of(draw, an_outcome(type="decision", decision_type="split_draw"))
    assert (o.cards_same, o.winner_same, o.method_same, o.decision_type_same) == (True, True, True, True)


def test_numbers_from_too_few_bouts_are_marked(settings):
    fights = [compare.fight_eval(evaluated(a_fight(), settings), settings.evaluation, settings.features)]
    rep = report.build(fights, [], W, settings.evaluation)
    assert rep.outcome.finish_time_indicative and rep.reliability.indicative and rep.catch.indicative
    text = report.markdown(rep)
    assert "(n = 1) · gösterge" in text and "Brier skoru" in text and text.count("gösterge") >= 10


def test_the_readme_table_shows_only_verified_bouts(settings):
    fe = compare.fight_eval(evaluated(a_fight(), settings), settings.evaluation, settings.features)
    unverified = fe.model_copy(update={"verified": False, "id": "other"})
    rep = report.build([fe, unverified], [], W, settings.evaluation)
    block = report.readme_block(rep, W, settings.evaluation)
    assert "Kalibrasyon seti: 2 maç (resmi kaynakta doğrulanmış: 1)" in block
    assert "| Raunt kazananı: AI hakem çoğunluğu = resmi çoğunluk (1 kartlı raunt) | 1/1" in block
    assert "gösterge" in block and block.startswith(report.README_START) and block.endswith(report.README_END)
    none = report.readme_block(report.build([unverified], [], W, settings.evaluation), W, settings.evaluation)
    assert "doğruluk henüz ölçülmedi" in none and "| Ölçüm |" not in none
    text = f"önce\n{report.README_START}\neski\n{report.README_END}\nsonra\n"
    assert report.with_readme_block(text, block) == f"önce\n{block}\nsonra\n"
    assert report.readme_block_of(report.with_readme_block(text, block)) == block
    with pytest.raises(ValueError):
        report.with_readme_block("işaret yok", block)
