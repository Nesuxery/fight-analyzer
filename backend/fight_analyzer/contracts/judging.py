"""Round scoring under the Unified Rules of MMA (10-Point Must) by three virtual judges.

Everything here is an AI estimate from 2D video analysis, never an official
result. Round boundaries, the way the bout ended and point deductions cannot
be read reliably from the video, so they are entered by the user (MatchSetup)
and reported as such.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated

from pydantic import Field, model_validator

from .common import JOB_ID_PATTERN, Contract, DataOrigin, VersionedContract
from .events import EventType
from .fighters import Fighter, FighterId
from .motion import PhaseTimes
from .tracking import TrackQuality

DISCLAIMER = ("AI tahmini: 2B video analizinden üretilmiştir; resmi hakem kararı ya da resmi maç "
              "sonucu değildir.")


class FinishMethod(StrEnum):
    unknown = "unknown"  # not entered: the system does not guess how the bout ended
    decision = "decision"  # went the distance: the scorecards decide
    ko = "ko"
    tko = "tko"
    submission = "submission"
    disqualification = "disqualification"
    referee_stoppage = "referee_stoppage"  # incl. doctor / corner stoppage
    no_contest = "no_contest"
    # stopped by an accidental foul: a technical decision when enough rounds were completed
    # (weights file, outcome.technical_decision_min_completed), otherwise a no contest
    accidental_foul = "accidental_foul"


FINISHES = frozenset({FinishMethod.ko, FinishMethod.tko, FinishMethod.submission,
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


class Criterion(StrEnum):
    """Unified Rules judging criteria in their order of priority."""

    effective_striking_grappling = "effective_striking_grappling"
    effective_aggressiveness = "effective_aggressiveness"  # only when the first is even
    cage_control = "cage_control"  # only when the first two are even


class ConfidenceLevel(StrEnum):
    low = "low"
    medium = "medium"
    high = "high"


class FighterRoundEvidence(Contract):
    """What the analysis measured for one fighter in one round (excluded parts left out)."""

    fighter_id: FighterId
    strike_attempts: int = Field(ge=0, description="Punch and knee attempts.")
    kick_attempts: int = Field(ge=0)
    possible_contact_strikes: int = Field(ge=0, description="Attempts whose limb overlapped the opponent in 2D.")
    possible_impact_strikes: int = Field(
        ge=0, description="Possible contact followed by the opponent's head snapping (sign of impact, unverified).")
    possible_knockdowns: int = Field(ge=0, description="Scored by this fighter, with enough evidence.")
    possible_takedowns: int = Field(ge=0)
    takedowns_to_control: int = Field(ge=0, description="Takedowns followed by top position.")
    control_s: float = Field(ge=0, description="Estimated top control on the ground.")
    advance_s: float = Field(ge=0)
    retreat_s: float = Field(ge=0)
    measured_s: float = Field(ge=0, description="Time this fighter could be measured.")
    identity_uncertain_s: float = Field(ge=0)
    uncertain_events: int = Field(ge=0, description="Possible knockdowns/takedowns below the evidence threshold.")


class KeyMoment(Contract):
    event_id: str
    time_s: float = Field(ge=0)
    fighter_id: FighterId | None
    type: EventType
    label: str
    confidence: float = Field(ge=0, le=1)
    uncertain: bool = True


class EdgeSummary(Contract):
    edge: FighterId | None = Field(description="Who had the advantage, if the evidence shows one.")
    text: str


class RoundAssessment(Contract):
    """Evidence and confidence of one round; the same for all judges."""

    number: int = Field(ge=1, le=5)
    marked: bool = Field(description="False: no rounds were marked and the whole video stands in for round 1.")
    start_frame: int
    end_frame: int
    start_s: float
    end_s: float
    recorded_s: float = Field(description="Fight time in the recording (excluded parts removed).")
    partial: bool = Field(description="Shorter than the scheduled round length.")
    scorable: bool = Field(description="Enough measured fight time to score the round.")
    unscorable_reason: str | None = None
    evidence: list[FighterRoundEvidence] = Field(min_length=2, max_length=2)
    key_moments: list[KeyMoment]
    damage: EdgeSummary
    grappling: EdgeSummary
    not_measured: list[str]
    confidence: float = Field(ge=0, le=1)
    confidence_level: ConfidenceLevel
    confidence_notes: list[str]


class JudgeProfile(Contract):
    judge_id: str
    name: str
    description: str


class CriterionMargin(Contract):
    criterion: Criterion
    red: float
    blue: float
    decisive: bool = Field(description="The difference was large enough for this judge.")


class JudgeRoundScore(Contract):
    round: int
    scored: bool = Field(description="False: not enough data; the round is left out of the totals.")
    red: int = Field(ge=5, le=10)
    blue: int = Field(ge=5, le=10)
    winner: FighterId | None = Field(description="None: 10-10.")
    deciding_criterion: Criterion | None
    criteria: list[CriterionMargin]
    deductions: dict[str, int] = Field(default_factory=dict, description="fighter_id -> points taken this round.")
    reasons: list[str]


class JudgeScorecard(Contract):
    judge: JudgeProfile
    rounds: list[JudgeRoundScore]
    total_red: int
    total_blue: int
    winner: FighterId | None = Field(description="None: the card is a draw.")


class RoundSummary(Contract):
    """Round across the three judges."""

    number: int
    scored: bool
    red: int = Field(description="Most common red score among the judges.")
    blue: int
    winner: FighterId | None
    judges_agree: int = Field(ge=0, le=3, description="Judges that gave this winner (or 10-10).")
    reason: str
    confidence: float = Field(ge=0, le=1)
    confidence_level: ConfidenceLevel


class DecisionType(StrEnum):
    unanimous = "unanimous"
    split = "split"
    majority = "majority"
    unanimous_draw = "unanimous_draw"
    majority_draw = "majority_draw"
    split_draw = "split_draw"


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


class VerdictStatus(StrEnum):
    decision = "decision"  # computed from the three AI scorecards
    finish = "finish"  # entered by the user; scorecards do not decide
    no_contest = "no_contest"
    not_computed = "not_computed"  # incomplete recording / unknown ending


class MatchVerdict(Contract):
    status: VerdictStatus
    method: FinishMethod
    decision_type: DecisionType | None
    winner: FighterId | None
    cards: list[str] = Field(description="Card totals, e.g. '29-28'.")
    summary: str
    reasons: list[str]
    source: str = Field(description="'ai_estimate' or 'user_input'.")
    confidence: float | None = Field(default=None, ge=0, le=1)
    confidence_level: ConfidenceLevel | None = None
    notes: list[str]


class Scorecards(VersionedContract):
    job_id: str = Field(pattern=JOB_ID_PATTERN)
    data_origin: DataOrigin
    ai_estimate: bool = Field(default=True, description="Always true: not an official result.")
    disclaimer: str = DISCLAIMER
    method: str
    fighters: list[Fighter]
    setup: MatchSetup
    rounds: list[RoundAssessment]
    round_summaries: list[RoundSummary]
    judges: list[JudgeScorecard] = Field(min_length=3, max_length=3)
    verdict: MatchVerdict
    warnings: list[str]
