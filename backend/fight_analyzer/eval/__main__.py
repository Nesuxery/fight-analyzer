"""The evaluation against official results on the command line (v2 Bölüm 6).

    python -m fight_analyzer.eval [--fight ID ...] [--dir DIR] [--no-write]
    python -m fight_analyzer.eval new --job JOB_ID [--dir DIR]
    python -m fight_analyzer.eval fixtures [--fight ID ...] [--rejudge] [--dir DIR]
    python -m fight_analyzer.eval tune [--include-unverified] [--no-write] [--dir DIR]
    python -m fight_analyzer.eval readme [--dir DIR]

The first form checks every file of calibration/fights, finds its analysis in the data dir of
FA_DATA_DIR (read-only: a copy of the job database), judges it and writes
calibration/reports/latest.md and latest.json. Exit status 1 when a file could not be evaluated
(the report lists it). The second writes a file's skeleton from an analysis into
calibration/fights (never over an existing file). `fixtures` writes the golden fixtures of the
calibration bouts (backend/tests/fixtures/calibration; eval/fixtures.py). `tune` searches the
weights leaving one bout out, from the fixtures and the verified files (eval/tune.py), and writes
calibration/reports/tuning.md and .json (a trial with --include-unverified is only printed). AI
estimates, never official results. Writing the report of the repo's calibration folder also writes the
README's accuracy table (its verified bouts only, between two markers); `readme` writes that table
again from reports/latest.json, without the data dir.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from pydantic import ValidationError

from fight_analyzer.config import PROJECT_ROOT, Settings, load_settings
from fight_analyzer.contracts.calibration import EvalReport
from fight_analyzer.judging import weights as weights_mod

from . import compare, dataset, fixtures, report, tune

REPORT_NAME = "latest"


def run(settings: Settings, root: Path, only: set[str] | None, write: bool) -> int:
    fights, errors = dataset.load_fights(root, only)
    w = dataset.weights_of(settings)
    evaluated = []
    with dataset.snapshot(settings) as store:
        jobs = dataset.analyses(store)
        for fight in fights:
            notes: list[str] = []
            try:
                job, found_notes = dataset.find_job(fight, jobs)
                notes += found_notes
                ev = dataset.evaluate(fight, job, store, settings, w, notes)
                evaluated.append(compare.fight_eval(ev, settings.evaluation, settings.features))
            except dataset.EvalError as e:
                errors.append(f"{fight.id}.json: {e}")
            except ValidationError as e:  # an input the engine refuses (no paths in the message)
                errors += [f"{fight.id}.json: {p}" for p in dataset.validation_problems(e)]
            except OSError as e:  # a cache file that cannot be read: the reason only, never the local path
                errors.append(f"{fight.id}.json: önbellek okunamadı ({e.strerror or type(e).__name__})")
    rep = report.build(evaluated, errors, w, settings.evaluation)
    text = report.markdown(rep)
    if write:
        out = root / "reports"
        out.mkdir(parents=True, exist_ok=True)
        (out / f"{REPORT_NAME}.json").write_text(rep.model_dump_json(indent=1) + "\n", encoding="utf-8", newline="\n")
        (out / f"{REPORT_NAME}.md").write_text(text, encoding="utf-8", newline="\n")
        print(f"Rapor yazıldı: {out / REPORT_NAME}.md ve .json")
        if root.resolve() == settings.evaluation.calibration_dir.resolve():
            write_readme(settings, rep)
    else:
        print(text)
    print(f"{len(evaluated)} maç değerlendirildi ({rep.verified_fights} doğrulanmış); "
          f"{len(errors)} sorun. AI tahmini — resmi sonuç değildir.")
    for e in errors:
        print(f"  - {e}", file=sys.stderr)
    return 1 if errors else 0


README = PROJECT_ROOT / "README.md"


def write_readme(settings: Settings, rep: EvalReport) -> None:
    """The README's accuracy table from a report (only its verified bouts)."""
    w = weights_mod.load(f"{rep.weights_version}.json")
    raw = README.read_bytes().decode("utf-8")
    newline = "\r\n" if "\r\n" in raw else "\n"  # the checkout's line endings stay
    text = raw.replace("\r\n", "\n")
    new_text = report.with_readme_block(text, report.readme_block(rep, w, settings.evaluation))
    if new_text != text:
        README.write_bytes(new_text.replace("\n", newline).encode("utf-8"))
    print("README doğruluk tablosu güncel.")


def readme_from_latest(settings: Settings, root: Path) -> int:
    path = root / "reports" / f"{REPORT_NAME}.json"
    if not path.is_file():
        print(f"{path.name} yok: önce python -m fight_analyzer.eval", file=sys.stderr)
        return 1
    write_readme(settings, EvalReport.model_validate_json(path.read_text(encoding="utf-8")))
    return 0


def new(settings: Settings, root: Path, job_id: str) -> int:
    with dataset.snapshot(settings) as store:
        job = store.get_job(job_id)
    if job is None:
        print(f"Analiz bulunamadı: {job_id}", file=sys.stderr)
        return 1
    doc = dataset.skeleton(job)
    path = dataset.fights_dir(root) / f"{doc['id']}.json"
    if path.exists():
        print(f"{path.name} zaten var; üzerine yazılmadı.", file=sys.stderr)
        return 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dataset.render_json(doc), encoding="utf-8", newline="\n")
    print(f"Yazıldı: {path}. Etkinlik, tarih, resmi sonuç ve raunt istatistiklerini doldurun "
          f"('? of ?', '?:??' ve null alanlar); kontrol: python -m fight_analyzer.eval --fight {doc['id']} --no-write")
    return 0


def fixture_dir(settings: Settings, root: Path) -> Path:
    """The repo's calibration folder keeps its fixtures in backend/tests/fixtures/calibration (the golden
    tests read them); another calibration folder keeps its own under <folder>/fixtures."""
    if root.resolve() == settings.evaluation.calibration_dir.resolve():
        return fixtures.FIXTURE_DIR
    return root / "fixtures"


def write_fixtures(settings: Settings, root: Path, only: set[str] | None, rejudge: bool) -> int:
    directory = fixture_dir(settings, root)
    w = dataset.weights_of(settings)
    if rejudge:  # the committed fixtures, judged again: no data dir
        done = fixtures.rejudge(directory, w, settings.features)
        print(f"Beklenen sonuçlar yeniden yazıldı ({len(done)}): {', '.join(done) or '—'}; ağırlıklar {w.version}")
        return 0
    fights, errors = dataset.load_fights(root, only)
    written = []
    with dataset.snapshot(settings) as store:
        jobs = dataset.analyses(store)
        for fight in fights:
            try:
                job, _ = dataset.find_job(fight, jobs)
                ev = dataset.evaluate(fight, job, store, settings, w, [])
                fixtures.write(ev, w, settings.features, directory)
                written.append(fight.id)
            except dataset.EvalError as e:
                errors.append(f"{fight.id}.json: {e}")
            except ValidationError as e:
                errors += [f"{fight.id}.json: {p}" for p in dataset.validation_problems(e)]
    removed = []
    if only is None and not errors and fights:  # the whole set was written: fixtures of removed files go
        for path in fixtures.stale({f.id for f in fights}, directory):
            path.unlink()
            removed.append(path.name)
    print(f"Fixture yazıldı ({len(written)}): {', '.join(written) or '—'}"
          + (f"; silinen eski fixture: {', '.join(removed)}" if removed else ""))
    for e in errors:
        print(f"  - {e}", file=sys.stderr)
    return 1 if errors else 0


def tune_weights(settings: Settings, root: Path, include_unverified: bool, write: bool) -> int:
    base = dataset.weights_of(settings)
    rep, proposed = tune.run(root, base, settings.features, settings.evaluation,
                             include_unverified=include_unverified, directory=fixture_dir(settings, root))
    text = report.tuning_markdown(rep)
    if write and not include_unverified:
        out = root / "reports"
        out.mkdir(parents=True, exist_ok=True)
        (out / "tuning.json").write_text(rep.model_dump_json(indent=1) + "\n", encoding="utf-8", newline="\n")
        (out / "tuning.md").write_text(text, encoding="utf-8", newline="\n")
        if proposed is not None and rep.proposal:
            (out / rep.proposal).write_text(proposed.model_dump_json(indent=2) + "\n", encoding="utf-8",
                                            newline="\n")
        print(f"Ayar raporu yazıldı: {out / 'tuning.md'} ve .json")
    else:
        print(text)
    print("Öneri: " + (rep.proposal or "yok (" + "; ".join(rep.blocked) + ")"))
    return 0


def main(argv: list[str]) -> int:
    for stream in (sys.stdout, sys.stderr):  # fighter names may be outside the console's code page
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    settings = load_settings()
    parser = argparse.ArgumentParser(prog="python -m fight_analyzer.eval", description=__doc__.split("\n\n")[0])
    parser.add_argument("--dir", type=Path, default=settings.evaluation.calibration_dir,
                        help="calibration folder (default: the repo's calibration/)")
    sub = parser.add_subparsers(dest="command")
    skeleton = sub.add_parser("new", help="a calibration file's skeleton from an analysis")
    skeleton.add_argument("--job", required=True, help="analysis id (data dir: FA_DATA_DIR)")
    golden = sub.add_parser("fixtures", help="the golden fixtures of the calibration bouts")
    golden.add_argument("--fight", action="append", help="only this file (its id); may repeat")
    golden.add_argument("--rejudge", action="store_true",
                        help="only write the expected results again from the committed fixtures (no data dir)")
    sub.add_parser("readme", help="the README's accuracy table from reports/latest.json (no data dir)")
    search = sub.add_parser("tune", help="the weight search, leaving one bout out")
    search.add_argument("--include-unverified", action="store_true", help="a trial with unverified files (printed)")
    search.add_argument("--no-write", action="store_true", help="print the report instead of writing it")
    parser.add_argument("--fight", action="append", help="only this file (its id); may repeat")
    parser.add_argument("--no-write", action="store_true", help="print the report instead of writing it")
    args = parser.parse_args(argv)
    try:
        if args.command == "new":
            return new(settings, args.dir, args.job)
        if args.command == "fixtures":
            return write_fixtures(settings, args.dir, set(args.fight) if args.fight else None, args.rejudge)
        if args.command == "readme":
            return readme_from_latest(settings, args.dir)
        if args.command == "tune":
            return tune_weights(settings, args.dir, args.include_unverified, not args.no_write)
        return run(settings, args.dir, set(args.fight) if args.fight else None, not args.no_write)
    except dataset.EvalError as e:
        print(str(e), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
