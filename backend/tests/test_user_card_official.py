"""The user's own card ("Kendi kartın") and the official result ("Resmi sonuç", v2 Bölüm 5.6): what
they accept, that they never change the AI cards, that they stay with the person when the corners are
swapped, and that exports carry them."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from fight_analyzer.contracts import (
    ExportOptions,
    FighterId,
    OfficialResult,
    UserScorecard,
)
from fight_analyzer.contracts.fighters import swap_fighter_ids
from fight_analyzer.jobs.store import PERSONAL_INPUTS, JobStore
from fight_analyzer.pipeline import export as export_job

from .test_corrections import analysis
from .test_swap_sides import finished_analysis, name_of, recalculated

JSON = {"X-Fight-Analyzer": "1"}
R, B = FighterId.fighter_a, FighterId.fighter_b


def test_a_user_card_takes_the_four_scores_a_judge_gives():
    UserScorecard(rounds=[{"round": 1, "winner": R, "loser_points": 9}, {"round": 2, "winner": None, "loser_points": 10},
                          {"round": 3, "winner": B, "loser_points": 7}])
    for bad in ({"round": 1, "winner": R, "loser_points": 6},  # 10-6 is no score
                {"round": 1, "winner": R, "loser_points": 10},  # a winner has more points
                {"round": 1, "winner": None, "loser_points": 9},  # even is 10-10
                {"round": 1, "winner": R, "winner_points": 9, "loser_points": 8}):  # the user's card is before deductions
        with pytest.raises(ValueError):
            UserScorecard(rounds=[bad])
    with pytest.raises(ValueError):  # a round once
        UserScorecard(rounds=[{"round": 1, "winner": R, "loser_points": 9}, {"round": 1, "winner": B, "loser_points": 9}])


def test_an_official_result_is_consistent():
    OfficialResult(method="ko", winner=B, round=2, time_s=212)
    OfficialResult(method="decision", winner=R, decision_type="split")
    OfficialResult(method="decision", decision_type="split_draw")
    OfficialResult(method="decision")  # a draw without its type
    OfficialResult(method="accidental_foul", winner=R, round=3, decision_type="unanimous")
    # an official card takes the scores a judge gives a round, for either fighter (user decision, 16 Dec 2026)
    OfficialResult(method="decision", winner=R, judges=[{"name": "A", "rounds": [
        {"round": 1, "winner": None, "loser_points": 10}, {"round": 2, "winner": R, "loser_points": 7},
        {"round": 3, "winner": B, "loser_points": 9}]}])
    for score in ({"winner": None, "winner_points": 9, "loser_points": 9},
                  {"winner": R, "winner_points": 9, "loser_points": 8},
                  {"winner": R, "loser_points": 6}):
        with pytest.raises(ValueError):
            OfficialResult(method="decision", judges=[{"rounds": [{"round": 1, **score}]}])
    for bad in ({"method": "unknown"}, {"method": "ko"}, {"method": "no_contest", "winner": R},
                {"method": "decision", "winner": R, "decision_type": "majority_draw"},
                {"method": "decision", "decision_type": "split"}, {"method": "submission", "winner": R,
                                                                    "decision_type": "split"},
                {"method": "accidental_foul"}):
        with pytest.raises(ValueError):
            OfficialResult.model_validate(bad)
    with pytest.raises(ValueError):
        OfficialResult(method="decision", judges=[{}, {}, {}, {}])  # three judges at most


def test_the_api_stores_them_apart_from_the_ai_cards(client: TestClient, store: JobStore, settings):
    job_id = analysis(store, settings)
    url = f"/api/v1/jobs/{job_id}"
    before = client.get(f"{url}/judging").json()
    resp = client.put(f"{url}/user-card", headers=JSON, json={"rounds": [
        {"round": 2, "winner": "fighter_b", "loser_points": 8}, {"round": 1, "winner": "fighter_a", "loser_points": 9}]})
    assert resp.status_code == 200
    assert [s["round"] for s in resp.json()["user_card"]["rounds"]] == [1, 2]  # kept in order
    resp = client.put(f"{url}/official", headers=JSON, json={
        "method": "tko", "winner": "fighter_b", "round": 2, "time_s": 95,
        "judges": [{"name": "  Sal  ", "rounds": [{"round": 1, "winner": "fighter_a", "loser_points": 9}]},
                   {"name": "   ", "rounds": []}]})
    assert resp.status_code == 200
    official = resp.json()["official"]
    assert official["judges"][0]["name"] == "Sal" and official["judges"][1]["name"] is None
    assert client.get(f"{url}/judging").json() == before  # never the AI cards
    job = client.get(url).json()
    assert job["user_card"]["rounds"][1]["winner"] == "fighter_b" and job["official"]["method"] == "tko"

    # rounds beyond the bout format are refused
    assert client.put(f"{url}/user-card", headers=JSON,
                      json={"rounds": [{"round": 4, "winner": "fighter_a", "loser_points": 9}]}).status_code == 422
    assert client.put(f"{url}/official", headers=JSON,
                      json={"method": "ko", "winner": "fighter_a", "round": 5}).status_code == 422
    assert client.put(f"{url}/user-card", headers=JSON, json={"rounds": [{"round": 1, "winner": "fighter_a",
                                                                          "loser_points": 6}]}).status_code == 422
    # ... and the bout format cannot drop rounds they score
    bout = client.get(url).json()["bout"]
    assert client.put(f"{url}/bout", headers=JSON, json={**bout, "scheduled_rounds": 5}).status_code == 200
    assert client.put(f"{url}/user-card", headers=JSON,
                      json={"rounds": [{"round": 4, "winner": "fighter_a", "loser_points": 9}]}).status_code == 200
    resp = client.put(f"{url}/bout", headers=JSON, json={**bout, "scheduled_rounds": 3})
    assert resp.status_code == 409 and "kendi kartında" in resp.json()["message"]

    # an empty card is no card; the official result can be removed
    assert client.put(f"{url}/user-card", headers=JSON, json={"rounds": []}).json()["user_card"] is None
    assert client.delete(f"{url}/official", headers=JSON).json()["official"] is None
    assert client.put(f"{url}/user-card", headers={}, json={"rounds": []}).status_code == 403  # the client header


def test_they_stay_with_the_person_when_the_corners_are_swapped(client: TestClient, store: JobStore):
    job_id = finished_analysis(store)
    url = f"/api/v1/jobs/{job_id}"
    # Topuria (red) won R1 on the user's card; officially he won by KO in R2, two judges had R1 for him
    assert client.put(f"{url}/user-card", headers=JSON,
                      json={"rounds": [{"round": 1, "winner": "fighter_a", "loser_points": 9}]}).status_code == 200
    assert client.put(f"{url}/official", headers=JSON, json={
        "method": "ko", "winner": "fighter_a", "round": 2, "time_s": 212,
        "judges": [{"name": "A", "rounds": [{"round": 1, "winner": "fighter_a", "loser_points": 9}]},
                   {"name": "B", "rounds": [{"round": 1, "winner": "fighter_b", "loser_points": 9}]}]}).status_code == 200
    before = store.get_params(job_id)

    job = client.post(f"{url}/swap", headers=JSON).json()
    assert [f["display_name"] for f in job["fighters"]] == ["Volkanovski", "Topuria"]
    assert name_of(job, job["user_card"]["rounds"][0]["winner"]) == "Topuria"
    assert name_of(job, job["official"]["winner"]) == "Topuria"
    assert [name_of(job, j["rounds"][0]["winner"]) for j in job["official"]["judges"]] == ["Topuria", "Volkanovski"]

    recalculated(store, job_id)
    assert client.post(f"{url}/swap", headers=JSON).status_code == 202
    assert store.get_params(job_id) == before  # swapping back restores every input exactly


def test_every_personal_input_is_swapped_and_only_its_ids_change():
    assert set(PERSONAL_INPUTS) == {"match", "user_card", "official"}
    card = OfficialResult(method="decision", winner=B, decision_type="split", judges=[
        {"name": "fighter_a", "rounds": [{"round": 1, "winner": R, "loser_points": 9}]}])
    swapped = swap_fighter_ids(card)
    assert swapped.winner == R and swapped.judges[0].rounds[0].winner == B
    assert swapped.judges[0].name == "fighter_a"  # free text is not an id
    assert swap_fighter_ids(swapped) == card


def test_an_export_carries_them(store: JobStore, settings):
    job_id = analysis(store, settings)
    store.update_params(job_id, {
        "user_card": UserScorecard(rounds=[{"round": 1, "winner": R, "loser_points": 9}]).model_dump(mode="json"),
        "official": OfficialResult(method="decision", winner=R).model_dump(mode="json")})
    job = store.get_job(job_id)
    # the export snapshot needs a tracking and a pose key: any will do here
    job = job.model_copy(update={"outputs": job.outputs.model_copy(update={
        "pose": _pose_summary(), "tracking": _tracking_summary()})})
    params = export_job.snapshot_params(job, ExportOptions())
    snap = export_job.ExportSnapshot.model_validate(params["snapshot"])
    assert snap.user_card == job.user_card and snap.official == job.official
    assert params["options"]["scoreboard"] is False  # off by default (user decision 5-B)


def _pose_summary():
    from fight_analyzer.contracts import PoseSummary
    return PoseSummary.model_construct(cache_key="p")


def _tracking_summary():
    from fight_analyzer.contracts import TrackingSummary
    return TrackingSummary.model_construct(cache_key="t")
