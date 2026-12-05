"""The data quality badge of a judged round (v2 Bölüm 5.5): 'İyi' / 'Orta' / 'Düşük' and why.

Shown beside the cards and never part of the score (the confidence has its own caps). It reads
what the round's data quality already carries:

- measured: fight time with both fighters measured (`measured_share`; without it the round has
  too little data, `insufficient_data`, and is 'Düşük');
- the tracking causes of both fighters (no footage, camera, overlap, image quality), the worse of
  the two per cause;
- the grappling state: mostly unknown ('grappling ölçülemedi') or the round 'Ölçülemedi'.

Thresholds: weights file, `data_quality` (and `eligibility` for too little data / 'Ölçülemedi').
The live round card has no tracking summary: its grade rests on the same shares, its reasons
lack the tracking causes.
"""

from __future__ import annotations

from fight_analyzer.contracts import DataGrade, DataIssue, DataIssueCode, QualityCause, RoundDataQuality

from .weights import Weights

CAUSES = {
    QualityCause.no_footage: DataIssueCode.no_footage,
    QualityCause.camera: DataIssueCode.camera,
    QualityCause.overlap: DataIssueCode.overlap,
    QualityCause.image: DataIssueCode.image,
}


def issues(q: RoundDataQuality, w: Weights) -> list[DataIssue]:
    """The reasons over the threshold, largest share first (ties in a fixed order)."""
    least = w.data_quality.issue_min_share
    out: list[DataIssue] = []
    m = q.measured_share
    # shares are kept to 3 decimals: compare what is reported (1 - 0.9 is 0.0999... in floats)
    if m is not None and round(1 - m, 3) >= least:
        out.append(DataIssue(code=DataIssueCode.unmeasured_time, share=round(1 - m, 3)))
    for cause, code in CAUSES.items():
        share = max((c.share for t in q.track for c in t.causes if c.cause == cause), default=0.0)
        if round(share, 3) >= least:
            out.append(DataIssue(code=code, share=round(share, 3)))
    if q.grappling_unmeasured and q.unknown_share is not None:  # flagged by the eligibility thresholds
        out.append(DataIssue(code=DataIssueCode.grappling_unknown, share=round(q.unknown_share, 3)))
    order = list(DataIssueCode)
    return sorted(out, key=lambda i: (-i.share, order.index(i.code)))


def grade(q: RoundDataQuality, unmeasured: bool, w: Weights) -> DataGrade:
    """'Düşük' with too little data (no measured share at all included), a round 'Ölçülemedi' or
    measured below `fair_measured_share`; 'Orta' below `good_measured_share` or with the grappling
    mostly unknown; else 'İyi'."""
    g = w.data_quality
    m = q.measured_share
    if m is None or q.insufficient_data or unmeasured or m < g.fair_measured_share:
        return DataGrade.poor
    if q.grappling_unmeasured or m < g.good_measured_share:
        return DataGrade.fair
    return DataGrade.good


def graded(q: RoundDataQuality, unmeasured: bool, w: Weights) -> RoundDataQuality:
    """The round's data quality with its badge and reasons."""
    return q.model_copy(update={"grade": grade(q, unmeasured, w), "issues": issues(q, w)})
