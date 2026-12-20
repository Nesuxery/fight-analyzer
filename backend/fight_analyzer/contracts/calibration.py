"""The calibration data set and the evaluation report (v2 Bölüm 6).

`CalibrationFight` is one file of `calibration/fights/`: a real bout the user analysed, with its
official result, the official judges' cards (when published), the official round statistics (as
UFCStats gives them) and, apart from those, media scores. The user enters it by hand from public
sources; the application stays offline and never fetches it. Numbers are written the way UFCStats
writes them ("26 of 52", "3:39") so they can be copied without conversion. Corners are the file's
own: the evaluation matches them to the analysis by name.

`EvalReport` is what `python -m fight_analyzer.eval` writes (calibration/reports/latest.json): the
analysis compared with the official numbers. Every AI number in it is an estimate, never an
official result. `CaseFixture` is a calibration bout as the judging engine reads it (the golden
tests, `eval fixtures`); `TuneReport` is the leave-one-fight-out weight search (`eval tune`,
calibration/reports/tuning.json). The JSON Schema of these is calibration/schema.json
(contracts.export writes it); none is part of the analysis schema.
"""

from __future__ import annotations

import datetime as dt
import re
from enum import StrEnum
from typing import Annotated

from pydantic import ConfigDict, Field, model_validator

from .broadcast import BoutConfig, RoundSegment
from .common import JOB_ID_PATTERN, Contract
from .events import DamageSignal, FightEvent
from .features import RoundFeatures
from .judging import (
    DISCLAIMER,
    ConfidenceBand,
    Corner,
    DecisionType,
    FinishMethod,
    MatchEnding,
    OutcomeType,
    PointDeduction,
    RoundStatus,
)
from .motion import ExcludedSegment
from .tracking import TrackQuality

CALIBRATION_FORMAT = 1

RATIO_PATTERN = r"^\d{1,4} of \d{1,4}$"
CLOCK_PATTERN = r"^\d{1,2}:[0-5]\d$"
CTRL_PATTERN = r"^(\d{1,2}:[0-5]\d|-{2,3})$"
SLUG_PATTERN = r"^[a-z0-9][a-z0-9-]{2,79}$"
SHA256_PATTERN = r"^[0-9a-f]{64}$"

Ratio = Annotated[str, Field(pattern=RATIO_PATTERN, description='"x of y": landed of attempted, as UFCStats writes it.')]
Clock = Annotated[str, Field(pattern=CLOCK_PATTERN, description='"m:ss".')]
Score = Annotated[int, Field(ge=0, le=10)]


def ratio(text: str) -> tuple[int, int]:
    """'26 of 52' -> (26, 52)."""
    m = re.fullmatch(r"(\d+) of (\d+)", text.strip())
    if m is None:
        raise ValueError(f'not "x of y": {text!r}')
    return int(m.group(1)), int(m.group(2))


def clock_s(text: str) -> float | None:
    """'3:39' -> 219.0; '--' or '---' (not tracked) -> None."""
    t = text.strip()
    if set(t) == {"-"}:
        return None
    m = re.fullmatch(r"(\d{1,2}):([0-5]\d)", t)
    if m is None:
        raise ValueError(f'not "m:ss": {text!r}')
    return float(int(m.group(1)) * 60 + int(m.group(2)))


def clock_text(seconds: float) -> str:
    """219.4 -> '3:39' (whole seconds elapsed, as the official time is written)."""
    s = int(seconds)
    return f"{s // 60}:{s % 60:02d}"


def valid_judge_score(red: int, blue: int) -> bool:
    """10-10, 10-9, 10-8 or 10-7 for either fighter: what a judge gives a round before deductions."""
    return max(red, blue) == 10 and 7 <= min(red, blue) <= 10


# ---- one bout of the data set ----------------------------------------------------------------------------------


class OfficialMethod(StrEnum):
    """How the bout ended, as UFCStats groups it (the same values as FinishMethod)."""

    decision = "decision"
    ko_tko = "ko_tko"  # "KO/TKO" and "TKO - Doctor's Stoppage"
    submission = "submission"
    disqualification = "disqualification"
    no_contest = "no_contest"
    accidental_foul = "accidental_foul"  # stopped by an accidental foul: technical decision (or draw), else no contest


FINISH_METHODS = frozenset({OfficialMethod.ko_tko, OfficialMethod.submission, OfficialMethod.disqualification})
DRAW_TYPES = frozenset({DecisionType.unanimous_draw, DecisionType.majority_draw, DecisionType.split_draw})


def finish_method(m: OfficialMethod) -> FinishMethod:
    return FinishMethod(m.value)


class CornerStats(Contract):
    """One fighter's numbers in one round, as UFCStats' "Per round" tables give them."""

    kd: int = Field(ge=0, le=20, description="Knockdowns.")
    sig: Ratio = Field(description='Significant strikes, "landed of attempted".')
    td: Ratio = Field(description='Takedowns, "landed of attempted".')
    ctrl: str = Field(pattern=CTRL_PATTERN, description='Control time "m:ss"; "--" when it was not tracked (not 0).')
    sub_att: int | None = Field(default=None, ge=0, le=20, description="Submission attempts.")
    rev: int | None = Field(default=None, ge=0, le=20, description="Reversals.")
    total: Ratio | None = Field(default=None, description="Total strikes.")
    head: Ratio | None = None
    body: Ratio | None = None
    leg: Ratio | None = None
    distance: Ratio | None = None
    clinch: Ratio | None = None
    ground: Ratio | None = None

    @model_validator(mode="after")
    def _consistent(self) -> CornerStats:
        for name in ("sig", "td", "total", "head", "body", "leg", "distance", "clinch", "ground"):
            value = getattr(self, name)
            if value is not None and ratio(value)[0] > ratio(value)[1]:
                raise ValueError(f"{name}: more landed than attempted ({value})")
        sig = ratio(self.sig)
        for group in (("head", "body", "leg"), ("distance", "clinch", "ground")):
            parts = [getattr(self, n) for n in group]
            if all(p is not None for p in parts):
                landed = sum(ratio(p)[0] for p in parts)
                attempted = sum(ratio(p)[1] for p in parts)
                if (landed, attempted) != sig:
                    raise ValueError(f"{' + '.join(group)} = {landed} of {attempted}, but sig = {self.sig}")
        if self.total is not None and (ratio(self.total)[0] < sig[0] or ratio(self.total)[1] < sig[1]):
            raise ValueError(f"total ({self.total}) is less than sig ({self.sig})")
        return self


class RoundStats(Contract):
    round: int = Field(ge=1, le=5)
    red: CornerStats
    blue: CornerStats


class Card(Contract):
    """A scorecard: each fighter's points round by round (index 0 = R1), as published. null or a
    shorter list: the round was not scored (or the score was not published)."""

    name: str | None = Field(default=None, max_length=60, description="The judge (or scorer).")
    red: list[Score | None] = Field(max_length=5)
    blue: list[Score | None] = Field(max_length=5)

    @model_validator(mode="after")
    def _paired(self) -> Card:
        if len(self.red) != len(self.blue):
            raise ValueError("red and blue list the same rounds")
        for k, (a, b) in enumerate(zip(self.red, self.blue), start=1):
            if (a is None) != (b is None):
                raise ValueError(f"R{k}: a score for both fighters, or for neither")
        return self

    def pairs(self) -> dict[int, tuple[int, int]]:
        """Round number -> (red, blue) as published."""
        return {k: (a, b) for k, (a, b) in enumerate(zip(self.red, self.blue), start=1)
                if a is not None and b is not None}


class MediaCard(Card):
    """A media score of the rounds (not official): kept apart, never used to tune or in the README
    table (user decision, 18 Dec 2026)."""

    source: str = Field(min_length=3, max_length=160, description="Where it was published.")

    @model_validator(mode="after")
    def _scores(self) -> MediaCard:
        for k, (a, b) in self.pairs().items():
            if not valid_judge_score(a, b):
                raise ValueError(f"R{k}: {a}-{b} is not a round score (10-10, 10-9, 10-8, 10-7)")
        return self


class Deduction(Contract):
    """A point the referee took; the published cards already show it."""

    round: int = Field(ge=1, le=5)
    corner: Corner
    points: int = Field(ge=1, le=2)


class OfficialBout(Contract):
    method: OfficialMethod
    winner: Corner | None = Field(default=None, description="null: a draw or a no contest.")
    decision_type: DecisionType | None = Field(default=None, description="Decisions and technical decisions.")
    round: int | None = Field(default=None, ge=1, le=5, description="Bouts stopped early: the round it ended in.")
    time: Clock | None = Field(default=None, description="Bouts stopped early: time into that round.")
    judges: list[Card] = Field(default_factory=list, max_length=3, description="The official cards, if published.")
    deductions: list[Deduction] = Field(default_factory=list, max_length=10)

    @model_validator(mode="after")
    def _consistent(self) -> OfficialBout:
        m = self.method
        if m in FINISH_METHODS:
            if self.winner is None:
                raise ValueError("a finish names its winner")
            if self.round is None or self.time is None:
                raise ValueError("a finish gives its round and time")
            if self.decision_type is not None:
                raise ValueError("only decisions have a decision type")
        elif m == OfficialMethod.decision:
            if self.round is not None or self.time is not None:
                raise ValueError("a decision went the distance: leave round and time out (a technical decision is "
                                 "accidental_foul with its decision type, round and time)")
            if self.decision_type is None:
                raise ValueError("a decision gives its type (unanimous, split, majority or a draw)")
        elif m == OfficialMethod.no_contest:
            if self.winner is not None or self.decision_type is not None:
                raise ValueError("a no contest has no winner and no decision type")
        elif m == OfficialMethod.accidental_foul:
            if self.round is None:
                raise ValueError("a stoppage by an accidental foul gives its round")
            if self.winner is not None and self.decision_type is None:
                raise ValueError("a technical decision gives its decision type; a no contest by an accidental foul "
                                 "names no winner")
        if self.decision_type is not None and (self.decision_type in DRAW_TYPES) != (self.winner is None):
            raise ValueError("a draw has no winner; a decision with a winner is no draw")
        for card in self.judges:
            for k, (a, b) in card.pairs().items():
                red, blue = a + self.deducted(k, Corner.red), b + self.deducted(k, Corner.blue)
                if not valid_judge_score(red, blue):
                    raise ValueError(f"{card.name or 'judge'} R{k}: {a}-{b} with the deductions is {red}-{blue}, "
                                     "not a round score (10-10, 10-9, 10-8, 10-7)")
        return self

    def deducted(self, rnd: int, corner: Corner) -> int:
        return sum(d.points for d in self.deductions if d.round == rnd and d.corner == corner)

    def raw(self, card: Card) -> dict[int, tuple[int, int]]:
        """A judge's scores before the deductions (who won the round on the criteria)."""
        return {k: (a + self.deducted(k, Corner.red), b + self.deducted(k, Corner.blue))
                for k, (a, b) in card.pairs().items()}

    def time_s(self) -> float | None:
        return None if self.time is None else clock_s(self.time)


class CalibrationVideo(Contract):
    filename: str = Field(min_length=1, max_length=255, description="The analysed file's name (no folders).")
    sha256: str | None = Field(default=None, pattern=SHA256_PATTERN)

    @model_validator(mode="after")
    def _bare(self) -> CalibrationVideo:
        if "/" in self.filename or "\\" in self.filename:
            raise ValueError("only the file name, no folders")
        return self


class CalibrationFight(Contract):
    """One file of calibration/fights/."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    schema_ref: str | None = Field(default=None, alias="$schema", description="Editor help: this file's JSON Schema.")
    format_version: int = Field(default=CALIBRATION_FORMAT, ge=1, le=CALIBRATION_FORMAT)
    id: str = Field(pattern=SLUG_PATTERN, description="The file's name without .json.")
    event: str = Field(min_length=1, max_length=80)
    date: dt.date
    scheduled_rounds: int = Field(ge=1, le=5)
    round_length_s: float = Field(default=300, gt=0, le=600)
    video: CalibrationVideo
    job: str | None = Field(default=None, pattern=JOB_ID_PATTERN,
                            description="The analysis, when the same video was analysed more than once.")
    red: str = Field(min_length=1, max_length=60)
    blue: str = Field(min_length=1, max_length=60)
    official: OfficialBout
    stats: list[RoundStats] = Field(min_length=1, max_length=5)
    media: list[MediaCard] = Field(default_factory=list, max_length=12)
    sources: list[str] = Field(default_factory=list, max_length=12)
    notes: str | None = Field(default=None, max_length=1000)
    verified: bool = Field(default=False, description="The user checked the numbers against the official source.")

    @model_validator(mode="after")
    def _bout(self) -> CalibrationFight:
        o = self.official
        if self.red.strip().casefold() == self.blue.strip().casefold():
            raise ValueError("red and blue are two fighters")
        if o.round is not None and o.round > self.scheduled_rounds:
            raise ValueError("the bout ended in a round beyond the scheduled rounds")
        stop = o.time_s()
        if stop is not None and stop > self.round_length_s:
            raise ValueError(f"official.time {o.time} is longer than a round ({self.round_length_s:g} s): it is the time "
                             "into the round, not the bout's total time")
        last = self.last_round()
        numbers = [s.round for s in self.stats]
        if len(set(numbers)) != len(numbers):
            raise ValueError("stats: each round once")
        if any(n > last for n in numbers):
            raise ValueError(f"stats: the bout ended in R{last}")
        carded = last - 1 if o.method in FINISH_METHODS else last  # a finish's round is not scored
        for card in [*o.judges, *self.media]:
            if any(k > carded for k in card.pairs()):
                raise ValueError(f"{card.name or 'card'}: a score after R{carded}")
        if any(d.round > last for d in o.deductions):
            raise ValueError(f"deduction after R{last}")
        self._decision_matches_cards()
        return self

    def last_round(self) -> int:
        """The round the bout ended in."""
        o = self.official
        return o.round if o.round is not None and o.method != OfficialMethod.decision else self.scheduled_rounds

    def round_s(self, rnd: int) -> float:
        """Official length of a round: the time of a stopped round, else the full length."""
        o = self.official
        if rnd == self.last_round() and o.round == rnd and o.time is not None:
            return clock_s(o.time) or 0.0
        return self.round_length_s

    def _decision_matches_cards(self) -> None:
        """A decision whose three cards are complete must add up to its type and winner (catches a
        score typed in the wrong order)."""
        o = self.official
        if o.method != OfficialMethod.decision or len(o.judges) != 3 or o.decision_type is None:
            return
        votes: list[Corner | None] = []
        for card in o.judges:
            scores = card.pairs()
            if sorted(scores) != list(range(1, self.scheduled_rounds + 1)):
                return
            red, blue = sum(a for a, _ in scores.values()), sum(b for _, b in scores.values())
            votes.append(None if red == blue else Corner.red if red > blue else Corner.blue)
        draws = votes.count(None)
        win = o.winner
        expected = {
            DecisionType.unanimous: win is not None and votes.count(win) == 3,
            DecisionType.split: win is not None and votes.count(win) == 2 and draws == 0,
            DecisionType.majority: win is not None and votes.count(win) == 2 and draws == 1,
            DecisionType.unanimous_draw: draws == 3,
            DecisionType.majority_draw: draws == 2,
            DecisionType.split_draw: draws == 1 and votes.count(Corner.red) == 1,
        }[o.decision_type]
        if not expected:
            totals = ", ".join("even" if v is None else v.value for v in votes)
            raise ValueError(f"the cards ({totals}) do not give a {o.decision_type.value} decision for "
                             f"{win.value if win else 'nobody'}: check the order (red first) of the scores")


# ---- the evaluation report ----------------------------------------------------------------------------------------


class Proportion(Contract):
    """k of n, with its Wilson 95 % interval (None without cases)."""

    k: int = Field(ge=0)
    n: int = Field(ge=0)
    value: float | None
    low: float | None
    high: float | None
    indicative: bool = Field(description="Fewer cases than the evaluation settings call meaningful.")


class Errors(Contract):
    """Detected against official numbers, over fighter-rounds."""

    n: int = Field(ge=0)
    detected: float = Field(description="Sum of the detected values.")
    official: float = Field(description="Sum of the official values.")
    mae: float | None = Field(description="Mean absolute error.")
    bias: float | None = Field(description="Mean of detected - official.")
    pearson: float | None
    spearman: float | None
    indicative: bool


class Counted(Contract):
    """An event counted in both (knockdowns, takedowns...), matched round by round per fighter."""

    official: int = Field(ge=0)
    detected: int = Field(ge=0)
    matched: int = Field(ge=0)
    precision: Proportion
    recall: Proportion


class Pair(Contract):
    red: int
    blue: int


class OfficialRoundNumbers(Contract):
    sig_landed: int
    sig_attempts: int
    kd: int
    td_landed: int
    td_attempts: int
    ctrl_s: float | None
    sub_att: int | None


class DetectedRoundNumbers(Contract):
    sig_landed: int
    sig_attempts: int
    expected_landed: float = Field(description="Significant strikes the engine credits him: sum of happened x "
                                               "landed x his over the round's strikes.")
    kd: int = Field(description="As the round features count them (possible ones included).")
    kd_significant: int = Field(description="Knockdowns that are significant damage for the engine.")
    td_landed: int
    td_attempts: int
    control_s: float = Field(description="On top on the ground.")
    clinch_control_s: float
    sub_att: int


class FighterRoundEval(Contract):
    corner: Corner = Field(description="The calibration file's corner.")
    name: str
    official: OfficialRoundNumbers
    detected: DetectedRoundNumbers | None = Field(description="None: the round is not in the analysis.")
    catch_estimate: float | None = Field(description="The engine's visibility catch estimate.")
    implied_base_catch: float | None = Field(
        description="expected_landed / official landed / catch_estimate: what unseen.base_catch would be "
                    "here (None below EvalSettings.catch_min_landed official landed strikes).")


class MediaRound(Contract):
    source: str
    name: str | None
    score: Pair


class RoundEval(Contract):
    round: int = Field(ge=1, le=5)
    in_analysis: bool
    source: str | None = Field(description="How the analysis found the round (ocr, break, manual).")
    official_s: float = Field(ge=0, description="The round's official length (a stopped round: its time).")
    fight_s: float | None = Field(description="Fight time of the round in the analysis.")
    coverage: float | None = Field(description="fight_s / official_s.")
    measured_share: float | None
    unattributed_events: int | None
    status: RoundStatus | None
    unmeasured: bool | None = Field(description="'Ölçülemedi': grappling unknown over the limit.")
    stopped: bool = Field(description="The round the bout was stopped in: not on the official cards.")
    compared: bool = Field(description="Scored and measured by the AI and before the stoppage: the rounds the "
                                       "application's 'AI ile uyum' compares (model/official.ts agreement).")
    fighters: list[FighterRoundEval] = Field(max_length=2, description="Red first (the file's corners).")
    official_cards: list[Pair] = Field(description="Each official judge's score before the deductions.")
    official_winner: Corner | None = Field(description="Most of the official judges (None: even or no majority).")
    official_ten_eight: bool | None = Field(description="Most of the official judges scored 10-8 or wider.")
    ai_cards: list[Pair] = Field(description="The AI judges A, B, C before the deductions.")
    ai_winner: Corner | None
    ai_ten_eight: bool | None
    p_red: float | None
    p_blue: float | None
    p_ten_eight: float | None
    level: ConfidenceBand | None
    media: list[MediaRound]


class OutcomeEval(Contract):
    official_method: OfficialMethod
    official_winner: Corner | None
    official_round: int | None
    official_time_s: float | None
    official_decision_type: DecisionType | None
    ai_type: OutcomeType = Field(description="The engine with the ending unknown: what it found itself.")
    ai_winner: Corner | None
    ai_method: str | None = Field(description="Method group (ko_tko, submission, decision, technical, dq, no_contest).")
    ai_round: int | None
    ai_time_s: float | None
    ai_decision_type: DecisionType | None
    withheld: bool
    suggestion_confidence: float | None
    winner_same: bool
    method_same: bool | None
    round_same: bool | None
    time_error_s: float | None
    decision_type_same: bool | None
    cards_winner: Corner | None = Field(description="Decisions: the AI cards' winner with the official ending.")
    cards_decision_type: DecisionType | None
    cards_same: bool | None = Field(description="Decisions: the AI cards gave a result and its winner is the official "
                                                "one (None: not a decision).")


class FightEval(Contract):
    id: str
    event: str
    date: dt.date
    verified: bool
    job_id: str
    red: str
    blue: str
    corners_swapped: bool = Field(description="The analysis has the file's red in its blue corner.")
    corrections: int = Field(ge=0, description="The user's event corrections in the analysis (applied).")
    profile: list[str] = Field(description="finish / decision, close, grappling / striking.")
    rounds: list[RoundEval]
    outcome: OutcomeEval
    notes: list[str]


class DetectionSummary(Contract):
    fighter_rounds: int = Field(ge=0)
    sig_landed: Errors
    sig_expected_landed: Errors
    sig_attempts: Errors
    knockdowns: Counted
    knockdowns_significant: Counted
    takedowns: Counted
    takedown_attempts: Counted
    submission_attempts: Counted
    control: Errors = Field(description="On top on the ground against the official control time.")
    control_with_clinch: Errors


class ScoringSummary(Contract):
    rounds_with_cards: int = Field(ge=0, description="Rounds the official judges and the AI both scored.")
    winner: Proportion = Field(description="AI panel winner = official majority (rounds with an official winner).")
    winner_measured: Proportion = Field(description="The same without the 'Ölçülemedi' rounds.")
    unmeasured: Proportion = Field(description="Share of the rounds the AI marked 'Ölçülemedi'.")
    judge_cards: Proportion = Field(description="Each official card's round winner = the AI panel's.")
    exact_score: Proportion = Field(description="The AI panel's score = the official majority's (e.g. 10-9).")
    ten_eight_precision: Proportion
    ten_eight_recall: Proportion


class OutcomeSummary(Contract):
    fights: int = Field(ge=0)
    winner: Proportion
    method: Proportion
    finish_round: Proportion
    finish_time_mae_s: float | None = Field(description="Bout time between the AI's and the official finish.")
    finish_time_n: int = Field(ge=0)
    finish_time_indicative: bool
    decision_type: Proportion
    cards_winner: Proportion = Field(description="Decisions: the AI cards' winner with the official ending.")


class ReliabilityBin(Contract):
    level: ConfidenceBand
    low: float = Field(ge=0, le=1)
    high: float = Field(ge=0, le=1)
    n: int = Field(ge=0)
    mean_p: float | None = Field(description="Mean probability of the AI's round winner.")
    accuracy: Proportion


class Reliability(Contract):
    bins: list[ReliabilityBin]
    brier_majority: float | None = Field(description="P(red) against the official majority (0/1).")
    brier_share: float | None = Field(description="P(red) against the official judges' red share.")
    n: int = Field(ge=0)
    indicative: bool = Field(description="The Brier scores rest on too few rounds or bouts.")


class CatchSummary(Contract):
    current: float = Field(description="unseen.base_catch of the weights file.")
    implied_median: float | None
    n: int = Field(ge=0, description="Fighter-rounds with official landed strikes and a catch estimate.")
    indicative: bool


class MediaSummary(Contract):
    rounds: int = Field(ge=0)
    winner: Proportion = Field(description="AI panel winner = the media scorers' majority (not official).")


class EvalReport(Contract):
    """calibration/reports/latest.json."""

    format_version: int = CALIBRATION_FORMAT
    eval_version: int = Field(ge=1)
    ai_estimate: bool = Field(default=True, description="Always true: the AI numbers are estimates.")
    disclaimer: str = DISCLAIMER
    ruleset: str
    engine_version: int = Field(ge=1)
    features_version: int = Field(ge=1)
    weights_version: str
    seed: int = Field(ge=0)
    samples: int = Field(ge=1)
    max_level: ConfidenceBand = Field(description="The highest confidence level the application shows.")
    fights: list[FightEval]
    verified_fights: int = Field(ge=0)
    detection: DetectionSummary
    scoring: ScoringSummary
    outcome: OutcomeSummary
    reliability: Reliability
    catch: CatchSummary
    media: MediaSummary
    errors: list[str] = Field(description="Files that could not be evaluated, and why.")


# ---- golden fixtures and the weight search (v2 Bölüm 6.3, 6.4) -------------------------------------------------


class FixtureRound(Contract):
    segment: RoundSegment
    features: RoundFeatures = Field(description="The round's features as the engine read them (cache_hit and "
                                                "compute_ms zeroed: they are not inputs).")


class CaseFixture(Contract):
    """backend/tests/fixtures/calibration/<id>.case.json: everything the judging engine reads of one
    calibration bout (judging/engine.py Case), with the official ending and deductions: the events and
    damage signals inside the rounds, the excluded parts, the rounds with their features, the bout format
    and the tracking quality. Measurements and ids only: no video, frame, local path or free text (the
    user's notes are left out). `eval fixtures` writes it from the analysis; the golden tests and `eval tune`
    judge it without the data dir."""

    format_version: int = Field(default=CALIBRATION_FORMAT, ge=1, le=CALIBRATION_FORMAT)
    fight: str = Field(pattern=SLUG_PATTERN, description="The calibration file's id.")
    job_id: str = Field(pattern=JOB_ID_PATTERN, description="The analysis it was made from.")
    swapped: bool = Field(description="The analysis had the file's red in its blue corner when written.")
    analysis_red: str = Field(min_length=1, max_length=80, description=(
        "The analysis' corner names (public fighter names): the corners are matched again to the file as it is now."))
    analysis_blue: str = Field(min_length=1, max_length=80)
    features_version: int = Field(ge=1)
    fps: float = Field(gt=0)
    frame_count: int = Field(ge=1)
    events: list[FightEvent]
    damage: list[DamageSignal]
    segments: list[ExcludedSegment]
    rounds: list[FixtureRound] = Field(max_length=5)
    bout: BoutConfig
    ending: MatchEnding
    deductions: list[PointDeduction]
    track: dict[int, list[TrackQuality]] = Field(description="Tracking quality per round (the data-quality badge).")


class TuneFold(Contract):
    """One bout left out: the values chosen on the others, and how both weights do on it."""

    fight: str
    chosen: dict[str, float]
    rounds: int = Field(ge=0, description="Its completed rounds with an official winner.")
    tuned: int = Field(ge=0, description="Of these, the AI winner (chosen values) is the official one.")
    current: int = Field(ge=0, description="The same with the current weights.")


class HighGate(Contract):
    """'Yüksek' (the confidence level kept off until this validation): rounds whose AI winner had at
    least the 'high' probability and whose level no cap holds down (unmeasured, close, visibility...:
    only rounds that could show 'Yüksek'), and how often it was the official winner."""

    threshold: float
    rounds: Proportion
    min_rounds: int
    min_accuracy: float
    passes: bool


class TuneReport(Contract):
    """calibration/reports/tuning.json."""

    format_version: int = CALIBRATION_FORMAT
    eval_version: int = Field(ge=1)
    ai_estimate: bool = True
    disclaimer: str = DISCLAIMER
    ruleset: str
    engine_version: int = Field(ge=1)
    base_weights_version: str
    dry_run: bool = Field(description="Unverified files included on request: a trial, no file is proposed.")
    fights: list[str] = Field(description="The bouts searched (verified ones with a fixture).")
    skipped: list[str] = Field(description="Calibration files left out, and why.")
    decision_fights: int = Field(ge=0, description="Decisions with published official cards.")
    card_rounds: int = Field(ge=0, description="Completed rounds with an official majority winner.")
    ten_eight_rounds: int = Field(ge=0, description="Official 10-8 (or wider) rounds.")
    grid: dict[str, list[float]]
    candidates: int = Field(ge=0)
    invalid: int = Field(ge=0, description="Candidates the weights file's rules refuse (e.g. w2 not above w3).")
    ten_eight_searched: bool
    current: Proportion = Field(description="The current weights on every searched bout.")
    best: dict[str, float] = Field(description="The best values on every searched bout (in sample).")
    best_score: Proportion
    folds: list[TuneFold]
    heldout_tuned: Proportion = Field(description="Left out: the chosen values on the bout they did not see.")
    heldout_current: Proportion
    gain_rounds: int
    ten_eight_f1_current: float | None
    ten_eight_f1_tuned: float | None = Field(description="Left out.")
    blocked: list[str] = Field(description="Why no weights file is proposed (empty: one is).")
    proposal: str | None = Field(description="The proposed weights file (calibration/reports), if any.")
    high: HighGate
