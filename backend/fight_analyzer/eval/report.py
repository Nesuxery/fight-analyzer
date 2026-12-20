"""The evaluation report: the summaries over every bout (EvalReport, calibration/reports/latest.json)
and its Markdown (latest.md). Deterministic: no clock time, bouts sorted by id, numbers rounded.
"""

from __future__ import annotations

import statistics
from collections.abc import Sequence

from fight_analyzer import features as features_mod
from fight_analyzer.config import EvalSettings
from fight_analyzer.contracts import ConfidenceBand, Corner
from fight_analyzer.contracts.calibration import (
    CatchSummary,
    DetectionSummary,
    EvalReport,
    FightEval,
    MediaSummary,
    OutcomeSummary,
    Proportion,
    Reliability,
    RoundEval,
    ScoringSummary,
    TuneReport,
)
from fight_analyzer.judging.engine import ENGINE_VERSION
from fight_analyzer.judging.weights import Weights

from . import EVAL_VERSION, metrics

# ---- summaries -----------------------------------------------------------------------------------------------------


def _fighter_rounds(fights: Sequence[FightEval]):
    return [fr for f in fights for r in f.rounds if r.in_analysis for fr in r.fighters if fr.detected is not None]


def min_cases(fights: Sequence[FightEval], s: EvalSettings) -> int:
    """Cases below which a number is indicative: also every number made from too few bouts (ten
    fighter-rounds of two bouts are not ten independent cases)."""
    return s.indicative_n if len(fights) >= s.indicative_fights else 10**9


def detection(fights: Sequence[FightEval], s: EvalSettings) -> DetectionSummary:
    rows = _fighter_rounds(fights)
    n = min_cases([f for f in fights if any(r.in_analysis for r in f.rounds)], s)
    det = [(fr.detected, fr.official) for fr in rows]
    ctrl = [(d, o) for d, o in det if o.ctrl_s is not None]
    return DetectionSummary(
        fighter_rounds=len(rows),
        sig_landed=metrics.errors([(d.sig_landed, o.sig_landed) for d, o in det], n),
        sig_expected_landed=metrics.errors([(d.expected_landed, o.sig_landed) for d, o in det], n),
        sig_attempts=metrics.errors([(d.sig_attempts, o.sig_attempts) for d, o in det], n),
        knockdowns=metrics.counted([(d.kd, o.kd) for d, o in det], n),
        knockdowns_significant=metrics.counted([(d.kd_significant, o.kd) for d, o in det], n),
        takedowns=metrics.counted([(d.td_landed, o.td_landed) for d, o in det], n),
        takedown_attempts=metrics.counted([(d.td_attempts, o.td_attempts) for d, o in det], n),
        submission_attempts=metrics.counted([(d.sub_att, o.sub_att) for d, o in det if o.sub_att is not None], n),
        control=metrics.errors([(d.control_s, o.ctrl_s) for d, o in ctrl], n),
        control_with_clinch=metrics.errors([(d.control_s + d.clinch_control_s, o.ctrl_s) for d, o in ctrl], n))


def carded(fights: Sequence[FightEval]) -> list[RoundEval]:
    """Rounds the official judges and the AI both scored (the stopped round is on no card)."""
    return [r for f in fights for r in f.rounds if r.official_cards and r.ai_cards and not r.stopped]


def scoring(fights: Sequence[FightEval], s: EvalSettings) -> ScoringSummary:
    rows = carded(fights)
    n = min_cases([f for f in fights if any(r in rows for r in f.rounds)], s)
    won = [r for r in rows if r.official_winner is not None]
    measured = [r for r in won if r.compared]
    cards = [(metrics.corner_of((c.red, c.blue)), r.ai_winner) for r in rows for c in r.official_cards]
    exact = [(metrics.panel_score([(c.red, c.blue) for c in r.official_cards]),
              metrics.panel_score([(c.red, c.blue) for c in r.ai_cards])) for r in rows]
    exact = [(a, b) for a, b in exact if a is not None]
    te = [(r.official_ten_eight, r.ai_ten_eight) for r in rows]
    return ScoringSummary(
        rounds_with_cards=len(rows),
        winner=metrics.proportion(sum(r.ai_winner == r.official_winner for r in won), len(won), n),
        winner_measured=metrics.proportion(sum(r.ai_winner == r.official_winner for r in measured), len(measured), n),
        unmeasured=metrics.proportion(sum(bool(r.unmeasured) for r in rows), len(rows), n),
        judge_cards=metrics.proportion(sum(a == b for a, b in cards), len(cards), n),
        exact_score=metrics.proportion(sum(a == b for a, b in exact), len(exact), n),
        ten_eight_precision=metrics.proportion(sum(bool(o and a) for o, a in te), sum(bool(a) for _, a in te), n),
        ten_eight_recall=metrics.proportion(sum(bool(o and a) for o, a in te), sum(bool(o) for o, _ in te), n))


def outcome(fights: Sequence[FightEval], s: EvalSettings) -> OutcomeSummary:
    n = min_cases(fights, s)
    outs = [f.outcome for f in fights]
    finishes = [o for o in outs if o.round_same is not None]
    times = [o.time_error_s for o in finishes if o.time_error_s is not None]
    decisions = [o for o in outs if o.decision_type_same is not None]
    # decisions and technical decisions: the official cards decided, so the AI cards can be compared
    by_cards = [o for o in outs if o.cards_same is not None]
    return OutcomeSummary(
        fights=len(outs),
        winner=metrics.proportion(sum(o.winner_same for o in outs), len(outs), n),
        method=metrics.proportion(sum(o.method_same for o in outs), len(outs), n),
        finish_round=metrics.proportion(sum(bool(o.round_same) for o in finishes), len(finishes), n),
        finish_time_mae_s=metrics.rounded(sum(times) / len(times), 2) if times else None,
        finish_time_n=len(times), finish_time_indicative=len(times) < n,
        decision_type=metrics.proportion(sum(bool(o.decision_type_same) for o in decisions), len(decisions), n),
        cards_winner=metrics.proportion(sum(bool(o.cards_same) for o in by_cards), len(by_cards), n))


def reliability(fights: Sequence[FightEval], w: Weights, s: EvalSettings) -> Reliability:
    rows = [r for r in carded(fights) if r.p_red is not None and r.p_blue is not None]
    cases = [((r.p_red if r.ai_winner == Corner.red else r.p_blue), r.ai_winner == r.official_winner)
             for r in rows if r.official_winner is not None and r.ai_winner is not None]
    c = w.confidence
    n = min_cases([f for f in fights if any(r in rows for r in f.rounds)], s)
    bins = metrics.reliability_bins(cases, metrics.bin_edges(c.low, c.medium, c.high), n)
    majority = [(r.p_red, 1.0 if r.official_winner == Corner.red else 0.0) for r in rows if r.official_winner]
    share = [(r.p_red, metrics.judge_share_red([(x.red, x.blue) for x in r.official_cards])) for r in rows]
    return Reliability(bins=bins, brier_majority=metrics.brier(majority), brier_share=metrics.brier(share),
                       n=len(cases), indicative=len(share) < n)


def catch(fights: Sequence[FightEval], w: Weights, s: EvalSettings) -> CatchSummary:
    implied = [fr.implied_base_catch for fr in _fighter_rounds(fights) if fr.implied_base_catch is not None]
    return CatchSummary(current=w.unseen.base_catch,
                        implied_median=metrics.rounded(statistics.median(implied)) if implied else None, n=len(implied),
                        indicative=len(implied) < min_cases(fights, s))


def media(fights: Sequence[FightEval], s: EvalSettings) -> MediaSummary:
    rows = [r for f in fights for r in f.rounds if r.media and r.ai_cards and not r.stopped]
    n = min_cases([f for f in fights if any(r in rows for r in f.rounds)], s)
    pairs = [(metrics.round_winner([(m.score.red, m.score.blue) for m in r.media]), r.ai_winner) for r in rows]
    pairs = [(m, a) for m, a in pairs if m is not None]
    return MediaSummary(rounds=len(pairs), winner=metrics.proportion(sum(m == a for m, a in pairs), len(pairs), n))


def build(fights: Sequence[FightEval], errors: Sequence[str], w: Weights, s: EvalSettings) -> EvalReport:
    ordered = sorted(fights, key=lambda f: f.id)
    return EvalReport(
        eval_version=EVAL_VERSION, ruleset=w.ruleset, engine_version=ENGINE_VERSION,
        features_version=features_mod.FEATURES_VERSION, weights_version=w.version, seed=w.monte_carlo.seed,
        samples=w.monte_carlo.samples, max_level=ConfidenceBand(w.confidence.max_level), fights=ordered, verified_fights=sum(f.verified for f in ordered),
        detection=detection(ordered, s), scoring=scoring(ordered, s), outcome=outcome(ordered, s),
        reliability=reliability(ordered, w, s), catch=catch(ordered, w, s), media=media(ordered, s), errors=list(errors))


# ---- Markdown ------------------------------------------------------------------------------------------------------

CORNER_TR = {Corner.red: "Kırmızı", Corner.blue: "Mavi"}
LEVEL_TR = {"very_close": "Çok yakın", "low": "Düşük", "medium": "Orta", "high": "Yüksek"}
METHOD_TR = {"decision": "Karar", "ko_tko": "KO/TKO", "submission": "Submission", "disqualification": "Diskalifiye",
             "dq": "Diskalifiye", "no_contest": "Sonuçsuz", "accidental_foul": "Kasıtsız faul",
             "technical": "Teknik karar"}
TYPE_TR = {"unanimous": "oybirliği", "split": "bölünmüş", "majority": "oy çokluğu",
           "unanimous_draw": "oybirliğiyle beraberlik", "majority_draw": "oy çokluğuyla beraberlik",
           "split_draw": "bölünmüş beraberlik"}
PROFILE_TR = {"finish": "bitiş", "decision": "karar", "accidental_foul": "teknik", "no_contest": "sonuçsuz",
              "close": "yakın", "grappling": "grappling ağırlıklı", "striking": "vuruş ağırlıklı"}
OUTCOME_TR = {"finish": "bitiş", "decision": "karar", "technical_decision": "teknik karar", "no_contest": "sonuçsuz",
              "dq": "diskalifiye", "incomplete": "kayıt tamamlanmadı"}


def num(x: float | None, digits: int = 2) -> str:
    if x is None:
        return "—"
    text = f"{x:.{digits}f}".rstrip("0").rstrip(".") if digits else f"{x:.0f}"
    return text.replace(".", ",")


def pct(x: float | None) -> str:
    return "—" if x is None else f"%{round(x * 100)}"


def prop(p: Proportion) -> str:
    if p.n == 0:
        return "— (0)"
    text = f"{p.k}/{p.n} · {pct(p.value)} (%95: {pct(p.low)}–{pct(p.high)})"
    return text + " · gösterge" if p.indicative else text


def clock(s: float | None) -> str:
    return "—" if s is None else f"{int(s) // 60}:{int(s) % 60:02d}"


def score(p) -> str:
    return f"{p.red}-{p.blue}"


def corner_name(f: FightEval, c: Corner | None) -> str:
    if c is None:
        return "—"
    return f.red if c == Corner.red else f.blue


def _official_line(f: FightEval) -> str:
    o = f.outcome
    text = METHOD_TR.get(o.official_method.value, o.official_method.value)
    if o.official_decision_type is not None:
        text += f" ({TYPE_TR[o.official_decision_type.value]})"
    if o.official_round is not None:
        text += f", R{o.official_round} {clock(o.official_time_s)}"
    return f"{corner_name(f, o.official_winner) if o.official_winner else 'kazanan yok'} · {text}"


def _ai_line(f: FightEval) -> str:
    o = f.outcome
    if o.withheld:
        return "Kesin tahmin yok"
    who = corner_name(f, o.ai_winner) if o.ai_winner else "kazanan belirsiz"
    text = f"{who} · {OUTCOME_TR.get(o.ai_type.value, o.ai_type.value)}"
    if o.ai_method and o.ai_type.value == "finish":
        text += f" {METHOD_TR.get(o.ai_method, o.ai_method)}"
    elif o.ai_type.value == "finish":
        text += " (yöntem belirsiz)"
    if o.ai_decision_type is not None:
        text += f" ({TYPE_TR[o.ai_decision_type.value]})"
    if o.ai_round is not None:
        text += f", R{o.ai_round} {clock(o.ai_time_s)}"
    return text


def _yes(b: bool | None) -> str:
    return "—" if b is None else ("aynı" if b else "farklı")


def markdown(rep: EvalReport) -> str:
    d, sc, oc, rel = rep.detection, rep.scoring, rep.outcome, rep.reliability
    lines = [
        "# Değerlendirme raporu",
        "",
        "> **AI tahmini — resmi sonuç değildir.** Uygulamanın hakem motoru, resmi sonuç ve resmi istatistiklerle "
        "karşılaştırıldı. Bu dosyayı `python -m fight_analyzer.eval` üretir; elle düzenlemeyin.",
        "",
        f"Kural seti {rep.ruleset} · motor v{rep.engine_version} · özellikler v{rep.features_version} · ağırlıklar "
        f"{rep.weights_version} · seed {rep.seed} ({rep.samples} örnek) · değerlendirme v{rep.eval_version}",
        "",
        f"**{len(rep.fights)} maç, {rep.verified_fights} doğrulanmış.** "
        "Aralıklar Wilson %95. Az örnekten ya da az maçtan çıkan değerler \"gösterge\" olarak işaretli: "
        "doğruluk iddiası değildir.",
    ]
    if rep.verified_fights < len(rep.fights):
        lines += ["", "> Doğrulanmamış veri içeriyor (`verified: false`): resmi sayılar kaynağında kontrol "
                      "edilmeden bu rapordaki sonuçlar yayımlanmaz, ayar ve README tablosu yalnızca doğrulanmış "
                      "maçları kullanır."]
    lines += ["", "## Maçlar", "",
              "| Maç | Profil | Resmi sonuç | AI (bitiş bilinmiyorken) | Analiz | Düzeltme | Doğrulandı |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
    for f in rep.fights:
        prof = ", ".join(PROFILE_TR.get(t, t) for t in f.profile)
        lines.append(f"| {f.event}: {f.red} – {f.blue} ({f.date.isoformat()}) | {prof} | {_official_line(f)} | "
                     f"{_ai_line(f)} | {f.job_id[:8]} | {f.corrections} | {'evet' if f.verified else 'hayır'} |")

    lines += ["", f"## Algılama ({d.fighter_rounds} dövüşçü-raunt)", "",
              "Her satır, dövüşçü-raunt başına tespit edilen ile resmi sayı. \"Beklenen pay\": motorun puanlarken "
              "kullandığı isabet (olma × isabet × sahiplik olasılığı toplamı).", "",
              "| Ölçüm | n | Tespit | Resmi | Ort. mutlak hata | Ort. sapma | Pearson | Spearman |",
              "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for label, e in (("Önemli isabet (sayılan)", d.sig_landed), ("Önemli isabet (beklenen pay)", d.sig_expected_landed),
                     ("Önemli deneme", d.sig_attempts), ("Kontrol, yer üstü (sn)", d.control),
                     ("Kontrol, yer üstü + klinç (sn)", d.control_with_clinch)):
        flag = " · gösterge" if e.indicative else ""
        lines.append(f"| {label} | {e.n}{flag} | {num(e.detected, 1)} | {num(e.official, 1)} | {num(e.mae)} | "
                     f"{num(e.bias)} | {num(e.pearson)} | {num(e.spearman)} |")
    lines += ["", "| Olay | Resmi | Tespit | Eşleşen | Precision | Recall |", "| --- | --- | --- | --- | --- | --- |"]
    for label, c in (("Knockdown (özellik sayımı, olasılar dahil)", d.knockdowns),
                     ("Knockdown (motor için önemli hasar)", d.knockdowns_significant), ("Takedown", d.takedowns),
                     ("Takedown denemesi", d.takedown_attempts), ("Submission denemesi", d.submission_attempts)):
        lines.append(f"| {label} | {c.official} | {c.detected} | {c.matched} | {prop(c.precision)} | "
                     f"{prop(c.recall)} |")

    lines += ["", f"## Puanlama ({sc.rounds_with_cards} resmi kartlı raunt)", "",
              "Raunt kazananı kesintiden önceki skorlarla: resmi hakem çoğunluğu ile AI hakem çoğunluğu. "
              "Resmi 10-8: hakemlerin çoğunluğu 10-8 ya da daha geniş.", "",
              "| Ölçüm | Değer |", "| --- | --- |",
              f"| Raunt kazananı uyumu | {prop(sc.winner)} |",
              f"| Raunt kazananı uyumu, \"Ölçülemedi\" olmayanlar | {prop(sc.winner_measured)} |",
              f"| AI'nın \"Ölçülemedi\" dediği rauntlar | {prop(sc.unmeasured)} |",
              f"| Hakem kartı düzeyinde uyum | {prop(sc.judge_cards)} |",
              f"| Skor uyumu (ör. 10-9) | {prop(sc.exact_score)} |",
              f"| 10-8 precision | {prop(sc.ten_eight_precision)} |",
              f"| 10-8 recall | {prop(sc.ten_eight_recall)} |"]

    lines += ["", f"## Maç sonucu ({oc.fights} maç)", "",
              "Motor bitişi bilmeden çalıştırıldı (uygulamada onay verilmeden önceki gibi): bitiş önerisi ya da kararı "
              "kendisi buldu mu?", "", "| Ölçüm | Değer |", "| --- | --- |",
              f"| Kazanan | {prop(oc.winner)} |", f"| Yöntem grubu | {prop(oc.method)} |",
              f"| Bitiş raundu | {prop(oc.finish_round)} |",
              f"| Bitiş anı, ortalama hata (maç süresi) | {num(oc.finish_time_mae_s, 1)} sn "
              f"(n = {oc.finish_time_n}){' · gösterge' if oc.finish_time_indicative else ''} |",
              f"| Karar türü | {prop(oc.decision_type)} |",
              f"| Kararda kartların kazananı (resmi bitişle) | {prop(oc.cards_winner)} |"]

    lines += ["", f"## Güvenilirlik ({rel.n} raunt)", "",
              "AI'nın raunt kazananına verdiği olasılık, güven düzeylerinin sınırlarıyla kutulara ayrıldı; her kutuda "
              "gerçekleşen doğruluk. Kutular olasılığa göredir: uygulama \"Yüksek\" düzeyi henüz göstermediği "
              f"için (en fazla \"{LEVEL_TR[rep.max_level.value]}\") o kutudaki rauntlar ekranda daha düşük düzeyle görünür.", "", "| Düzey | Olasılık | Raunt | Ortalama olasılık | Doğruluk |",
              "| --- | --- | --- | --- | --- |"]
    for b in rel.bins:
        lines.append(f"| {LEVEL_TR[b.level.value]} | {pct(b.low)}–{pct(b.high)} | {b.n} | {pct(b.mean_p)} | "
                     f"{prop(b.accuracy)} |")
    lines += ["", f"Brier skoru: resmi çoğunluğa karşı {num(rel.brier_majority, 3)}, hakem oy payına karşı "
                  f"{num(rel.brier_share, 3)}" + (" · gösterge." if rel.indicative else ".")]

    c = rep.catch
    lines += ["", "## Görülmeyen vuruş hacmi", "",
              f"`unseen.base_catch` şu an {num(c.current, 2)}. Bu veriyle ima edilen değer (beklenen isabet / resmi "
              f"isabet / görünürlük tahmini; resmi isabeti en az birkaç olan dövüşçü-rauntların medyanı): "
              f"{num(c.implied_median, 2)} (n = {c.n}{' · gösterge' if c.indicative else ''}). "
              "Yalnızca güveni etkiler; kendiliğinden değiştirilmez."]

    m = rep.media
    lines += ["", "## Medya skorları (resmi değil)", "",
              "Ayara ve README doğruluk tablosuna girmez; resmi kartı olmayan rauntlarda yön gösterir.", "",
              f"AI raunt kazananı = medya puanlayıcılarının çoğunluğu: {prop(m.winner)}."]

    for f in rep.fights:
        lines += ["", f"## {f.event}: {f.red} – {f.blue}", "",
                  f"Kırmızı: {f.red} · Mavi: {f.blue} · analiz {f.job_id[:8]}"
                  + (" (köşeler analizde ters)" if f.corners_swapped else ""), ""]
        lines += ["| R | Resmi kartlar | Resmi | AI kartları (A, B, C) | AI | P (AI'nın kazananı) | Düzey | Medya |",
                  "| --- | --- | --- | --- | --- | --- | --- | --- |"]
        for r in f.rounds:
            off = ", ".join(score(x) for x in r.official_cards) or ("durduruldu" if r.stopped else "yok")
            ai = ", ".join(score(x) for x in r.ai_cards) or "—"
            if r.unmeasured:
                ai += " (Ölçülemedi)"
            p = r.p_red if r.ai_winner == Corner.red else r.p_blue if r.ai_winner == Corner.blue else None
            media_text = "; ".join(f"{x.name or x.source}: {score(x.score)}" for x in r.media) or "—"
            lines.append(f"| R{r.round} | {off} | {CORNER_TR.get(r.official_winner, '—') if r.official_cards else '—'} | "
                         f"{ai} | {CORNER_TR.get(r.ai_winner, '—')} | {pct(p)} | "
                         f"{LEVEL_TR[r.level.value] if r.level else '—'} | {media_text} |")
        lines += ["", "| R | Köşe | Önemli isabet: resmi / tespit / beklenen | Önemli deneme: resmi / tespit | KD | "
                      "TD | Kontrol: resmi / tespit (yer + klinç) | Submission den. | Kapsam |",
                  "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
        for r in f.rounds:
            for fr in r.fighters:
                o, dt = fr.official, fr.detected
                if dt is None:
                    lines.append(f"| R{r.round} | {CORNER_TR[fr.corner]} | {o.sig_landed} / — / — | "
                                 f"{o.sig_attempts} / — | {o.kd} / — | {o.td_landed} / — | {clock(o.ctrl_s)} / — | "
                                 f"{o.sub_att if o.sub_att is not None else '—'} / — | analizde yok |")
                    continue
                lines.append(
                    f"| R{r.round} | {CORNER_TR[fr.corner]} | {o.sig_landed} / {dt.sig_landed} / "
                    f"{num(dt.expected_landed, 1)} | {o.sig_attempts} / {dt.sig_attempts} | {o.kd} / {dt.kd} | "
                    f"{o.td_landed} / {dt.td_landed} | {clock(o.ctrl_s)} / {clock(dt.control_s)} "
                    f"({clock(dt.control_s + dt.clinch_control_s)}) | "
                    f"{o.sub_att if o.sub_att is not None else '—'} / {dt.sub_att} | {pct(r.coverage)} |")
        if f.notes:
            lines += ["", *[f"- {n}" for n in f.notes]]

    if rep.errors:
        lines += ["", "## Değerlendirilemeyen dosyalar", "", *[f"- {e}" for e in rep.errors]]
    return "\n".join(lines) + "\n"


# ---- the weight search (eval tune) ---------------------------------------------------------------------------------

PARAM_TR = {"effectiveness.w2": "w2 / w1", "effectiveness.w3": "w3 / w1", "strikes.cumulative_scale": "kümülatif ölçek",
            "ten_eight.scale": "önemli hasar eşikleri (×)", "ten_eight.damage_margin": "10-8 marjı"}


def _params(p: dict[str, float]) -> str:
    return ", ".join(f"{PARAM_TR.get(k, k)} {num(v, 3)}" for k, v in p.items())


def tuning_markdown(rep: TuneReport) -> str:
    lines = [
        "# Ağırlık ayarı (maç bazında dışarıda bırakarak)",
        "",
        "> **AI tahmini — resmi sonuç değildir.** Hakem motorunun ağırlıkları resmi hakem kartlarına göre arandı. Bu "
        "dosyayı `python -m fight_analyzer.eval tune` üretir; elle düzenlemeyin.",
        "",
        f"Kural seti {rep.ruleset} · motor v{rep.engine_version} · şimdiki ağırlıklar {rep.base_weights_version} · "
        f"değerlendirme v{rep.eval_version}",
    ]
    if rep.dry_run:
        lines += ["", "> Deneme: doğrulanmamış dosyalar da kullanıldı; öneri yazılmaz."]
    lines += ["", "## Veri", "",
              f"- Aranan maçlar ({len(rep.fights)}): {', '.join(rep.fights) or '—'}",
              f"- Resmi kartı olan kararla biten: {rep.decision_fights} · resmi kazananı olan kartlı raunt: "
              f"{rep.card_rounds} · "
              f"resmi 10-8: {rep.ten_eight_rounds}"]
    lines += [f"- Dışarıda kalan: {s}" for s in rep.skipped]
    grid = "; ".join(f"{PARAM_TR.get(k, k)} ∈ {{{', '.join(num(v, 3) for v in vs)}}}" for k, vs in rep.grid.items())
    lines += ["", "## Arama", "", f"- Izgara: {grid}.",
              f"- {rep.candidates} aday; ağırlık dosyasının kurallarının reddettiği {rep.invalid} (ör. w2, w3'ün "
              "üstünde değil).",
              "- 10-8 eşikleri " + ("arandı." if rep.ten_eight_searched else
                                    "aranmadı: yeterli resmi 10-8 raunt yok."),
              "", "## Sonuç", "", "| | Raunt kazananı uyumu |", "| --- | --- |",
              f"| Şimdiki ağırlıklar, tüm maçlar | {prop(rep.current)} |",
              f"| En iyi değerler, tüm maçlar (aynı veride) | {prop(rep.best_score)} |",
              f"| Dışarıda bırakılan maç: seçilen değerlerle | {prop(rep.heldout_tuned)} |",
              f"| Dışarıda bırakılan maç: şimdiki ağırlıklarla | {prop(rep.heldout_current)} |",
              "", f"Kazanç: {rep.gain_rounds} raunt. 10-8 F1 (dışarıda bırakılan): şimdiki "
                  f"{num(rep.ten_eight_f1_current, 3)}, seçilen {num(rep.ten_eight_f1_tuned, 3)}.",
              "", f"En iyi değerler: {_params(rep.best)}."]
    if rep.folds:
        lines += ["", "| Dışarıda bırakılan maç | Diğerlerinde seçilen | Raunt | Seçilenle | Şimdikiyle |",
                  "| --- | --- | --- | --- | --- |"]
        lines += [f"| {f.fight} | {_params(f.chosen)} | {f.rounds} | {f.tuned} | {f.current} |" for f in rep.folds]
    lines += ["", "## Karar", ""]
    if rep.proposal:
        lines.append(f"Önerilen ağırlık dosyası: `calibration/reports/{rep.proposal}`. Varsayılan yapılması ayrı bir "
                     "adımdır ve onay ister.")
    else:
        lines += ["Yeni ağırlık dosyası önerilmedi:", "", *[f"- {b}" for b in rep.blocked]]
    h = rep.high
    lines += ["", "## \"Yüksek\" güven düzeyi", "",
              f"AI'nın raunt kazananına en az {pct(h.threshold)} olasılık verdiği ve düzeyi başka bir nedenle (ör. "
              f"\"Ölçülemedi\", çok yakın) sınırlanmayan rauntlar: {prop(h.rounds)}. Koşul: en "
              f"az {h.min_rounds} raunt ve en az {pct(h.min_accuracy)} doğruluk. "
              + ("Koşul sağlanıyor: \"Yüksek\" açılabilir (ayrı adım, onay ister)." if h.passes
                 else "Koşul sağlanmıyor: \"Yüksek\" kapalı kalır.")]
    return "\n".join(lines) + "\n"


# ---- the README's accuracy table (v2 Bölüm 6.5) ----------------------------------------------------------------------

README_START = "<!-- eval:başla · python -m fight_analyzer.eval yazar, elle düzenlemeyin -->"
README_END = "<!-- eval:bitti -->"


def readme_block(rep: EvalReport, w: Weights, s: EvalSettings) -> str:
    """The accuracy table of the README: the verified bouts of the latest report only (unverified data and
    media scores never reach it)."""
    verified = [f for f in rep.fights if f.verified]
    lines = [README_START, "",
             f"**AI tahmini — resmi sonuç değildir.** Kalibrasyon seti: {len(rep.fights)} maç (resmi kaynakta "
             f"doğrulanmış: {len(verified)}). Motor v{rep.engine_version}, ağırlıklar {rep.weights_version}, "
             f"değerlendirme v{rep.eval_version}."]
    if not verified:
        lines += ["", "Doğrulanmış maç olmadığı için doğruluk henüz ölçülmedi. Doğrulanmamış verinin ön bakışı: "
                      "[calibration/reports/latest.md](calibration/reports/latest.md)."]
    else:
        sub = build(verified, [], w, s)
        d, sc, oc = sub.detection, sub.scoring, sub.outcome
        e = d.sig_landed
        lines += ["", "| Ölçüm | Sonuç |", "| --- | --- |",
                  f"| Raunt kazananı: AI hakem çoğunluğu = resmi çoğunluk ({sc.rounds_with_cards} kartlı raunt) | "
                  f"{prop(sc.winner)} |",
                  f"| Aynısı, \"Ölçülemedi\" olmayan rauntlarda | {prop(sc.winner_measured)} |",
                  f"| 10-8 precision · recall | {prop(sc.ten_eight_precision)} · {prop(sc.ten_eight_recall)} |",
                  f"| Maç kazananı (motor bitişi bilmeden) | {prop(oc.winner)} |",
                  f"| Bitiş raundu | {prop(oc.finish_round)} |",
                  f"| Karar türü | {prop(oc.decision_type)} |",
                  f"| Önemli isabet: ortalama mutlak hata, Pearson ({e.n} dövüşçü-raunt) | {num(e.mae)}, "
                  f"{num(e.pearson)}{' · gösterge' if e.indicative else ''} |",
                  f"| Takedown recall | {prop(d.takedowns.recall)} |",
                  f"| Kontrol süresi: ortalama mutlak hata | {num(d.control.mae, 1)} sn"
                  f"{' · gösterge' if d.control.indicative else ''} |",
                  f"| Brier skoru (raunt olasılığı, resmi çoğunluğa karşı) | {num(sub.reliability.brier_majority, 3)}"
                  f"{' · gösterge' if sub.reliability.indicative else ''} |",
                  "", "Aralıklar Wilson %95; az örnekten ya da az maçtan çıkan değerler \"gösterge\". Ayrıntı: "
                      "[calibration/reports/latest.md](calibration/reports/latest.md)."]
    return "\n".join(lines + ["", README_END])


def with_readme_block(text: str, block: str) -> str:
    """The README with its accuracy table replaced (between the markers)."""
    start, end = text.find(README_START), text.find(README_END)
    if start < 0 or end < start:
        raise ValueError("README'de doğruluk tablosu işaretleri yok")
    return text[:start] + block + text[end + len(README_END):]


def readme_block_of(text: str) -> str | None:
    start, end = text.find(README_START), text.find(README_END)
    return None if start < 0 or end < start else text[start:end + len(README_END)]
