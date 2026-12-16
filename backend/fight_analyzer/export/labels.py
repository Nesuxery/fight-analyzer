"""Turkish texts of the exported score card (PNG / PDF), the round CSV and the MP4 score strip
(v2 Bölüm 5.8), in one place. They follow the interface's texts (frontend/src/labels.ts:
JUDGING_LABELS, STRIP_LABELS, DECISION_LABELS), so a file says what the screen says.

Upper case is written out, never converted in code (İ / I: the interface relies on lang="tr").
"""

from __future__ import annotations

from fight_analyzer.contracts import Corner, DecisionType, FinishMethod, MatchOutcome, OutcomeType

ESTIMATE = "AI tahmini"
DISCLAIMER = "AI tahmini — resmi sonuç değildir"
DISCLAIMER_LONG = ("2B video analizinden üretilmiş AI tahminidir; resmi hakem kararı ya da resmi maç sonucu "
                   "değildir. Momentum puanlamada kullanılmaz.")
DEMO = "Demo verisi — gerçek bir sonuç değildir"
CORNER = {Corner.red: "Kırmızı köşe", Corner.blue: "Mavi köşe"}

# a stopped round's cell (JUDGING_LABELS.stopMethod)
STOP_METHOD: dict[FinishMethod, str] = {
    FinishMethod.unknown: "Bitiş",
    FinishMethod.decision: "Karar",
    FinishMethod.ko_tko: "KO/TKO",
    FinishMethod.ko: "KO",
    FinishMethod.tko: "TKO",
    FinishMethod.submission: "Submission",
    FinishMethod.disqualification: "Diskalifiye",
    FinishMethod.referee_stoppage: "Hakem durdurması",
    FinishMethod.no_contest: "Sonuçsuz",
    FinishMethod.accidental_foul: "Kasıtsız faul",
}
DECISION_TYPE: dict[DecisionType, str] = {
    DecisionType.unanimous: "Oybirliği kararı",
    DecisionType.split: "Bölünmüş karar",
    DecisionType.majority: "Oy çokluğu kararı",
    DecisionType.unanimous_draw: "Oybirliğiyle beraberlik",
    DecisionType.majority_draw: "Oy çokluğuyla beraberlik",
    DecisionType.split_draw: "Bölünmüş beraberlik",
}
CELL = {
    "unmeasured": "Ölçülemedi",
    "split": "Ayrıştı",
    "not_scored": "Puanlanamadı",
    "not_fought": "yapılmadı",
    "hidden": "—",
    "even": "Berabere",
}
NOT_SCORED_WHY = {"not_recorded": "kayıtta yok", "excluded": "tamamı dışlandı", "no_difference": "veri yok"}
LEVEL = {"very_close": "Çok yakın", "low": "Düşük", "medium": "Orta", "high": "Yüksek"}
GRADE = {"good": "İyi", "fair": "Orta", "poor": "Düşük"}
STATUS = {"complete": "tamamlandı", "partial": "kısmi", "excluded": "dışlandı", "no_data": "veri yok"}


def round_label(n: int) -> str:
    return f"R{n}"


def clock(seconds: float | None) -> str:
    """'3:32' from seconds into the round (whole seconds elapsed, as a fight clock counts them)."""
    if seconds is None:
        return "—"
    s = max(0, int(seconds + 1e-6))
    return f"{s // 60}:{s % 60:02d}"


def stop_text(method: FinishMethod, time_s: float | None) -> str:
    """'KO/TKO 3:32' (JUDGING_LABELS / judgingParts.stopText)."""
    return STOP_METHOD[method] + ("" if time_s is None else f" {clock(time_s)}")


def score(red: int | None, blue: int | None) -> str:
    return "—" if red is None or blue is None else f"{red}-{blue}"


def outcome_line(o: MatchOutcome, names: dict[Corner, str]) -> str:
    """The decision line: 'X kazandı · KO/TKO · R2 3:32', 'X kazandı · Bölünmüş karar · 29-28, …'
    (judgingParts.decisionParts / outcomeText.outcomeTitle)."""
    who = names.get(o.winner) if o.winner else None
    dtype = DECISION_TYPE[o.decision_type] if o.decision_type else None
    totals = ", ".join(f"{t.red}-{t.blue}" for t in o.judge_totals)
    at = f"R{o.round} {clock(o.time_s)}" if o.round else None
    if o.withheld:
        rounds = next((str(r.params.get("rounds") or "") for r in o.summary_reasons
                       if r.code.value == "unmeasured_pivotal"), "")
        listed = ", ".join(f"R{x}" for x in rounds.split(",") if x)
        return f"Kesin tahmin yok: {listed or '—'} grappling ölçülemedi"
    if o.type == OutcomeType.finish:
        if not o.user_confirmed:
            return f"Bitiş önerisi: R{o.round or 0} {clock(o.time_s)} — onay bekliyor"
        return " · ".join(x for x in (who and f"{who} kazandı", o.method and STOP_METHOD[o.method], at) if x)
    if o.type == OutcomeType.decision:
        return " · ".join(x for x in (who and f"{who} kazandı", dtype, totals) if x)
    if o.type == OutcomeType.technical_decision:
        return " · ".join(x for x in (who and f"{who} kazandı", "Teknik karar", dtype, totals) if x)
    if o.type == OutcomeType.dq:
        return " · ".join(x for x in (who and f"{who} kazandı", "Diskalifiye") if x)
    if o.type == OutcomeType.no_contest:
        return "Sonuçsuz (no contest)"
    leader = names.get(o.leader) if o.leader else None
    if o.through_round is None:
        return "Kayıt tamamlanmadı — puanlanan raunt yok"
    return f"Kayıt tamamlanmadı — R{o.through_round} sonunda kartlarda " + (
        f"önde: {leader}" if leader else "eşitlik")


# ---- the score card (PNG / PDF) ----------------------------------------------------------------------------------

CARD = {
    "brand": "Fight Analyzer",
    "title": "Skor kartı",
    "result": "Sonuç",
    "round": "Raunt",
    "judge": lambda jid: f"Hakem {jid}",
    "panel": "Raunt sonucu",
    "confidence": "Güven",
    "total": "Toplam",
    "total_through": lambda n: f"Toplam (R{n} sonuna kadar)",
    "stopped": "maç bitti · raunt puanlanmaz",
    "user": "Kendi kartın",
    "user_note": "Kullanıcı girdisi · kesintiler dahil",
    "official": "Resmi sonuç",
    "official_note": "Kullanıcının girdiği resmi bilgi · AI kartlarını değiştirmez",
    "official_judge": lambda k, name: f"Resmi hakem {k}" + (f" · {name}" if name else ""),
    "deductions": "Puan kesintileri",
    "deduction": lambda r, who, pts: f"R{r}: {who} −{pts}",
    "grade_short": lambda g: f"veri {g}",
    "rules": lambda weights, engine, samples: (
        f"Kural seti ABC 2025 · ağırlıklar {weights} · motor {engine} · güven {samples} örnekli Monte Carlo"),
    "made": lambda when: f"Oluşturuldu: {when}",
    "level": lambda level, pct: f"{level} · %{pct}",
}

# ---- the round CSV -----------------------------------------------------------------------------------------------

ROUND_CSV_COLUMNS: dict[str, str] = {
    "round": "Raunt numarası",
    "start_s": "Raundun video başlangıcı, saniye",
    "end_s": "Raundun video bitişi, saniye (son karenin sonu)",
    "fight_s": "Dövüş süresi, saniye (dışlanan bölümler düşülmüş)",
    "status": "complete (tamamlandı), partial (kısmi), excluded (dışlandı), no_data (veri yok)",
    "counted": "1 = kartlarda sayılır; 0 = girilen bitişin olduğu raunt (puanlanmaz) ya da puanlanamadı",
    "stoppage": "Bu rauntta biten maçın yöntemi ve süresi (kullanıcı girdisi ya da onayı), örn. KO/TKO 3:32",
    "panel": "Panelin AI skoru, kırmızı-mavi (örn. 10-9); boş: puanlanmadı ya da hakemler ayrıştı",
    "panel_winner": "red / blue; boş: berabere, ayrıştı ya da puanlanmadı",
    "unmeasured": "1 = Ölçülemedi: grappling'in çoğu görülemedi (en olası skor yine yazılır)",
    "judge_a": "Sanal hakem A'nın skoru, kırmızı-mavi (kesintiler dahil)",
    "judge_b": "Sanal hakem B'nin skoru",
    "judge_c": "Sanal hakem C'nin skoru",
    "decided_by": "Kararı veren kriter: effective_techniques, aggressiveness, area_control, tie_break, even",
    "confidence": "Güven düzeyi: very_close, low, medium, high",
    "p_red": "Monte Carlo: panelin raundu kırmızıya verme olasılığı",
    "p_blue": "Monte Carlo: panelin raundu maviye verme olasılığı",
    "data_grade": "Veri kalitesi rozeti: good (İyi), fair (Orta), poor (Düşük)",
    "measured_share": "İki dövüşçünün birlikte ölçüldüğü dövüş süresi payı",
    "unknown_share": "Grappling durumu bilinmeyen süre payı",
}
_ROUND_SIDE: dict[str, str] = {
    "sig_landed": "Önemli isabet (tahmini)",
    "sig_attempts": "Önemli deneme",
    "head": "Önemli isabet: kafa",
    "body": "Önemli isabet: gövde",
    "leg": "Önemli isabet: bacak",
    "knockdowns": "Knockdown (olası dahil)",
    "takedowns": "Takedown",
    "takedown_attempts": "Takedown denemesi (başarılılar dahil)",
    "control_s": "Yer kontrolü, saniye (tahmini)",
    "active_control_s": "Aktif kontrol, saniye (tahmini)",
    "submission_attempts": "Olası submission girişimi",
}
for _side, _label in (("red", "Kırmızı"), ("blue", "Mavi")):
    for _name, _meaning in _ROUND_SIDE.items():
        ROUND_CSV_COLUMNS[f"{_side}_{_name}"] = f"{_label} köşe: {_meaning}"
ROUND_CSV_COLUMNS["unattributed_events"] = "Kime ait belirsiz olaylar (hiçbir köşenin sayımına girmez)"
