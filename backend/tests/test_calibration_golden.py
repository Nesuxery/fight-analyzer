"""Golden tests (v2 Bölüm 6.4): every calibration bout, as the judging engine reads it (a fixture of
backend/tests/fixtures/calibration), is judged again and must give the result written with it. An
engine change that moves a score fails here. When it is deliberate: bump ENGINE_VERSION
(judging/engine.py) and write the expected results again from the committed fixtures,
`python -m fight_analyzer.eval fixtures --rejudge` (no data dir). New weight values go into a new
weights file version (never edited in place); the expected files name the version they were judged
with. `python -m fight_analyzer.eval fixtures` (FA_DATA_DIR with the analyses) writes the fixtures
themselves again, e.g. after FEATURES_VERSION changed."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from fight_analyzer import features as features_mod
from fight_analyzer.config import FeatureSettings
from fight_analyzer.eval import dataset, fixtures
from fight_analyzer.judging.engine import ENGINE_VERSION, judge
from fight_analyzer.judging.weights import load

from .test_eval_compare import a_fight, evaluated
from .test_judging_engine import W

ROOT = Path(__file__).resolve().parents[2]
CASES = sorted(fixtures.FIXTURE_DIR.glob(f"*{fixtures.CASE_SUFFIX}"))
HINT = ("Bilinçli bir motor değişikliğiyse ENGINE_VERSION'ı artırın ve beklenen sonuçları yeniden yazın: "
        "python -m fight_analyzer.eval fixtures --rejudge. Ağırlık değerleri yeni bir ağırlık dosyası sürümüyle "
        "değişir, var olan dosya düzenlenmez.")


def test_every_calibration_bout_has_its_fixture():
    files = {p.stem for p in (ROOT / "calibration" / "fights").glob("*.json")}
    have = {p.name.removesuffix(fixtures.CASE_SUFFIX) for p in CASES}
    assert files == have, f"fixture eksik ya da fazla: {sorted(files ^ have)}; python -m fight_analyzer.eval fixtures"
    for fight in have:
        assert fixtures.paths(fight)[1].is_file()


@pytest.mark.parametrize("path", CASES, ids=[p.name.removesuffix(fixtures.CASE_SUFFIX) for p in CASES])
def test_the_engine_still_judges_the_calibration_bout_the_same(path: Path):
    fx, expected = fixtures.load(path.name.removesuffix(fixtures.CASE_SUFFIX))
    assert expected.engine_version == ENGINE_VERSION, HINT
    assert fx.features_version == features_mod.FEATURES_VERSION, (
        "Fixture eski bir özellik sürümüyle yazılmış: python -m fight_analyzer.eval fixtures (FA_DATA_DIR analizlerle)")
    got = judge(fixtures.case_of(fx), load(f"{expected.weights_version}.json"), FeatureSettings())
    problems = fixtures.diff(expected.model_dump(mode="json"), got.model_dump(mode="json"))
    assert not problems, "\n".join([HINT, *problems[:25]])


@pytest.mark.parametrize("path", CASES, ids=[p.name.removesuffix(fixtures.CASE_SUFFIX) for p in CASES])
def test_a_fixture_is_numbers_only(path: Path):
    """Committed to the public repo: no local path, no file of the analysis."""
    local = re.compile(r"(?<![a-z0-9])[a-z]:[\\/]|[\\/](users|home)[\\/]|appdata|\.mp4|\.npy|\.jpg|\.png", re.I)
    for p in fixtures.paths(path.name.removesuffix(fixtures.CASE_SUFFIX)):
        assert not local.search(p.read_text(encoding="utf-8")), p.name
    fx = fixtures.load_case(path.name.removesuffix(fixtures.CASE_SUFFIX))
    notes = [x.note for x in [*fx.events, *fx.damage, *fx.segments]]
    assert notes and all(n is None for n in notes)  # no free text the user may have written


def test_the_diff_allows_only_monte_carlo_wobble():
    a = {"rounds": [{"confidence": {"p_red": 0.5}, "margin": 0.1, "red": 10}], "outcome": {"type": "finish"}}
    assert fixtures.diff(a, {"rounds": [{"confidence": {"p_red": 0.51}, "margin": 0.1 + 1e-9, "red": 10}],
                             "outcome": {"type": "finish"}}) == []
    got = fixtures.diff(a, {"rounds": [{"confidence": {"p_red": 0.55}, "margin": 0.11, "red": 9}],
                            "outcome": {"type": "decision", "extra": 1}})
    assert got == ["outcome.extra: yok → 1", "outcome.type: 'finish' → 'decision'", "rounds[0].confidence.p_red: 0.5 → 0.55",
                   "rounds[0].margin: 0.1 → 0.11", "rounds[0].red: 10 → 9"]
    assert fixtures.diff({"x": [1, 2]}, {"x": [1]}) == ["x: 2 öğe → 1 öğe"]
    # a contract version bump is no score change; a nested schema_version would still count
    assert fixtures.diff({"schema_version": "2.3.0"}, {"schema_version": "2.4.0"}) == []
    assert fixtures.diff({"a": {"schema_version": 1}}, {"a": {"schema_version": 2}}) == ["a.schema_version: 1 → 2"]


def test_a_fixture_holds_everything_the_engine_reads(settings, tmp_path: Path, monkeypatch):
    ev = evaluated(a_fight(), settings)
    case_path, expected_path = fixtures.write(ev, W, settings.features, tmp_path)
    fx, expected = fixtures.load("synthetic", tmp_path)
    assert expected == ev.result  # judged from the fixture alone
    assert all(r.features.compute_ms == 0 and not r.features.cache_hit for r in fx.rounds)
    assert fx.bout.names is None and fx.swapped is False
    assert fixtures.load("missing", tmp_path) is None
    # a fixture that leaves out what the engine reads is refused
    original = fixtures.fixture_of
    monkeypatch.setattr(fixtures, "fixture_of", lambda e: original(e).model_copy(update={"damage": []}))
    with pytest.raises(dataset.EvalError, match="farklı"):
        fixtures.write(ev, W, settings.features, tmp_path)


def test_expected_results_are_written_again_without_the_data_dir(settings, tmp_path: Path):
    fixtures.write(evaluated(a_fight(), settings), W, settings.features, tmp_path)
    expected_path = fixtures.paths("synthetic", tmp_path)[1]
    good = expected_path.read_text(encoding="utf-8")
    expected_path.write_text(good.replace('"engine_version": ', '"engine_version": 9'), encoding="utf-8")
    assert fixtures.rejudge(tmp_path, W, settings.features) == ["synthetic"]
    assert expected_path.read_text(encoding="utf-8") == good


def test_stale_fixtures_are_found(tmp_path: Path):
    for name in ("kept.case.json", "kept.expected.json", "gone.case.json", "gone.expected.json"):
        (tmp_path / name).write_text("{}", encoding="utf-8")
    assert [p.name for p in fixtures.stale({"kept"}, tmp_path)] == ["gone.case.json", "gone.expected.json"]
