"""The weight search, leaving one bout out (v2 Bölüm 6.3, `python -m fight_analyzer.eval tune`).

Read from the golden fixtures (the analyses as the engine reads them) and the calibration files
(the official ending, deductions and cards), so it runs without the data dir. Only verified files
count; `--include-unverified` makes a trial that never proposes a file.

Candidates: the base weights with w2, w3 (w1 = 1, the order w1 > w2 > w3 kept: every candidate is
built with Weights.model_validate, so the weights file's rules hold for each), the cumulative damage
scale and, only with enough official 10-8 rounds, the significant-damage thresholds and the 10-8
margin. The 10-8 rules themselves are code and never searched. The score of a candidate on a set of
bouts: rounds whose AI panel winner is the official majority's (before deductions); then single
official cards that agree; a candidate that lowers the 10-8 F1 of the current weights is refused;
ties go to the values closest to the current ones.

Each bout is left out once: the values are chosen on the others and judged on it. A new weights file
is proposed (calibration/reports/proposed-<version>.json; making it the default is a separate,
approved step) only when the approved thresholds hold (config.EvalSettings): enough decisions and
carded rounds, at least `min_gain_rounds` more rounds agreeing left out, and no lower 10-8 F1.
"""

from __future__ import annotations

import math
import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from pydantic import ValidationError

from fight_analyzer import features as features_mod
from fight_analyzer.config import EvalSettings, FeatureSettings
from fight_analyzer.contracts import ConfidenceCap, Corner
from fight_analyzer.contracts.calibration import (
    CalibrationFight,
    CaseFixture,
    HighGate,
    OfficialMethod,
    TuneFold,
    TuneReport,
)
from fight_analyzer.judging.engine import ENGINE_VERSION, Case, judge
from fight_analyzer.judging.weights import Weights

from . import EVAL_VERSION, compare, dataset, fixtures, metrics

Params = dict[str, float]


@dataclass(frozen=True)
class Score:
    """A candidate on one bout or a set of bouts."""

    agree: int = 0  # rounds whose AI winner is the official majority's
    rounds: int = 0  # rounds with an official majority winner
    cards_agree: int = 0  # official cards whose winner is the AI's
    cards: int = 0
    te_tp: int = 0  # 10-8 (or wider) by most officials and by most AI judges
    te_fp: int = 0
    te_fn: int = 0

    def __add__(self, o: Score) -> Score:
        return Score(*(a + b for a, b in zip(self.astuple(), o.astuple())))

    def astuple(self) -> tuple[int, ...]:
        return (self.agree, self.rounds, self.cards_agree, self.cards, self.te_tp, self.te_fp, self.te_fn)

    @property
    def f1(self) -> float | None:
        """10-8 F1; None with no 10-8 on either side."""
        d = 2 * self.te_tp + self.te_fp + self.te_fn
        return None if d == 0 else 2 * self.te_tp / d


@dataclass(frozen=True)
class Bout:
    fight: CalibrationFight
    fixture: CaseFixture
    case: Case
    swapped: bool  # matched again from the fixture's analysis names and the file as it is now


@dataclass(frozen=True)
class Candidate:
    params: Params
    weights: Weights | None  # None: the weights file's rules refuse it
    distance: float  # from the current values (log ratios)


@dataclass
class Selection:
    folds: list[tuple[int, int]] = field(default_factory=list)  # (bout, chosen candidate) per left-out bout
    best: int = 0


# ---- scoring -------------------------------------------------------------------------------------------------------


def score(bout: Bout, result) -> Score:
    """The rounds the official judges scored and the AI judged, before the deductions."""
    stop = compare.stopped_round(bout.fight)
    s = Score()
    for judged in result.rounds:
        n = judged.index
        if stop is not None and n >= stop:
            continue
        off = compare.official_cards(bout.fight, n)
        ai = compare.ai_pairs(judged, bout.swapped)
        if not off or not ai:
            continue
        ow, aw = metrics.round_winner(off), metrics.round_winner(ai)
        ote, ate = bool(metrics.ten_eight(off)), bool(metrics.ten_eight(ai))
        s += Score(agree=int(ow is not None and aw == ow), rounds=int(ow is not None),
                   cards_agree=sum(metrics.corner_of(c) == aw for c in off), cards=len(off),
                   te_tp=int(ote and ate), te_fp=int(ate and not ote), te_fn=int(ote and not ate))
    return s


def total(table: Sequence[Sequence[Score]], cand: int, bouts: Sequence[int]) -> Score:
    out = Score()
    for b in bouts:
        out += table[cand][b]
    return out


def ten_eight_worse(t: Score, cur: Score) -> bool:
    """A lower 10-8 F1 than the current weights; with no 10-8 anywhere for them (F1 undefined), any 10-8
    the officials did not give."""
    if cur.f1 is None:
        return t.te_fp > cur.te_fp
    return (t.f1 or 0.0) < cur.f1


def choose(table: Sequence[Sequence[Score]], valid: Sequence[int], bouts: Sequence[int], current: int,
           distance: Sequence[float]) -> int:
    """The best candidate on these bouts: most rounds agreeing, then most cards agreeing, then the
    closest to the current values; never one whose 10-8 calls are worse than the current weights'."""
    cur = total(table, current, bouts)
    best, key = current, None
    for i in valid:
        t = total(table, i, bouts)
        if ten_eight_worse(t, cur):
            continue
        k = (t.agree, t.cards_agree, -distance[i])
        if key is None or k > key:
            best, key = i, k
    return best


def select(table: Sequence[Sequence[Score]], valid: Sequence[int], current: int,
           distance: Sequence[float]) -> Selection:
    """Leave each bout out once; then the best on all of them."""
    everything = list(range(len(table[current])))
    sel = Selection()
    for b in everything:
        sel.folds.append((b, choose(table, valid, [x for x in everything if x != b], current, distance)))
    sel.best = choose(table, valid, everything, current, distance)
    return sel


# ---- candidates ----------------------------------------------------------------------------------------------------


def candidates(base: Weights, s: EvalSettings, ten_eight: bool) -> list[Candidate]:
    """The grid around the base weights (the first candidate is the current values)."""
    w1 = base.effectiveness.w1
    current: Params = {"effectiveness.w2": base.effectiveness.w2 / w1, "effectiveness.w3": base.effectiveness.w3 / w1,
                       "strikes.cumulative_scale": base.strikes.cumulative_scale}
    grids: dict[str, Sequence[float]] = {"effectiveness.w2": s.tune_w2, "effectiveness.w3": s.tune_w3,
                                         "strikes.cumulative_scale": s.tune_cumulative_scale}
    if ten_eight:
        current |= {"ten_eight.scale": 1.0, "ten_eight.damage_margin": base.ten_eight.damage_margin}
        grids |= {"ten_eight.scale": s.tune_ten_eight_scale, "ten_eight.damage_margin": s.tune_damage_margin}
    combos: list[Params] = [{}]
    for name, values in grids.items():
        combos = [c | {name: v} for c in combos for v in sorted(set(values) | {round(current[name], 6)})]
    combos.sort(key=lambda c: c != {k: round(v, 6) for k, v in current.items()})  # the current values first
    out = []
    for params in combos:
        dist = sum(abs(math.log(params[k] / current[k])) for k in params if current[k] > 0)
        out.append(Candidate(params=params, weights=weights_with(base, params, s.tune_samples), distance=dist))
    return out


def weights_with(base: Weights, params: Params, samples: int | None = None) -> Weights | None:
    """The base weights with these values (None: the weights file's rules refuse them)."""
    doc = base.model_dump(mode="json")
    w1 = doc["effectiveness"]["w1"]
    doc["effectiveness"]["w2"] = round(params["effectiveness.w2"] * w1, 6)
    doc["effectiveness"]["w3"] = round(params["effectiveness.w3"] * w1, 6)
    doc["strikes"]["cumulative_scale"] = params["strikes.cumulative_scale"]
    if "ten_eight.scale" in params:
        doc["ten_eight"]["immediate"] = round(base.ten_eight.immediate * params["ten_eight.scale"], 6)
        doc["ten_eight"]["cumulative"] = round(base.ten_eight.cumulative * params["ten_eight.scale"], 6)
        doc["ten_eight"]["damage_margin"] = params["ten_eight.damage_margin"]
    if samples is not None:
        doc["monte_carlo"]["samples"] = samples
    try:
        return Weights.model_validate(doc)
    except ValidationError:
        return None


def next_version(version: str) -> str:
    """abc_2025_v1 -> abc_2025_v2."""
    m = re.fullmatch(r"(.*_v)(\d+)", version)
    return f"{m.group(1)}{int(m.group(2)) + 1}" if m else f"{version}_v2"


# ---- the search ----------------------------------------------------------------------------------------------------


def bouts_of(root: Path, include_unverified: bool, directory: Path = fixtures.FIXTURE_DIR
             ) -> tuple[list[Bout], list[str]]:
    """The calibration bouts the search may use (verified, with a fixture), and why the others are left out.
    The official ending and deductions come from the calibration file, the analysis from its fixture."""
    fights, problems = dataset.load_fights(root)
    bouts, skipped = [], list(problems)
    again = "python -m fight_analyzer.eval fixtures"
    for fight in fights:
        if not fight.verified and not include_unverified:
            skipped.append(f"{fight.id}: doğrulanmamış (verified: false)")
            continue
        try:
            fx = fixtures.load_case(fight.id, directory)
        except (ValidationError, ValueError, OSError):
            skipped.append(f"{fight.id}: fixture okunamadı ({again})")
            continue
        if fx is None:
            skipped.append(f"{fight.id}: fixture yok ({again})")
            continue
        if fx.features_version != features_mod.FEATURES_VERSION:
            skipped.append(f"{fight.id}: fixture eski (özellik sürümü {fx.features_version}, şimdiki "
                           f"{features_mod.FEATURES_VERSION}; {again})")
            continue
        if fight.job is not None and fight.job != fx.job_id:
            skipped.append(f"{fight.id}: fixture başka bir analizden ({fx.job_id[:8]}; {again})")
            continue
        try:  # the file's corners may have been corrected since the fixture was written
            swapped = dataset.swapped_by_names(fight, fx.analysis_red, fx.analysis_blue)
        except dataset.EvalError as e:
            skipped.append(f"{fight.id}: {e}")
            continue
        setup = dataset.official_setup(fight, swapped)
        bout = fx.bout.model_copy(update={"scheduled_rounds": fight.scheduled_rounds,
                                          "round_length_s": fight.round_length_s})
        case = fixtures.case_of(fx, ending=setup.ending, deductions=setup.deductions, bout=bout)
        bouts.append(Bout(fight=fight, fixture=fx, case=case, swapped=swapped))
    return bouts, skipped


def decision_with_cards(fight: CalibrationFight) -> bool:
    """A decision whose official cards were published (user decision, 20 Dec 2026: only these count)."""
    o = fight.official
    return o.method == OfficialMethod.decision and any(card.pairs() for card in o.judges)


def uncapped(caps) -> bool:
    """No cap holds the round's level down except 'Yüksek' being off (max_level): a round that could
    show 'Yüksek' (user decision, 20 Dec 2026: only these count for the gate)."""
    return all(cap == ConfidenceCap.max_level for cap in caps)


def high_gate(bouts: Sequence[Bout], base: Weights, f: FeatureSettings, s: EvalSettings) -> HighGate:
    """Rounds the current weights give with at least the 'high' probability and no cap on their level,
    and how often the AI winner was the official one."""
    threshold = base.confidence.high
    hits = n = 0
    for bout in bouts:
        res = judge(bout.case, base, f)
        stop = compare.stopped_round(bout.fight)
        for judged in res.rounds:
            if (stop is not None and judged.index >= stop) or judged.confidence is None:
                continue
            off = metrics.round_winner(compare.official_cards(bout.fight, judged.index))
            ai = metrics.round_winner(compare.ai_pairs(judged, bout.swapped))
            if off is None or ai is None:
                continue
            c = judged.confidence
            if not uncapped(c.caps):
                continue
            p_red, p_blue = (c.p_blue, c.p_red) if bout.swapped else (c.p_red, c.p_blue)
            if (p_red if ai == Corner.red else p_blue) >= threshold:
                n += 1
                hits += ai == off
    rounds = metrics.proportion(hits, n, s.indicative_n)
    return HighGate(threshold=threshold, rounds=rounds, min_rounds=s.high_min_rounds, min_accuracy=s.high_min_accuracy,
                    passes=n >= s.high_min_rounds and (rounds.value or 0.0) >= s.high_min_accuracy)


def run(root: Path, base: Weights, f: FeatureSettings, s: EvalSettings, *, include_unverified: bool = False,
        directory: Path = fixtures.FIXTURE_DIR) -> tuple[TuneReport, Weights | None]:
    """The search and its report; the proposed weights when every threshold holds."""
    bouts, skipped = bouts_of(root, include_unverified, directory)
    plain = sum((score(b, judge(b.case, base, f)) for b in bouts), Score())  # the current weights
    te_rounds = plain.te_tp + plain.te_fn
    search_te = te_rounds >= s.min_ten_eight_rounds
    cands = candidates(base, s, search_te)
    valid = [i for i, c in enumerate(cands) if c.weights is not None]
    table = [[score(b, judge(b.case, c.weights, f)) for b in bouts] if c.weights is not None else
             [Score() for _ in bouts] for c in cands]
    current = 0  # the current values are the first candidate (always valid: they are the base weights)
    sel = select(table, valid, current, [c.distance for c in cands]) if bouts else Selection()
    folds, held_t, held_c = [], Score(), Score()
    for b, chosen in sel.folds:
        t, c = table[chosen][b], table[current][b]
        held_t, held_c = held_t + t, held_c + c
        folds.append(TuneFold(fight=bouts[b].fight.id, chosen=_shown(cands[chosen].params), rounds=t.rounds,
                              tuned=t.agree, current=c.agree))
    everything = list(range(len(bouts)))
    best = cands[sel.best] if bouts else cands[current]
    best_score = total(table, sel.best, everything) if bouts else Score()
    decisions = sum(decision_with_cards(b.fight) for b in bouts)
    gain = held_t.agree - held_c.agree
    blocked = blocked_by(s, include_unverified=include_unverified, decisions=decisions, card_rounds=plain.rounds,
                         tuned=held_t, current=held_c, same=sel.best == current)
    proposal = None
    proposed = None
    if not blocked:
        proposed = proposal_weights(base, best.params, len(bouts), held_t, held_c)
        proposal = f"proposed-{proposed.version}.json"
    n = s.indicative_n
    rep = TuneReport(
        eval_version=EVAL_VERSION, ruleset=base.ruleset, engine_version=ENGINE_VERSION,
        base_weights_version=base.version, dry_run=include_unverified, fights=[b.fight.id for b in bouts],
        skipped=skipped, decision_fights=decisions, card_rounds=plain.rounds, ten_eight_rounds=te_rounds,
        grid={k: sorted({c.params[k] for c in cands}) for k in cands[0].params}, candidates=len(cands),
        invalid=len(cands) - len(valid), ten_eight_searched=search_te,
        current=metrics.proportion(plain.agree, plain.rounds, n), best=_shown(best.params),
        best_score=metrics.proportion(best_score.agree, best_score.rounds, n), folds=folds,
        heldout_tuned=metrics.proportion(held_t.agree, held_t.rounds, n),
        heldout_current=metrics.proportion(held_c.agree, held_c.rounds, n), gain_rounds=gain,
        ten_eight_f1_current=metrics.rounded(held_c.f1), ten_eight_f1_tuned=metrics.rounded(held_t.f1),
        blocked=blocked, proposal=proposal, high=high_gate(bouts, base, f, s))
    return rep, proposed


def blocked_by(s: EvalSettings, *, include_unverified: bool, decisions: int, card_rounds: int, tuned: Score,
               current: Score, same: bool) -> list[str]:
    """Why no weights file is proposed, by the approved thresholds (empty: one is). `tuned` and
    `current`: the bouts left out, with the values chosen on the others and with the current weights."""
    out = []
    if include_unverified:
        out.append("Doğrulanmamış dosyalarla deneme (--include-unverified): öneri yazılmaz.")
    if decisions < s.min_decision_fights:
        out.append(f"Resmi kartı olan kararla biten maç {decisions}; en az {s.min_decision_fights} gerekli.")
    if card_rounds < s.min_card_rounds:
        out.append(f"Resmi kazananı olan kartlı raunt {card_rounds}; en az {s.min_card_rounds} gerekli.")
    gain = tuned.agree - current.agree
    if gain < s.min_gain_rounds:
        out.append(f"Dışarıda bırakılan maçlarda kazanç {gain} raunt; en az {s.min_gain_rounds} gerekli.")
    if ten_eight_worse(tuned, current):
        out.append("Dışarıda bırakılan maçlarda 10-8 kararları kötüleşti (F1 düştü ya da resmi kartlarda olmayan "
                   "10-8 geldi).")
    if same:
        out.append("En iyi değerler şimdiki ağırlıklarla aynı.")
    return out


def _shown(params: Params) -> Params:
    return {k: round(v, 4) for k, v in params.items()}


def proposal_weights(base: Weights, params: Params, bouts: int, tuned: Score, current: Score) -> Weights:
    proposed = weights_with(base, params)
    assert proposed is not None  # a valid candidate
    return proposed.model_copy(update={
        "version": next_version(base.version),
        "note": (f"Calibrated in v2 Bölüm 6 from {base.version}: leave-one-fight-out over {bouts} verified bouts, "
                 f"{tuned.agree}/{tuned.rounds} rounds agreeing with the official majority left out "
                 f"({current.agree}/{current.rounds} with {base.version}). The order w1 > w2 > w3 and the 10-8 rules "
                 "are unchanged. A proposal: it becomes the default only with the user's approval.")})
