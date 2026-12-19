"""The calibration files, the analyses they name, and the engine's two runs on each.

Read-only: the job database is copied byte for byte (with its write-ahead log) into a temporary
folder and only the copy is opened, so nothing is written under the data dir (not even SQLite's
shared-memory file). The caches are only read.

Run 1 judges the analysis with the official ending and deductions of the file (not whatever the
user entered in the application): the round cards. Run 2 leaves the ending unknown, as before the
user confirms anything: what the engine finds by itself (the finish suggestion, or the decision).
Both read the effective analysis (features.prepare: the user's corrections applied) and build the
Case in the one place the application does (judging/analysis.py case_of).
"""

from __future__ import annotations

import dataclasses
import json
import re
import shutil
import sqlite3
import time
import tempfile
import unicodedata
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from pydantic import ValidationError

from fight_analyzer import features as features_mod
from fight_analyzer.config import Settings
from fight_analyzer.contracts import (
    Corner,
    EventCorrection,
    FighterId,
    Job,
    JobStatus,
    JobType,
    JudgingResult,
    MatchEnding,
    MatchSetup,
    PointDeduction,
)
from fight_analyzer.contracts.calibration import (
    CalibrationFight,
    OfficialMethod,
    clock_text,
    finish_method,
)
from fight_analyzer.jobs.store import JobStore
from fight_analyzer.judging import weights as weights_mod
from fight_analyzer.judging.analysis import IdentArrays, case_of, track_by_round, windows
from fight_analyzer.judging.engine import Case, judge
from fight_analyzer.judging.weights import Weights
from fight_analyzer.motion import store as motion_store
from fight_analyzer.pipeline import scoring as scoring_stage
from fight_analyzer.tracking import results as identity_results

DB_SUFFIXES = ("", "-wal")


class EvalError(Exception):
    """A calibration file that cannot be evaluated (the message says why, in Turkish)."""


# ---- files ---------------------------------------------------------------------------------------------------------


def fights_dir(root: Path) -> Path:
    return root / "fights"


def load_fights(root: Path, only: set[str] | None = None) -> tuple[list[CalibrationFight], list[str]]:
    """Every file of calibration/fights (sorted by name), and the problems of the files that could
    not be read: '<file>: <field>: <message>'."""
    fights: list[CalibrationFight] = []
    problems: list[str] = []
    if not fights_dir(root).is_dir():
        raise EvalError(f"Kalibrasyon klasörü bulunamadı: {root.name}/fights (--dir'i kontrol edin).")
    for path in sorted(fights_dir(root).glob("*.json")):
        if only is not None and path.stem not in only:
            continue
        try:  # utf-8-sig: a byte order mark (some Windows editors write one) is not an error
            fight = CalibrationFight.model_validate_json(path.read_text(encoding="utf-8-sig"))
        except ValidationError as e:
            problems += [f"{path.name}: {p}" for p in validation_problems(e)]
            continue
        except OSError as e:  # the reason only: the message of an OSError names the full local path
            problems.append(f"{path.name}: okunamadı ({e.strerror or type(e).__name__})")
            continue
        except UnicodeDecodeError:
            problems.append(f"{path.name}: UTF-8 değil")
            continue
        if fight.id != path.stem:
            problems.append(f"{path.name}: id: dosya adıyla aynı olmalı ({fight.id!r})")
            continue
        fights.append(fight)
    if only is not None:
        missing = sorted(only - {f.id for f in fights} - {p.split(":")[0].removesuffix(".json") for p in problems})
        problems += [f"{m}.json: dosya bulunamadı" for m in missing]
    return fights, problems


def validation_problems(e: ValidationError) -> list[str]:
    """'<field>: <message>' for every error (no input values, no paths)."""
    return [f"{'.'.join(str(p) for p in err['loc']) or '(dosya)'}: {err['msg']}" for err in e.errors()]


# ---- the data dir, read-only ---------------------------------------------------------------------------------------

def _state(paths: Sequence[Path]) -> tuple:
    """Size and modification time of each file (None when it is not there)."""
    out = []
    for p in paths:
        try:
            st = p.stat()
            out.append((st.st_size, st.st_mtime_ns))
        except FileNotFoundError:
            out.append(None)
    return tuple(out)


def _healthy(db: Path) -> bool:
    conn = sqlite3.connect(db)
    try:
        return conn.execute("PRAGMA quick_check").fetchone()[0] == "ok"
    except sqlite3.DatabaseError:
        return False
    finally:
        conn.close()


def copy_database(db: Path, into: Path, *, attempts: int = 8, wait_s: float = 2.0,
                  sleep: Callable[[float], None] = time.sleep) -> Path:
    """Copy the job database and its write-ahead log byte for byte. The application may be writing
    (its worker writes every few seconds, more while it processes a video), so a copy is kept only
    when neither file changed while it was taken and SQLite's quick check passes; otherwise it waits
    `wait_s` and tries again, `attempts` times in all (user decision, 19 Dec 2026)."""
    sources = [db.with_name(db.name + suffix) for suffix in DB_SUFFIXES]
    target = into / db.name
    for attempt in range(attempts):
        if attempt:
            sleep(wait_s)
        before = _state(sources)
        (into / (db.name + "-shm")).unlink(missing_ok=True)  # the last attempt's shared memory
        for src in sources:
            dst = into / src.name
            dst.unlink(missing_ok=True)
            try:
                shutil.copyfile(src, dst)
            except FileNotFoundError:  # the log was checkpointed away meanwhile
                pass
        if _state(sources) == before and _healthy(target):
            return target
    raise EvalError(f"Analiz veritabanının tutarlı bir kopyası {attempts} denemede alınamadı (uygulama sürekli "
                    "yazıyor ya da dosya bozuk); biraz sonra yeniden deneyin.")


@contextmanager
def snapshot(settings: Settings) -> Iterator[JobStore]:
    """A job store on a copy of the data dir's database (the original is never opened)."""
    db = settings.db_path
    if not db.is_file():
        raise EvalError(f"Analiz veritabanı bulunamadı ({db.name}); FA_DATA_DIR'i kontrol edin.")
    with tempfile.TemporaryDirectory(prefix="fa-eval-", ignore_cleanup_errors=True) as tmp:
        ev = settings.evaluation
        yield JobStore(copy_database(db, Path(tmp), attempts=ev.copy_attempts, wait_s=ev.copy_wait_s))


def analyses(store: JobStore) -> list[Job]:
    """Completed analyses with their events, newest first."""
    return [j for j in store.list_jobs(limit=10_000, job_type=JobType.analysis)
            if j.status == JobStatus.completed and j.outputs.events is not None and j.outputs.analysis_video is not None]


def find_job(fight: CalibrationFight, jobs: list[Job]) -> tuple[Job, list[str]]:
    """The analysis a file names: its `job`, else its video's sha256, else its file name (the
    newest when several match; the note says so)."""
    notes: list[str] = []
    if fight.job is not None:
        hit = [j for j in jobs if j.job_id == fight.job]
        if not hit:
            raise EvalError(f"job {fight.job[:8]}: tamamlanmış analiz bulunamadı")
        return hit[0], notes
    v = fight.video
    if v.sha256 is not None:
        hit = [j for j in jobs if j.source is not None and j.source.sha256 == v.sha256]
        what = f"sha256 {v.sha256[:8]}"
    else:
        hit = [j for j in jobs if j.source is not None and j.source.filename.casefold() == v.filename.casefold()]
        what = f"{v.filename!r}"
    if not hit:
        raise EvalError(f"{what} ile tamamlanmış analiz bulunamadı")
    if len(hit) > 1:
        others = ", ".join(j.job_id[:8] for j in hit[1:])
        notes.append(f"Aynı videonun {len(hit)} analizi var; en yenisi ({hit[0].job_id[:8]}) kullanıldı, "
                     f"diğerleri: {others}. Başkası için dosyaya \"job\" yazın.")
    return hit[0], notes


# ---- corners -------------------------------------------------------------------------------------------------------


def normalized_name(name: str) -> str:
    """Case, accents, dotted and dotless i and extra spaces do not matter."""
    s = unicodedata.normalize("NFKD", name.replace("ı", "i").replace("İ", "I"))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return " ".join(s.casefold().split())


def name_match(a: str, b: str) -> int:
    """2: the same name; 1: one name's words are all in the other's ("Khabib" / "Khabib
    Nurmagomedov"); 0: different."""
    na, nb = normalized_name(a), normalized_name(b)
    if na == nb:
        return 2
    ta, tb = set(na.split()), set(nb.split())
    return 1 if ta and tb and (ta <= tb or tb <= ta) else 0


def job_names(job: Job) -> tuple[str, str]:
    if len(job.fighters) == 2:
        return job.fighters[0].display_name, job.fighters[1].display_name
    if job.bout.names is not None:
        return job.bout.names.red, job.bout.names.blue
    raise EvalError("analizde dövüşçü adları yok")


def corners_swapped(fight: CalibrationFight, job: Job) -> bool:
    """Whether the analysis has the file's red in its blue corner (matched by name)."""
    return swapped_by_names(fight, *job_names(job))


def swapped_by_names(fight: CalibrationFight, red: str, blue: str) -> bool:
    """The same from the analysis' corner names (red, blue)."""
    same = (name_match(fight.red, red), name_match(fight.blue, blue))
    crossed = (name_match(fight.red, blue), name_match(fight.blue, red))
    same_ok, crossed_ok = min(same) > 0, min(crossed) > 0
    if same_ok and (not crossed_ok or sum(same) > sum(crossed)):
        return False
    if crossed_ok and (not same_ok or sum(crossed) > sum(same)):
        return True
    raise EvalError(f"adlar analizdekilerle eşleşmedi: dosyada {fight.red!r} / {fight.blue!r}, "
                    f"analizde {red!r} / {blue!r}")


def fighter_of(corner: Corner, swapped: bool) -> FighterId:
    """The analysis' fighter id of the file's corner (fighter_a is the analysis' red)."""
    red_side = (corner == Corner.red) != swapped
    return FighterId.fighter_a if red_side else FighterId.fighter_b


def job_index(corner: Corner, swapped: bool) -> int:
    """0 (the analysis' red) or 1 for the file's corner."""
    return 0 if fighter_of(corner, swapped) == FighterId.fighter_a else 1


def file_corner(job_corner: Corner | None, swapped: bool) -> Corner | None:
    """The file's corner of an analysis corner."""
    if job_corner is None or not swapped:
        return job_corner
    return Corner.blue if job_corner == Corner.red else Corner.red


# ---- the engine's runs ---------------------------------------------------------------------------------------------


def official_setup(fight: CalibrationFight, swapped: bool) -> MatchSetup:
    """The official ending and deductions as the engine's input."""
    o = fight.official
    time_s = o.time_s()
    if o.method == OfficialMethod.decision:
        ending = MatchEnding(method=finish_method(o.method))
    elif o.method in (OfficialMethod.ko_tko, OfficialMethod.submission, OfficialMethod.disqualification):
        assert o.winner is not None  # checked by the contract
        ending = MatchEnding(method=finish_method(o.method), winner=fighter_of(o.winner, swapped), round=o.round,
                             time_s=time_s)
    else:  # no contest, accidental foul: the engine computes a technical decision from the cards
        ending = MatchEnding(method=finish_method(o.method), round=o.round, time_s=time_s)
    deductions = [PointDeduction(round=d.round, fighter_id=fighter_of(d.corner, swapped), points=d.points)
                  for d in o.deductions]
    return MatchSetup(scheduled_rounds=fight.scheduled_rounds, round_length_s=fight.round_length_s, ending=ending,
                      deductions=deductions)


@dataclass(frozen=True)
class Evaluated:
    """One file with its analysis and the engine's two runs."""

    fight: CalibrationFight
    job: Job
    swapped: bool
    corrections: int
    case: Case  # run 1: the official ending and deductions
    result: JudgingResult  # run 1
    found: JudgingResult  # run 2: the ending unknown
    weights: Weights
    notes: tuple[str, ...]


def evaluate(fight: CalibrationFight, job: Job, store: JobStore, settings: Settings, w: Weights,
             notes: list[str]) -> Evaluated:
    """Read one analysis from the caches (read-only) and judge it twice."""
    events = job.outputs.events
    assert events is not None  # analyses() keeps only those
    data = motion_store.read_events(settings.cache_dir, events.cache_key)
    if data is None:
        raise EvalError(f"analiz {job.job_id[:8]}: olay sonuçları önbellekte yok (yeniden işleyin)")
    tr = job.outputs.tracking
    ident = identity_results.read_arrays(settings.cache_dir, tr.cache_key) if tr is not None else None
    return judge_job(fight, job, data, store.list_corrections(job.job_id), ident, settings, w, notes)


def judge_job(fight: CalibrationFight, job: Job, data: motion_store.EventsData, corrections: Sequence[EventCorrection],
              ident: IdentArrays | None, settings: Settings, w: Weights, notes: list[str]) -> Evaluated:
    """The engine's two runs on an analysis (see the module text); no I/O."""
    events, video = job.outputs.events, job.outputs.analysis_video
    assert events is not None and video is not None
    swapped = corners_swapped(fight, job)
    segments = job.outputs.scoring.exclusions if job.outputs.scoring else scoring_stage.excluded_parts(job)
    inp = features_mod.prepare(data, list(corrections), fps=video.video.fps, frame_count=video.video.frame_count,
                               segments=segments, windows=windows(job.rounds), sample_hz=settings.motion.sample_hz,
                               f=settings.features, events_key=events.cache_key)
    track = track_by_round(ident, job.rounds, inp)
    bout = job.bout.model_copy(update={"scheduled_rounds": fight.scheduled_rounds,
                                       "round_length_s": fight.round_length_s})
    if (job.bout.scheduled_rounds, job.bout.round_length_s) != (fight.scheduled_rounds, fight.round_length_s):
        notes.append(f"Analizdeki maç biçimi {job.bout.scheduled_rounds} × {job.bout.round_length_s:g} sn, dosyada "
                     f"{fight.scheduled_rounds} × {fight.round_length_s:g} sn: dosyadaki kullanıldı.")
    case = case_of(job.job_id, inp, job.rounds, bout, official_setup(fight, swapped), settings.features,
                   settings.motion, track=track)
    result = judge(case, w, settings.features)
    found = judge(dataclasses.replace(case, ending=MatchEnding()), w, settings.features)
    return Evaluated(fight=fight, job=job, swapped=swapped, corrections=len(corrections), case=case, result=result,
                     found=found, weights=w, notes=tuple(notes))


def weights_of(settings: Settings) -> Weights:
    return weights_mod.load(settings.judging.weights_file)


# ---- a file's skeleton -----------------------------------------------------------------------------------------------

PLACEHOLDER_STATS = {"kd": None, "sig": "? of ?", "td": "? of ?", "ctrl": "?:??", "sub_att": None, "rev": None}
APP_METHODS = {"ko": "ko_tko", "tko": "ko_tko", "ko_tko": "ko_tko", "referee_stoppage": "ko_tko"}


def skeleton(job: Job | None = None) -> dict:
    """A calibration file to fill in: placeholders ('? of ?', '?:??', null) that do not pass the
    check until the official numbers are written over them. From an analysis: the names, the
    video, the bout format, its rounds and the official result entered in the application."""
    red, blue = job_names(job) if job is not None else ("", "")
    rounds = [r.index for r in job.rounds] if job is not None and job.rounds else [1]
    official: dict = {"method": "", "winner": None, "decision_type": None, "round": None, "time": None,
                      "judges": [], "deductions": []}
    if job is not None and job.official is not None:
        o = job.official
        official.update({
            "method": APP_METHODS.get(o.method.value, o.method.value),
            "winner": None if o.winner is None else ("red" if o.winner == FighterId.fighter_a else "blue"),
            "decision_type": o.decision_type.value if o.decision_type else None,
            "round": o.round, "time": None if o.time_s is None else clock_text(o.time_s),
        })
        for judge_card in o.judges:
            last = max((s.round for s in judge_card.rounds), default=0)
            reds: list[int | None] = [None] * last
            blues: list[int | None] = [None] * last
            for s in judge_card.rounds:
                win, lose = s.winner_points, s.loser_points
                red_won = s.winner == FighterId.fighter_a
                reds[s.round - 1], blues[s.round - 1] = (win, lose) if red_won or s.winner is None else (lose, win)
            official["judges"].append({"name": judge_card.name, "red": reds, "blue": blues})
    source = job.source if job is not None else None
    last_names = [normalized_name(n).split()[-1] for n in (red, blue) if n.strip()]
    slug = re.sub(r"[^a-z0-9]+", "-", "-".join(last_names)).strip("-") or "yeni-mac"
    return {
        "$schema": "../schema.json",
        "id": slug,
        "event": "",
        "date": "",
        "scheduled_rounds": job.bout.scheduled_rounds if job is not None else 3,
        "round_length_s": job.bout.round_length_s if job is not None else 300,
        "video": {"filename": source.filename if source else "", "sha256": source.sha256 if source else None},
        "red": red,
        "blue": blue,
        "official": official,
        "stats": [{"round": n, "red": dict(PLACEHOLDER_STATS), "blue": dict(PLACEHOLDER_STATS)} for n in rounds],
        "media": [],
        "sources": [],
        "notes": None,
        "verified": False,
    }


def render_json(doc: dict) -> str:
    return json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
