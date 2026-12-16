"""The AI score strip of the exports (v2 Bölüm 5.8): one cell per scheduled round and the judges'
totals, for the score card (PNG / PDF), the round CSV and the MP4 "Skor şeridi" layer.

The same rules as the result screen (frontend/src/model/strip.ts → stripCells / stripTotals and
model/reveal.ts → endFrame, roundShown):
- a stoppage the user entered or confirmed leaves the round it ended the bout in off the cards: its
  cell shows the method and the time, the rounds after it were not fought ("yapılmadı");
- on the video a round's cell fills once its last frame has played; the totals, the stopped round and
  the rounds after it once the result's moment has played: the end of the stopped round, else the
  video's last half second (a video may stop a frame short of its stated length). The MP4 differs in one
  place (user decision, 16 Dec 2026): a bout the cards decided opens its totals at the end of its last
  round (`video_end_frame`), so the viewer sees them; the result screen waits for the video's end.
shared/fixtures/stoppage.json checks the cells against the browser's.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from fight_analyzer.contracts import (
    Corner,
    FinishMethod,
    JudgedRound,
    JudgingResult,
    OutcomeType,
    ReasonCode,
    RoundStatus,
)
from fight_analyzer.judging.outcome import Stoppage, stoppage

CellKind = Literal["score", "unmeasured", "split", "not_scored", "stopped", "not_fought", "hidden"]


@dataclass(frozen=True)
class JudgeScore:
    judge_id: str
    red: int | None
    blue: int | None


@dataclass(frozen=True)
class Cell:
    index: int
    kind: CellKind
    judges: tuple[JudgeScore, ...] = ()
    winner: Corner | None = None
    red: int | None = None  # the panel's score ("score"; the most likely one when "unmeasured")
    blue: int | None = None
    why: str | None = None  # not_scored: not_recorded / excluded / no_difference
    method: FinishMethod | None = None  # stopped
    time_s: float | None = None  # stopped
    confirmed: bool = False  # not_fought: the user entered the stoppage


@dataclass(frozen=True)
class Total:
    judge_id: str
    red: int
    blue: int
    winner: Corner | None


@dataclass(frozen=True)
class Span:
    """A round in effect (Job.rounds): its first and last frame."""

    index: int
    start_frame: int
    end_frame: int


def judge_ids(result: JudgingResult) -> list[str]:
    """The judge ids in card order (A, B, C), from the first scored round or the match totals."""
    scored = next((r for r in result.rounds if r.judges), None)
    if scored is not None:
        return [j.judge_id for j in scored.judges]
    if result.outcome.judge_totals:
        return [t.judge_id for t in result.outcome.judge_totals]
    return ["A", "B", "C"]


def not_scored_why(r: JudgedRound) -> str:
    why = next((x.params.get("why") for x in r.reasons if x.code == ReasonCode.no_data), None)
    if why == "excluded" or r.status == RoundStatus.excluded:
        return "excluded"
    return "no_difference" if why == "no_difference" else "not_recorded"


def cells(result: JudgingResult) -> list[Cell]:
    """One cell per scheduled round (R1, R2, ...), in order."""
    ids = judge_ids(result)
    stop: Stoppage | None = stoppage(result)
    out: list[Cell] = []
    for index in range(1, max(1, result.scheduled_rounds) + 1):
        if stop is not None and index == stop.round:
            out.append(Cell(index, "stopped", winner=stop.winner, method=stop.method, time_s=stop.time_s))
            continue
        r = next((x for x in result.rounds if x.index == index), None)
        if r is None or (stop is not None and index > stop.round):
            out.append(Cell(index, "not_fought", confirmed=stop is not None))
            continue
        judges = tuple(JudgeScore(jid, j.red if j else None, j.blue if j else None)
                       for jid in ids for j in [next((x for x in r.judges if x.judge_id == jid), None)])
        if r.status in (RoundStatus.no_data, RoundStatus.excluded) or not r.judges:
            out.append(Cell(index, "not_scored", why=not_scored_why(r)))
        elif r.unmeasured:
            out.append(Cell(index, "unmeasured", judges, winner=r.winner, red=r.red, blue=r.blue))
        elif r.red is None or r.blue is None:
            out.append(Cell(index, "split", judges))
        else:
            out.append(Cell(index, "score", judges, winner=r.winner, red=r.red, blue=r.blue))
    return out


def totals(result: JudgingResult) -> tuple[list[Total], int | None]:
    """The judges' totals in card order and the round they count up to (None: every scheduled round)."""
    o = result.outcome
    by_id = {t.judge_id: t for t in o.judge_totals}
    out = [Total(jid, by_id[jid].red, by_id[jid].blue, by_id[jid].winner) for jid in judge_ids(result) if jid in by_id]
    through = o.through_round if o.through_round is not None and o.through_round < result.scheduled_rounds else None
    return out, through


def end_frame(result: JudgingResult, spans: Sequence[Span], last_frame: int, tail: int = 0) -> int:
    """The frame from which the whole result is known: the end of the round a stoppage ended the
    bout in, else the end of the video (its last `tail` frames count as the end)."""
    stop = stoppage(result)
    span = next((s for s in spans if stop is not None and s.index == stop.round), None)
    return min(span.end_frame, last_frame) if span is not None else max(0, last_frame - tail)


DECIDED_BY_CARDS = frozenset({OutcomeType.decision, OutcomeType.technical_decision})


def video_end_frame(result: JudgingResult, spans: Sequence[Span], last_frame: int, tail: int = 0) -> int:
    """The result's moment on the exported video: as `end_frame`, but a bout the cards decided
    (a decision, a technical decision) opens its totals at the end of the last round the engine lists
    (user decision, 16 Dec 2026: at the video's end they would show for half a second)."""
    if result.outcome.type in DECIDED_BY_CARDS:
        listed = {r.index for r in result.rounds}
        last = max((s.end_frame for s in spans if s.index in listed), default=None)
        if last is not None:
            return min(last, last_frame)
    return end_frame(result, spans, last_frame, tail)


def round_shown(index: int, spans: Sequence[Span], frame: int, end: int) -> bool:
    """Whether a round's cell is shown once `frame` has played (model/reveal.ts → roundShown with
    "Sonucu gizle" on and the frame as the furthest watched)."""
    if frame >= end:
        return True
    span = next((s for s in spans if s.index == index), None)
    return span is not None and span.end_frame < end and span.end_frame <= frame


def gate(all_cells: Sequence[Cell], spans: Sequence[Span], frame: int, end: int) -> list[Cell]:
    """The cells as the video shows them at `frame`: a round not yet over is hidden."""
    return [c if round_shown(c.index, spans, frame, end) else Cell(c.index, "hidden") for c in all_cells]


def steps(spans: Sequence[Span], end: int) -> list[int]:
    """The frames at which the strip changes: the round ends before the result's moment, and that moment."""
    return sorted({*(s.end_frame for s in spans if s.end_frame < end), end})


@dataclass(frozen=True)
class Board:
    """What the MP4 layer draws: every cell, the totals and when each appears."""

    cells: tuple[Cell, ...]
    totals: tuple[Total, ...]
    through: int | None
    spans: tuple[Span, ...]
    end: int
    demo: bool = False

    def at(self, frame: int) -> tuple[list[Cell], bool]:
        """The cells shown at `frame` and whether the totals are."""
        return gate(self.cells, self.spans, frame, self.end), frame >= self.end

    def state_key(self, frame: int) -> int:
        """Changes only when what is shown changes (the number of steps passed)."""
        return sum(1 for s in steps(self.spans, self.end) if frame >= s)


def half_second(fps: float) -> int:
    """Frames of half a second, rounded as the browser rounds it (Math.round: halves go up)."""
    return int(fps / 2 + 0.5)


def board(result: JudgingResult, spans: Sequence[Span], last_frame: int, fps: float) -> Board:
    t, through = totals(result)
    return Board(cells=tuple(cells(result)), totals=tuple(t), through=through, spans=tuple(spans),
                 end=video_end_frame(result, spans, last_frame, half_second(fps)),
                 demo=result.data_origin.value == "demo")
