"""Confidence levels: a probability becomes 'çok yakın' / düşük / orta / yüksek; caps only lower it.
'Yüksek' stays off until the Bölüm 6 validation (weights file, confidence.max_level)."""

from __future__ import annotations

from collections.abc import Iterable

from fight_analyzer.contracts import ConfidenceBand, ConfidenceCap

from .weights import Weights

ORDER = (ConfidenceBand.very_close, ConfidenceBand.low, ConfidenceBand.medium, ConfidenceBand.high)

# what each cap holds the level at
CAP_LEVEL = {
    ConfidenceCap.close: ConfidenceBand.very_close,
    ConfidenceCap.judges_split: ConfidenceBand.very_close,
    ConfidenceCap.visibility: ConfidenceBand.very_close,
    ConfidenceCap.unknown_outcomes: ConfidenceBand.very_close,
    ConfidenceCap.unattributed: ConfidenceBand.very_close,
    ConfidenceCap.close_rounds: ConfidenceBand.very_close,
    ConfidenceCap.grappling_unmeasured: ConfidenceBand.low,
    ConfidenceCap.insufficient_data: ConfidenceBand.low,
    ConfidenceCap.unmeasured: ConfidenceBand.low,
    ConfidenceCap.legacy_outcomes: ConfidenceBand.low,
    ConfidenceCap.low_data_rounds: ConfidenceBand.low,
}


def band(p: float, w: Weights) -> ConfidenceBand:
    c = w.confidence
    if p >= c.high:
        return ConfidenceBand.high
    if p >= c.medium:
        return ConfidenceBand.medium
    if p >= c.low:
        return ConfidenceBand.low
    return ConfidenceBand.very_close


def lowest(*levels: ConfidenceBand) -> ConfidenceBand:
    return min(levels, key=ORDER.index)


def level(p: float, caps: Iterable[ConfidenceCap], w: Weights) -> tuple[ConfidenceBand, list[ConfidenceCap]]:
    """The level of probability `p` under `caps`, held at most at the allowed level. Returns the
    level and the caps that apply (max_level added when it held the level down)."""
    out = band(p, w)
    applied = sorted(set(caps), key=list(ConfidenceCap).index)
    for c in applied:
        if c in CAP_LEVEL:
            out = lowest(out, CAP_LEVEL[c])
    allowed = ConfidenceBand(w.confidence.max_level)
    if ORDER.index(out) > ORDER.index(allowed):
        out = allowed
        applied.append(ConfidenceCap.max_level)
    return out, applied
