"""The evaluation's arithmetic: proportions with their Wilson intervals, errors and correlations,
counted events, round winners from a set of cards, method groups and the reliability bins. Pure
functions, no I/O.

The official round winner is the majority of the judges who scored the round (the browser's
model/official.ts officialRound does the same; shared/fixtures/official-agreement.json checks
both). Scores are compared before the referee's deductions: who won the round on the criteria.
"""

from __future__ import annotations

import math
import statistics
from collections import Counter
from collections.abc import Iterable, Sequence

from fight_analyzer.contracts import ConfidenceBand, Corner, FinishMethod, JudgedRound, RoundStatus
from fight_analyzer.contracts.calibration import (
    Counted,
    Errors,
    OfficialMethod,
    Proportion,
    ReliabilityBin,
)

Z95 = 1.959963984540054
DIGITS = 4

ScorePair = tuple[int, int]


def rounded(x: float | None, digits: int = DIGITS) -> float | None:
    return None if x is None else round(float(x), digits)


def wilson(k: int, n: int) -> tuple[float | None, float | None]:
    """Wilson score interval (95 %) of k successes in n: deterministic, sensible at small n."""
    if n <= 0:
        return None, None
    p = k / n
    z2 = Z95 * Z95
    denom = 1.0 + z2 / n
    centre = (p + z2 / (2 * n)) / denom
    half = Z95 * math.sqrt(p * (1.0 - p) / n + z2 / (4 * n * n)) / denom
    low = 0.0 if k == 0 else max(0.0, centre - half)  # exactly, not a rounding error away from it
    high = 1.0 if k == n else min(1.0, centre + half)
    return low, high


def proportion(k: int, n: int, indicative_n: int) -> Proportion:
    low, high = wilson(k, n)
    return Proportion(k=k, n=n, value=rounded(k / n) if n else None, low=rounded(low), high=rounded(high),
                      indicative=n < indicative_n)


def correlation(xs: Sequence[float], ys: Sequence[float], method: str) -> float | None:
    """Pearson ('linear') or Spearman ('ranked'); None with fewer than 3 points or a constant side."""
    if len(xs) < 3:
        return None
    try:
        return rounded(statistics.correlation(list(xs), list(ys), method=method))
    except statistics.StatisticsError:
        return None


def errors(pairs: Sequence[tuple[float, float]], indicative_n: int) -> Errors:
    """(detected, official) pairs."""
    n = len(pairs)
    det = [d for d, _ in pairs]
    off = [o for _, o in pairs]
    diff = [d - o for d, o in pairs]
    return Errors(n=n, detected=round(sum(det), 3), official=round(sum(off), 3),
                  mae=rounded(sum(abs(x) for x in diff) / n) if n else None,
                  bias=rounded(sum(diff) / n) if n else None,
                  pearson=correlation(det, off, "linear"), spearman=correlation(det, off, "ranked"),
                  indicative=n < indicative_n)


def counted(pairs: Sequence[tuple[int, int]], indicative_n: int) -> Counted:
    """(detected, official) counts per fighter-round; a detection matches an official event of the
    same fighter in the same round (min of the two)."""
    det = sum(d for d, _ in pairs)
    off = sum(o for _, o in pairs)
    matched = sum(min(d, o) for d, o in pairs)
    return Counted(official=off, detected=det, matched=matched, precision=proportion(matched, det, indicative_n),
                   recall=proportion(matched, off, indicative_n))


# ---- cards -------------------------------------------------------------------------------------------------------


def corner_of(pair: ScorePair) -> Corner | None:
    red, blue = pair
    return None if red == blue else Corner.red if red > blue else Corner.blue


def majority[T](votes: Sequence[T]) -> T | None:
    """The value more than half of the votes give (None: no majority, or no votes)."""
    for value, count in Counter(votes).most_common():
        if count * 2 > len(votes):
            return value
    return None


def round_winner(cards: Sequence[ScorePair]) -> Corner | None:
    """The winner most of the judges gave the round (None: even, no majority, or no cards)."""
    return majority([corner_of(p) for p in cards])


def ten_eight(cards: Sequence[ScorePair]) -> bool | None:
    """Most of the judges scored the round 10-8 or wider (None without cards); as the engine's
    Monte Carlo counts it (montecarlo.RoundDraws.ten_eight)."""
    if not cards:
        return None
    return sum(abs(a - b) >= 2 for a, b in cards) * 2 > len(cards)


def panel_score(cards: Sequence[ScorePair]) -> ScorePair | None:
    """The score most of the judges gave (None: no majority)."""
    return majority(list(cards))


def judge_share_red(cards: Sequence[ScorePair]) -> float | None:
    """Share of the judges who gave red the round (an even round counts half)."""
    if not cards:
        return None
    return sum(1.0 if a > b else 0.5 if a == b else 0.0 for a, b in cards) / len(cards)


def ai_cards(r: JudgedRound) -> list[ScorePair]:
    """The AI judges' scores of a round before the deductions (empty: not scored)."""
    if r.status in (RoundStatus.no_data, RoundStatus.excluded):
        return []
    return [(j.red + j.deducted_red, j.blue + j.deducted_blue) for j in r.judges
            if j.red is not None and j.blue is not None]


def compared(r: JudgedRound, stopped_round: int | None) -> bool:
    """The AI scored the round and it can stand beside official cards: scored, measured
    ('Ölçülemedi' rounds are not compared), and before a stoppage. The browser's agreement()
    (model/official.ts, roundCell kind 'score') takes the same rounds."""
    if stopped_round is not None and r.index >= stopped_round:
        return False
    if r.status in (RoundStatus.no_data, RoundStatus.excluded) or not r.judges or r.unmeasured:
        return False
    return r.red is not None and r.blue is not None


# ---- methods ---------------------------------------------------------------------------------------------------

METHOD_GROUPS = {
    FinishMethod.ko: "ko_tko", FinishMethod.tko: "ko_tko", FinishMethod.ko_tko: "ko_tko",
    FinishMethod.referee_stoppage: "ko_tko", FinishMethod.submission: "submission",
    FinishMethod.decision: "decision", FinishMethod.disqualification: "dq", FinishMethod.no_contest: "no_contest",
    FinishMethod.accidental_foul: "technical",
}


def method_group(m: FinishMethod | OfficialMethod) -> str | None:
    """The browser's methodGroup (model/official.ts): KO, TKO and stoppages are one group."""
    return METHOD_GROUPS.get(FinishMethod(m.value))


# ---- reliability -------------------------------------------------------------------------------------------------


def bin_edges(low: float, medium: float, high: float) -> list[tuple[ConfidenceBand, float, float]]:
    """The confidence levels' bands of the weights file (levels.band)."""
    return [(ConfidenceBand.very_close, 0.0, low), (ConfidenceBand.low, low, medium),
            (ConfidenceBand.medium, medium, high), (ConfidenceBand.high, high, 1.0)]


def reliability_bins(cases: Iterable[tuple[float, bool]], edges: Sequence[tuple[ConfidenceBand, float, float]],
                     indicative_n: int) -> list[ReliabilityBin]:
    """(probability of the AI's winner, it was the official winner) into the level bands."""
    rows = list(cases)
    out = []
    for k, (level, low, high) in enumerate(edges):
        last = k == len(edges) - 1
        inside = [(p, ok) for p, ok in rows if low <= p < high or (last and p >= high)]
        n = len(inside)
        out.append(ReliabilityBin(level=level, low=low, high=high, n=n,
                                  mean_p=rounded(sum(p for p, _ in inside) / n) if n else None,
                                  accuracy=proportion(sum(ok for _, ok in inside), n, indicative_n)))
    return out


def brier(pairs: Sequence[tuple[float, float]]) -> float | None:
    """Mean squared difference of (probability, outcome) pairs."""
    return rounded(sum((p - y) ** 2 for p, y in pairs) / len(pairs)) if pairs else None
