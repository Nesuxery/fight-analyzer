"""The judging result of an analysis on the command line (the same as GET /jobs/{id}/judging).

    python -m fight_analyzer.judging <job_id> [--json]

Reads the data dir of FA_DATA_DIR. An AI estimate, never an official result.
"""

from __future__ import annotations

import argparse
import sys
import time

from fight_analyzer import features as features_mod
from fight_analyzer.config import load_settings
from fight_analyzer.contracts import Corner, JudgingResult
from fight_analyzer.jobs.store import DEFAULT_NAMES, JobStore
from fight_analyzer.motion import store as motion_store
from fight_analyzer.pipeline import scoring as scoring_stage
from fight_analyzer.tracking import results as identity_results

from .analysis import judge_analysis, windows

STATUS = {"complete": "tamamlandı", "partial": "yarım", "excluded": "dışlandı", "no_data": "puanlanamadı"}
LEVEL = {"very_close": "çok yakın", "low": "düşük", "medium": "orta", "high": "yüksek"}


def _clock(s: float | None) -> str:
    return "—" if s is None else f"{int(s // 60)}:{int(s % 60):02d}"  # whole seconds elapsed


def table(res: JudgingResult, names: dict[Corner, str]) -> str:
    lines = [f"AI tahmini — resmi sonuç değildir. Kural seti {res.ruleset}, motor v{res.engine_version}, "
             f"ağırlıklar {res.weights_version}, seed {res.seed} ({res.samples} örnek)."]
    head = f"{'Raunt':<7}{'Durum':<14}{'A':>7}{'B':>7}{'C':>7}  {'Panel':<28}{'Güven':<20}"
    lines += [head, "-" * len(head)]
    for r in res.rounds:
        judges = {j.judge_id: "—" if j.red is None else f"{j.red}-{j.blue}" for j in r.judges}
        if r.red is None:
            panel = "Puanlanamadı" if not r.judges else "Hakemler ayrıştı"
        else:
            panel = f"{names[r.winner] if r.winner else 'Berabere'} {r.red}-{r.blue}"
        if r.unmeasured:
            panel = f"Ölçülemedi ({panel})"
        conf = "" if r.confidence is None else \
            f"{LEVEL[r.confidence.level.value]} (P kırmızı %{round(r.confidence.p_red * 100)})"
        lines.append(f"R{r.index:<6}{STATUS[r.status.value]:<14}{judges.get('A', '—'):>7}{judges.get('B', '—'):>7}"
                     f"{judges.get('C', '—'):>7}  {panel[:27]:<28}{conf:<20}")
    o = res.outcome
    totals = ", ".join(f"{t.judge_id} {t.red}-{t.blue}" for t in o.judge_totals) or "—"
    who = names[o.winner] if o.winner else "kazanan yok"
    lines += ["", f"Sonuç: {o.type.value} — {who}" + (" (Kesin tahmin yok)" if o.withheld else "")
              + (f", R{o.round} {_clock(o.time_s)}" if o.round else "")
              + ("" if o.user_confirmed else " [onaylanmadı]"), f"Kartlar: {totals}"]
    if o.leader is not None:
        lines.append(f"Kartlarda önde (R{o.through_round} sonunda): {names[o.leader]}")
    s = res.finish_suggestion
    if s is not None:
        lines.append(f"Bitiş önerisi: R{s.round} {_clock(s.time_s)} ({s.time_source.value}), {s.method.value}, "
                     f"{names[s.winner] if s.winner else 'kazanan belirsiz'}, güven {s.confidence}")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m fight_analyzer.judging", description=__doc__.split("\n\n")[0])
    parser.add_argument("job_id", help="analysis id (data dir: FA_DATA_DIR)")
    parser.add_argument("--json", action="store_true", help="print the JudgingResult as JSON")
    args = parser.parse_args(argv)
    settings = load_settings()
    store = JobStore(settings.db_path)
    store.initialize()
    job = store.get_job(args.job_id)
    if job is None or job.outputs.events is None or job.outputs.analysis_video is None:
        print("Analiz ya da olay sonuçları bulunamadı.", file=sys.stderr)
        return 1
    data = motion_store.read_events(settings.cache_dir, job.outputs.events.cache_key)
    if data is None:
        print("Olay sonuçları önbellekte yok; analizi yeniden işleyin.", file=sys.stderr)
        return 1
    video = job.outputs.analysis_video.video
    segments = job.outputs.scoring.exclusions if job.outputs.scoring else scoring_stage.excluded_parts(job)
    started = time.perf_counter()
    inp = features_mod.prepare(data, store.list_corrections(job.job_id), fps=video.fps, frame_count=video.frame_count,
                               segments=segments, windows=windows(job.rounds), sample_hz=settings.motion.sample_hz,
                               f=settings.features, events_key=job.outputs.events.cache_key)
    tr = job.outputs.tracking
    res = judge_analysis(job.job_id, inp, job.rounds, job.bout, job.match, settings,
                         tracking_key=tr.cache_key if tr else None,
                         ident=lambda: identity_results.read_arrays(settings.cache_dir, tr.cache_key) if tr else None)
    ms = (time.perf_counter() - started) * 1000
    if args.json:
        print(res.model_dump_json(indent=1))
        return 0
    shown = [f.display_name for f in job.fighters] or [DEFAULT_NAMES["red"], DEFAULT_NAMES["blue"]]
    print(table(res, {Corner.red: shown[0], Corner.blue: shown[1]}))
    print(f"Hesap süresi: {ms:.0f} ms (olayların hazırlanması dahil)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
