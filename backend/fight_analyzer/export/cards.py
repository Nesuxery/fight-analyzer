"""The user's own card and the official result as the exports show them (v2 Bölüm 5.6), the same
rules as the interface (frontend/src/model/userCard.ts, model/official.ts):

- the user scores a round as a judge does (10-10, 10-9, 10-8, 10-7); the referee's deductions the
  user entered come off it like on the AI cards (a point taken from the winner of a 10-9 makes it
  9-9, judging/rules.py → with_deductions);
- its total counts the rounds the AI totals count (`counted_rounds`);
- an official judge's card is entered as published: 10-10, 10-9, 10-8 or 10-7 for either fighter.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from fight_analyzer.contracts import (
    FINISHES,
    Corner,
    JudgingResult,
    FighterId,
    FinishMethod,
    OfficialResult,
    PointDeduction,
    RoundScore,
    UserScorecard,
)

from fight_analyzer.judging.outcome import stoppage

from .labels import DECISION_TYPE, STOP_METHOD, clock

CORNER_OF = {FighterId.fighter_a: Corner.red, FighterId.fighter_b: Corner.blue}


@dataclass(frozen=True)
class Points:
    red: int
    blue: int

    @property
    def winner(self) -> Corner | None:
        return None if self.red == self.blue else Corner.red if self.red > self.blue else Corner.blue

    def text(self) -> str:
        return f"{self.red}-{self.blue}"


def points(score: RoundScore) -> Points:
    """Red and blue points of a round score."""
    if score.winner is None:
        return Points(score.winner_points, score.loser_points)
    if CORNER_OF[score.winner] == Corner.red:
        return Points(score.winner_points, score.loser_points)
    return Points(score.loser_points, score.winner_points)


def counted_rounds(result: JudgingResult) -> list[int]:
    """The rounds the AI totals count, which the user's total counts too: up to
    `outcome.through_round` (the rounds before a stoppage, the scored run of an incomplete recording,
    the rounds up to a finish suggestion), or without totals the rounds the engine lists (before a
    stoppage). The interface: frontend model/userCard.ts → countedRounds with the whole result shown."""
    through = result.outcome.through_round
    if through is not None:
        return list(range(1, through + 1))
    stop = stoppage(result)
    return [r.index for r in result.rounds if stop is None or r.index < stop.round]


def user_round(card: UserScorecard | None, n: int, deductions: Sequence[PointDeduction] = ()) -> Points | None:
    """The user's score of round `n` with the referee's deductions taken off; None when not scored."""
    score = next((s for s in card.rounds if s.round == n), None) if card else None
    if score is None:
        return None
    p = points(score)
    red = sum(d.points for d in deductions if d.round == n and d.fighter_id == FighterId.fighter_a)
    blue = sum(d.points for d in deductions if d.round == n and d.fighter_id == FighterId.fighter_b)
    return Points(max(0, p.red - red), max(0, p.blue - blue))


def user_total(card: UserScorecard | None, deductions: Sequence[PointDeduction], counted: Sequence[int]) -> Points | None:
    """The user's total over the rounds `counted` they scored; None when they scored none of them."""
    scored = [p for n in counted if (p := user_round(card, n, deductions)) is not None]
    if not scored:
        return None
    return Points(sum(p.red for p in scored), sum(p.blue for p in scored))


def official_total(judge_rounds: Sequence[RoundScore]) -> Points | None:
    if not judge_rounds:
        return None
    ps = [points(s) for s in judge_rounds]
    return Points(sum(p.red for p in ps), sum(p.blue for p in ps))


def official_line(o: OfficialResult, names: dict[Corner, str]) -> str:
    """'Ilia Topuria kazandı · KO · R2 3:32', 'X kazandı · Bölünmüş karar', 'Beraberlik', 'Sonuçsuz'."""
    who = names[CORNER_OF[o.winner]] if o.winner else None
    at = f"R{o.round}" + (f" {clock(o.time_s)}" if o.time_s is not None else "") if o.round else None
    dtype = DECISION_TYPE[o.decision_type] if o.decision_type else None
    if o.method in FINISHES:
        parts = [f"{who} kazandı" if who else None, STOP_METHOD[o.method], at]
    elif o.method == FinishMethod.decision:
        parts = [f"{who} kazandı", dtype or "Karar"] if who else [dtype or "Beraberlik"]
    elif o.method == FinishMethod.accidental_foul:
        parts = ["Teknik karar", f"{who} kazandı" if who else (dtype or "Beraberlik ya da sonuçsuz"), at]
    else:  # no contest
        parts = ["Sonuçsuz", at]
    return " · ".join(p for p in parts if p)
