"""The evaluation's files, analyses and corners (eval/dataset.py): which analysis a file names,
how the corners are matched by name, the official ending as the engine's input, the skeleton of a
new file, and that the data dir is only read (a copy of the job database)."""

from __future__ import annotations

import hashlib
import json
import shutil
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from pydantic import ValidationError

from fight_analyzer.contracts import (
    Corner,
    Fighter,
    FighterId,
    FinishMethod,
    Job,
    JobStatus,
    JobType,
    OfficialJudge,
    OfficialResult,
    RoundScore,
    SourceVideo,
)
from fight_analyzer.contracts.calibration import CalibrationFight
from fight_analyzer.eval import dataset

ROOT = Path(__file__).resolve().parents[2]
TOPURIA = ROOT / "calibration" / "fights" / "ufc298-volkanovski-topuria.json"
SHA = hashlib.sha256(b"video").hexdigest()


def a_job(job_id: str, filename="fight.mp4", sha=SHA, red="Alexander Volkanovski", blue="Ilia Topuria", age=0,
          official: OfficialResult | None = None) -> Job:
    now = datetime(2026, 12, 1, tzinfo=UTC) - timedelta(days=age)
    return Job(job_id=job_id, job_type=JobType.analysis, status=JobStatus.completed, progress=1.0, attempts=1,
               created_at=now, updated_at=now, official=official,
               source=SourceVideo(filename=filename, size_bytes=1, sha256=sha, width=1920, height=1080,
                                  duration_ms=1000.0),
               fighters=[Fighter(fighter_id=FighterId.fighter_a, display_name=red, color="#d62828"),
                         Fighter(fighter_id=FighterId.fighter_b, display_name=blue, color="#1d4ed8")])


def a_fight(**kw) -> CalibrationFight:
    doc = json.loads(TOPURIA.read_text(encoding="utf-8"))
    return CalibrationFight.model_validate({**doc, **kw})


def test_names_match_whatever_the_case_accents_and_dotted_i():
    assert dataset.normalized_name("İlia  TOPURIA") == dataset.normalized_name("Ilia Topuria") == "ilia topuria"
    assert dataset.normalized_name("Jiří Procházka") == "jiri prochazka"
    assert dataset.name_match("Khabib", "Khabib Nurmagomedov") == 1
    assert dataset.name_match("Khabib Nurmagomedov", "Dustin Poirier") == 0


def test_corners_are_matched_by_name():
    fight = a_fight()  # red Volkanovski, blue Topuria
    assert dataset.corners_swapped(fight, a_job("a" * 32)) is False
    assert dataset.corners_swapped(fight, a_job("a" * 32, red="İlia Topuria", blue="Volkanovski")) is True
    with pytest.raises(dataset.EvalError, match="eşleşmedi"):
        dataset.corners_swapped(fight, a_job("a" * 32, red="Max Holloway", blue="Ilia Topuria"))
    assert dataset.fighter_of(Corner.red, swapped=True) == FighterId.fighter_b
    assert dataset.job_index(Corner.blue, swapped=False) == 1
    assert dataset.file_corner(Corner.red, swapped=True) == Corner.blue
    assert dataset.file_corner(None, swapped=True) is None


def test_the_official_ending_is_the_engines_input():
    fight = a_fight()
    setup = dataset.official_setup(fight, swapped=False)
    assert (setup.ending.method, setup.ending.winner, setup.ending.round, setup.ending.time_s) == (
        FinishMethod.ko_tko, FighterId.fighter_b, 2, 212.0)
    assert dataset.official_setup(fight, swapped=True).ending.winner == FighterId.fighter_a
    decision = a_fight(official={"method": "decision", "winner": "red", "decision_type": "unanimous",
                                 "deductions": [{"round": 1, "corner": "blue", "points": 1}]})
    setup = dataset.official_setup(decision, swapped=True)
    assert (setup.ending.method, setup.ending.winner) == (FinishMethod.decision, None)
    assert [(d.round, d.fighter_id, d.points) for d in setup.deductions] == [(1, FighterId.fighter_a, 1)]


def test_the_analysis_is_found_by_job_sha_or_file_name():
    newer, older, other = a_job("a" * 32, age=0), a_job("b" * 32, age=3), a_job("c" * 32, filename="x.mp4",
                                                                                sha="0" * 64)
    jobs = [newer, older, other]  # newest first, as the store lists them
    job, notes = dataset.find_job(a_fight(job="b" * 32), jobs)
    assert job is older and not notes
    job, notes = dataset.find_job(a_fight(video={"filename": "anything.mp4", "sha256": SHA}), jobs)
    assert job is newer and "en yenisi" in notes[0] and "bbbbbbbb" in notes[0]
    job, _ = dataset.find_job(a_fight(video={"filename": "X.MP4"}), jobs)
    assert job is other
    with pytest.raises(dataset.EvalError, match="bulunamadı"):
        dataset.find_job(a_fight(video={"filename": "missing.mp4"}), jobs)
    with pytest.raises(dataset.EvalError, match="bulunamadı"):
        dataset.find_job(a_fight(job="d" * 32), jobs)


def test_files_are_read_with_their_problems(tmp_path: Path):
    fights = tmp_path / "fights"
    fights.mkdir()
    shutil.copy(TOPURIA, fights / TOPURIA.name)
    (fights / "renamed.json").write_text(TOPURIA.read_text(encoding="utf-8"), encoding="utf-8")  # id != file name
    doc = json.loads(TOPURIA.read_text(encoding="utf-8"))
    doc["stats"][0]["red"]["sig"] = "26 of fifty"
    (fights / "broken.json").write_text(json.dumps({**doc, "id": "broken"}), encoding="utf-8")
    found, problems = dataset.load_fights(tmp_path)
    assert [f.id for f in found] == ["ufc298-volkanovski-topuria"]
    assert any(p.startswith("broken.json: stats.0.red.sig:") for p in problems)
    assert any(p.startswith("renamed.json: id:") for p in problems)
    found, problems = dataset.load_fights(tmp_path, only={"ufc298-volkanovski-topuria", "nowhere"})
    assert len(found) == 1 and problems == ["nowhere.json: dosya bulunamadı"]


def test_the_data_dir_is_only_read(settings, store):
    job = store.create_job(params={"names": {"red": "A", "blue": "B"}})
    before = {p.name: p.read_bytes() for p in settings.data_dir.iterdir() if p.is_file()}
    with dataset.snapshot(settings) as copy:
        assert copy.db_path.parent != settings.db_path.parent
        assert copy.get_job(job.job_id) is not None
        assert dataset.analyses(copy) == []  # queued, not a completed analysis
    after = {p.name: p.read_bytes() for p in settings.data_dir.iterdir() if p.is_file()}
    assert after == before  # not a byte changed, no -shm or -wal made
    settings.db_path.unlink()
    for extra in settings.data_dir.glob("jobs.sqlite3-*"):
        extra.unlink()
    with pytest.raises(dataset.EvalError, match="bulunamadı"), dataset.snapshot(settings):
        pass


def test_a_skeleton_does_not_pass_until_filled_in():
    official = OfficialResult(method=FinishMethod.ko, winner=FighterId.fighter_b, round=2, time_s=212.4, judges=[
        OfficialJudge(name="Judge One", rounds=[RoundScore(round=1, winner=FighterId.fighter_a, loser_points=9)])])
    doc = dataset.skeleton(a_job("a" * 32, official=official))
    assert (doc["id"], doc["red"], doc["video"]["sha256"]) == ("volkanovski-topuria", "Alexander Volkanovski", SHA)
    assert doc["official"] == {"method": "ko_tko", "winner": "blue", "decision_type": None, "round": 2,
                               "time": "3:32", "judges": [{"name": "Judge One", "red": [10], "blue": [9]}],
                               "deductions": []}
    with pytest.raises(ValidationError):
        CalibrationFight.model_validate(doc)
    filled = {**doc, "event": "UFC 298", "date": "2024-02-17",
              "stats": [{"round": 1, "red": {"kd": 0, "sig": "26 of 52", "td": "0 of 0", "ctrl": "0:00"},
                         "blue": {"kd": 0, "sig": "15 of 38", "td": "0 of 0", "ctrl": "0:00"}}]}
    assert CalibrationFight.model_validate(filled).official.judges[0].pairs() == {1: (10, 9)}
    assert dataset.skeleton()["stats"][0]["red"]["sig"] == "? of ?"  # the blank template


def test_the_template_is_the_blank_skeleton():
    """calibration/template.json is what dataset.skeleton() gives without an analysis."""
    assert (ROOT / "calibration" / "template.json").read_text(encoding="utf-8") == dataset.render_json(
        dataset.skeleton())


def test_a_byte_order_mark_is_fine_and_an_unreadable_file_names_no_path(tmp_path: Path):
    fights = tmp_path / "fights"
    fights.mkdir()
    (fights / TOPURIA.name).write_bytes("\ufeff".encode("utf-8") + TOPURIA.read_bytes())
    (fights / "locked.json").mkdir()  # cannot be read as a file
    found, problems = dataset.load_fights(tmp_path)
    assert [f.id for f in found] == ["ufc298-volkanovski-topuria"]
    assert len(problems) == 1 and problems[0].startswith("locked.json: okunamadı")
    assert str(tmp_path) not in problems[0] and ":\\" not in problems[0]


def test_the_copy_sees_the_write_ahead_log_of_a_running_application(settings, store):
    import sqlite3
    app = sqlite3.connect(settings.db_path)  # the application keeps a connection open: its log stays
    try:
        app.execute("PRAGMA journal_mode = WAL")
        job = store.create_job(params={"names": {"red": "A", "blue": "B"}})
        assert (settings.data_dir / "jobs.sqlite3-wal").is_file()
        before = {p.name: p.read_bytes() for p in settings.data_dir.iterdir() if p.is_file()}
        with dataset.snapshot(settings) as copy:
            assert copy.get_job(job.job_id) is not None  # only in the log, not yet in the database file
        after = {p.name: p.read_bytes() for p in settings.data_dir.iterdir() if p.is_file()}
        assert after == before
    finally:
        app.close()


def test_a_broken_copy_is_retried_then_an_error(tmp_path: Path):
    db = tmp_path / "data" / "jobs.sqlite3"
    db.parent.mkdir()
    db.write_bytes(b"not a database at all" * 100)
    into = tmp_path / "copy"
    into.mkdir()
    waits: list[float] = []
    with pytest.raises(dataset.EvalError, match="3 denemede alınamadı"):
        dataset.copy_database(db, into, attempts=3, wait_s=2.0, sleep=waits.append)
    assert waits == [2.0, 2.0]  # it waited before each new attempt


def test_a_copy_taken_while_the_database_changed_is_taken_again(tmp_path: Path, monkeypatch):
    import sqlite3
    db = tmp_path / "data" / "jobs.sqlite3"
    db.parent.mkdir()
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE t (x)")
    conn.commit()
    conn.close()
    states = iter([("a",), ("b",), ("c",), ("c",)])  # changed during the first copy, then still
    monkeypatch.setattr(dataset, "_state", lambda paths: next(states))
    waits: list[float] = []
    into = tmp_path / "copy"
    into.mkdir()
    assert dataset.copy_database(db, into, attempts=3, wait_s=1.5, sleep=waits.append) == into / "jobs.sqlite3"
    assert waits == [1.5]