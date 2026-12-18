"""The evaluation's arithmetic (eval/metrics.py), checked against hand-computed values, and the rule
it shares with the browser's 'AI ile uyum' (shared/fixtures/official-agreement.json, checked by
frontend tests/official-agreement.test.ts too)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from fight_analyzer.contracts import ConfidenceBand, Corner, FinishMethod, JudgedRound
from fight_analyzer.eval import metrics
from fight_analyzer.judging.outcome import stoppage

from .test_scorecard_export import fixture_result

ROOT = Path(__file__).resolve().parents[2]
SHARED = json.loads((ROOT / "shared" / "fixtures" / "official-agreement.json").read_text(encoding="utf-8"))


def test_wilson_intervals():
    assert metrics.wilson(0, 0) == (None, None)
    low, high = metrics.wilson(1, 1)
    assert (round(low, 4), high) == (0.2065, 1.0)
    low, high = metrics.wilson(5, 10)
    assert (round(low, 4), round(high, 4)) == (0.2366, 0.7634)
    low, high = metrics.wilson(0, 7)
    assert (low, round(high, 4)) == (0.0, 0.3543)
    p = metrics.proportion(3, 4, indicative_n=10)
    assert (p.value, p.indicative) == (0.75, True)
    assert metrics.proportion(30, 40, indicative_n=10).indicative is False
    assert metrics.proportion(0, 0, 10).value is None


def test_errors_and_correlations():
    e = metrics.errors([(2, 26), (1, 15), (5, 4)], indicative_n=10)
    assert (e.n, e.detected, e.official) == (3, 8, 45)
    assert e.mae == round((24 + 14 + 1) / 3, 4) and e.bias == round((-24 - 14 + 1) / 3, 4)
    assert e.pearson is not None and e.spearman == -0.5  # ranks (2, 1, 3) against (3, 2, 1)
    assert metrics.errors([(0, 5), (0, 7), (0, 9)], 10).pearson is None  # a constant side
    assert metrics.errors([(1, 2), (2, 3)], 10).pearson is None  # fewer than three points
    assert metrics.errors([], 10).mae is None


def test_counted_events_match_per_fighter_round():
    c = metrics.counted([(1, 1), (0, 3), (2, 0)], indicative_n=10)
    assert (c.official, c.detected, c.matched) == (4, 3, 1)
    assert (c.precision.k, c.precision.n, c.recall.k, c.recall.n) == (1, 3, 1, 4)


def test_round_winners_ten_eights_and_scores():
    assert metrics.round_winner([(10, 9), (9, 10), (10, 9)]) == Corner.red
    assert metrics.round_winner([(10, 9), (9, 10), (10, 10)]) is None
    assert metrics.round_winner([]) is None
    assert metrics.ten_eight([(10, 8), (10, 8), (10, 9)]) is True
    assert metrics.ten_eight([(10, 8), (10, 9), (10, 9)]) is False
    assert metrics.ten_eight([(7, 10), (8, 10), (10, 9)]) is True
    assert metrics.ten_eight([]) is None
    assert metrics.panel_score([(10, 9), (10, 8), (10, 9)]) == (10, 9)
    assert metrics.panel_score([(10, 9), (10, 8), (9, 10)]) is None
    assert metrics.judge_share_red([(10, 9), (10, 10), (9, 10)]) == 0.5


def test_ai_cards_are_compared_before_the_deductions():
    res = fixture_result({"scheduled": 3, "outcome": {"type": "decision", "user_confirmed": False, "method": "decision",
                                                      "winner": "red", "round": None, "time_s": None},
                          "rounds": [{"index": 1, "status": "complete", "judges": [[9, 9]] * 3, "panel": [9, 9]}]})
    r = res.rounds[0].model_copy(update={"judges": [j.model_copy(update={"deducted_red": 1})
                                                    for j in res.rounds[0].judges]})
    assert metrics.ai_cards(r) == [(10, 9)] * 3
    no_data = JudgedRound.model_validate({**r.model_dump(), "status": "no_data"})
    assert metrics.ai_cards(no_data) == []


def test_reliability_bins_and_brier():
    edges = metrics.bin_edges(0.6, 0.75, 0.9)
    assert [e[0] for e in edges] == [ConfidenceBand.very_close, ConfidenceBand.low, ConfidenceBand.medium,
                                     ConfidenceBand.high]
    bins = metrics.reliability_bins([(0.55, True), (0.6, False), (0.89, True), (0.9, True), (1.0, False)], edges, 10)
    assert [b.n for b in bins] == [1, 1, 1, 2]
    assert bins[3].accuracy.k == 1 and bins[3].mean_p == 0.95
    assert bins[1].accuracy.value == 0.0
    assert metrics.brier([(0.9, 1.0), (0.6, 0.0)]) == round((0.01 + 0.36) / 2, 4)
    assert metrics.brier([]) is None


# ---- the rule shared with the browser ----------------------------------------------------------------------------

@pytest.mark.parametrize("method, group", SHARED["methods"])
def test_method_groups_are_the_browsers(method, group):
    assert metrics.method_group(FinishMethod(method)) == group


@pytest.mark.parametrize("case", SHARED["official_rounds"], ids=[c["name"] for c in SHARED["official_rounds"]])
def test_the_official_round_winner_is_the_browsers(case):
    cards = [tuple(c) for c in case["cards"]]
    got = metrics.round_winner(cards)
    if case["winner"] == "no_cards":
        assert not cards and got is None
    else:
        assert got == (None if case["winner"] is None else Corner(case["winner"]))


@pytest.mark.parametrize("case", SHARED["compared"], ids=[c["name"] for c in SHARED["compared"]])
def test_the_rounds_compared_are_the_browsers(case):
    res = fixture_result(case)
    stop = stoppage(res)
    rounds = [r.index for r in res.rounds if metrics.compared(r, stop.round if stop else None)
              and case["official_cards"].get(str(r.index))]
    assert rounds == case["expect"]
