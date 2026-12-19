"""One bout against its official numbers: round by round (detection, the cards, the confidence)
and the outcome. Everything is given in the calibration file's corners.
"""

from __future__ import annotations

from fight_analyzer.config import EvalSettings, FeatureSettings
from fight_analyzer.contracts import Corner, DamageType, DecisionType, JudgedRound, OutcomeType
from fight_analyzer.contracts.calibration import (
    FINISH_METHODS,
    CalibrationFight,
    DetectedRoundNumbers,
    FighterRoundEval,
    FightEval,
    MediaRound,
    OfficialMethod,
    OfficialRoundNumbers,
    OutcomeEval,
    Pair,
    RoundEval,
    RoundStats,
    clock_s,
    ratio,
)
from fight_analyzer.judging import outcome as outcome_mod
from fight_analyzer.judging import round_input, rules
from fight_analyzer.judging.engine import RoundSlot
from fight_analyzer.judging.round_input import ItemKind
from fight_analyzer.judging.weights import Weights

from . import metrics
from .dataset import Evaluated, file_corner, job_index

CLOSE_TYPES = frozenset({DecisionType.split, DecisionType.majority, DecisionType.unanimous_draw,
                         DecisionType.majority_draw, DecisionType.split_draw})


def _pair(p: tuple[int, int], swapped: bool) -> tuple[int, int]:
    """An analysis score pair in the file's corners."""
    return (p[1], p[0]) if swapped else p


def stopped_round(fight: CalibrationFight) -> int | None:
    """The round the official cards leave out: the one a finish or a no contest stopped the bout
    in (a technical decision scores it)."""
    o = fight.official
    if o.round is None:
        return None
    if o.method in FINISH_METHODS or o.method == OfficialMethod.no_contest:
        return o.round
    if o.method == OfficialMethod.accidental_foul and o.decision_type is None:
        return o.round
    return None


def official_cards(fight: CalibrationFight, n: int) -> list[tuple[int, int]]:
    """Each official judge's score of round n before the deductions (empty: not published)."""
    return [fight.official.raw(card)[n] for card in fight.official.judges if n in fight.official.raw(card)]


def ai_pairs(judged: JudgedRound, swapped: bool) -> list[tuple[int, int]]:
    """The AI judges' scores of a round before the deductions, in the file's corners."""
    return [_pair(p, swapped) for p in metrics.ai_cards(judged)]


def _official_numbers(stats: RoundStats | None, corner: Corner) -> OfficialRoundNumbers | None:
    if stats is None:
        return None
    s = stats.red if corner == Corner.red else stats.blue
    sig, td = ratio(s.sig), ratio(s.td)
    return OfficialRoundNumbers(sig_landed=sig[0], sig_attempts=sig[1], kd=s.kd, td_landed=td[0], td_attempts=td[1],
                                ctrl_s=clock_s(s.ctrl), sub_att=s.sub_att)


def _detected(slot: RoundSlot, ri: round_input.RoundInput, k: int, w: Weights) -> tuple[DetectedRoundNumbers, float | None]:
    """The analysis' numbers of fighter k (0: the analysis' red) and his catch estimate."""
    f = slot.features.fighters[k]
    expected = 0.0
    kd_significant = 0
    for item in ri.items:
        if item.kind == ItemKind.strike and item.significant:
            base = item.p_include * item.p_land
            expected += base * (item.p_owner if item.fighter == k else 1.0 - item.p_owner)
        if item.damage_type == DamageType.knockdown and item.qualifies and item.fighter == k:
            kd_significant += 1
    g = f.grappling
    numbers = DetectedRoundNumbers(
        sig_landed=f.strikes.significant_landed, sig_attempts=f.strikes.significant_attempts,
        expected_landed=round(expected, 3), kd=f.strikes.knockdowns, kd_significant=kd_significant,
        td_landed=g.takedowns, td_attempts=g.takedown_attempts, control_s=round(g.control_s, 2),
        clinch_control_s=round(g.clinch_control_s, 2), sub_att=len(g.submission_attempts))
    return numbers, rules.catch_estimate(ri.fighters[k], w)


def _stopped(ev: Evaluated) -> int | None:
    """The round the AI result leaves off the cards (the application's stoppage rule)."""
    stop = outcome_mod.stoppage(ev.result)
    return stop.round if stop is not None else None


def round_eval(ev: Evaluated, n: int, s: EvalSettings, f: FeatureSettings) -> RoundEval:
    fight, w, swapped = ev.fight, ev.weights, ev.swapped
    stats = next((x for x in fight.stats if x.round == n), None)
    slot = next((x for x in ev.case.rounds if x.segment.index == n), None)
    judged: JudgedRound | None = next((r for r in ev.result.rounds if r.index == n), None)
    stop = stopped_round(fight)
    engine_stop = _stopped(ev)
    official_s = fight.round_s(n)
    ri = round_input.build(ev.case.inp, slot.features, w, f, partial=slot.segment.partial) if slot else None

    fighters: list[FighterRoundEval] = []
    for corner, name in ((Corner.red, fight.red), (Corner.blue, fight.blue)):
        off = _official_numbers(stats, corner)
        if off is None:
            continue
        det, catch = (None, None)
        if slot is not None and ri is not None:
            det, catch = _detected(slot, ri, job_index(corner, swapped), w)
        implied = None
        if det is not None and catch and off.sig_landed >= s.catch_min_landed:
            implied = metrics.rounded(det.expected_landed / off.sig_landed / catch)
        fighters.append(FighterRoundEval(corner=corner, name=name, official=off, detected=det,
                                         catch_estimate=metrics.rounded(catch), implied_base_catch=implied))

    cards = official_cards(fight, n)
    ai = ai_pairs(judged, swapped) if judged is not None else []
    conf = judged.confidence if judged is not None else None
    p_red = p_blue = None
    if conf is not None:
        p_red, p_blue = (conf.p_blue, conf.p_red) if swapped else (conf.p_red, conf.p_blue)
    media = [MediaRound(source=m.source, name=m.name, score=Pair(red=m.pairs()[n][0], blue=m.pairs()[n][1]))
             for m in fight.media if n in m.pairs()]
    fight_s = slot.features.fight_s if slot is not None else None
    dq = judged.data_quality if judged is not None else None
    return RoundEval(
        round=n, in_analysis=slot is not None, source=slot.segment.source.value if slot is not None else None,
        official_s=official_s, fight_s=metrics.rounded(fight_s, 2),
        coverage=metrics.rounded(fight_s / official_s, 3) if fight_s is not None and official_s > 0 else None,
        measured_share=metrics.rounded(dq.measured_share, 3) if dq is not None else None,
        unattributed_events=slot.features.unattributed.events if slot is not None else None,
        status=judged.status if judged is not None else None,
        unmeasured=judged.unmeasured if judged is not None else None,
        stopped=stop is not None and n >= stop,
        compared=judged is not None and metrics.compared(judged, engine_stop), fighters=fighters,
        official_cards=[Pair(red=a, blue=b) for a, b in cards],
        official_winner=metrics.round_winner(cards), official_ten_eight=metrics.ten_eight(cards),
        ai_cards=[Pair(red=a, blue=b) for a, b in ai], ai_winner=metrics.round_winner(ai),
        ai_ten_eight=metrics.ten_eight(ai), p_red=metrics.rounded(p_red), p_blue=metrics.rounded(p_blue),
        p_ten_eight=metrics.rounded(conf.p_ten_eight) if conf is not None else None,
        level=conf.level if conf is not None else None, media=media)


def _ai_method(ev: Evaluated) -> str | None:
    out, sug = ev.found.outcome, ev.found.finish_suggestion
    if out.type == OutcomeType.finish:
        if out.method is not None:
            return metrics.method_group(out.method)
        return sug.method.value if sug is not None and sug.method.value != "unknown" else None
    return {OutcomeType.decision: "decision", OutcomeType.technical_decision: "technical", OutcomeType.dq: "dq",
            OutcomeType.no_contest: "no_contest"}.get(out.type)


def gave_result(out) -> bool:
    """The AI named a result: not withheld ('Kesin tahmin yok'), not an incomplete recording, and not a
    finish without its winner (the browser's agreement(): `decided`)."""
    return not out.withheld and out.type != OutcomeType.incomplete and not (
        out.type == OutcomeType.finish and out.winner is None)


def elapsed_s(rnd: int | None, time_s: float | None, round_length_s: float) -> float | None:
    """Bout time at a round's time (the rests not counted): finishes in different rounds compare too."""
    if rnd is None or time_s is None:
        return None
    return (rnd - 1) * round_length_s + time_s


def outcome_eval(ev: Evaluated) -> OutcomeEval:
    fight, swapped = ev.fight, ev.swapped
    o = fight.official
    out, sug = ev.found.outcome, ev.found.finish_suggestion
    gives = gave_result(out)
    winner = file_corner(out.winner, swapped)
    method = _ai_method(ev) if gives else None
    finish = o.method in FINISH_METHODS
    off_time = o.time_s()
    ai_at = elapsed_s(out.round, out.time_s, fight.round_length_s)
    off_at = elapsed_s(o.round, off_time, fight.round_length_s)
    time_error = abs(ai_at - off_at) if finish and ai_at is not None and off_at is not None else None
    decision = o.method == OfficialMethod.decision
    technical = o.method == OfficialMethod.accidental_foul and o.decision_type is not None
    cards = ev.result.outcome
    by_cards = decision or technical
    cards_winner = file_corner(cards.winner, swapped) if by_cards else None
    return OutcomeEval(
        official_method=o.method, official_winner=o.winner, official_round=o.round, official_time_s=off_time,
        official_decision_type=o.decision_type, ai_type=out.type, ai_winner=winner, ai_method=method,
        ai_round=out.round, ai_time_s=metrics.rounded(out.time_s, 2), ai_decision_type=out.decision_type,
        withheld=out.withheld, suggestion_confidence=sug.confidence if sug is not None else None,
        winner_same=gives and winner == o.winner,
        method_same=method is not None and method == metrics.method_group(o.method),
        round_same=(out.round == o.round) if finish else None,
        time_error_s=metrics.rounded(time_error, 2),
        decision_type_same=(gives and out.type == OutcomeType.decision and out.decision_type == o.decision_type)
        if decision else None,
        cards_winner=cards_winner, cards_decision_type=cards.decision_type if by_cards else None,
        cards_same=(gave_result(cards) and cards_winner == o.winner) if by_cards else None)


def profile(fight: CalibrationFight, rounds: list[RoundEval], s: EvalSettings) -> list[str]:
    o = fight.official
    tags = ["finish" if o.method in FINISH_METHODS else o.method.value]
    split_round = any(len({metrics.corner_of((c.red, c.blue)) for c in r.official_cards}) > 1
                      for r in rounds if r.official_cards)
    if o.decision_type in CLOSE_TYPES or split_round:
        tags.append("close")
    official_s = sum(fight.round_s(s_.round) for s_ in fight.stats)
    ctrl = sum((fr.official.ctrl_s or 0.0) for r in rounds for fr in r.fighters)
    tds = [sum(fr.official.td_landed for r in rounds for fr in r.fighters if fr.corner == c)
           for c in (Corner.red, Corner.blue)]
    grappling = (official_s > 0 and ctrl / official_s >= s.grappling_control_share) or max(tds) >= s.grappling_takedowns
    tags.append("grappling" if grappling else "striking")
    return tags


def fight_eval(ev: Evaluated, s: EvalSettings, f: FeatureSettings) -> FightEval:
    fight = ev.fight
    numbers = sorted({st.round for st in fight.stats} | {slot.segment.index for slot in ev.case.rounds
                                                         if slot.segment.index <= fight.last_round()})
    rounds = [round_eval(ev, n, s, f) for n in numbers]
    notes = list(ev.notes)
    if not fight.verified:
        notes.insert(0, "Doğrulanmamış veri (verified: false): resmi kaynakla karşılaştırılmadı.")
    if ev.swapped:
        notes.append("Analizde köşeler ters (dosyanın kırmızısı analizde mavi); karşılaştırma dosyanın köşeleriyle.")
    for r in rounds:
        if not r.in_analysis:
            notes.append(f"R{r.round} analizde yok (raunt sınırı girilmemiş ya da kayıtta yok).")
        elif r.coverage is not None and r.coverage < s.coverage_note:
            notes.append(f"R{r.round}: analizde resmi sürenin %{round(r.coverage * 100)}'i var "
                         f"({r.fight_s:g} / {r.official_s:g} sn); sayılar ölçeklenmedi.")
    notes += _app_official_notes(ev)
    return FightEval(id=fight.id, event=fight.event, date=fight.date, verified=fight.verified,
                     job_id=ev.job.job_id, red=fight.red, blue=fight.blue, corners_swapped=ev.swapped,
                     corrections=ev.corrections, profile=profile(fight, rounds, s), rounds=rounds,
                     outcome=outcome_eval(ev), notes=notes)


def _app_official_notes(ev: Evaluated) -> list[str]:
    """The official result entered in the application, when it disagrees with the file."""
    app = ev.job.official
    if app is None:
        return []
    o = ev.fight.official
    problems = []
    if metrics.method_group(app.method) != metrics.method_group(o.method):
        problems.append(f"yöntem {app.method.value} / {o.method.value}")
    app_winner = None if app.winner is None else file_corner(
        Corner.red if app.winner.value == "fighter_a" else Corner.blue, ev.swapped)
    if app_winner != o.winner:
        problems.append("kazanan")
    if app.round != o.round and o.method != OfficialMethod.decision:
        problems.append(f"raunt {app.round} / {o.round}")
    if not problems:
        return []
    return ["Uygulamaya girilen Resmi sonuç dosyayla çelişiyor (" + ", ".join(problems) + "); dosya kullanıldı."]
