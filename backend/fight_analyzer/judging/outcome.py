"""The match outcome (v2 Bölüm 4.5) from the judged rounds, the user's ending and the finish
suggestion.

- A finish the user entered or confirmed comes before the cards, always. A finish found in the
  recording but not confirmed is shown as a finish with `user_confirmed` false (the interface
  asks "Onayla / Düzelt"); its winner is only a suggestion.
- Disqualification and no contest are only the user's input. A stoppage by an accidental foul
  is a technical decision when enough rounds were completed (weights file, per format),
  otherwise a no contest; in a technical decision the stopped round is scored too.
- A stoppage the user entered (finish, disqualification, no contest) leaves the round it ended
  the bout in off the cards: the totals count the rounds before it (user decision, 5 Dec 2026;
  the interface shows the method and the time in that round's place). The round is still judged,
  so its details and the live round card stay available.
- Otherwise, with every scheduled round scored, the cards decide: each judge's total gives his
  winner or a draw, and the three give the decision type. A recording that ends before the
  distance gives no winner: "Kayıt tamamlanmadı — R2 sonunda kartlarda önde: X".
- 'Ölçülemedi' (user decision, 4 Dec 2026): when a round whose grappling could mostly not be
  seen could change the result (any of its scores, 10-9 either way, for every judge alike), no
  winner is named ("Kesin tahmin yok: R1'de grappling ölçülemedi"); a confirmed finish stands.
- Confidence: the Monte Carlo draws of every counted round added up per judge; the level is
  lowered when very close rounds or rounds of poor data could change the result.
"""

from __future__ import annotations

import itertools
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np

from fight_analyzer.contracts import (
    FINISHES,
    ConfidenceBand,
    ConfidenceCap,
    Corner,
    DecisionType,
    FighterId,
    FinishMethod,
    FinishSuggestion,
    JudgeTotal,
    JudgingReason,
    JudgingResult,
    MatchEnding,
    MatchOutcome,
    OutcomeConfidence,
    OutcomeType,
    ReasonCode,
    TimeSource,
)

from . import levels
from .montecarlo import RoundDraws
from .weights import Weights

CORNERS = (Corner.red, Corner.blue)
FIGHTERS = (FighterId.fighter_a, FighterId.fighter_b)


@dataclass(frozen=True)
class CardRound:
    """A scored round as the cards count it."""

    index: int
    partial: bool
    cards: tuple[tuple[int, int], ...]  # per judge (red, blue), after deductions
    deducted: tuple[int, int]
    draws: RoundDraws
    unmeasured: bool
    level: ConfidenceBand
    winner: int | None  # the panel on the cards
    margin: float
    key_reason: JudgingReason | None  # why it went the panel's way (size, damage, strikes or dominance)


@dataclass(frozen=True)
class Listed:
    """Every round of the bout as far as it went: scored or not."""

    index: int
    complete: bool  # ran its course
    scored: CardRound | None
    reasons: list[JudgingReason] = field(default_factory=list)


def _corner(i: int | None) -> Corner | None:
    return None if i is None else CORNERS[i]


def decision_type(winners: Sequence[int | None]) -> tuple[DecisionType, int | None]:
    c = Counter(winners)
    red, blue, draw = c[0], c[1], c[None]
    n = len(winners)
    if red == n or blue == n:
        return DecisionType.unanimous, 0 if red == n else 1
    if red * 2 > n or blue * 2 > n:
        return (DecisionType.majority if draw else DecisionType.split), 0 if red > blue else 1
    if draw == n:
        return DecisionType.unanimous_draw, None
    if draw * 2 > n:
        return DecisionType.majority_draw, None
    return DecisionType.split_draw, None


def _card_winner(red: int, blue: int) -> int | None:
    return None if red == blue else 0 if red > blue else 1


def totals(rounds: Sequence[CardRound], judges: int) -> list[tuple[int, int]]:
    return [(sum(r.cards[j][0] for r in rounds), sum(r.cards[j][1] for r in rounds)) for j in range(judges)]


def _panel(cards: Sequence[tuple[int, int]]) -> int | None:
    return decision_type([_card_winner(*c) for c in cards])[1]


def pivotal(rounds: Sequence[CardRound], which: Sequence[int], judges: int, swing: int) -> bool:
    """Could the rounds `which` change the panel's winner, each scored either way (10-10 too where
    the round was stopped), for every judge alike? The referee's deductions stay."""
    base = _panel(totals(rounds, judges))
    chosen = [r for r in rounds if r.index in which]
    if not chosen:
        return False
    rest = totals([r for r in rounds if r.index not in which], judges)
    options = [[(10, 10 - swing), (10 - swing, 10)] + ([(10, 10)] if r.partial else []) for r in chosen]
    for combo in itertools.product(*options):
        red = sum(pts[0] - r.deducted[0] for pts, r in zip(combo, chosen))
        blue = sum(pts[1] - r.deducted[1] for pts, r in zip(combo, chosen))
        if _panel([(a + red, b + blue) for a, b in rest]) != base:
            return True
    return False


def sample_winners(rounds: Sequence[CardRound]) -> np.ndarray:
    """[samples]: the panel's winner in each Monte Carlo draw of the counted rounds (-1 draw)."""
    red = sum(r.draws.red.astype(np.int32) - r.deducted[0] for r in rounds)
    blue = sum(r.draws.blue.astype(np.int32) - r.deducted[1] for r in rounds)
    red_cards, blue_cards = (red > blue).sum(0), (blue > red).sum(0)
    judges = red.shape[0]
    return np.where(red_cards * 2 > judges, 0, np.where(blue_cards * 2 > judges, 1, -1))


def _confidence(rounds: Sequence[CardRound], winner: int | None, judges: int, w: Weights) -> OutcomeConfidence:
    won = sample_winners(rounds)
    target = -1 if winner is None else winner
    p_red, p_blue = float((won == 0).mean()), float((won == 1).mean())
    p_result = float((won == target).mean())
    close = [r.index for r in rounds if r.level == ConfidenceBand.very_close]
    poor = [r.index for r in rounds if r.level == ConfidenceBand.low]
    caps: list[ConfidenceCap] = []
    swing = w.outcome.unmeasured_swing
    pivots: list[int] = []
    if close and pivotal(rounds, close, judges, swing):
        caps.append(ConfidenceCap.close_rounds)
        pivots += close
    if poor and pivotal(rounds, close + poor, judges, swing):
        caps.append(ConfidenceCap.low_data_rounds)
        pivots += poor
    lvl, applied = levels.level(p_result, caps, w)
    return OutcomeConfidence(p_red=round(p_red, 3), p_blue=round(p_blue, 3),
                             p_draw=round(max(0.0, 1.0 - p_red - p_blue), 3), p_result=round(p_result, 3), level=lvl,
                             caps=applied, pivotal_rounds=sorted(set(pivots)))


def _join(xs: Sequence[int]) -> str:
    return ",".join(str(x) for x in xs)


def _cards_text(cards: Sequence[tuple[int, int]]) -> str:
    return ", ".join(f"{a}-{b}" for a, b in cards)


def _card_reasons(rounds: Sequence[CardRound], winner: int | None, cards: Sequence[tuple[int, int]]) -> list[JudgingReason]:
    """Why the winner won: the rounds the panel gave each fighter, then what decided his best rounds."""
    if winner is None:
        return [JudgingReason(code=ReasonCode.draw, params={
            "cards": _cards_text(cards), "red_rounds": _join([r.index for r in rounds if r.winner == 0]),
            "blue_rounds": _join([r.index for r in rounds if r.winner == 1])})]
    mine = [r for r in rounds if r.winner == winner]
    theirs = [r.index for r in rounds if r.winner == 1 - winner]
    out = [JudgingReason(code=ReasonCode.rounds_won, params={
        "side": CORNERS[winner].value, "rounds": _join([r.index for r in mine]), "other_rounds": _join(theirs),
        "cards": _cards_text(cards)})]
    best = sorted(mine, key=lambda r: (min(min(c) for c in r.cards), -abs(r.margin), r.index))
    for r in best[:2]:
        if r.key_reason is not None:
            k = r.key_reason
            out.append(JudgingReason(code=ReasonCode.round_reason, round=r.index,
                                     params={"of": k.code.value, **k.params}, evidence_event_ids=k.evidence_event_ids))
    taken = [(r.index, r.deducted) for r in rounds if any(r.deducted)]
    if taken:
        out.append(JudgingReason(code=ReasonCode.deduction, params={
            "red": sum(d[0] for _, d in taken), "blue": sum(d[1] for _, d in taken),
            "rounds": _join([n for n, _ in taken])}))
    return out


def _incomplete(listed: Sequence[Listed], ids: Sequence[str], w: Weights, *, scheduled: int,
                extra: Sequence[JudgingReason] = ()) -> MatchOutcome:
    """No winner: who leads on the cards at the end of the last round of an unbroken run of
    completed, scored rounds."""
    judges = len(ids)
    run: list[CardRound] = []
    for r in listed:
        if not (r.complete and r.scored is not None):
            break
        run.append(r.scored)
    unscored = [r.index for r in listed if r.scored is None]
    reasons = [*extra, JudgingReason(code=ReasonCode.recording_incomplete, params={
        "through_round": run[-1].index if run else None, "scheduled": scheduled})]
    if unscored:
        reasons.append(JudgingReason(code=ReasonCode.rounds_unscored, params={"rounds": _join(unscored)}))
    if not run:
        return MatchOutcome(type=OutcomeType.incomplete, winner=None, withheld=False, method=None, round=None,
                            time_s=None, time_source=None, user_confirmed=False, decision_type=None, judge_totals=[],
                            through_round=None, leader=None, summary_reasons=reasons, confidence=None)
    cards = totals(run, judges)
    leader = _panel(cards)
    unmeasured = [r.index for r in run if r.unmeasured]
    withheld = bool(unmeasured) and pivotal(run, unmeasured, judges, w.outcome.unmeasured_swing)
    if withheld:
        reasons.append(JudgingReason(code=ReasonCode.unmeasured_pivotal, params={"rounds": _join(unmeasured)}))
    return MatchOutcome(type=OutcomeType.incomplete, winner=None, withheld=withheld, method=None, round=None,
                        time_s=None, time_source=None, user_confirmed=False, decision_type=None,
                        judge_totals=_judge_totals(cards, ids), through_round=run[-1].index,
                        leader=None if withheld else _corner(leader), summary_reasons=reasons,
                        confidence=None if withheld else _confidence(run, leader, judges, w))


def _judge_totals(cards: Sequence[tuple[int, int]], ids: Sequence[str]) -> list[JudgeTotal]:
    return [JudgeTotal(judge_id=j, red=a, blue=b, winner=_corner(_card_winner(a, b))) for j, (a, b) in zip(ids, cards)]


def _by_cards(kind: OutcomeType, rounds: Sequence[CardRound], ids: Sequence[str], w: Weights,
              extra: Sequence[JudgingReason], **fields) -> MatchOutcome:
    judges = len(ids)
    cards = totals(rounds, judges)
    dtype, winner = decision_type([_card_winner(*c) for c in cards])
    unmeasured = [r.index for r in rounds if r.unmeasured]
    if unmeasured and pivotal(rounds, unmeasured, judges, w.outcome.unmeasured_swing):
        return MatchOutcome(type=kind, winner=None, withheld=True, decision_type=None,
                            judge_totals=_judge_totals(cards, ids), through_round=rounds[-1].index, leader=None,
                            summary_reasons=[*extra, JudgingReason(code=ReasonCode.unmeasured_pivotal,
                                                                   params={"rounds": _join(unmeasured)})],
                            confidence=None, **fields)
    return MatchOutcome(type=kind, winner=_corner(winner), withheld=False, decision_type=dtype,
                        judge_totals=_judge_totals(cards, ids), through_round=rounds[-1].index, leader=None,
                        summary_reasons=[*extra, *_card_reasons(rounds, winner, cards)],
                        confidence=_confidence(rounds, winner, judges, w), **fields)


def before_stop(listed: Sequence[Listed], ending: MatchEnding) -> list[CardRound]:
    """The scored rounds a stoppage the user entered leaves on the cards: those before the round
    it ended the bout in (the entered round, else the last round listed)."""
    if not listed:
        return []
    stop = ending.round if ending.round is not None else listed[-1].index
    return [r.scored for r in listed if r.scored is not None and r.index < stop]


# outcome types of a stoppage the user entered or confirmed
STOPPAGE_TYPES = frozenset({OutcomeType.finish, OutcomeType.dq, OutcomeType.no_contest})


@dataclass(frozen=True)
class Stoppage:
    """A stoppage the user entered or confirmed: the round it ended the bout in is off the cards
    (exports show the method and the time in its place), the rounds after it were not fought."""

    round: int
    method: FinishMethod  # no_contest also for a no contest by an accidental foul
    winner: Corner | None
    time_s: float | None


def stoppage_of(o: MatchOutcome, listed: Sequence[int]) -> Stoppage | None:
    """The stoppage of an outcome, `listed`: the numbers of the rounds the engine lists (up to the
    one the bout was stopped in). A technical decision scores its stopped round: no stoppage here.
    The interface has the same rule (frontend/src/model/judging.ts → stoppage); both are checked
    against shared/fixtures/stoppage.json."""
    if not o.user_confirmed or o.type not in STOPPAGE_TYPES:
        return None
    rnd = o.round if o.round is not None else (listed[-1] if listed else None)
    if rnd is None:
        return None
    return Stoppage(round=rnd, method=o.method or FinishMethod.no_contest, winner=o.winner, time_s=o.time_s)


def stoppage(result: JudgingResult) -> Stoppage | None:
    """The stoppage of a judging result (None without one)."""
    return stoppage_of(result.outcome, [r.index for r in result.rounds])


def _user_finish(ending: MatchEnding, kind: OutcomeType, cards_of: Sequence[CardRound], ids: Sequence[str],
                 code: ReasonCode, suggestion: FinishSuggestion | None) -> MatchOutcome:
    winner = None if ending.winner is None else FIGHTERS.index(ending.winner)
    time_s, source = ending.time_s, TimeSource.user if ending.time_s is not None else None
    if time_s is None and suggestion is not None and suggestion.round == ending.round:
        time_s, source = suggestion.time_s, suggestion.time_source
    params = {"method": ending.method.value, "side": None if winner is None else CORNERS[winner].value,
              "time_s": time_s, "confirmed": 1}
    return MatchOutcome(type=kind, winner=_corner(winner), withheld=False, method=ending.method, round=ending.round,
                        time_s=time_s, time_source=source, user_confirmed=True, decision_type=None,
                        judge_totals=_judge_totals(totals(cards_of, len(ids)), ids) if cards_of else [],
                        through_round=cards_of[-1].index if cards_of else None, leader=None,
                        summary_reasons=[JudgingReason(code=code, round=ending.round, params=params)], confidence=None)


def decide(listed: Sequence[Listed], ending: MatchEnding, suggestion: FinishSuggestion | None, scheduled: int,
           ids: Sequence[str], w: Weights) -> MatchOutcome:
    scored = [r.scored for r in listed if r.scored is not None]
    method = ending.method
    stopped = before_stop(listed, ending)
    if method == FinishMethod.no_contest:
        return _user_finish(ending, OutcomeType.no_contest, stopped, ids, ReasonCode.no_contest, suggestion)
    if method == FinishMethod.disqualification:
        return _user_finish(ending, OutcomeType.dq, stopped, ids, ReasonCode.disqualification, suggestion)
    if method in FINISHES:
        return _user_finish(ending, OutcomeType.finish, stopped, ids, ReasonCode.finish, suggestion)
    if method == FinishMethod.accidental_foul:
        completed = ending.round - 1
        needed = w.outcome.technical_decision_min_completed[str(scheduled)]
        params = {"completed": completed, "needed": needed}
        when = {"method": None, "round": ending.round, "time_s": ending.time_s,
                "time_source": TimeSource.user if ending.time_s is not None else None, "user_confirmed": True}
        if completed < needed:
            return MatchOutcome(type=OutcomeType.no_contest, winner=None, withheld=False, decision_type=None,
                                judge_totals=_judge_totals(totals(stopped, len(ids)), ids) if stopped else [],
                                through_round=stopped[-1].index if stopped else None, leader=None,
                                summary_reasons=[JudgingReason(code=ReasonCode.no_contest, round=ending.round,
                                                               params={**params, "accidental_foul": 1})],
                                confidence=None, **when)
        counted = [r for r in listed if r.index <= ending.round]
        reason = JudgingReason(code=ReasonCode.technical_decision, round=ending.round, params=params)
        if any(r.scored is None for r in counted):
            return _incomplete(listed, ids, w, scheduled=scheduled, extra=[reason])
        return _by_cards(OutcomeType.technical_decision, [r.scored for r in counted], ids, w, [reason], **when)
    if method == FinishMethod.unknown and suggestion is not None:
        winner = None if suggestion.winner is None else CORNERS.index(suggestion.winner)
        lvl, caps = levels.level(suggestion.confidence, [ConfidenceCap.suggested], w)
        p = suggestion.confidence
        conf = OutcomeConfidence(p_red=round(p if winner == 0 else 0.0, 3), p_blue=round(p if winner == 1 else 0.0, 3),
                                 p_draw=0.0, p_result=p, level=lvl, caps=caps, pivotal_rounds=[])
        reason = JudgingReason(code=ReasonCode.finish, round=suggestion.round, params={
            "method": suggestion.method.value, "side": None if winner is None else CORNERS[winner].value,
            "time_s": suggestion.time_s, "confirmed": 0}, evidence_event_ids=suggestion.evidence_event_ids)
        cards_of = [r for r in scored if r.index <= suggestion.round]
        return MatchOutcome(type=OutcomeType.finish, winner=_corner(winner), withheld=False, method=None,
                            round=suggestion.round, time_s=suggestion.time_s, time_source=suggestion.time_source,
                            user_confirmed=False, decision_type=None,
                            judge_totals=_judge_totals(totals(cards_of, len(ids)), ids) if cards_of else [],
                            through_round=cards_of[-1].index if cards_of else None, leader=None,
                            summary_reasons=[reason], confidence=conf)
    # the cards: every scheduled round must be in and scored, the last one run to its end
    distance = len(listed) == scheduled and all(r.scored is not None and r.complete for r in listed)
    if not distance:
        return _incomplete(listed, ids, w, scheduled=scheduled)
    extra = [JudgingReason(code=ReasonCode.assumed_decision)] if method == FinishMethod.unknown else []
    return _by_cards(OutcomeType.decision, scored, ids, w, extra, method=FinishMethod.decision, round=None,
                     time_s=None, time_source=None, user_confirmed=method == FinishMethod.decision)
