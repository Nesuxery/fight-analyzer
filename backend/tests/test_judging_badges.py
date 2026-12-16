"""Stage (b) of v2 Bölüm 5 on the server: the data quality badge of a judged round (İyi / Orta /
Düşük with its reasons), GET /judging/outcome for the history list and GET /frames/{n}.jpg for
the key moments of the judging tab."""

from __future__ import annotations

from pathlib import Path

import cv2
import pytest
from fastapi.testclient import TestClient

from fight_analyzer.config import FeatureSettings
from fight_analyzer.contracts import (
    CauseShare,
    DataGrade,
    DataIssueCode,
    FighterId,
    QualityCause,
    RoundDataQuality,
    TrackQuality,
)
from fight_analyzer.judging import data_quality as dq
from fight_analyzer.judging import engine
from fight_analyzer.media import frames as frames_mod
from fight_analyzer.media.analysis_video import video_path
from fight_analyzer.media.thumbnail import ensure_thumbnail
from tests.support.media import make_video

from .test_corrections import analysis
from .test_judging_engine import W, a_case, red_round_blue_knockout


def quality(measured=0.95, unknown=0.05, *, grappling=False, insufficient=False, track=()) -> RoundDataQuality:
    return RoundDataQuality(recorded_s=300, fight_s=290, measured_share=measured, unknown_share=unknown,
                            hidden_share=0.0, grappling_unmeasured=grappling, insufficient_data=insufficient,
                            unattributed_events=0, unknown_outcome_strikes=0, legacy_outcomes=False, catch_red=None,
                            catch_blue=None, volume_uncertainty_red=0.1, volume_uncertainty_blue=0.1, track=list(track))


def track(fighter: FighterId, measurable: float, **causes: float) -> TrackQuality:
    return TrackQuality(fighter_id=fighter, frames=9000, measurable_share=measurable, occluded_share=0.0,
                        uncertain_ms=0.0, longest_uncertain_ms=0.0, identity_changes=0,
                        causes=[CauseShare(cause=QualityCause(c), share=s) for c, s in causes.items()])


def test_the_grade_follows_the_measured_time_and_the_grappling_state():
    g = W.data_quality
    assert (g.good_measured_share, g.fair_measured_share, g.issue_min_share) == (0.85, 0.6, 0.1)  # weights file
    assert dq.grade(quality(0.95), False, W) == DataGrade.good
    assert dq.grade(quality(0.85), False, W) == DataGrade.good  # the threshold itself is still "İyi"
    assert dq.grade(quality(0.84), False, W) == DataGrade.fair
    assert dq.grade(quality(0.95, 0.35, grappling=True), False, W) == DataGrade.fair  # grappling mostly unknown
    assert dq.grade(quality(0.59), False, W) == DataGrade.poor
    assert dq.grade(quality(0.95, 0.55, grappling=True), True, W) == DataGrade.poor  # the round is "Ölçülemedi"
    assert dq.grade(quality(0.7, insufficient=True), False, W) == DataGrade.poor
    # no measured share at all is too little data (as the engine flags it)
    assert dq.grade(quality(None, insufficient=True, track=[track(FighterId.fighter_a, 0.9)]), False, W) == DataGrade.poor


def test_the_reasons_name_what_lowered_it_largest_first():
    q = quality(0.6, 0.4, grappling=True, track=[
        track(FighterId.fighter_a, 0.8, overlap=0.18, camera=0.05),
        track(FighterId.fighter_b, 0.7, no_footage=0.12, overlap=0.1, image=0.3)])
    got = [(i.code, i.share) for i in dq.issues(q, W)]
    # the worse fighter per cause; below 10 % of the fight time (camera 5 %) is not listed
    assert got == [(DataIssueCode.unmeasured_time, 0.4), (DataIssueCode.grappling_unknown, 0.4),
                   (DataIssueCode.image, 0.3), (DataIssueCode.overlap, 0.18), (DataIssueCode.no_footage, 0.12)]
    assert dq.issues(quality(0.95), W) == []
    # exactly 10 % unmeasured is listed (1 - 0.9 is 0.0999... in floats)
    assert [(i.code, i.share) for i in dq.issues(quality(0.9), W)] == [(DataIssueCode.unmeasured_time, 0.1)]


def test_the_engine_puts_the_badge_on_every_scored_round():
    ev, _ = red_round_blue_knockout()
    res = engine.judge(a_case(ev[:8], frames=1600, unknown=(0, 600)), W, FeatureSettings())
    r1 = res.rounds[0]
    assert r1.unmeasured and r1.data_quality.grade == DataGrade.poor  # "Ölçülemedi"
    assert [i.code for i in r1.data_quality.issues] == [DataIssueCode.grappling_unknown]
    assert res.engine_version == engine.ENGINE_VERSION == 4


# ---- GET /judging/outcome ----------------------------------------------------------------------------------

def test_the_outcome_endpoint_is_the_outcome_of_the_judging_result(client: TestClient, store, settings):
    job_id = analysis(store, settings)
    full = client.get(f"/api/v1/jobs/{job_id}/judging")
    assert full.status_code == 200
    resp = client.get(f"/api/v1/jobs/{job_id}/judging/outcome")
    assert resp.status_code == 200
    body = resp.json()
    assert body["outcome"] == full.json()["outcome"]
    assert (body["job_id"], body["ai_estimate"], body["engine_version"]) == (job_id, True, engine.ENGINE_VERSION)
    assert client.get(f"/api/v1/jobs/{'0' * 32}/judging/outcome").status_code == 404


# ---- GET /frames/{n}.jpg -----------------------------------------------------------------------------------

def test_a_key_moment_frame_is_written_once_and_kept_apart_from_the_thumbnail(tmp_path: Path):
    video = make_video(tmp_path / "v.mp4", seconds=2, size="640x360", rate="25")
    job_dir = tmp_path / "job"
    thumb = ensure_thumbnail(job_dir, video, "a" * 64, 5)
    first = frames_mod.ensure_frame(job_dir, video, "a" * 64, 10)
    assert first == frames_mod.frame_path(job_dir, "a" * 64, 10) and first.is_file()
    image = cv2.imread(str(first))
    assert image.shape[1] == 320 and image.shape[0] == 180
    mtime = first.stat().st_mtime_ns
    assert frames_mod.ensure_frame(job_dir, video, "a" * 64, 10) == first and first.stat().st_mtime_ns == mtime
    second = frames_mod.ensure_frame(job_dir, video, "a" * 64, 20)
    assert first.exists() and second.exists() and thumb.exists()  # frames stay; the thumbnail is not touched
    assert ensure_thumbnail(job_dir, video, "a" * 64, 6).exists() and first.exists()  # nor the other way round
    # a new analysis copy starts the folder afresh
    third = frames_mod.ensure_frame(job_dir, video, "b" * 64, 10)
    assert third.exists() and not first.exists() and not second.exists()
    assert frames_mod.ensure_frame(job_dir, tmp_path / "missing.mp4", "c" * 64, 0) is None


def test_the_frame_folder_keeps_the_newest(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(frames_mod, "KEEP", 2)
    video = make_video(tmp_path / "v.mp4", seconds=1, size="320x180", rate="25")
    paths = [frames_mod.ensure_frame(tmp_path / "job", video, "a" * 64, n) for n in (1, 2, 3)]
    assert [p.exists() for p in paths] == [False, True, True]


def test_the_frame_endpoint_serves_a_small_jpeg(client: TestClient, store, settings):
    job_id = analysis(store, settings)
    path = video_path(settings.cache_dir, "v")
    path.parent.mkdir(parents=True, exist_ok=True)
    make_video(path, seconds=1, size="640x360", rate="30")
    resp = client.get(f"/api/v1/jobs/{job_id}/frames/12.jpg")
    assert resp.status_code == 200 and resp.headers["content-type"] == "image/jpeg"
    assert resp.headers["cache-control"] == "no-cache"
    assert (settings.jobs_dir / job_id / "frames").is_dir()
    assert client.get(f"/api/v1/jobs/{job_id}/frames/1800.jpg").status_code == 404  # past the last frame
    assert client.get(f"/api/v1/jobs/{job_id}/frames/-1.jpg").status_code in (404, 422)
    assert client.get(f"/api/v1/jobs/{'0' * 32}/frames/1.jpg").status_code == 404
