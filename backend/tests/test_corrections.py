"""User corrections of the detected events (v2 Bölüm 3.6) and the round features (3.5).

Acceptance: corrections are stored apart and the cached detection never changes; delete,
owner, outcome, add and visible-injury corrections are applied in one place and the counts,
round features, momentum and scorecards follow; a correction finds its event again after
the ids changed, and is kept as "unmatched" when the event is gone; corrections stay with
the person when the corners are swapped; events of uncertain attribution are counted for
nobody until the user sets the owner; after a correction only the stretches it touches are
computed again, well under a second.
"""

from __future__ import annotations

import time
from datetime import UTC, datetime, timedelta

import numpy as np
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from fight_analyzer import corrections as cm
from fight_analyzer import features as fm
from fight_analyzer.config import FeatureSettings, MomentumSettings, MotionSettings
from fight_analyzer.contracts import (
    AnalysisVideo,
    CorrectionKind,
    CorrectionRequest,
    CorrectionStatus,
    DamageKind,
    DamageSignal,
    DamageType,
    DataOrigin,
    EventCorrection,
    EventRef,
    EventsSummary,
    EventType,
    EvidenceSignal,
    ExcludedSegment,
    FighterId,
    FightEvent,
    JobStatus,
    ScopeKind,
    StrikeOutcome,
    TargetZone,
    TranscodeInfo,
    VideoInfo,
)
from fight_analyzer.export import frames as frames_mod
from fight_analyzer.jobs.store import JobStore
from fight_analyzer.motion import grappling as gm
from fight_analyzer.motion import store as motion_store
from fight_analyzer.pipeline import scoring as scoring_stage

FPS = 30.0
HZ = 10.0
FRAMES = 1800  # one minute: R1 = frames 0..899, R2 = 900..1799
RED, BLUE = FighterId.fighter_a, FighterId.fighter_b
F, MS = FeatureSettings(), MotionSettings()
JSON = {"X-Fight-Analyzer": "1"}
T0 = datetime(2026, 12, 4, tzinfo=UTC)


def strike(eid: str, actor: FighterId, at_s: float, outcome: StrikeOutcome, *, type_=EventType.punch,
           zone=TargetZone.head, uncertain=False, inferred=False) -> FightEvent:
    f = int(at_s * FPS)
    return FightEvent(event_id=eid, type=type_, actor=actor, target=BLUE if actor == RED else RED,
                      start_frame=f - 3, end_frame=f + 3, start_ms=(f - 3) * 1000 / FPS, end_ms=(f + 3) * 1000 / FPS,
                      peak_frame=f, peak_ms=f * 1000 / FPS, confidence=0.8, target_zone=zone, outcome=outcome,
                      significant=True, attribution_confidence=0.3 if uncertain else 0.9,
                      attribution_uncertain=uncertain,
                      evidence=[EvidenceSignal.identity_inferred] if inferred else [], data_origin=DataOrigin.measured)


def control(eid: str, actor: FighterId, a: int, b: int) -> FightEvent:
    return FightEvent(event_id=eid, type=EventType.ground_control, actor=actor, target=BLUE if actor == RED else RED,
                      start_frame=a, end_frame=b, start_ms=a * 1000 / FPS, end_ms=b * 1000 / FPS,
                      measures={"seconds": round((b - a) / FPS, 2)}, confidence=0.7, attribution_confidence=0.9,
                      data_origin=DataOrigin.measured)


def heavy(linked: FightEvent) -> DamageSignal:
    return DamageSignal(signal_id="heavy_head_strike-b-60", type=DamageType.heavy_head_strike,
                        kind=DamageKind.immediate, frame=linked.peak_frame, time_ms=linked.peak_ms,
                        target_fighter=linked.target, by_fighter=linked.actor, severity=0.6, confidence=0.5,
                        attribution_confidence=0.9, linked_event_id=linked.event_id, data_origin=DataOrigin.measured)


def detected() -> tuple[list[FightEvent], list[DamageSignal]]:
    e1 = strike("punch-a-60", RED, 2.0, StrikeOutcome.landed)  # R1, with a heavy head strike
    e2 = strike("punch-b-150", BLUE, 5.0, StrikeOutcome.blocked)  # R1
    e3 = strike("punch-a-1200", RED, 40.0, StrikeOutcome.landed, uncertain=True)  # R2, "Kime ait belirsiz"
    e4 = strike("kick-b-1350", BLUE, 45.0, StrikeOutcome.missed, type_=EventType.kick, zone=TargetZone.leg)  # R2
    gc = control("ground_control-a-300", RED, 300, 600)  # R1, 10 s on top
    return [e1, e2, gc, e3, e4], [heavy(e1)]


def frames_arrays() -> dict[str, np.ndarray]:
    state = np.full(FRAMES, gm.DISTANCE, np.int8)
    state[300:601] = gm.RED_TOP
    return {"grappling": state, "clinch_by": np.full(FRAMES, -1, np.int8),
            "grappling_hidden": np.full(FRAMES, gm.UNKNOWN, np.int8)}


def signals() -> dict[str, np.ndarray]:
    n = int(FRAMES / FPS * HZ)
    return {"sample_ms": np.arange(n) * 1000 / HZ, "valid": np.ones((2, n), bool),
            "activity": np.full((2, n), 0.5, np.float32), "hand_speed": np.full((2, n), 2.0, np.float32),
            "foot_speed": np.full((2, n), 1.0, np.float32), "approach": np.zeros((2, n), np.float32),
            "movement": np.full((2, n), 2, np.int8), "posture": np.zeros((2, n), np.int8),
            "camera_known": np.ones(n, bool), "distance": np.full(n, 2.0),
            "facing_away": np.zeros((2, n), np.int8), "wrists_measured": np.ones((2, n), np.float32)}


def events_data() -> motion_store.EventsData:
    events, damage = detected()
    return motion_store.EventsData(events=events, runs=[], stats=[{}, {}], camera_known_share=1.0,
                                   signals=signals(), damage=damage, frames=frames_arrays(), phases={})


def fix(kind: CorrectionKind, n: int = 0, **kw) -> EventCorrection:
    return EventCorrection(kind=kind, correction_id=f"{n:012x}", created_at=T0 + timedelta(seconds=n), **kw)


def ref(e: FightEvent) -> EventRef:
    return cm.ref_of(e)


# ---- the contract ---------------------------------------------------------------------------------------

def test_a_correction_must_fit_its_kind():
    e1 = detected()[0][0]
    CorrectionRequest(kind=CorrectionKind.delete, ref=ref(e1))
    CorrectionRequest(kind=CorrectionKind.owner, ref=ref(e1), actor=BLUE)
    CorrectionRequest(kind=CorrectionKind.outcome, ref=ref(e1), outcome=StrikeOutcome.blocked)
    CorrectionRequest(kind=CorrectionKind.add, type=EventType.kick, actor=RED, frame=10, outcome=StrikeOutcome.landed)
    CorrectionRequest(kind=CorrectionKind.add, type=EventType.ground_control, actor=RED, frame=10, end_frame=90)
    CorrectionRequest(kind=CorrectionKind.visible_injury, target=BLUE, frame=10, note="Kaşında kesik")
    bad = [dict(kind="delete"), dict(kind="owner", ref=ref(e1)), dict(kind="outcome", ref=ref(e1)),
           dict(kind="owner", ref=ref(e1), actor=BLUE, outcome="landed"),
           dict(kind="outcome", ref=ref(detected()[0][2]), outcome="landed"),  # control has no outcome
           dict(kind="add", type="punch", frame=10), dict(kind="add", type="clinch", actor=RED, frame=10),
           dict(kind="add", type="ground_control", actor=RED, frame=10),  # a span needs its end
           dict(kind="add", type="punch", actor=RED, frame=10, end_frame=20),
           dict(kind="add", type="takedown", actor=RED, frame=10, outcome="landed"),
           dict(kind="visible_injury", frame=10), dict(kind="visible_injury", target=BLUE),
           dict(kind="delete", ref=ref(e1), frame=3)]
    for body in bad:
        with pytest.raises(ValidationError):
            CorrectionRequest(**body)


# ---- applying them ------------------------------------------------------------------------------------------

def test_the_detection_is_not_changed_and_without_corrections_nothing_is_copied():
    events, damage = detected()
    snapshot = [e.model_dump() for e in events]
    eff = cm.apply(events, damage, [], FPS, FRAMES)
    assert eff.events == events and eff.listed == events and eff.key == "" and eff.states == []
    cm.apply(events, damage, [fix(CorrectionKind.delete, ref=ref(events[0])),
                              fix(CorrectionKind.owner, 1, ref=ref(events[3]), actor=BLUE)], FPS, FRAMES)
    assert [e.model_dump() for e in events] == snapshot


def test_a_deleted_event_is_listed_counted_nowhere_and_takes_its_damage_with_it():
    events, damage = detected()
    eff = cm.apply(events, damage, [fix(CorrectionKind.delete, ref=ref(events[0]))], FPS, FRAMES)
    assert "punch-a-60" not in [e.event_id for e in eff.events]
    gone = next(e for e in eff.listed if e.event_id == "punch-a-60")
    assert gone.deleted and gone.corrections == ["000000000000"]
    assert eff.damage == []  # the heavy head strike came from it
    assert eff.states[0].status == CorrectionStatus.applied and eff.states[0].event_id == "punch-a-60"


def test_setting_the_owner_counts_an_uncertain_event_and_its_damage_follows():
    events, damage = detected()
    eff = cm.apply(events, damage, [fix(CorrectionKind.owner, ref=ref(events[3]), actor=BLUE),
                                    fix(CorrectionKind.owner, 1, ref=ref(events[0]), actor=BLUE)], FPS, FRAMES)
    e3 = next(e for e in eff.events if e.event_id == "punch-a-1200")
    assert (e3.actor, e3.target, e3.attribution_uncertain, e3.attribution_confidence) == (BLUE, RED, False, 1.0)
    assert e3.detected.actor == RED and e3.detected.attribution_uncertain
    (d,) = eff.damage
    assert (d.by_fighter, d.target_fighter, d.attribution_uncertain) == (BLUE, RED, False)
    assert d.corrections == ["000000000001"]


def test_an_outcome_that_is_no_longer_landed_drops_the_signals_that_need_a_landed_strike():
    events, damage = detected()
    eff = cm.apply(events, damage, [fix(CorrectionKind.outcome, ref=ref(events[0]), outcome=StrikeOutcome.blocked)],
                   FPS, FRAMES)
    e1 = eff.events[0]
    assert (e1.outcome, e1.outcome_confidence, e1.detected.outcome) == (StrikeOutcome.blocked, 1.0, StrikeOutcome.landed)
    assert eff.damage == []
    # setting the zone only keeps the outcome; a strike set to landed gets no damage signal
    eff = cm.apply(events, damage, [fix(CorrectionKind.outcome, ref=ref(events[1]), outcome=StrikeOutcome.landed,
                                        target_zone=TargetZone.body)], FPS, FRAMES)
    e2 = next(e for e in eff.events if e.event_id == "punch-b-150")
    assert (e2.outcome, e2.target_zone) == (StrikeOutcome.landed, TargetZone.body) and len(eff.damage) == 1


def test_added_events_and_injury_flags_are_the_users_and_a_knockdown_brings_its_damage():
    events, damage = detected()
    eff = cm.apply(events, damage, [
        fix(CorrectionKind.add, type=EventType.punch, actor=BLUE, frame=450, outcome=StrikeOutcome.landed),  # on top
        fix(CorrectionKind.add, 1, type=EventType.kick, actor=RED, frame=90),
        fix(CorrectionKind.add, 2, type=EventType.knockdown, actor=BLUE, frame=1500),
        fix(CorrectionKind.add, 3, type=EventType.ground_control, actor=BLUE, frame=1000, end_frame=1149),
        fix(CorrectionKind.visible_injury, 4, target=RED, frame=1600, note="Kaşında kesik")], FPS, FRAMES, frames_arrays())
    added = {e.event_id: e for e in eff.events if e.user_added}
    assert len(added) == 4 and all(e.confidence == 1.0 and not e.attribution_uncertain for e in added.values())
    punch = added["user-000000000000"]
    assert (punch.phase.value, punch.significant, punch.outcome_confidence) == ("ground", False, 1.0)
    kick = added["user-000000000001"]  # at distance, outcome not given: significant, outcome unknown
    assert (kick.significant, kick.outcome, kick.outcome_confidence) == (True, StrikeOutcome.unknown, None)
    assert added["user-000000000003"].measures["seconds"] == 5.0
    kd = next(d for d in eff.damage if d.type == DamageType.knockdown)
    assert (kd.by_fighter, kd.target_fighter, kd.linked_event_id, kd.user_added) == (BLUE, RED, "user-000000000002", True)
    injury = next(d for d in eff.damage if d.type == DamageType.visible_injury)
    assert (injury.target_fighter, injury.kind, injury.note) == (RED, DamageKind.cumulative, "Kaşında kesik")
    # the added control puts blue on top in the per-frame states (dominance and area control read them)
    assert (eff.frames["grappling"][1000:1150] == gm.BLUE_TOP).all()


def test_control_corrections_change_the_per_frame_states():
    events, damage = detected()
    gc = events[2]
    eff = cm.apply(events, damage, [fix(CorrectionKind.delete, ref=ref(gc))], FPS, FRAMES, frames_arrays())
    assert (eff.frames["grappling"][300:601] == gm.UNKNOWN).all()
    eff = cm.apply(events, damage, [fix(CorrectionKind.owner, ref=ref(gc), actor=BLUE)], FPS, FRAMES, frames_arrays())
    assert (eff.frames["grappling"][300:601] == gm.BLUE_TOP).all()
    assert (frames_arrays()["grappling"][300:601] == gm.RED_TOP).all()


def test_a_correction_finds_its_event_after_processing_again_or_is_kept_unmatched():
    events, damage = detected()
    c = fix(CorrectionKind.delete, ref=ref(events[1]))
    # processed again: the same strike two frames later under another id
    moved = events[1].model_copy(update={"event_id": "punch-b-152", "peak_frame": 152, "peak_ms": 152 * 1000 / FPS})
    eff = cm.apply([events[0], moved, *events[2:]], damage, [c], FPS, FRAMES)
    assert eff.states[0].event_id == "punch-b-152" and "punch-b-152" not in [e.event_id for e in eff.events]
    # gone (or now the other fighter's): kept, applies to nothing
    for others in ([events[0], *events[2:]], [events[0], moved.model_copy(update={"actor": RED}), *events[2:]]):
        eff = cm.apply(others, damage, [c], FPS, FRAMES)
        assert eff.states[0].status == CorrectionStatus.unmatched and eff.states[0].event_id is None
        assert len(eff.events) == len(others)


def test_corrections_apply_in_order_and_the_key_follows_them():
    events, damage = detected()
    a = fix(CorrectionKind.outcome, ref=ref(events[0]), outcome=StrikeOutcome.missed)
    b = fix(CorrectionKind.outcome, 1, ref=ref(events[0]), outcome=StrikeOutcome.blocked)
    assert cm.apply(events, damage, [b, a], FPS, FRAMES).events[0].outcome == StrikeOutcome.blocked
    assert cm.digest([a, b]) == cm.digest(cm.ordered([b, a])) != cm.digest([a]) != ""


def test_swapping_the_corners_moves_a_correction_with_the_person():
    events, _ = detected()
    c = fix(CorrectionKind.owner, ref=ref(events[3]), actor=BLUE)
    s = cm.swapped(c)
    assert (s.ref.event_id, s.ref.actor, s.actor) == ("punch-b-1200", BLUE, RED)
    assert cm.swapped(s) == c
    inj = fix(CorrectionKind.visible_injury, 1, target=RED, frame=5)
    assert cm.swapped(inj).target == BLUE and cm.swapped(cm.swapped(inj)) == inj


# ---- round features -----------------------------------------------------------------------------------------

def inputs(corrections=(), segments=()) -> fm.Inputs:
    return fm.prepare(events_data(), list(corrections), fps=FPS, frame_count=FRAMES, segments=list(segments),
                      windows=[(1, 0, 899), (2, 900, 1799)], sample_hz=HZ, f=F, events_key="ek")


def fighter(sc, fid):
    return next(x for x in sc.fighters if x.fighter_id == fid)


def test_round_features_count_per_fighter_and_keep_uncertain_events_apart():
    rep = fm.report("f" * 32, inputs(), [(1, 0, 899), (2, 900, 1799)], F, MS)
    bout, r1, r2 = rep.scopes
    assert [s.scope for s in rep.scopes] == [ScopeKind.bout, ScopeKind.round, ScopeKind.round]
    red1, blue1 = fighter(r1, RED), fighter(r1, BLUE)
    assert (red1.strikes.attempts, red1.strikes.landed, red1.strikes.significant_landed) == (1, 1, 1)
    assert [(z.zone, z.attempts, z.landed) for z in red1.strikes.significant_by_zone] == [
        (TargetZone.head, 1, 1), (TargetZone.body, 0, 0), (TargetZone.leg, 0, 0)]
    assert (blue1.strikes.attempts, blue1.strikes.blocked, blue1.strikes.accuracy) == (1, 1, 0.0)
    assert red1.damage.immediate_score == 0.3 and red1.damage.by_type == {"heavy_head_strike": 1}
    assert red1.grappling.control_s == 10.03 and blue1.grappling.control_s == 0
    assert r1.phases.ground_s == 10.03 and r1.fight_s == 30.0
    # the uncertain red punch of round 2 is nobody's
    red2 = fighter(r2, RED)
    assert red2.strikes.attempts == 0 and red2.quality.unattributed_events == 1
    assert (r2.unattributed.events, r2.unattributed.strikes, r2.unattributed.landed) == (1, 1, 1)
    assert r2.quality.unattributed_share == 0.5
    assert fighter(bout, RED).strikes.attempts == 1 and bout.unattributed.events == 1
    assert red1.visibility.facing_away_share == 0.0 and red1.visibility.wrists_measured_share == 1.0
    assert red1.dominance.offensive_pace.value is not None and red1.last_resort.not_measured == ["center_control"]


def test_excluded_parts_are_not_fight_time_and_a_playback_moment_sees_only_what_ended():
    inp = inputs(segments=[ExcludedSegment(start_frame=0, end_frame=89, reason="replay")])
    r1 = fm.scope(inp, ScopeKind.round, 0, 899, F, MS, rnd=1)
    assert r1.fight_s == 27.0 and r1.excluded_s == 3.0
    assert fighter(r1, RED).strikes.attempts == 0  # its punch lies in the replay
    until = fm.scope(inputs(), ScopeKind.until, 0, 100, F, MS)
    assert fighter(until, RED).strikes.attempts == 1 and fighter(until, BLUE).strikes.attempts == 0


def test_corrections_change_the_features_and_only_the_rounds_they_touch_are_computed_again():
    events, _ = detected()
    base = inputs()
    fm.report("f" * 32, base, [(1, 0, 899), (2, 900, 1799)], F, MS)
    again = fm.report("f" * 32, base, [(1, 0, 899), (2, 900, 1799)], F, MS)
    assert all(s.cache_hit for s in again.scopes)
    fixed = inputs([fix(CorrectionKind.owner, ref=ref(events[3]), actor=BLUE)])  # the round-2 punch is blue's
    started = time.perf_counter()
    rep = fm.report("f" * 32, fixed, [(1, 0, 899), (2, 900, 1799)], F, MS)
    elapsed = time.perf_counter() - started
    bout, r1, r2 = rep.scopes
    assert r1.cache_hit and not r2.cache_hit and not bout.cache_hit
    assert fighter(r2, BLUE).strikes.attempts == 2 and r2.unattributed.events == 0 and r2.corrections == 1
    assert rep.corrections_key == fixed.corrections_key != ""
    assert elapsed < 1.0


# ---- counts on screen and in the MP4 / CSV --------------------------------------------------------------

def test_uncertain_and_deleted_events_are_not_in_the_side_counts():
    events, _ = detected()
    deleted = events[1].model_copy(update={"deleted": True})
    inferred = strike("inferred", BLUE, 50.0, StrikeOutcome.landed, uncertain=True, inferred=True)
    evs = [events[0], deleted, events[3], inferred]
    frames = np.arange(FRAMES)
    assert int(frames_mod.unattributed_counts(frames, evs)[-1]) == 2
    assert not frames_mod.counted(deleted) and not frames_mod.counted(events[3]) and frames_mod.counted(events[0])


# ---- the API -----------------------------------------------------------------------------------------------

def analysis(store: JobStore, settings) -> str:
    job = store.create_job(params={"selection": {"anchors": [{"frame_index": 0, "red_detection_id": 0,
                                                               "blue_detection_id": 1}]},
                                   "names": {"red": "Kırmızı K.", "blue": "Mavi M."}})
    store.claim_next("w")
    video = VideoInfo(width=1280, height=720, fps=FPS, frame_count=FRAMES, duration_ms=FRAMES * 1000 / FPS)
    transcode = TranscodeInfo(version=2, max_short_side=1080, max_fps=30, crf=20, preset="veryfast",
                              audio_bitrate_k=128)
    store.set_video(job.job_id, "w", video.model_dump_json())
    data = events_data()
    motion_store.write_events(settings.cache_dir, "ek", {}, data)
    summary = scoring_stage.summarize(settings.cache_dir, "ek", data, MomentumSettings(), [], FPS)
    store.merge_outputs(job.job_id, "w",
                        analysis_video=AnalysisVideo(video=video, sha256="0" * 64, size_bytes=1, cache_key="v",
                                                     transcode=transcode),
                        events=EventsSummary(cache_key="ek", cache_hit=False, version=6, method="test",
                                             events=len(data.events), camera_known_share=1.0, fighters=[]),
                        scoring=summary)
    store.finish(job.job_id, "w", JobStatus.completed)
    store.update_params(job.job_id, {"match": {"scheduled_rounds": 3, "round_length_s": 300.0, "rounds": [
        {"number": 1, "start_frame": 0, "end_frame": 899}, {"number": 2, "start_frame": 900, "end_frame": 1799}]}})
    return job.job_id


def test_corrections_through_the_api_follow_into_events_features_momentum_and_can_be_undone(
        client: TestClient, store: JobStore, settings):
    job_id = analysis(store, settings)
    url = f"/api/v1/jobs/{job_id}"
    before = client.get(f"{url}/momentum").json()
    assert before["unattributed_event_ids"] == ["punch-a-1200"]
    events = client.get(f"{url}/events").json()["events"]
    e3 = next(e for e in events if e["event_id"] == "punch-a-1200")

    # the owner of the uncertain punch: blue. The momentum follows in the same request.
    resp = client.post(f"{url}/corrections", headers=JSON,
                       json={"kind": "owner", "ref": {"event_id": e3["event_id"], "type": "punch", "actor": "fighter_b",
                                                      "frame": 0}, "actor": "fighter_b"})
    assert resp.status_code == 201
    job = resp.json()
    assert job["outputs"]["scoring"]["corrections"] == 1 and job["outputs"]["scoring"]["corrections_key"]
    stored = store.list_corrections(job_id)[0]
    assert (stored.ref.actor, stored.ref.frame) == (RED, 1200)  # the reference is the detection, not the request
    momentum = client.get(f"{url}/momentum").json()
    assert momentum["unattributed_event_ids"] == []
    assert any(c["event_id"] == "punch-a-1200" and c["fighter_id"] == "fighter_b" for c in momentum["contributions"])
    timeline = client.get(f"{url}/events").json()
    fixed = next(e for e in timeline["events"] if e["event_id"] == "punch-a-1200")
    assert fixed["actor"] == "fighter_b" and fixed["detected"]["actor"] == "fighter_a" and timeline["corrections_key"]
    feats = client.get(f"{url}/features", params={"until_frame": 1500}).json()
    assert [s["scope"] for s in feats["scopes"]] == ["bout", "round", "round", "until"]
    r2 = feats["scopes"][2]
    assert r2["unattributed"]["events"] == 0 and r2["fighters"][1]["strikes"]["attempts"] == 2

    # delete the red punch, add a visible injury: listed with their marks
    e1 = next(e for e in events if e["event_id"] == "punch-a-60")
    assert client.post(f"{url}/corrections", headers=JSON, json={
        "kind": "delete", "ref": {"event_id": e1["event_id"], "type": "punch", "actor": "fighter_a",
                                  "frame": 60}}).status_code == 201
    assert client.post(f"{url}/corrections", headers=JSON, json={
        "kind": "visible_injury", "target": "fighter_b", "frame": 700, "note": "Burun kanaması"}).status_code == 201
    timeline = client.get(f"{url}/events").json()
    assert next(e for e in timeline["events"] if e["event_id"] == "punch-a-60")["deleted"]
    assert [d["type"] for d in timeline["damage"]] == ["visible_injury"]
    listing = client.get(f"{url}/corrections").json()
    assert [c["correction"]["kind"] for c in listing["corrections"]] == ["owner", "delete", "visible_injury"]
    assert all(c["status"] == "applied" for c in listing["corrections"])
    judged = client.get(f"{url}/judging")
    assert judged.status_code == 200 and judged.json()["ai_estimate"] is True

    # undo everything: the detection applies again
    for c in listing["corrections"]:
        assert client.delete(f"{url}/corrections/{c['correction']['correction_id']}", headers=JSON).status_code == 200
    assert client.get(f"{url}/momentum").json()["unattributed_event_ids"] == ["punch-a-1200"]
    job = client.get(url).json()
    # without corrections the momentum is the cached entry of the detection again
    assert job["outputs"]["scoring"]["corrections_key"] == ""
    assert job["outputs"]["scoring"]["cache_key"] == motion_store.momentum_key("ek", MomentumSettings(), [], FPS)[0]
    assert client.get(f"{url}/events").json()["events"] == events


def test_corrections_are_refused_while_processing_and_for_unknown_events_or_frames(
        client: TestClient, store: JobStore, settings):
    job_id = analysis(store, settings)
    url = f"/api/v1/jobs/{job_id}/corrections"
    gone = {"kind": "delete", "ref": {"event_id": "punch-a-9", "type": "punch", "actor": "fighter_a", "frame": 9}}
    assert client.post(url, headers=JSON, json=gone).json()["code"] == "event_not_found"
    late = {"kind": "add", "type": "punch", "actor": "fighter_a", "frame": FRAMES}
    assert client.post(url, headers=JSON, json=late).status_code == 422
    assert client.post(url, json=late).status_code == 403  # state-changing requests need the client header
    assert client.delete(f"{url}/{'0' * 32}", headers=JSON).status_code == 404
    store.resubmit(job_id, allowed=("completed",))
    ok = {"kind": "visible_injury", "target": "fighter_a", "frame": 5}
    assert client.post(url, headers=JSON, json=ok).json()["code"] == "job_busy"


def test_a_correction_replaces_the_previous_one_of_its_kind_and_swapping_moves_them(store: JobStore, settings):
    job_id = analysis(store, settings)
    events, _ = detected()
    store.put_correction(job_id, fix(CorrectionKind.outcome, ref=ref(events[0]), outcome=StrikeOutcome.missed))
    store.put_correction(job_id, fix(CorrectionKind.owner, 1, ref=ref(events[0]), actor=BLUE))
    store.put_correction(job_id, fix(CorrectionKind.outcome, 2, ref=ref(events[0]), outcome=StrikeOutcome.blocked))
    assert [(c.kind, c.outcome) for c in store.list_corrections(job_id)] == [
        (CorrectionKind.owner, None), (CorrectionKind.outcome, StrikeOutcome.blocked)]
    stored = store.list_corrections(job_id)
    assert store.swap_corners(job_id, allowed=("completed",), clear_outputs=("events", "scoring"), message="x")
    swapped = store.list_corrections(job_id)
    assert [(c.ref.event_id, c.ref.actor, c.actor) for c in swapped] == [
        ("punch-b-60", BLUE, RED), ("punch-b-60", BLUE, None)]
    assert store.delete_correction(job_id, swapped[0].correction_id) and not store.delete_correction(job_id, "x" * 12)
    assert [c.correction_id for c in store.list_corrections(job_id)] == [stored[1].correction_id]
