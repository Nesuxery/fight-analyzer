"""The calibration file (v2 Bölüm 6.1, contracts/calibration.py): numbers as UFCStats writes them,
the checks that catch a typed-in mistake, and the files of calibration/fights."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from fight_analyzer.contracts import Corner, DecisionType
from fight_analyzer.contracts.calibration import (
    CalibrationFight,
    Card,
    CornerStats,
    OfficialBout,
    OfficialMethod,
    clock_s,
    clock_text,
    ratio,
)
from fight_analyzer.contracts.export import CALIBRATION_SCHEMA_PATH, render_calibration

ROOT = Path(__file__).resolve().parents[2]
FIGHTS = sorted((ROOT / "calibration" / "fights").glob("*.json"))


def stats(sig="5 of 10", **kw) -> dict:
    return {"kd": 0, "sig": sig, "td": "0 of 0", "ctrl": "0:00", **kw}


def a_fight(**kw) -> dict:
    doc = {"id": "test-fight", "event": "Test", "date": "2024-01-01", "scheduled_rounds": 3,
           "video": {"filename": "fight.mp4"}, "red": "Red Fighter", "blue": "Blue Fighter",
           "official": {"method": "decision", "winner": "red", "decision_type": "unanimous"},
           "stats": [{"round": 1, "red": stats(), "blue": stats()}]}
    return {**doc, **kw}


def test_numbers_as_ufcstats_writes_them():
    assert ratio("26 of 52") == (26, 52) and ratio(" 0 of 0 ") == (0, 0)
    assert clock_s("3:39") == 219.0 and clock_s("0:03") == 3.0
    assert clock_s("--") is None and clock_s("---") is None  # not tracked: not 0
    assert clock_text(219.9) == "3:39" and clock_text(126.5) == "2:06"
    with pytest.raises(ValueError):
        ratio("26/52")


def test_a_round_line_must_add_up():
    CornerStats.model_validate(stats("8 of 12", head="7 of 11", body="0 of 0", leg="1 of 1", distance="1 of 3",
                                     clinch="0 of 0", ground="7 of 9", total="22 of 27"))
    for bad in (stats("9 of 8"),  # more landed than attempted
                stats("8 of 12", head="7 of 11", body="1 of 1", leg="1 of 1"),  # head + body + leg != sig
                stats("8 of 12", distance="1 of 3", clinch="0 of 0", ground="6 of 9"),
                stats("8 of 12", total="7 of 30"),  # total below sig
                stats(ctrl="3:75"), stats(td="three of four")):
        with pytest.raises(ValidationError):
            CornerStats.model_validate(bad)


def test_cards_and_deductions():
    with pytest.raises(ValidationError):
        Card(red=[10, 10], blue=[9])  # the same rounds for both
    with pytest.raises(ValidationError):
        Card(red=[10, None], blue=[9, 9])  # a score for both, or for neither
    assert Card(red=[10, None, 9], blue=[9, None, 10]).pairs() == {1: (10, 9), 3: (9, 10)}
    with pytest.raises(ValidationError):
        OfficialBout(method=OfficialMethod.decision, winner=Corner.red, decision_type=DecisionType.unanimous,
                     judges=[Card(red=[10], blue=[11])])
    with pytest.raises(ValidationError, match="not a round score"):
        OfficialBout(method=OfficialMethod.decision, winner=Corner.red, decision_type=DecisionType.unanimous,
                     judges=[Card(red=[9], blue=[9])])  # 9-9 without a deduction
    # published 9-9 with a point taken from red: red won the round 10-9 on the criteria
    o = OfficialBout(method=OfficialMethod.decision, winner=Corner.blue, decision_type=DecisionType.unanimous,
                     judges=[Card(red=[9], blue=[9])], deductions=[{"round": 1, "corner": "red", "points": 1}])
    assert o.raw(o.judges[0]) == {1: (10, 9)}


@pytest.mark.parametrize("official, message", [
    ({"method": "ko_tko", "winner": "blue", "round": 2}, "round and time"),
    ({"method": "ko_tko", "round": 2, "time": "3:32"}, "winner"),
    ({"method": "submission", "winner": "red", "round": 2, "time": "1:00", "decision_type": "split"}, "decision type"),
    ({"method": "decision", "winner": "red", "decision_type": "split", "round": 3, "time": "5:00"}, "distance"),
    ({"method": "decision", "winner": "red"}, "type"),
    ({"method": "decision", "winner": "red", "decision_type": "split_draw"}, "draw"),
    ({"method": "decision", "winner": None, "decision_type": "unanimous"}, "draw"),
    ({"method": "no_contest", "winner": "red"}, "no contest"),
    ({"method": "accidental_foul"}, "round"),
])
def test_the_official_result_is_consistent(official, message):
    with pytest.raises(ValidationError, match=message):
        OfficialBout.model_validate(official)


def test_a_bout_checks_rounds_names_and_its_decision():
    CalibrationFight.model_validate(a_fight(**{"$schema": "../schema.json"}))
    with pytest.raises(ValidationError, match="two fighters"):
        CalibrationFight.model_validate(a_fight(blue="red fighter"))
    with pytest.raises(ValidationError, match="folders"):
        CalibrationFight.model_validate(a_fight(video={"filename": "C:\\videos\\fight.mp4"}))
    ko = {"method": "ko_tko", "winner": "blue", "round": 2, "time": "3:32",
          "judges": [{"red": [10, 10], "blue": [9, 9]}]}
    with pytest.raises(ValidationError, match="after R1"):  # the stopped round is on no card
        CalibrationFight.model_validate(a_fight(official=ko))
    with pytest.raises(ValidationError, match="ended in R2"):
        CalibrationFight.model_validate(a_fight(official={**ko, "judges": []},
                                                stats=[{"round": 3, "red": stats(), "blue": stats()}]))
    cards = [{"red": [10, 10, 9], "blue": [9, 9, 10]}, {"red": [10, 9, 9], "blue": [9, 10, 10]},
             {"red": [10, 10, 10], "blue": [9, 9, 9]}]  # 29-28, 28-29, 30-27: a split decision for red
    CalibrationFight.model_validate(a_fight(official={"method": "decision", "winner": "red", "decision_type": "split",
                                                      "judges": cards}))
    with pytest.raises(ValidationError, match="order"):  # typed blue first: the cards do not add up
        CalibrationFight.model_validate(a_fight(official={"method": "decision", "winner": "red",
                                                          "decision_type": "unanimous", "judges": cards}))
    assert CalibrationFight.model_validate(a_fight()).round_s(1) == 300
    stopped = CalibrationFight.model_validate(a_fight(official={**ko, "judges": [{"red": [10], "blue": [9]}]}))
    assert (stopped.last_round(), stopped.round_s(2), stopped.round_s(1)) == (2, 212.0, 300)


@pytest.mark.parametrize("path", FIGHTS, ids=[p.stem for p in FIGHTS])
def test_the_calibration_files_are_valid(path: Path):
    fight = CalibrationFight.model_validate_json(path.read_text(encoding="utf-8"))
    assert fight.id == path.stem
    raw = json.loads(path.read_text(encoding="utf-8"))
    assert raw["$schema"] == "../schema.json"
    text = path.read_text(encoding="utf-8")
    assert ":\\" not in text and "Users" not in text  # no local paths in a committed file


def test_the_calibration_files_exist_and_the_schema_is_current():
    assert len(FIGHTS) >= 2
    assert CALIBRATION_SCHEMA_PATH.read_text(encoding="utf-8") == render_calibration()


def test_the_finish_time_is_into_the_round_and_a_technical_decision_has_its_type():
    ko = {"method": "ko_tko", "winner": "blue", "round": 2, "judges": []}
    CalibrationFight.model_validate(a_fight(official={**ko, "time": "4:59"}))
    with pytest.raises(ValidationError, match="time into the round"):  # the bout's total time typed in
        CalibrationFight.model_validate(a_fight(official={**ko, "time": "8:32"}))
    with pytest.raises(ValidationError, match="technical decision gives its decision type"):
        OfficialBout.model_validate({"method": "accidental_foul", "winner": "blue", "round": 3, "time": "2:06"})
    OfficialBout.model_validate({"method": "accidental_foul", "winner": "blue", "round": 3, "time": "2:06",
                                 "decision_type": "unanimous"})
    OfficialBout.model_validate({"method": "accidental_foul", "round": 1, "time": "0:40"})  # a no contest


def test_no_committed_calibration_text_names_a_local_path_or_user():
    """The files calibration/ commits to the public repo (and the shared fixture) carry no local path."""
    import re
    texts = [*sorted((ROOT / "calibration").rglob("*.json")), *sorted((ROOT / "calibration").rglob("*.md")),
             ROOT / "shared" / "fixtures" / "official-agreement.json"]
    local = re.compile(r"(?<![a-z0-9])[a-z]:[\\/]|[\\/](users|home)[\\/]|appdata|scratchpad", re.I)
    for path in texts:
        assert not local.search(path.read_text(encoding="utf-8-sig")), path.name


def test_the_readme_accuracy_table_is_the_latest_report():
    """README.md carries the accuracy table of calibration/reports/latest.json (its verified bouts only)."""
    from fight_analyzer.config import EvalSettings
    from fight_analyzer.contracts.calibration import EvalReport
    from fight_analyzer.eval import report
    from fight_analyzer.judging.weights import load
    rep = EvalReport.model_validate_json((ROOT / "calibration" / "reports" / "latest.json").read_text(encoding="utf-8"))
    block = report.readme_block(rep, load(f"{rep.weights_version}.json"), EvalSettings())
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert report.readme_block_of(readme) == block, "python -m fight_analyzer.eval readme"
    assert "AI tahmini — resmi sonuç değildir" in block
