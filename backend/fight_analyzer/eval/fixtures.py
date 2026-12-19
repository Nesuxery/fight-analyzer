"""Golden fixtures of the calibration bouts (v2 Bölüm 6.4).

`eval fixtures` writes, for every calibration file whose analysis is found, what the judging engine
reads of the bout (CaseFixture: the events and damage signals inside the rounds, the excluded parts,
the rounds with their features, the bout format, the tracking quality, the official ending and
deductions) and the result the current engine and weights give it (JudgingResult). The golden tests
judge every fixture again and compare: an engine change that moves a score shows up in the local
test command. A deliberate change bumps ENGINE_VERSION and writes the fixtures again.

A fixture is checked when it is written: judged from the fixture alone (read back from its JSON),
the bout must give exactly the result it gave from the analysis, so the fixture holds everything the
engine reads. `eval fixtures --rejudge` writes only the expected results again, from the committed
fixtures and the current engine and default weights, without the data dir (after a deliberate engine
change, with ENGINE_VERSION bumped).
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from pathlib import Path

from fight_analyzer import features as features_mod
from fight_analyzer.config import FeatureSettings
from fight_analyzer.contracts import DataOrigin, JudgingResult, MatchEnding, PointDeduction
from fight_analyzer.contracts import BoutConfig
from fight_analyzer.contracts.calibration import CaseFixture, FixtureRound
from fight_analyzer.judging.engine import Case, RoundSlot, judge
from fight_analyzer.judging.weights import Weights

from .dataset import EvalError, Evaluated, job_names

FIXTURE_DIR = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "calibration"
CASE_SUFFIX = ".case.json"
EXPECTED_SUFFIX = ".expected.json"
SAMPLE_HZ = 10.0  # the engine reads no 10 Hz signal; Inputs only needs a value
PROBABILITY_TOLERANCE = 0.02  # Monte Carlo probabilities may move a little with another numpy
VALUE_TOLERANCE = 1e-6


def fixture_of(ev: Evaluated) -> CaseFixture:
    """What the engine read of one bout in run 1 (the official ending), events limited to the rounds."""
    case = ev.case
    if not case.rounds:
        raise EvalError(f"{ev.fight.id}: analizde raunt yok, fixture yazılmadı")
    first = min(s.segment.start_frame for s in case.rounds)
    last = max(s.segment.end_frame for s in case.rounds)
    # free text the user may have written (correction notes, excluded-part notes) is left out: public repo
    events = [e.model_copy(update={"note": None}) for e in case.inp.events
              if e.end_frame >= first and e.start_frame <= last]
    damage = [d.model_copy(update={"note": None}) for d in case.inp.damage if first <= d.frame <= last]
    segments = [x.model_copy(update={"note": None}) for x in case.inp.segments]
    red, blue = job_names(ev.job)
    rounds = [FixtureRound(segment=s.segment, features=s.features.model_copy(update={"cache_hit": False,
                                                                                      "compute_ms": 0.0}))
              for s in case.rounds]
    return CaseFixture(
        fight=ev.fight.id, job_id=case.job_id, swapped=ev.swapped, analysis_red=red, analysis_blue=blue,
        features_version=features_mod.FEATURES_VERSION, fps=case.inp.fps, frame_count=case.inp.frame_count,
        events=events, damage=damage, segments=segments, rounds=rounds, bout=case.bout.model_copy(update={"names": None}),
        ending=case.ending, deductions=list(case.deductions), track={k: list(v) for k, v in case.track.items()})


def case_of(fx: CaseFixture, *, ending: MatchEnding | None = None,
            deductions: Sequence[PointDeduction] | None = None, bout: BoutConfig | None = None) -> Case:
    """The engine's Case from a fixture (another ending, deductions or bout format: the calibration file's
    current ones)."""
    inp = features_mod.Inputs(events=list(fx.events), listed=list(fx.events), damage=list(fx.damage), frames={},
                              signals={}, sample_hz=SAMPLE_HZ, fps=fx.fps, frame_count=fx.frame_count,
                              segments=list(fx.segments), events_key=f"fixture-{fx.fight}",
                              corrections_key="fixture")
    return Case(job_id=fx.job_id, data_origin=DataOrigin.measured, inp=inp,
                rounds=tuple(RoundSlot(r.segment, r.features) for r in fx.rounds), bout=bout or fx.bout,
                ending=ending if ending is not None else fx.ending,
                deductions=tuple(deductions if deductions is not None else fx.deductions), track=dict(fx.track))


def _probability(path: str) -> bool:
    """The Monte Carlo's numbers: p_red, p_blue, p_draw, p_ten_eight, p_result."""
    return path.rsplit(".", 1)[-1].startswith("p_")


IGNORED = frozenset({"schema_version"})  # document metadata: a contract version bump is no score change


def diff(expected: object, got: object, path: str = "") -> list[str]:
    """Where two JSON values differ: numbers within a tolerance (Monte Carlo probabilities a wider one);
    the top level's schema_version is not compared."""
    if isinstance(expected, dict) and isinstance(got, dict):
        out: list[str] = []
        for key in sorted(set(expected) | set(got)):
            if not path and key in IGNORED:
                continue
            here = f"{path}.{key}" if path else str(key)
            if key not in expected or key not in got:
                left = "yok" if key not in expected else repr(expected[key])
                right = "yok" if key not in got else repr(got[key])
                out.append(f"{here}: {left} → {right}")
            else:
                out += diff(expected[key], got[key], here)
        return out
    if isinstance(expected, list) and isinstance(got, list):
        if len(expected) != len(got):
            return [f"{path}: {len(expected)} öğe → {len(got)} öğe"]
        return [d for k, (a, b) in enumerate(zip(expected, got)) for d in diff(a, b, f"{path}[{k}]")]
    numbers = (int, float)
    if isinstance(expected, numbers) and isinstance(got, numbers) and not isinstance(expected, bool) \
            and not isinstance(got, bool):
        tol = PROBABILITY_TOLERANCE if _probability(path) else VALUE_TOLERANCE
        return [] if math.isclose(expected, got, rel_tol=0, abs_tol=tol) else [f"{path}: {expected!r} → {got!r}"]
    return [] if expected == got else [f"{path}: {expected!r} → {got!r}"]


def paths(fight: str, directory: Path = FIXTURE_DIR) -> tuple[Path, Path]:
    return directory / f"{fight}{CASE_SUFFIX}", directory / f"{fight}{EXPECTED_SUFFIX}"


def write(ev: Evaluated, w: Weights, f: FeatureSettings, directory: Path = FIXTURE_DIR) -> tuple[Path, Path]:
    """Write one bout's fixture and its expected result, after checking the fixture alone gives the
    analysis' result."""
    text = fixture_of(ev).model_dump_json(indent=1) + "\n"
    result = judge(case_of(CaseFixture.model_validate_json(text)), w, f)  # from the JSON, as the tests read it
    if result != ev.result:
        problems = diff(ev.result.model_dump(mode="json"), result.model_dump(mode="json"))
        raise EvalError(f"{ev.fight.id}: fixture'dan puanlama analizdekinden farklı "
                        f"({'; '.join(problems[:5]) or 'çok küçük sayısal fark'})")
    case_path, expected_path = paths(ev.fight.id, directory)
    directory.mkdir(parents=True, exist_ok=True)
    case_path.write_text(text, encoding="utf-8", newline="\n")
    expected_path.write_text(result.model_dump_json(indent=1) + "\n", encoding="utf-8", newline="\n")
    return case_path, expected_path


def stale(ids: set[str], directory: Path = FIXTURE_DIR) -> list[Path]:
    """Fixture files of calibration bouts that are no longer in calibration/fights."""
    out = []
    for p in sorted(directory.glob(f"*{CASE_SUFFIX}")) + sorted(directory.glob(f"*{EXPECTED_SUFFIX}")):
        fight = p.name.removesuffix(CASE_SUFFIX).removesuffix(EXPECTED_SUFFIX)
        if fight not in ids:
            out.append(p)
    return out


def load_case(fight: str, directory: Path = FIXTURE_DIR) -> CaseFixture | None:
    case_path = paths(fight, directory)[0]
    if not case_path.is_file():
        return None
    return CaseFixture.model_validate_json(case_path.read_text(encoding="utf-8"))


def rejudge(directory: Path, w: Weights, f: FeatureSettings) -> list[str]:
    """Write every expected result again from its committed fixture (no data dir)."""
    done = []
    for case_path in sorted(directory.glob(f"*{CASE_SUFFIX}")):
        fx = CaseFixture.model_validate_json(case_path.read_text(encoding="utf-8"))
        result = judge(case_of(fx), w, f)
        paths(fx.fight, directory)[1].write_text(result.model_dump_json(indent=1) + "\n", encoding="utf-8",
                                                newline="\n")
        done.append(fx.fight)
    return done


def load(fight: str, directory: Path = FIXTURE_DIR) -> tuple[CaseFixture, JudgingResult] | None:
    case_path, expected_path = paths(fight, directory)
    if not case_path.is_file() or not expected_path.is_file():
        return None
    return (CaseFixture.model_validate_json(case_path.read_text(encoding="utf-8")),
            JudgingResult.model_validate_json(expected_path.read_text(encoding="utf-8")))
