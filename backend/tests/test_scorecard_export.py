"""Stage (c) of v2 Bölüm 5 on the server: the stoppage rule shared with the browser, the score strip
of the exports (score card, round CSV, MP4 layer) and the instant downloads (score card PNG / PDF,
round CSV, judging JSON)."""

from __future__ import annotations

import csv
import io
import json
import re
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from fight_analyzer.config import FeatureSettings
from fight_analyzer.contracts import (
    Corner,
    ExportOptions,
    FighterId,
    FinishMethod,
    JudgingExport,
    JudgingResult,
    MatchEnding,
    OfficialResult,
    PointDeduction,
    UserScorecard,
)
from fight_analyzer.export import cards, files, render, scoreboard, scorecard
from fight_analyzer.export.frames import FrameMetrics
from fight_analyzer.export.labels import ROUND_CSV_COLUMNS
from fight_analyzer.export.style import load_style
from fight_analyzer.judging import engine
from fight_analyzer.judging.outcome import stoppage

from .test_corrections import analysis
from .test_judging_engine import W, a_case, punch

JSON = {"X-Fight-Analyzer": "1"}
R, B = FighterId.fighter_a, FighterId.fighter_b
ROOT = Path(__file__).resolve().parents[2]
FIXTURE = json.loads((ROOT / "shared" / "fixtures" / "stoppage.json").read_text(encoding="utf-8"))


# ---- a judging result from a fixture case (only what the rules read is in the case) --------------------------

def _judge(jid: str, pair: list[int] | None) -> dict:
    red, blue = (None, None) if pair is None else pair
    winner = None if red is None or red == blue else "red" if red > blue else "blue"
    return {"judge_id": jid, "red": red, "blue": blue, "winner": winner, "decided_by": "effective_techniques",
            "margin": 0.1, "effectiveness_red": 0.2, "effectiveness_blue": 0.1, "close": False, "sensitivity": [],
            "deducted_red": 0, "deducted_blue": 0, "reasons": []}


def _round(r: dict) -> dict:
    panel = r.get("panel")
    red, blue = (None, None) if panel is None else panel
    winner = None if red is None or red == blue else "red" if red > blue else "blue"
    reasons = [{"code": "no_data", "round": None, "params": {"why": r["why"]}, "evidence_event_ids": []}] \
        if "why" in r else []
    return {"index": r["index"], "status": r["status"], "unmeasured": r.get("unmeasured", False), "start_frame": None,
            "end_frame": None, "phase_split": None, "red": red, "blue": blue, "winner": winner,
            "decided_by": "effective_techniques" if panel else None, "margin": None, "fighters": [],
            "damage_edge": None, "grappling_edge": None, "top_attacks": [],
            "judges": [_judge(j, p) for j, p in zip("ABC", r["judges"])], "reasons": reasons, "confidence": None,
            "data_quality": None}


def fixture_result(case: dict) -> JudgingResult:
    o = case["outcome"]
    totals = [{"judge_id": j, "red": 29, "blue": 28, "winner": "red"} for j in "ABC"]
    return JudgingResult.model_validate({
        "job_id": "f" * 32, "data_origin": "measured", "ruleset": "abc_2025", "engine_version": 4,
        "weights_version": "test", "seed": 1, "samples": 10, "scheduled_rounds": case["scheduled"],
        "round_length_s": 300, "rounds": [_round(r) for r in case["rounds"]], "finish_suggestion": None,
        "outcome": {**o, "withheld": False, "time_source": None, "decision_type": None, "judge_totals": totals,
                    "through_round": None, "leader": None, "summary_reasons": [], "confidence": None}})


def kinds(cells: list[scoreboard.Cell]) -> list[str]:
    out = []
    for c in cells:
        if c.kind == "not_scored":
            out.append(f"not_scored:{c.why}")
        elif c.kind == "not_fought" and c.confirmed:
            out.append("not_fought:confirmed")
        else:
            out.append(c.kind)
    return out


SPANS = [scoreboard.Span(s["index"], s["start_frame"], s["end_frame"]) for s in FIXTURE["spans"]]


@pytest.mark.parametrize("case", FIXTURE["cases"], ids=[c["name"] for c in FIXTURE["cases"]])
def test_the_stoppage_rule_and_the_cells_are_the_browsers(case):
    """shared/fixtures/stoppage.json: frontend tests/result-export.test.ts checks the same cases."""
    res = fixture_result(case)
    stop = stoppage(res)
    want = case["expect"]["stoppage"]
    got = None if stop is None else {"round": stop.round, "method": stop.method.value,
                                     "winner": stop.winner.value if stop.winner else None, "time_s": stop.time_s}
    assert got == want
    assert kinds(scoreboard.cells(res)) == case["expect"]["cells"]
    assert scoreboard.end_frame(res, SPANS, FIXTURE["last_frame"], FIXTURE["tail"]) == case["expect"]["end"]


def test_the_engine_names_the_stopped_round():
    case = a_case([punch("punch-a-1", R, 3.0), punch("punch-b-1", B, 40.0)])
    assert engine.judge(case, W, FeatureSettings()).stopped_round is None
    ko = MatchEnding(method=FinishMethod.ko_tko, winner=B, round=2, time_s=8.0)
    res = engine.judge(a_case([punch("punch-a-1", R, 3.0)], ending=ko), W, FeatureSettings())
    assert res.stopped_round == 2 and stoppage(res).round == 2
    assert [r.index for r in res.rounds] == [1, 2]  # the stopped round keeps its estimate for the details
    assert res.outcome.through_round == 1


# ---- the MP4 score strip ------------------------------------------------------------------------------------

def test_the_strip_fills_round_by_round_and_the_totals_at_the_result():
    ko = FIXTURE["cases"][1]  # a KO the user confirmed in R2
    board = scoreboard.board(fixture_result(ko), SPANS, FIXTURE["last_frame"], 30)
    assert board.end == 5899
    cells, totals = board.at(2998)
    assert [c.kind for c in cells] == ["hidden", "hidden", "hidden"] and not totals
    cells, totals = board.at(2999)  # R1's last frame shown: its cell, nothing more
    assert [c.kind for c in cells] == ["score", "hidden", "hidden"] and not totals
    cells, totals = board.at(5899)  # the result's moment: the stopped round, the rest and the totals
    assert [c.kind for c in cells] == ["score", "stopped", "not_fought"] and totals
    assert board.state_key(2998) < board.state_key(2999) < board.state_key(5899) == board.state_key(8999)

    # a decision: on the video the totals open at the end of the last round (user decision, 16 Dec 2026), the
    # result screen waits for the video's last half second
    res = fixture_result(FIXTURE["cases"][0])
    decision = scoreboard.board(res, SPANS, FIXTURE["last_frame"], 29.97)
    assert decision.end == 8799 and scoreboard.end_frame(res, SPANS, FIXTURE["last_frame"], 15) == 8999 - 15
    assert [c.kind for c in decision.at(8798)[0]] == ["score", "score", "hidden"] and not decision.at(8798)[1]
    assert [c.kind for c in decision.at(8799)[0]] == ["score", "score", "score"] and decision.at(8799)[1]
    # a technical decision too (its last listed round); an incomplete recording still waits for the video's end
    technical = scoreboard.board(fixture_result(FIXTURE["cases"][6]), SPANS, FIXTURE["last_frame"], 30)
    assert technical.end == 8799
    incomplete = scoreboard.board(fixture_result(FIXTURE["cases"][7]), SPANS, FIXTURE["last_frame"], 30)
    assert incomplete.end == 8999 - 15


def _metrics(n: int) -> FrameMetrics:
    zeros = np.zeros(n)
    stats = {side: {k: np.zeros(n, np.int64) for k in ("strike_attempts", "kick_attempts", "significant")}
             for side in ("red", "blue")}
    return FrameMetrics(frames=np.arange(n), t_ms=zeros, red_shown=np.full(n, 50), red_share=zeros, m=np.zeros((2, n)),
                        insufficient=np.zeros(n, bool), excluded=np.zeros(n, bool), motion_sample=np.full(n, -1),
                        stats=stats, unattributed=np.zeros(n, np.int64))


def test_the_strip_is_drawn_only_when_chosen():
    res = fixture_result(FIXTURE["cases"][1])
    board = scoreboard.board(res, SPANS, FIXTURE["last_frame"], 30)
    names = {"red": "Kırmızı Köşe Adı", "blue": "Mavi"}
    plain = ExportOptions(skeleton=False, effects=False, momentum=False, counters=False)
    images = {}
    for on in (False, True):
        r = render.Renderer(1280, 720, names, plain.model_copy(update={"scoreboard": on}), load_style(), board)
        img = np.full((720, 1280, 3), 128, np.uint8)
        r.draw(img, 6000, None, _metrics(9000), _no_effects(), None)
        images[on] = img
    # no top band here: the strip is at the top; nothing below it changes
    strip = (slice(10, 60), slice(200, 1080))
    assert np.array_equal(images[False][120:], images[True][120:])
    assert np.abs(images[True][strip].astype(int) - images[False][strip].astype(int)).mean() > 20


def test_the_strip_does_not_tell_an_early_stoppage_before_the_result():
    """'Toplam (R1 sonuna kadar)' would tell that the bout ended early: before the result's moment the
    strip looks the same as for a bout whose totals count every round."""
    res = fixture_result(FIXTURE["cases"][1])  # KO in R2: the totals count R1
    early = res.model_copy(update={"outcome": res.outcome.model_copy(update={"through_round": 1})})
    options = ExportOptions(skeleton=False, effects=False, momentum=False, counters=False, scoreboard=True)

    def frame(result, at):
        board = scoreboard.board(result, SPANS, FIXTURE["last_frame"], 30)
        r = render.Renderer(1280, 720, {"red": "A", "blue": "B"}, options, load_style(), board)
        img = np.full((720, 1280, 3), 128, np.uint8)
        r.draw(img, at, None, _metrics(9000), _no_effects(), None)
        return img, r

    before, r = frame(early, 3000)
    assert np.array_equal(before, frame(res, 3000)[0])  # after R1, before the result: no hint
    assert not np.array_equal(frame(early, 5899)[0], frame(res, 5899)[0])  # at the result: "R1 sonuna kadar"
    assert r._top_reserved() > r._band_height()  # the name labels keep clear of the strip


def _no_effects():
    from fight_analyzer.export.frames import Effects
    return Effects(flashes=[], rings=[], warnings=[])


# ---- the user's card and the official result in the exports ------------------------------------------------

def test_the_users_card_takes_the_deductions_off_like_the_ai_cards():
    card = UserScorecard(rounds=[{"round": 1, "winner": R, "loser_points": 9},
                                 {"round": 2, "winner": None, "loser_points": 10},
                                 {"round": 3, "winner": B, "loser_points": 8}])
    deds = [PointDeduction(round=1, fighter_id=R, points=1), PointDeduction(round=3, fighter_id=R, points=2)]
    assert cards.user_round(card, 1, deds) == cards.Points(9, 9)  # a point from the winner of a 10-9: 9-9
    assert cards.user_round(card, 3, deds) == cards.Points(6, 10)
    assert cards.user_round(card, 4, deds) is None
    assert cards.user_total(card, deds, [1, 2, 3]) == cards.Points(25, 29)
    assert cards.user_total(card, deds, [1]) == cards.Points(9, 9)  # only the rounds the AI totals count
    names = {Corner.red: "Topuria", Corner.blue: "Volkanovski"}
    assert cards.official_line(OfficialResult(method="ko", winner=B, round=2, time_s=212), names) == \
        "Volkanovski kazandı · KO · R2 3:32"
    assert cards.official_line(OfficialResult(method="decision", winner=R, decision_type="split"), names) == \
        "Topuria kazandı · Bölünmüş karar"
    assert cards.official_line(OfficialResult(method="decision", decision_type="majority_draw"), names) == \
        "Oy çokluğuyla beraberlik"
    assert cards.official_line(OfficialResult(method="no_contest", round=1), names) == "Sonuçsuz · R1"


def _doc(res: JudgingResult) -> scorecard.ScorecardInput:
    return scorecard.ScorecardInput(
        result=res, names=scorecard.corner_names("Kırmızı Köşe", "Mavi Köşe"),
        deductions=[PointDeduction(round=1, fighter_id=R, points=1, note="kasık")],
        user_card=UserScorecard(rounds=[{"round": 1, "winner": R, "loser_points": 9}]),
        official=OfficialResult(method="ko_tko", winner=B, round=2, time_s=212,
                                judges=[{"name": "Hakem Bir", "rounds": [{"round": 1, "winner": R, "loser_points": 9}]}]),
        made_at=datetime(2026, 12, 16, 12, 0, tzinfo=UTC))


def test_the_score_card_is_an_a4_page_in_the_light_theme():
    doc = _doc(fixture_result(FIXTURE["cases"][1]))
    png = scorecard.png_bytes(doc)
    img = Image.open(io.BytesIO(png))
    assert img.size == (2480, 3508) and img.format == "PNG"  # A4 at 300 dpi
    assert round(img.info["dpi"][0]) == 300
    rgb = np.asarray(img.convert("RGB"))
    assert (rgb[5, 5] == [255, 255, 255]).all()  # the page is white (light theme)
    # the corner colours are on the page (the fighters' bars)
    assert (np.abs(rgb.reshape(-1, 3).astype(int) - [0xd0, 0x14, 0x2c]).sum(axis=1) < 6).any()
    assert (np.abs(rgb.reshape(-1, 3).astype(int) - [0x24, 0x57, 0xc5]).sum(axis=1) < 6).any()
    pdf = scorecard.pdf_bytes(doc)
    assert pdf.startswith(b"%PDF") and b"/MediaBox" in pdf
    box = [float(x) for x in re.search(rb"/MediaBox \[ ?([\d. ]+)\]", pdf).group(1).split()]
    assert box[2:] == pytest.approx([595.2, 841.9], abs=1)  # A4 in points
    small = Image.open(io.BytesIO(scorecard.png_bytes(doc, scorecard.PREVIEW_DPI)))
    assert small.size == (794, 1123)


def test_the_score_card_colours_are_the_light_themes_tokens():
    """CLAUDE.md: the score card is always made in the light theme."""
    css = (ROOT / "frontend" / "src" / "styles" / "tokens.css").read_text(encoding="utf-8")
    light = css[css.index(":root {"):css.index("}", css.index(":root {"))]
    tokens = dict(re.findall(r"--([a-z0-9-]+):\s*(#[0-9a-fA-F]{6})\s*;", light))
    for name, value in scorecard.PALETTE.items():
        assert tokens.get(name, "").lower() == value.lower(), name


# ---- the instant downloads -----------------------------------------------------------------------------------

def test_the_instant_downloads(client: TestClient, store, settings):
    job_id = analysis(store, settings)
    url = f"/api/v1/jobs/{job_id}"
    assert client.put(f"{url}/user-card", headers=JSON,
                      json={"rounds": [{"round": 2, "winner": "fighter_b", "loser_points": 9}]}).status_code == 200
    assert client.put(f"{url}/official", headers=JSON,
                      json={"method": "decision", "winner": "fighter_a", "decision_type": "unanimous"}).status_code == 200
    judged = client.get(f"{url}/judging").json()

    png = client.get(f"{url}/scorecard.png")
    assert png.status_code == 200 and png.headers["content-type"] == "image/png"
    assert png.headers["content-disposition"] == 'attachment; filename="kirmizi-k-mavi-m-skor-karti.png"'
    assert png.headers["cache-control"] == "no-store"
    assert Image.open(io.BytesIO(png.content)).size == (2480, 3508)
    preview = client.get(f"{url}/scorecard.png", params={"preview": "true"})
    assert "content-disposition" not in preview.headers and Image.open(io.BytesIO(preview.content)).size == (794, 1123)
    pdf = client.get(f"{url}/scorecard.pdf")
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
    assert pdf.headers["content-disposition"].endswith('skor-karti.pdf"')

    rounds = client.get(f"{url}/rounds.csv")
    assert rounds.status_code == 200 and rounds.headers["content-type"].startswith("text/csv")
    text = rounds.content.decode("utf-8")
    assert text.startswith("﻿")
    rows = list(csv.DictReader(io.StringIO(text.lstrip("﻿"))))
    assert list(rows[0]) == list(ROUND_CSV_COLUMNS)
    assert [r["round"] for r in rows] == ["1", "2", "3"]
    first = rows[0]
    r1 = judged["rounds"][0]
    if r1["judges"]:
        assert first["judge_a"] == f"{r1['judges'][0]['red']}-{r1['judges'][0]['blue']}"
    assert first["red_sig_attempts"] != "" and first["status"] == r1["status"]

    doc = client.get(f"{url}/judging.json")
    assert doc.status_code == 200 and doc.headers["content-disposition"].endswith('hakem-sonucu.json"')
    body = JudgingExport.model_validate_json(doc.content)
    assert body.judging.model_dump(mode="json") == judged
    assert body.user_card.rounds[0].winner == B and body.official.decision_type.value == "unanimous"
    assert [f.display_name for f in body.fighters] == ["Kırmızı K.", "Mavi M."]
    assert client.get(f"/api/v1/jobs/{'0' * 32}/scorecard.png").status_code == 404


def test_the_round_csv_leaves_the_stopped_round_off_the_cards(client: TestClient, store, settings):
    job_id = analysis(store, settings)
    url = f"/api/v1/jobs/{job_id}"
    match = client.get(url).json()["match"]
    match["ending"] = {"method": "ko_tko", "winner": "fighter_b", "round": 2, "time_s": 20}
    assert client.put(f"{url}/match", headers=JSON, json=match).status_code == 200
    judged = client.get(f"{url}/judging").json()
    assert judged["stopped_round"] == 2
    rows = list(csv.DictReader(io.StringIO(client.get(f"{url}/rounds.csv").content.decode("utf-8").lstrip("﻿"))))
    r2 = rows[1]
    assert (r2["counted"], r2["stoppage"], r2["panel"], r2["judge_a"]) == ("0", "KO/TKO 0:20", "", "")
    assert rows[2]["status"] == "" and rows[2]["counted"] == "0"  # not fought


@pytest.mark.parametrize("size", [(640, 480), (720, 540), (1080, 1920), (1920, 1080)])
def test_the_strip_fits_narrow_and_portrait_videos(size):
    """Five rounds, long names, at the result: the strip stays inside the picture."""
    case = {**FIXTURE["cases"][0], "scheduled": 5,
            "rounds": [{"index": n, "status": "complete", "judges": [[10, 9]] * 3, "panel": [10, 9]} for n in range(1, 6)]}
    res = fixture_result(case)
    spans = [scoreboard.Span(n, (n - 1) * 1000, n * 1000 - 1) for n in range(1, 6)]
    board = scoreboard.board(res, spans, 5999, 30)
    w, h = size
    r = render.Renderer(w, h, {"red": "Alexander Volkanovski", "blue": "Khabib Nurmagomedov"},
                        ExportOptions(skeleton=False, effects=False, momentum=False, counters=False, scoreboard=True),
                        load_style(), board)
    shown, totals = board.at(5999)
    assert totals
    lay = r._strip_layout(shown, totals, r.px)
    img = np.full((h, w, 3), 128, np.uint8)
    r.draw(img, 5999, None, _metrics(6000), _no_effects(), None)
    dark = np.where((img[:, :, :] < 60).all(axis=2).any(axis=0))[0]  # the strip's dark background columns
    assert dark.size and dark.min() >= 0 and dark.max() <= w - 1
    if lay["width"] > w - 16 * r.px:  # too wide at full size: drawn smaller, with a margin on both sides
        assert dark.min() >= 4 * r.px - 1 and dark.max() <= w - 4 * r.px


def _incomplete_result() -> JudgingResult:
    """The recording stops in R2: R1 complete, R2 partial, R3 not recorded; the totals count R1 only."""
    case = {"scheduled": 3, "outcome": {"type": "incomplete", "user_confirmed": False, "method": None, "winner": None,
                                        "round": None, "time_s": None},
            "rounds": [{"index": 1, "status": "complete", "judges": [[10, 9]] * 3, "panel": [10, 9]},
                       {"index": 2, "status": "partial", "judges": [[9, 10]] * 3, "panel": [9, 10]},
                       {"index": 3, "status": "no_data", "judges": [], "panel": None, "why": "not_recorded"}]}
    res = fixture_result(case)
    return res.model_copy(update={"outcome": res.outcome.model_copy(update={"through_round": 1})})


def test_the_rounds_the_ai_totals_count_are_the_users_and_the_csvs():
    res = _incomplete_result()
    assert cards.counted_rounds(res) == [1]
    rows = list(csv.DictReader(io.StringIO(files.rounds_csv(res, None, []))))
    assert [(r["round"], r["status"], r["counted"]) for r in rows] == [("1", "complete", "1"), ("2", "partial", "0"),
                                                                       ("3", "no_data", "0")]
    card = UserScorecard(rounds=[{"round": n, "winner": R, "loser_points": 9} for n in (1, 2, 3)])
    assert cards.user_total(card, [], cards.counted_rounds(res)) == cards.Points(10, 9)
    ko = fixture_result(FIXTURE["cases"][1])  # KO in R2 the user confirmed: through R1
    ko = ko.model_copy(update={"outcome": ko.outcome.model_copy(update={"through_round": 1})})
    assert cards.counted_rounds(ko) == [1]
    decision = fixture_result(FIXTURE["cases"][0])
    assert cards.counted_rounds(decision) == [1, 2, 3]  # no totals in the case: the rounds listed
