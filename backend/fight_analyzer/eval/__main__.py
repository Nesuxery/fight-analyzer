"""The evaluation against official results on the command line (v2 Bölüm 6).

    python -m fight_analyzer.eval [--fight ID ...] [--dir DIR] [--no-write]
    python -m fight_analyzer.eval new --job JOB_ID [--dir DIR]

The first form checks every file of calibration/fights, finds its analysis in the data dir of
FA_DATA_DIR (read-only: a copy of the job database), judges it and writes
calibration/reports/latest.md and latest.json. Exit status 1 when a file could not be evaluated
(the report lists it). The second writes a file's skeleton from an analysis into
calibration/fights (never over an existing file). AI estimates, never official results.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from pydantic import ValidationError

from fight_analyzer.config import Settings, load_settings

from . import compare, dataset, report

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
    else:
        print(text)
    print(f"{len(evaluated)} maç değerlendirildi ({rep.verified_fights} doğrulanmış); "
          f"{len(errors)} sorun. AI tahmini — resmi sonuç değildir.")
    for e in errors:
        print(f"  - {e}", file=sys.stderr)
    return 1 if errors else 0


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
    parser.add_argument("--fight", action="append", help="only this file (its id); may repeat")
    parser.add_argument("--no-write", action="store_true", help="print the report instead of writing it")
    args = parser.parse_args(argv)
    try:
        if args.command == "new":
            return new(settings, args.dir, args.job)
        return run(settings, args.dir, set(args.fight) if args.fight else None, not args.no_write)
    except dataset.EvalError as e:
        print(str(e), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
