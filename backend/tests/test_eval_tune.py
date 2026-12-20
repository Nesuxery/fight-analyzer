"""The weight search, leaving one bout out (eval/tune.py, v2 Bölüm 6.3): the grid keeps the weights
file's rules, the choice on hand-made score tables, the approved thresholds, and a run on a
synthetic calibration bout that proposes nothing."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from fight_analyzer.config import EvalSettings, FeatureSettings
from fight_analyzer.contracts.calibration import HighGate
from fight_analyzer.eval import __main__ as cli
from fight_analyzer.eval import fixtures, report, tune
from fight_analyzer.eval.tune import Score
from fight_analyzer.judging.weights import Weights

from .test_eval_compare import a_fight, evaluated
from .test_judging_engine import W


def test_scores_add_up_and_give_the_ten_eight_f1():
    a, b = Score(agree=2, rounds=3, te_tp=1, te_fp=1), Score(agree=1, rounds=2, te_fn=1)
    assert (a + b).astuple() == (3, 5, 0, 0, 1, 1, 1)
    assert (a + b).f1 == 0.5 and Score().f1 is None


def test_the_grid_keeps_the_weights_files_rules():
    s = EvalSettings()
    cands = tune.candidates(W, s, ten_eight=False)
    assert len(cands) == 4 * 4 * 3
    assert cands[0].params == {"effectiveness.w2": 0.6, "effectiveness.w3": 0.35, "strikes.cumulative_scale": 0.25}
    assert cands[0].distance == 0 and cands[0].weights.monte_carlo.samples == s.tune_samples
    refused = {(c.params["effectiveness.w2"], c.params["effectiveness.w3"]) for c in cands if c.weights is None}
    assert refused == {(0.4, 0.45), (0.5, 0.45)}  # w2 not above w3 (judge B: 0.9 x 0.5 = 0.45)
    ok = next(c for c in cands if c.params == {"effectiveness.w2": 0.7, "effectiveness.w3": 0.2,
                                               "strikes.cumulative_scale": 0.15})
    assert (ok.weights.effectiveness.w2, ok.weights.effectiveness.w3, ok.weights.strikes.cumulative_scale) == (
        0.7, 0.2, 0.15)
    with_ten_eight = tune.candidates(W, s, ten_eight=True)
    assert len(with_ten_eight) == 48 * 9
    first = with_ten_eight[0].weights.ten_eight
    assert (first.immediate, first.cumulative, first.damage_margin) == (0.8, 1.0, 0.25)
    assert tune.next_version("abc_2025_v1") == "abc_2025_v2" and tune.next_version("custom") == "custom_v2"


def table(*rows):
    """rows of (agree, rounds) per bout, one row per candidate."""
    return [[Score(agree=a, rounds=n) for a, n in row] for row in rows]


def test_each_bout_is_left_out_once():
    t = table([(1, 3), (1, 3), (1, 3)],  # 0: the current values
              [(3, 3), (3, 3), (0, 3)],  # 1: better on bouts 0 and 1, worse on 2
              [(2, 3), (2, 3), (2, 3)])  # 2: a little better everywhere
    sel = tune.select(t, [0, 1, 2], 0, [0.0, 1.0, 0.5])
    assert sel.folds == [(0, 2), (1, 2), (2, 1)]  # left out 2: chosen on bouts 0, 1 (where 1 wins)
    assert sel.best == 2  # on all bouts: 6 against 6, the closer one


def test_the_ten_eight_f1_must_not_drop_and_ties_go_to_the_current_values():
    t = [[Score(agree=2, rounds=3, te_tp=1)], [Score(agree=3, rounds=3, te_fn=1)], [Score(agree=2, rounds=3, te_tp=1)]]
    assert tune.choose(t, [0, 1, 2], [0], 0, [0.0, 0.2, 0.1]) == 0  # 1 loses the 10-8; 2 only ties
    assert tune.choose(t, [], [0], 0, [0.0, 0.2, 0.1]) == 0  # nothing valid: the current values


def test_a_synthetic_bout_proposes_nothing(settings, tmp_path: Path):
    root, fix = tmp_path / "calibration", tmp_path / "fixtures"
    (root / "fights").mkdir(parents=True)
    fight = a_fight()  # verified, a KO with R1 on the cards
    (root / "fights" / "synthetic.json").write_text(fight.model_dump_json(by_alias=True), encoding="utf-8")
    unverified = json.loads(fight.model_dump_json(by_alias=True)) | {"id": "unverified", "verified": False}
    (root / "fights" / "unverified.json").write_text(json.dumps(unverified), encoding="utf-8")
    fixtures.write(evaluated(fight, settings), W, settings.features, fix)
    rep, proposed = tune.run(root, W, FeatureSettings(), EvalSettings(), directory=fix)
    assert proposed is None and rep.proposal is None and rep.fights == ["synthetic"]
    assert any("unverified" in s and "doğrulanmamış" in s for s in rep.skipped)
    assert (rep.decision_fights, rep.card_rounds, rep.candidates, rep.invalid) == (0, 1, 48, 6)
    assert rep.current.k == 1 and rep.heldout_current.n == 1 and len(rep.folds) == 1
    assert any("kararla biten" in b for b in rep.blocked) and any("kartlı raunt 1" in b for b in rep.blocked)
    assert not rep.ten_eight_searched and rep.high.passes is False
    trial, _ = tune.run(root, W, FeatureSettings(), EvalSettings(), include_unverified=True, directory=fix)
    assert trial.dry_run and any("deneme" in b for b in trial.blocked)
    assert any("fixture yok" in s for s in trial.skipped)  # unverified.json has no fixture
    text = report.tuning_markdown(rep)
    assert "AI tahmini — resmi sonuç değildir" in text and "önerilmedi" in text and "kapalı kalır" in text


def test_a_proposal_keeps_the_rules_and_says_where_it_comes_from():
    params = {"effectiveness.w2": 0.5, "effectiveness.w3": 0.3, "strikes.cumulative_scale": 0.35}
    w = tune.proposal_weights(W, params, 8, Score(agree=20, rounds=24), Score(agree=17, rounds=24))
    assert (w.version, w.effectiveness.w2, w.effectiveness.w3, w.strikes.cumulative_scale) == (
        "abc_2025_v2", 0.5, 0.3, 0.35)
    assert w.monte_carlo.samples == W.monte_carlo.samples and "20/24" in w.note and "17/24" in w.note
    assert Weights.model_validate(w.model_dump(mode="json")) == w  # loads like a weights file


def test_with_no_ten_eight_anywhere_a_candidate_may_not_add_one():
    """The current weights give no 10-8 and the officials none: F1 is undefined, yet a candidate that only
    adds 10-8 rounds the officials did not give is refused."""
    t = [[Score(agree=2, rounds=3)] * 3, [Score(agree=3, rounds=3, te_fp=1)] * 3]
    sel = tune.select(t, [0, 1], 0, [0.0, 0.1])
    assert sel.best == 0 and all(chosen == 0 for _, chosen in sel.folds)
    assert tune.ten_eight_worse(Score(te_fp=1), Score()) and not tune.ten_eight_worse(Score(), Score())


def test_the_approved_thresholds():
    s = EvalSettings()
    ok = dict(include_unverified=False, decisions=6, card_rounds=20, tuned=Score(agree=12, rounds=20),
              current=Score(agree=10, rounds=20), same=False)
    assert tune.blocked_by(s, **ok) == []
    assert len(tune.blocked_by(s, **(ok | {"tuned": Score(agree=11, rounds=20)}))) == 1  # a gain of 1 is not enough
    assert len(tune.blocked_by(s, **(ok | {"decisions": 5}))) == 1
    assert len(tune.blocked_by(s, **(ok | {"card_rounds": 19}))) == 1
    assert len(tune.blocked_by(s, **(ok | {"tuned": Score(agree=12, rounds=20, te_fp=1)}))) == 1
    assert len(tune.blocked_by(s, **(ok | {"same": True, "include_unverified": True}))) == 2


def a_root(tmp_path: Path, settings, ids=("synthetic",), **edit) -> tuple[Path, Path]:
    """A calibration folder with verified synthetic bouts and their fixtures (in <folder>/fixtures)."""
    root = tmp_path / "calibration"
    (root / "fights").mkdir(parents=True)
    fight = a_fight()
    fixtures.write(evaluated(fight, settings), W, settings.features, root / "fixtures")
    for fid in ids:
        doc = json.loads(fight.model_dump_json(by_alias=True)) | {"id": fid} | edit
        (root / "fights" / f"{fid}.json").write_text(json.dumps(doc), encoding="utf-8")
        if fid != "synthetic":
            for src in fixtures.paths("synthetic", root / "fixtures"):
                text = src.read_text(encoding="utf-8").replace('"fight": "synthetic"', f'"fight": "{fid}"')
                src.with_name(src.name.replace("synthetic", fid)).write_text(text, encoding="utf-8")
    return root, root / "fixtures"


def test_corners_corrected_in_the_file_after_the_fixture_are_matched_again(settings, tmp_path: Path):
    root, fix = a_root(tmp_path, settings)
    straight = tune.bouts_of(root, False, fix)[0][0]
    swapped_doc = json.loads(a_fight(swap=True).model_dump_json(by_alias=True))  # the same bout, corners reversed
    (root / "fights" / "synthetic.json").write_text(json.dumps(swapped_doc), encoding="utf-8")
    turned = tune.bouts_of(root, False, fix)[0][0]
    assert (straight.swapped, turned.swapped) == (False, True)
    for b in (straight, turned):
        assert tune.score(b, tune.judge(b.case, W, FeatureSettings())).astuple()[:4] == (1, 1, 3, 3)


def test_stale_or_unreadable_fixtures_are_left_out(settings, tmp_path: Path):
    root, fix = a_root(tmp_path, settings, ids=("synthetic", "other", "broken", "elsewhere"))
    other = fixtures.paths("other", fix)[0]
    other.write_text(other.read_text(encoding="utf-8").replace('"features_version": 1', '"features_version": 99'),
                     encoding="utf-8")
    fixtures.paths("broken", fix)[0].write_text("{ not json", encoding="utf-8")
    doc = json.loads((root / "fights" / "elsewhere.json").read_text(encoding="utf-8")) | {"job": "a" * 32}
    (root / "fights" / "elsewhere.json").write_text(json.dumps(doc), encoding="utf-8")
    bouts, skipped = tune.bouts_of(root, False, fix)
    assert [b.fight.id for b in bouts] == ["synthetic"]
    text = " | ".join(skipped)
    assert "other: fixture eski" in text and "broken: fixture okunamadı" in text
    assert "elsewhere: fixture başka bir analizden" in text
    renamed = json.loads((root / "fights" / "synthetic.json").read_text(encoding="utf-8")) | {"red": "Someone Else"}
    (root / "fights" / "synthetic.json").write_text(json.dumps(renamed), encoding="utf-8")
    assert any("eşleşmedi" in x for x in tune.bouts_of(root, False, fix)[1])


def test_a_proposal_is_written_when_every_threshold_holds(settings, tmp_path: Path, monkeypatch):
    """Fake scores: only w2 / w1 = 0.7 agrees with the officials. Left out, each bout gains a round."""
    root, fix = a_root(tmp_path, settings, ids=("synthetic", "two", "three"))
    monkeypatch.setattr(tune, "judge", lambda case, w, f: w)
    monkeypatch.setattr(tune, "score", lambda bout, w: Score(agree=int(round(w.effectiveness.w2, 3) == 0.7), rounds=1))
    gate = HighGate(threshold=0.9, rounds=tune.metrics.proportion(0, 0, 10), min_rounds=15, min_accuracy=0.85,
                    passes=False)
    monkeypatch.setattr(tune, "high_gate", lambda *a, **k: gate)
    s = EvalSettings(min_decision_fights=0, min_card_rounds=3)
    rep, proposed = tune.run(root, W, FeatureSettings(), s, directory=fix)
    assert rep.blocked == [] and rep.proposal == "proposed-abc_2025_v2.json" and rep.gain_rounds == 3
    assert rep.best["effectiveness.w2"] == 0.7 and rep.best["effectiveness.w3"] == 0.35  # the closest such values
    assert proposed.effectiveness.w2 == 0.7 and proposed.version == "abc_2025_v2"
    monkeypatch.setattr(cli, "fixture_dir", lambda settings_, root_: fix)
    monkeypatch.setattr(tune, "run", lambda *a, **k: (rep, proposed))
    assert cli.tune_weights(settings, root, False, True) == 0
    written = Weights.model_validate_json((root / "reports" / "proposed-abc_2025_v2.json").read_text(encoding="utf-8"))
    assert written == proposed and (root / "reports" / "tuning.md").is_file()


def test_the_fixture_folder_follows_the_calibration_folder(settings, tmp_path: Path):
    assert cli.fixture_dir(settings, settings.evaluation.calibration_dir) == fixtures.FIXTURE_DIR
    assert cli.fixture_dir(settings, tmp_path) == tmp_path / "fixtures"
    before = sorted(p.name for p in fixtures.FIXTURE_DIR.iterdir())
    with pytest.raises(tune.dataset.EvalError, match="bulunamadı"):  # a mistyped --dir deletes nothing
        cli.write_fixtures(settings, tmp_path / "calibraton", None, False)
    assert sorted(p.name for p in fixtures.FIXTURE_DIR.iterdir()) == before


def test_only_decisions_with_published_cards_count():
    """User decision (20 Dec 2026): a decision without published official cards is not one of the six."""
    carded = a_fight().model_copy(update={"official": a_fight().official.model_copy(update={
        "method": "decision", "winner": "red", "decision_type": "unanimous", "round": None, "time": None})})
    assert tune.decision_with_cards(carded)
    blank = carded.model_copy(update={"official": carded.official.model_copy(update={"judges": []})})
    assert not tune.decision_with_cards(blank) and not tune.decision_with_cards(a_fight())  # a_fight: a KO


def test_the_high_gate_counts_only_rounds_that_could_show_high(settings, tmp_path: Path, monkeypatch):
    """User decision (20 Dec 2026): a round whose level a cap holds down (e.g. 'Ölçülemedi') does not count."""
    from fight_analyzer.contracts import ConfidenceCap
    root, fix = a_root(tmp_path, settings)
    bouts, _ = tune.bouts_of(root, False, fix)
    real = tune.judge(bouts[0].case, W, FeatureSettings())

    def with_caps(*caps):
        r1 = real.rounds[0]
        conf = r1.confidence.model_copy(update={"p_red": 0.95, "p_blue": 0.05, "caps": list(caps)})
        return real.model_copy(update={"rounds": [r1.model_copy(update={"confidence": conf}), *real.rounds[1:]]})

    monkeypatch.setattr(tune, "judge", lambda case, w, f: with_caps(ConfidenceCap.max_level))
    assert tune.high_gate(bouts, W, FeatureSettings(), EvalSettings()).rounds.n == 1  # held down only by max_level
    monkeypatch.setattr(tune, "judge", lambda case, w, f: with_caps(ConfidenceCap.unmeasured, ConfidenceCap.max_level))
    assert tune.high_gate(bouts, W, FeatureSettings(), EvalSettings()).rounds.n == 0
    assert tune.uncapped([]) and not tune.uncapped([ConfidenceCap.visibility])
