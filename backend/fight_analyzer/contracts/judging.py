"""The bout as the user entered it (MatchSetup) and the ABC 2025 judging engine's result
(JudgingResult, GET /jobs/{id}/judging): every round scored by three virtual judges under the
10-Point Must System, with its confidence, and the match outcome.

Everything the engine gives is an AI estimate from 2D video analysis, never an official result.
The way the bout ended and point deductions cannot be read reliably from the video: they are
the user's input (a finish found in the recording is only a suggestion until the user confirms
it). Schema 2.0.0 removed the scorecards of the earlier engine (Aşama 9).
"""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated

from pydantic import Field, model_validator

from .common import JOB_ID_PATTERN, Contract, DataOrigin, VersionedContract
from .fighters import FighterId
from .motion import PhaseTimes
from .tracking import TrackQuality

DISCLAIMER = ("AI tahmini: 2B video analizinden üretilmiştir; resmi hakem kararı ya da resmi maç "
              "sonucu değildir.")


class FinishMethod(StrEnum):
    unknown = "unknown"  # not entered: the system does not guess how the bout ended
    decision = "decision"  # went the distance: the scorecards decide
    # KO or TKO, not told apart: what a confirmed finish suggestion stores by default (a knockdown
    # does not mean a KO; the user may pick KO or TKO instead)
    ko_tko = "ko_tko"
    ko = "ko"
    tko = "tko"
    submission = "submission"
    disqualification = "disqualification"
    referee_stoppage = "referee_stoppage"  # incl. doctor / corner stoppage
    no_contest = "no_contest"
    # stopped by an accidental foul: a technical decision when enough rounds were completed
    # (weights file, outcome.technical_decision_min_completed), otherwise a no contest
    accidental_foul = "accidental_foul"


FINISHES = frozenset({FinishMethod.ko_tko, FinishMethod.ko, FinishMethod.tko, FinishMethod.submission,
                      FinishMethod.disqualification, FinishMethod.referee_stoppage})


class RoundMark(Contract):
    """A round in the analysis video, marked by the user."""

    number: int = Field(ge=1, le=5)
    start_frame: int = Field(ge=0)
    end_frame: int = Field(ge=0, description="Last frame of the round (inclusive).")

    @model_validator(mode="after")
    def _ordered(self) -> RoundMark:
        if self.end_frame < self.start_frame:
            raise ValueError("round must not end before it starts")
        return self


class PointDeduction(Contract):
    """A point taken by the referee (fouls cannot be detected from video: user input)."""

    round: int = Field(ge=1, le=5)
    fighter_id: FighterId
    points: int = Field(ge=1, le=2)
    note: str | None = Field(default=None, max_length=80)


class MatchEnding(Contract):
    """How the bout ended, as entered by the user (official information)."""

    method: FinishMethod = FinishMethod.unknown
    winner: FighterId | None = Field(default=None, description="Required for finishes and disqualifications.")
    round: int | None = Field(default=None, ge=1, le=5)
    time_s: float | None = Field(default=None, ge=0, le=600, description="Time into the final round.")

    @model_validator(mode="after")
    def _consistent(self) -> MatchEnding:
        if self.method in FINISHES and self.winner is None:
            raise ValueError("a finish needs the winning fighter")
        if self.method not in FINISHES and self.winner is not None:
            raise ValueError("only finishes name a winner; decisions are computed from the scorecards")
        if self.method == FinishMethod.accidental_foul and self.round is None:
            raise ValueError("a stoppage by an accidental foul needs its round")
        return self


class MatchSetup(Contract):
    scheduled_rounds: int = Field(default=3, ge=1, le=5,
                                  description="Mirrors BoutConfig (Job.bout), which is the source since 1.7.0.")
    round_length_s: float = Field(default=300, gt=0, le=600, description="Mirrors BoutConfig.")
    rounds: list[RoundMark] = Field(default_factory=list, max_length=5,
                                    description="The user's round marks; each replaces the automatic round of "
                                                "the same number. Effective rounds: Job.rounds.")
    cleared_rounds: list[Annotated[int, Field(ge=1, le=5)]] = Field(
        default_factory=list, max_length=5, description="Automatic rounds the user removed (by number).")
    ending: MatchEnding = Field(default_factory=MatchEnding)
    deductions: list[PointDeduction] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def _rounds(self) -> MatchSetup:
        numbers = [r.number for r in self.rounds]
        if len(set(numbers)) != len(numbers):
            raise ValueError("each round can be marked once")
        if any(n > self.scheduled_rounds for n in numbers):
            raise ValueError("round number beyond the scheduled rounds")
        ordered = sorted(self.rounds, key=lambda r: r.number)
        for a, b in zip(ordered, ordered[1:]):
            if b.start_frame <= a.end_frame:
                raise ValueError("rounds must be in order and must not overlap")
        if any(d.round > self.scheduled_rounds for d in self.deductions):
            raise ValueError("deduction in a round beyond the scheduled rounds")
        return self


class DecisionType(StrEnum):
    unanimous = "unanimous"
    split = "split"
    majority = "majority"
    unanimous_draw = "unanimous_draw"
    majority_draw = "majority_draw"
    split_draw = "split_draw"


DRAWS = frozenset({DecisionType.unanimous_draw, DecisionType.majority_draw, DecisionType.split_draw})


# ---- the user's own card and the official result (v2 Bölüm 5.6) -----------------------------------------------


class RoundScore(Contract):
    """One round on a card: the winner's and the loser's points. Stored by fighter id, so it stays
    with the person when the corners are swapped (contracts/fighters.py swap_fighter_ids)."""

    round: int = Field(ge=1, le=5)
    winner: FighterId | None = Field(description="None: even (10-10, or level after deductions: 9-9).")
    winner_points: int = Field(default=10, ge=0, le=10)
    loser_points: int = Field(ge=0, le=10, description="The other fighter's points (even: the same as the winner's).")

    @model_validator(mode="after")
    def _ordered(self) -> RoundScore:
        if self.winner is None and self.winner_points != self.loser_points:
            raise ValueError("an even round gives both fighters the same points")
        if self.winner is not None and self.winner_points <= self.loser_points:
            raise ValueError("the winner of a round has more points")
        return self


def _unique_rounds(scores: list[RoundScore]) -> None:
    numbers = [s.round for s in scores]
    if len(set(numbers)) != len(numbers):
        raise ValueError("each round can be scored once")


def _judge_scores(scores: list[RoundScore]) -> None:
    """10-10, 10-9, 10-8 or 10-7 for either fighter: the scores a judge gives a round."""
    _unique_rounds(scores)
    for s in scores:
        if s.winner_points != 10 or not 7 <= s.loser_points <= 10:
            raise ValueError("a round is scored 10-10, 10-9, 10-8 or 10-7")


class UserScorecard(Contract):
    """'Kendi kartın' (v2 Bölüm 5.6): the user's own score of the rounds, as a judge scores them:
    10-10, 10-9, 10-8 or 10-7, before the referee's deductions (the interface takes those off like
    on the AI cards). The user's input; it never changes the AI cards."""

    rounds: list[RoundScore] = Field(default_factory=list, max_length=5)

    @model_validator(mode="after")
    def _scores(self) -> UserScorecard:
        _judge_scores(self.rounds)
        return self


class OfficialJudge(Contract):
    """One official judge's card as published: every round 10-10, 10-9, 10-8 or 10-7 for either fighter
    (user decision, 16 Dec 2026), every round optional."""

    name: str | None = Field(default=None, max_length=60)
    rounds: list[RoundScore] = Field(default_factory=list, max_length=5)

    @model_validator(mode="after")
    def _scores(self) -> OfficialJudge:
        _judge_scores(self.rounds)
        return self


class OfficialResult(Contract):
    """'Resmi sonuç' (v2 Bölüm 5.6): the official result of the bout as the user entered it from an
    official source. A record of its own: it never changes the AI cards ('Bitişi resmi sonuçtan
    uygula' copies its ending into the match details when none is entered). Stored by fighter id
    (it stays with the person when the corners are swapped); exported for the validation of the AI
    estimate (v2 Bölüm 6).

    method: a finish (ko_tko, ko, tko, submission, disqualification, referee_stoppage) names its
    winner; 'decision' names the winner or none (a draw); 'accidental_foul' is a technical decision
    (a winner, or none: a technical draw) or a no contest by an accidental foul, with its round;
    'no_contest' names none."""

    method: FinishMethod
    winner: FighterId | None = None
    decision_type: DecisionType | None = Field(default=None, description="Decisions: how the judges split.")
    round: int | None = Field(default=None, ge=1, le=5, description="The round the bout ended in.")
    time_s: float | None = Field(default=None, ge=0, le=600, description="Time into that round.")
    judges: list[OfficialJudge] = Field(default_factory=list, max_length=3, description="Official cards (optional).")

    @model_validator(mode="after")
    def _consistent(self) -> OfficialResult:
        m = self.method
        if m == FinishMethod.unknown:
            raise ValueError("an official result has a method")
        if m in FINISHES and self.winner is None:
            raise ValueError("a finish needs the winning fighter")
        if m == FinishMethod.no_contest and self.winner is not None:
            raise ValueError("a no contest has no winner")
        if m in FINISHES or m == FinishMethod.no_contest:
            if self.decision_type is not None:
                raise ValueError("only decisions have a decision type")
        elif self.decision_type is not None and (self.decision_type in DRAWS) != (self.winner is None):
            raise ValueError("a draw has no winner, a decision with a winner is no draw")
        if m == FinishMethod.accidental_foul and self.round is None:
            raise ValueError("a stoppage by an accidental foul needs its round")
        return self


# ---- ABC 2025 judging engine (v2 Bölüm 4) ----------------------------------------------------------------------


class DecidedBy(StrEnum):
    """What decided a judge's round (ABC 2025)."""

    effective_techniques = "effective_techniques"  # damage, dominance x duration: the effectiveness E
    aggressiveness = "aggressiveness"  # last resort, no order between the two: the larger difference
    area_control = "area_control"
    tie_break = "tie_break"  # a completed round is never 10-10: the first difference, however small ("very close")
    even = "even"  # 10-10: only in a round that did not run its course (or nothing at all told them apart)


class ReasonCode(StrEnum):
    """Why a judge scored a round as he did. The text comes from a template in the interface
    (labels.ts); a reason carries only its code, its numbers and the evidence."""

    effective_techniques = "effective_techniques"  # E red / blue, margin
    aggressiveness = "aggressiveness"
    area_control = "area_control"
    tie_break = "tie_break"  # by: effective / last_resort / landed / attempts
    even_partial = "even_partial"  # 10-10 in a round that did not run its course
    tie_unbroken = "tie_unbroken"  # nothing told them apart in a completed round
    damage = "damage"  # damage signs of both fighters by type
    strikes = "strikes"  # landed strikes (expected, weighted) and significant ones landed
    dominance = "dominance"  # control, active control, one-sided time, grappling actions, time share
    ten_eight_damage = "ten_eight_damage"  # 10-8: significant damage (and the round margin)
    ten_eight_dominance = "ten_eight_dominance"  # 10-8: serious dominance, some damage, almost no offense back
    ten_seven = "ten_seven"
    ten_eight_margin_short = "ten_eight_margin_short"  # significant damage, but the round margin is too small
    no_ten_eight_without_damage = "no_ten_eight_without_damage"  # dominance without damage is never 10-8
    deduction = "deduction"  # points taken by the referee in this round
    insufficient_data = "insufficient_data"  # too little of the round measured: the most likely score anyway
    grappling_unmeasured = "grappling_unmeasured"  # much of the grappling unseen: the score rests on what was seen
    round_unmeasured = "round_unmeasured"  # "Ölçülemedi": most of the grappling unseen; the score only in the details
    no_data = "no_data"  # "Puanlanamadı (veri yok)": not in the recording, excluded, or nothing told them apart
    # the match (outcome.summary_reasons)
    finish = "finish"  # method, round, time; confirmed by the user or suggested from the recording
    rounds_won = "rounds_won"  # the rounds the panel gave each fighter and the cards
    round_reason = "round_reason"  # why a won round went his way: `of` = the round's reason code
    draw = "draw"  # the cards end level
    recording_incomplete = "recording_incomplete"  # the recording ends before the scheduled distance, no finish
    rounds_unscored = "rounds_unscored"  # rounds the cards cannot count (not recorded, excluded, no data)
    unmeasured_pivotal = "unmeasured_pivotal"  # "Kesin tahmin yok": an unmeasured round could change the result
    assumed_decision = "assumed_decision"  # no ending entered: every round is in the recording, a decision assumed
    technical_decision = "technical_decision"  # accidental foul after enough completed rounds: the cards decide
    no_contest = "no_contest"  # entered by the user, or an accidental foul too early
    disqualification = "disqualification"  # entered by the user


class EdgeStrength(StrEnum):
    none = "none"
    slight = "slight"
    clear = "clear"
    large = "large"
    unmeasured = "unmeasured"  # could not be told (grappling not measured)


class DominanceLevel(StrEnum):
    none = "none"
    some = "some"
    serious = "serious"  # the 10-8 level (with some damage)
    overwhelming = "overwhelming"  # the 10-7 level


class Corner(StrEnum):
    """Corner-named fields of the new engine use red / blue (fighter_a is always red)."""

    red = "red"
    blue = "blue"


class RoundStatus(StrEnum):
    complete = "complete"  # ran its course (a part missing from the recording is a data-quality matter)
    partial = "partial"  # stopped early (finish, accidental foul), or the recording ends inside it: 10-10 possible
    excluded = "excluded"  # in the recording, but all of it excluded: not scored
    no_data = "no_data"  # "Puanlanamadı": not in the recording, or nothing at all told the fighters apart


class Sensitivity(StrEnum):
    """What could turn a judge's round to the other fighter (lowers the confidence, never the score)."""

    visibility = "visibility"  # the less visible fighter's volume raised by the estimated catch gap
    unknown_outcomes = "unknown_outcomes"  # without the strikes whose outcome could not be told
    unattributed = "unattributed"  # the events of uncertain attribution given to one fighter


class ConfidenceBand(StrEnum):
    """How sure the AI estimate is, lowest first. 'high' stays off until the Bölüm 6 validation
    (weights file, confidence.max_level); the probability is shown either way."""

    very_close = "very_close"  # "Çok yakın"
    low = "low"
    medium = "medium"
    high = "high"


class ConfidenceCap(StrEnum):
    """Why a confidence level is lower than its probability alone would give."""

    close = "close"  # a completed round decided by the tie-break ("çok yakın")
    judges_split = "judges_split"  # the three judges do not agree on the round
    visibility = "visibility"  # Sensitivity: the catch gap could turn the round
    unknown_outcomes = "unknown_outcomes"
    unattributed = "unattributed"
    grappling_unmeasured = "grappling_unmeasured"
    insufficient_data = "insufficient_data"
    unmeasured = "unmeasured"  # "Ölçülemedi"
    legacy_outcomes = "legacy_outcomes"  # analysed before strike outcomes existed: process again
    max_level = "max_level"  # held at the highest level allowed before validation
    close_rounds = "close_rounds"  # match: very close rounds could change the result
    low_data_rounds = "low_data_rounds"  # match: rounds of poor data could change the result
    suggested = "suggested"  # match: a finish found in the recording, not yet confirmed by the user


class FinishSignal(StrEnum):
    """What in the recording says the bout was stopped (a suggestion; the user confirms it)."""

    round_short = "round_short"  # the last round in the recording ended before its length
    between_rounds = "between_rounds"  # no next round although the scheduled rounds are not done
    clock_stopped = "clock_stopped"  # the scorebug clock was read stopped with time left
    post_fight = "post_fight"  # the broadcast shows no fight afterwards (scorebug gone or clock stopped)
    recording_continues = "recording_continues"  # the video goes on long enough after it without fighting
    late_knockdown = "late_knockdown"  # a (possible) knockdown shortly before the stop
    late_damage = "late_damage"  # heavy head strikes / wobble shortly before the stop
    late_submission = "late_submission"  # a submission attempt or submission danger shortly before the stop


class SuggestedFinish(StrEnum):
    ko_tko = "ko_tko"  # the video cannot tell a KO from a TKO; the user confirms which
    submission = "submission"
    unknown = "unknown"  # stopped, the way it ended cannot be told


class TimeSource(StrEnum):
    clock = "clock"  # the scorebug clock (round length - seconds left)
    video = "video"  # fight time of the round in the video (no readable clock)
    round_end = "round_end"  # stopped between rounds: the full round
    user = "user"  # entered by the user


class OutcomeType(StrEnum):
    finish = "finish"
    decision = "decision"
    technical_decision = "technical_decision"
    no_contest = "no_contest"
    dq = "dq"
    incomplete = "incomplete"  # "Kayıt tamamlanmadı": no winner, only who leads on the cards


ReasonParam = float | int | str | None


class JudgingReason(Contract):
    """A reason as code, numbers and evidence; the text comes from a template (labels.ts)."""

    code: ReasonCode
    round: int | None = Field(default=None, ge=1, le=5, description="The round it is about (match reasons).")
    params: dict[str, ReasonParam] = Field(default_factory=dict)
    evidence_event_ids: list[str] = Field(default_factory=list, description="Event ids (or damage signal ids).")


class JudgingEdge(Contract):
    """Who was ahead on damage (or on the ground and in the clinch) and how clearly."""

    side: Corner | None
    strength: EdgeStrength
    red: float
    blue: float


class TopAttack(Contract):
    event_id: str
    corner: Corner
    contribution: float = Field(ge=0, description="Its share of the fighter's effectiveness E (judge A).")


class JudgeRound(Contract):
    """One virtual judge's score of one round (after the referee's deductions)."""

    judge_id: str
    red: int | None = Field(ge=0, le=10, description="None: the round could not be scored.")
    blue: int | None = Field(ge=0, le=10)
    winner: Corner | None = Field(description="None: 10-10, level after deductions, or not scored.")
    decided_by: DecidedBy
    margin: float = Field(description="(E_red - E_blue) / (E_red + E_blue).")
    effectiveness_red: float = Field(ge=0)
    effectiveness_blue: float = Field(ge=0)
    close: bool = Field(description="A completed round decided by the tie-break.")
    sensitivity: list[Sensitivity]
    deducted_red: int = Field(ge=0)
    deducted_blue: int = Field(ge=0)
    reasons: list[JudgingReason] = Field(max_length=4)


class FighterRound(Contract):
    """What the round shows of one fighter (the same for every judge)."""

    corner: Corner
    significant_damage: bool
    dominance_level: DominanceLevel
    effective_time_share: float = Field(ge=0, le=1)
    damage_immediate: float = Field(ge=0, description="D_imm.")
    damage_cumulative: float = Field(ge=0, description="D_cum.")
    dominance: float = Field(ge=0, description="Dom: dominance x duration.")
    landed: float = Field(ge=0, description="Weighted expected landed strikes.")


class RoundConfidence(Contract):
    p_red: float = Field(ge=0, le=1, description="Monte Carlo: the panel gives the round to red.")
    p_blue: float = Field(ge=0, le=1)
    p_ten_eight: float = Field(ge=0, le=1, description="A majority of the cards has 10-8 or wider.")
    p_result: float = Field(ge=0, le=1, description="The panel gives the round as the cards do.")
    level: ConfidenceBand
    caps: list[ConfidenceCap]


class DataGrade(StrEnum):
    """The data quality badge of a round (v2 Bölüm 5.5): how far its measurements can be trusted.
    Shown next to the cards, never part of the score (weights file, data_quality)."""

    good = "good"  # "İyi"
    fair = "fair"  # "Orta"
    poor = "poor"  # "Düşük"


class DataIssueCode(StrEnum):
    """Why a round's data quality is lower (the badge's reasons)."""

    unmeasured_time = "unmeasured_time"  # fight time without both fighters measured ("Raundun %40'ı ölçülemedi")
    no_footage = "no_footage"  # a fighter is not in the picture (eksik görüntü)
    camera = "camera"  # far camera or a view after a cut in which he cannot be told apart (kamera açısı)
    overlap = "overlap"  # the fighters overlap and could not be verified by appearance (örtüşme)
    image = "image"  # low image quality: resolution, blur, low keypoint confidence
    grappling_unknown = "grappling_unknown"  # the grappling state is mostly unknown (grappling ölçülemedi)


class DataIssue(Contract):
    code: DataIssueCode
    share: float = Field(ge=0, le=1, description=(
        "Share of the round's fight time it concerns (a tracking cause: the worse of the two fighters)."))


class RoundDataQuality(Contract):
    recorded_s: float = Field(ge=0, description="Video seconds of the round, excluded parts included.")
    fight_s: float = Field(ge=0, description="Fight time: excluded parts removed.")
    measured_share: float | None = Field(description="Fight time with both fighters measured.")
    unknown_share: float | None = Field(description="Grappling state unknown (None: analysed before the states).")
    hidden_share: float | None = Field(
        description="Part of the unknown time estimated as tied up (gizli rakip çıkarımı): evidence, not a measurement.")
    grappling_unmeasured: bool
    insufficient_data: bool
    unattributed_events: int = Field(ge=0, description="'Kime ait belirsiz': counted for nobody.")
    unknown_outcome_strikes: int = Field(ge=0)
    legacy_outcomes: bool = Field(description="Analysed before strike outcomes existed (schema 1.11.0).")
    catch_red: float | None = Field(
        description="Estimated share of red's strikes the camera can catch (visibility; None: not measured).")
    catch_blue: float | None
    volume_uncertainty_red: float = Field(
        ge=0, description="Relative uncertainty of red's unseen strike volume used by the Monte Carlo.")
    volume_uncertainty_blue: float = Field(ge=0)
    track: list[TrackQuality] = Field(default_factory=list, max_length=2,
                                      description="Tracking quality of both fighters in the round.")
    grade: DataGrade | None = Field(default=None, description=(
        "'İyi' / 'Orta' / 'Düşük' (engine 3, schema 2.2.0; data_quality.py); None only in older results."))
    issues: list[DataIssue] = Field(default_factory=list, description="Its reasons, largest share first.")


class JudgedRound(Contract):
    index: int = Field(ge=1, le=5)
    status: RoundStatus
    unmeasured: bool = Field(
        description="'Ölçülemedi': grappling unknown share over the threshold. The cards show 'Ölçülemedi'; the "
                    "most likely score stays in the details with a low confidence.")
    start_frame: int | None = Field(ge=0)
    end_frame: int | None = Field(ge=0)
    phase_split: PhaseTimes | None
    red: int | None = Field(ge=0, le=10, description="The panel's score: the most common among the majority.")
    blue: int | None = Field(ge=0, le=10)
    winner: Corner | None = Field(description="Two or three judges agree; None: 10-10, split, or not scored.")
    decided_by: DecidedBy | None = Field(description="Of the first judge (A, B, C) that agrees with the panel.")
    margin: float | None
    fighters: list[FighterRound] = Field(max_length=2, description="Red first; empty when not scored.")
    damage_edge: JudgingEdge | None
    grappling_edge: JudgingEdge | None
    top_attacks: list[TopAttack] = Field(max_length=5)
    judges: list[JudgeRound] = Field(max_length=3)
    reasons: list[JudgingReason] = Field(description="Round-level notes (not scored, unmeasured).")
    confidence: RoundConfidence | None
    data_quality: RoundDataQuality | None


class JudgeTotal(Contract):
    judge_id: str
    red: int = Field(ge=0)
    blue: int = Field(ge=0)
    winner: Corner | None


class OutcomeConfidence(Contract):
    p_red: float = Field(ge=0, le=1)
    p_blue: float = Field(ge=0, le=1)
    p_draw: float = Field(ge=0, le=1)
    p_result: float = Field(ge=0, le=1, description="The result as announced (or, unconfirmed finish: its suggestion).")
    level: ConfidenceBand
    caps: list[ConfidenceCap]
    pivotal_rounds: list[int] = Field(description="Uncertain rounds that could change the result.")


class FinishSuggestion(Contract):
    """'Bitiş tespit edildi: R2 3:32, KO/TKO. Onayla / Düzelt': found in the recording, never applied
    as fact until the user confirms it (MatchEnding)."""

    round: int = Field(ge=1, le=5)
    time_s: float = Field(ge=0, description="Into the round.")
    time_source: TimeSource
    method: SuggestedFinish
    winner: Corner | None
    confidence: float = Field(ge=0, le=1)
    level: ConfidenceBand
    signals: list[FinishSignal]
    evidence_event_ids: list[str]


class MatchOutcome(Contract):
    type: OutcomeType
    winner: Corner | None = Field(description="None: draw, no contest, incomplete, withheld, or unknown.")
    withheld: bool = Field(description="'Kesin tahmin yok': an unmeasured round could change the result.")
    method: FinishMethod | None = Field(description="Finishes: as confirmed by the user (None while suggested).")
    round: int | None = Field(ge=1, le=5)
    time_s: float | None = Field(ge=0)
    time_source: TimeSource | None
    user_confirmed: bool = Field(description="The ending was entered or confirmed by the user.")
    decision_type: DecisionType | None
    judge_totals: list[JudgeTotal] = Field(max_length=3)
    through_round: int | None = Field(
        ge=1, le=5, description="The cards count up to this round (incomplete: who leads at its end).")
    leader: Corner | None = Field(description="Incomplete: who leads on the cards (None: level, or withheld).")
    summary_reasons: list[JudgingReason] = Field(description="Why the winner won (the decision card's text).")
    confidence: OutcomeConfidence | None = Field(description="None: the ending is the user's input.")


class JudgingResult(VersionedContract):
    """GET /jobs/{id}/judging: the ABC 2025 judging engine (v2 Bölüm 4). An AI estimate, never an
    official result. The cards are the deterministic point estimate; the Monte Carlo only gives
    their confidence."""

    job_id: str = Field(pattern=JOB_ID_PATTERN)
    data_origin: DataOrigin
    ai_estimate: bool = Field(default=True, description="Always true: not an official result.")
    disclaimer: str = DISCLAIMER
    ruleset: str
    engine_version: int = Field(ge=1)
    weights_version: str
    seed: int = Field(ge=0)
    samples: int = Field(ge=1)
    scheduled_rounds: int = Field(ge=1, le=5)
    round_length_s: float = Field(gt=0)
    rounds: list[JudgedRound] = Field(max_length=5)
    outcome: MatchOutcome
    finish_suggestion: FinishSuggestion | None
    stopped_round: int | None = Field(default=None, ge=1, le=5, description=(
        "The round a stoppage the user entered or confirmed (finish, disqualification, no contest) ended the "
        "bout in: off the cards, its estimate stays in `rounds` for the details only (engine 4, schema 2.3.0). "
        "None without one; a technical decision scores its stopped round."))


class JudgingOutcome(VersionedContract):
    """GET /jobs/{id}/judging/outcome: only the match outcome of GET /judging (the same cached
    result), for the history list. An AI estimate, never an official result."""

    job_id: str = Field(pattern=JOB_ID_PATTERN)
    data_origin: DataOrigin
    ai_estimate: bool = Field(default=True, description="Always true: not an official result.")
    disclaimer: str = DISCLAIMER
    engine_version: int = Field(ge=1)
    outcome: MatchOutcome


# ---- the live round card (v2 Bölüm 5) ---------------------------------------------------------------------------


class LivePhase(StrEnum):
    """Where the playback moment is in the bout."""

    no_rounds = "no_rounds"  # no round boundaries in effect: nothing can be scored
    before = "before"  # before the first round
    round = "round"  # inside a round
    between = "between"  # after a round, before the next one
    after = "after"  # after the last round in the recording


class LiveThresholds(Contract):
    """The 10-8 lines the round card marks on its bars (weights file, ten_eight)."""

    damage_immediate: float = Field(gt=0, description="D_imm that is significant damage.")
    damage_cumulative: float = Field(gt=0, description="D_cum that is significant damage.")
    dominance: float = Field(gt=0, description="Dom of serious dominance.")
    time_share: float = Field(ge=0, le=1, description="Effective time share of the dominance path.")


class LiveRound(VersionedContract):
    """GET /jobs/{id}/judging/live?frame=N: the round at the playback moment as the cards would
    score it from what is known by then (the live round card). Inside a round it is scored as a
    round still going on ('partial') from the events and damage signals that ended by the frame;
    on the round's last frame its cards and confidence are those of that round of GET /judging
    (its data quality has no tracking summary). An AI estimate, never an official result."""

    job_id: str = Field(pattern=JOB_ID_PATTERN)
    data_origin: DataOrigin
    ai_estimate: bool = Field(default=True, description="Always true: not an official result.")
    disclaimer: str = DISCLAIMER
    frame: int = Field(ge=0)
    phase: LivePhase
    round: int | None = Field(ge=1, le=5, description=(
        "Inside: the round; between / after: the last round that ended; before: the first round."))
    start_frame: int | None = Field(ge=0)
    end_frame: int | None = Field(ge=0, description="The round's last frame in effect.")
    until_frame: int | None = Field(ge=0, description="The round was judged up to this frame (inclusive).")
    ongoing: bool = Field(description="Inside a round that goes on after the frame: the estimate can change.")
    fight_s: float | None = Field(ge=0, description="Fight time of the round so far (excluded parts removed).")
    judged: JudgedRound | None = Field(description=(
        "Inside a round on the cards only; between rounds GET /judging has the card."))
    thresholds: LiveThresholds
