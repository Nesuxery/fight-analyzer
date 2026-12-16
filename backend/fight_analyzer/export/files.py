"""CSV (one row per frame) and JSON (events, momentum ledger, settings) of an export, and the round CSV
of the instant downloads (v2 Bölüm 5.8)."""

from __future__ import annotations

import csv
import io
import math
from collections import defaultdict
from collections.abc import Sequence
from pathlib import Path

import numpy as np

from fight_analyzer.contracts import (
    AnalysisExport,
    FeatureReport,
    FightEvent,
    FighterId,
    JudgingResult,
    MotionTimeline,
    RoundSegment,
    ScopeKind,
)

from .frames import SIDES, FrameMetrics, event_frame

STATES = ("tracked", "occluded", "uncertain")

# Column -> meaning (also written into the JSON file). Empty cell = no valid measurement.
CSV_COLUMNS: dict[str, str] = {
    "frame": "Kare numarası (analiz videosu, 0'dan başlar)",
    "time_s": "Karenin video zamanı, saniye (kare / fps)",
    "red_share": "Ekranda gösterilen deneysel momentum, kırmızı köşe yüzdesi (tam sayı)",
    "blue_share": "Ekranda gösterilen deneysel momentum, mavi köşe yüzdesi (100 - kırmızı)",
    "red_share_exact": "Kırmızı köşe payının yuvarlanmamış değeri, %",
    "momentum_red": "Kırmızı köşenin sönümlenmiş momentum puanı",
    "momentum_blue": "Mavi köşenin sönümlenmiş momentum puanı",
    "momentum_insufficient": "1 = bu anda dövüşçülerden biri ölçülemiyor (veri yetersiz)",
    "excluded": "1 = kullanıcının dışladığı bölüm (tekrar vb.): olay sayılmaz, puan ve süre birikmez",
    "camera_known": "1 = kamera hareketi arka plandan kestirilebildi (10 Hz örnek)",
    "distance_body": "Kalça merkezleri arası mesafe, gövde boyu (10 Hz örnek)",
}
_SIDE_COLUMNS: dict[str, str] = {
    "identity": "Kimlik durumu: tracked (takipte), occluded (örtüşme), uncertain (belirsiz)",
    "measured": "1 = dövüşçü bu örnekte güvenilir ölçüldü (10 Hz örnek)",
    "strike_attempts": "Bu kareye kadar yumruk, diz, dirsek ve yerde vuruş denemeleri",
    "kick_attempts": "Bu kareye kadar tekme denemeleri",
    "possible_contacts": "Bu kareye kadar olası temaslı denemeler (2B örtüşme, temas kesin değil)",
    "knockdowns": "Bu kareye kadar olası knockdown",
    "takedowns": "Bu kareye kadar olası takedown",
    "activity_pct": "Ortalama el/ayak hareketliliği, % (3 sn'den az ölçümde boş)",
    "pressure_pct": "İlerleyerek geçen ölçülen süre payı, %",
    "advance_pct": "Hareket ederken ilerleme payı, %",
    "retreat_pct": "Hareket ederken geri çekilme payı, %",
    "control_s": "Tahmini yer kontrolü, saniye (yuvarlanmış)",
    "measured_s": "Bu kareye kadar güvenilir ölçülen süre, saniye",
    "hand_speed": "Bileklerin kalçaya göre hızı, gövde boyu/sn (10 Hz örnek)",
    "foot_speed": "Ayak bileklerinin kalçaya göre hızı, gövde boyu/sn (10 Hz örnek)",
    "approach_speed": "Rakibe doğru (+) / uzağa (-) hız, gövde boyu/sn (10 Hz örnek)",
    "movement": "advancing / retreating / neutral (10 Hz örnek)",
    "posture": "standing / grounded / transition (10 Hz örnek)",
}
for _side, _label in (("red", "Kırmızı"), ("blue", "Mavi")):
    for _name, _meaning in _SIDE_COLUMNS.items():
        CSV_COLUMNS[f"{_side}_{_name}"] = f"{_label} köşe: {_meaning}"
CSV_COLUMNS["unattributed_events"] = ("Bu kareye kadar kime ait olduğu belirsiz olaylar (hiçbir köşenin sayımına "
                                      "girmez)")
CSV_COLUMNS["events"] = "Tepe anı bu karede olan olaylar: tür:köşe:olay_kimliği (; ile ayrılmış)"


def _num(v, digits: int) -> str:
    if v is None:
        return ""
    f = float(v)
    return "" if not math.isfinite(f) else f"{f:.{digits}f}"


def _int(v) -> str:
    f = float(v)
    return "" if not math.isfinite(f) else str(int(f))


def _flag(v) -> str:
    return "" if v is None else ("1" if v else "0")


def write_csv(path: Path, metrics: FrameMetrics, motion: MotionTimeline, events: Sequence[FightEvent],
              ident_state: np.ndarray | None) -> None:
    at_frame: dict[int, list[str]] = defaultdict(list)
    for e in events:  # the counted ones (deleted events are not passed in)
        side = "red" if e.actor == FighterId.fighter_a else "blue" if e.actor == FighterId.fighter_b else "-"
        at_frame[event_frame(e)].append(f"{e.type.value}:{side}:{e.event_id}")
    signals = {("red" if f.fighter_id == FighterId.fighter_a else "blue"): f for f in motion.fighters}
    with path.open("w", encoding="utf-8", newline="") as fh:
        out = csv.writer(fh)
        out.writerow(CSV_COLUMNS)
        for k, frame in enumerate(metrics.frames.tolist()):
            j = int(metrics.motion_sample[k])
            row = [frame, f"{metrics.t_ms[k] / 1000:.3f}", int(metrics.red_shown[k]), 100 - int(metrics.red_shown[k]),
                   f"{metrics.red_share[k]:.4f}", f"{metrics.m[0, k]:.4f}", f"{metrics.m[1, k]:.4f}",
                   _flag(bool(metrics.insufficient[k])), _flag(bool(metrics.excluded[k])),
                   _flag(motion.camera_known[j]) if j >= 0 else "",
                   _num(motion.distance[j], 3) if j >= 0 else ""]
            for f_idx, side in enumerate(SIDES):
                st = metrics.stats[side]
                sig = signals.get(side)
                state = ""
                if ident_state is not None and frame < ident_state.shape[0]:
                    state = STATES[int(ident_state[frame, f_idx])]
                sample = j >= 0 and sig is not None
                row += [state, _flag(sig.valid[j]) if sample else "",
                        int(st["strike_attempts"][k]), int(st["kick_attempts"][k]), int(st["possible_contacts"][k]),
                        int(st["knockdowns"][k]), int(st["takedowns"][k]),
                        _int(st["activity"][k]), _int(st["pressure"][k]), _int(st["advance"][k]),
                        _int(st["retreat"][k]), int(st["control_s"][k]), f"{st['measured_s'][k]:.1f}",
                        _num(sig.hand_speed[j], 3) if sample else "", _num(sig.foot_speed[j], 3) if sample else "",
                        _num(sig.approach_speed[j], 3) if sample else "",
                        (sig.movement[j] or "") if sample else "", (sig.posture[j] or "") if sample else ""]
            row.append(int(metrics.unattributed[k]))
            row.append(";".join(at_frame.get(frame, [])))
            out.writerow(row)


def write_bundle(path: Path, bundle: AnalysisExport) -> None:
    path.write_text(bundle.model_dump_json(indent=2), encoding="utf-8")


def rounds_csv(result: JudgingResult, report: FeatureReport | None, spans: Sequence[RoundSegment]) -> str:
    """The round statistics ("Raunt istatistikleri (CSV)", v2 Bölüm 5.8): one row per scheduled round
    with the AI cards (the stopped round off the cards, as on screen), the confidence, the data
    quality and the round features of both fighters. Column meanings: export/labels.py."""
    from .cards import counted_rounds
    from .labels import ROUND_CSV_COLUMNS, stop_text
    from .scoreboard import cells as strip_cells
    from .scoreboard import judge_ids

    feats = {sc.round: sc for sc in (report.scopes if report else []) if sc.scope == ScopeKind.round}
    by_span = {r.index: r for r in spans}
    ids = judge_ids(result)
    counted = set(counted_rounds(result))  # the rounds the AI totals count
    fps = report.fps if report else None
    buf = io.StringIO()
    out = csv.writer(buf)
    out.writerow(ROUND_CSV_COLUMNS)
    for c in strip_cells(result):
        r = next((x for x in result.rounds if x.index == c.index), None)
        span = by_span.get(c.index)
        f = feats.get(c.index)
        scored = c.kind in ("score", "unmeasured", "split")
        q = r.data_quality if r is not None else None
        conf = r.confidence if r is not None and scored else None
        judge_cells = []
        for jid in ids[:3]:
            js = next((j for j in c.judges if j.judge_id == jid), None)
            judge_cells.append("" if js is None or js.red is None or js.blue is None else f"{js.red}-{js.blue}")
        judge_cells += [""] * (3 - len(judge_cells))
        row = [c.index,
               "" if span is None or not fps else f"{span.start_frame / fps:.3f}",
               "" if span is None or not fps else f"{(span.end_frame + 1) / fps:.3f}",
               "" if f is None else f"{f.fight_s:.2f}",
               "" if r is None else r.status.value,
               "1" if scored and c.index in counted else "0",
               stop_text(c.method, c.time_s) if c.kind == "stopped" else "",
               f"{c.red}-{c.blue}" if c.kind == "score" or (c.kind == "unmeasured" and c.red is not None) else "",
               c.winner.value if c.kind in ("score", "unmeasured") and c.winner is not None else "",
               "1" if c.kind == "unmeasured" else "0" if scored else "",
               *judge_cells,
               "" if not scored or r is None or r.decided_by is None else r.decided_by.value,
               "" if conf is None else conf.level.value,
               "" if conf is None else f"{conf.p_red:.3f}",
               "" if conf is None else f"{conf.p_blue:.3f}",
               "" if q is None or q.grade is None else q.grade.value,
               "" if q is None or q.measured_share is None else f"{q.measured_share:.3f}",
               "" if q is None or q.unknown_share is None else f"{q.unknown_share:.3f}"]
        for k in (0, 1):
            ff = f.fighters[k] if f is not None else None
            if ff is None:
                row += [""] * 11
                continue
            zone = {z.zone.value if z.zone else None: z.landed for z in ff.strikes.significant_by_zone}
            g = ff.grappling
            row += [ff.strikes.significant_landed, ff.strikes.significant_attempts, zone.get("head", 0),
                    zone.get("body", 0), zone.get("leg", 0), ff.strikes.knockdowns, g.takedowns, g.takedown_attempts,
                    f"{g.control_s:.1f}", f"{g.active_control_s:.1f}", len(g.submission_attempts)]
        row.append("" if f is None else f.unattributed.events)
        out.writerow(row)
    return buf.getvalue()
