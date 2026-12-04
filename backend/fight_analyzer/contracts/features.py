"""Round features (v2 Bölüm 3.5): what the judging engine (Bölüm 4) will read, per fighter,
for any stretch of the bout: a round, the whole bout, or up to the playback moment.

Measurements only, no scores: every value comes from the detected events with the
user's corrections applied, the 10 Hz motion signals and the per-frame grappling
states (fight_analyzer/features.py). Excluded parts (replays, breaks...) are not
fight time in any scope. Events of uncertain attribution ("Kime ait belirsiz") are
in no fighter's numbers: they have a group of their own (`unattributed`).

Values that rest on estimates carry their confidence (0..1); `None` means it could not
be measured in the stretch, never zero.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import Field

from .common import JOB_ID_PATTERN, Contract, DataOrigin, VersionedContract
from .events import TargetZone
from .fighters import FighterId
from .motion import PhaseTimes


class ScopeKind(StrEnum):
    round = "round"  # one round in effect (Job.rounds)
    bout = "bout"  # the whole video
    until = "until"  # from the start of the video up to a frame (the playback moment)


class ScoredValue(Contract):
    value: float | None = Field(description="None: not measurable in the stretch.")
    confidence: float = Field(ge=0, le=1)


class ZoneStrikes(Contract):
    zone: TargetZone | None = Field(description="None: the target zone could not be measured.")
    attempts: int = Field(ge=0)
    landed: int = Field(ge=0)


class StrikeFeatures(Contract):
    attempts: int = Field(ge=0, description="Strike attempts of every kind (punch, kick, knee, elbow, ground strike).")
    landed: int = Field(ge=0, description="Estimated as landed.")
    blocked: int = Field(ge=0)
    missed: int = Field(ge=0)
    unknown: int = Field(ge=0, description="Outcome not told (not 'missed'); analyses before 1.11.0 count here too.")
    accuracy: float | None = Field(description="landed / attempts; None without attempts.")
    significant_attempts: int = Field(ge=0)
    significant_landed: int = Field(ge=0)
    significant_accuracy: float | None
    significant_by_zone: list[ZoneStrikes] = Field(description="Significant strikes by target zone (head, body, leg).")
    knockdowns: int = Field(ge=0, description="Knockdowns scored (possible ones included).")


class DamageFeatures(Contract):
    """Damage this fighter caused (signals credited to him)."""

    immediate_score: float = Field(
        ge=0, description="Sum of severity x confidence of the immediate signals (knockdown, heavy head strike, "
                          "wobble, forced retreat, submission danger). A measurement, not a judging weight.")
    cumulative_score: float = Field(
        ge=0, description="The same for the cumulative signals (output drop, visible injury set by the user).")
    by_type: dict[str, int] = Field(description="Signal counts by DamageType.")
    signal_ids: list[str]


class SubmissionFeature(Contract):
    event_id: str
    time_s: float = Field(ge=0)
    confidence: float = Field(ge=0, le=1)
    danger: float | None = Field(
        default=None, ge=0, le=1, description="Severity of its submission-danger signal (None: none was found).")


class GrapplingFeatures(Contract):
    takedowns: int = Field(ge=0, description="Landed takedowns (brief ones included).")
    brief_takedowns: int = Field(ge=0)
    takedown_attempts: int = Field(ge=0, description="Attempts, landed ones included.")
    control_s: float = Field(ge=0, description="On top on the ground (estimated; user spans included).")
    clinch_control_s: float = Field(ge=0, description="Clinch control (low confidence; the cage is not measured).")
    active_control_s: float = Field(
        ge=0, description="Control during which he kept striking or held a submission attempt.")
    submission_attempts: list[SubmissionFeature] = Field(description="Possible submission attempts with their danger.")
    reversals: int = Field(ge=0)
    get_ups: int = Field(ge=0)


class DominanceFeatures(Contract):
    """Dominance and duration (ABC 2025), from motion/dominance.py."""

    one_sided_s: ScoredValue = Field(description="On offense while the measured opponent attempted nothing.")
    offensive_pace: ScoredValue = Field(description="Significant attempts, grappling attempts and combinations per minute.")
    effective_time_share: ScoredValue = Field(description="Share of fight time with effective techniques imposed.")


class LastResortFeatures(Contract):
    """The last-resort criteria: aggressiveness and fighting area control (0..1 each)."""

    aggressiveness: ScoredValue
    area_control: ScoredValue
    components: dict[str, float] = Field(description="What the dominance and last-resort values are made of.")
    not_measured: list[str] = Field(description="Parts that one camera cannot measure (e.g. the octagon centre).")


class VisibilityFeatures(Contract):
    """How well the camera saw this fighter's strikes: a fighter seen from behind loses attempts."""

    facing_away_share: float | None = Field(description="Share of his measured samples with his back to the camera.")
    wrists_measured_share: float | None = Field(description="Mean share of frames with his wrists measured.")


class FighterQuality(Contract):
    measured_s: float = Field(ge=0, description="Fight time with valid measurements of him.")
    measured_share: float | None = Field(description="measured_s / fight time; None without fight time.")
    mean_event_confidence: float | None = Field(description="Mean detector confidence of his counted events.")
    events: int = Field(ge=0, description="His counted events.")
    unattributed_events: int = Field(
        ge=0, description="Events detected as his but of uncertain attribution (counted for nobody).")


class FighterFeatures(Contract):
    fighter_id: FighterId
    strikes: StrikeFeatures
    damage: DamageFeatures
    grappling: GrapplingFeatures
    dominance: DominanceFeatures
    last_resort: LastResortFeatures
    visibility: VisibilityFeatures
    quality: FighterQuality


class UnattributedFeatures(Contract):
    """'Kime ait belirsiz': events below the attribution threshold, counted for nobody."""

    events: int = Field(ge=0)
    strikes: int = Field(ge=0)
    landed: int = Field(ge=0)
    inferred_only: int = Field(ge=0, description="Of these, seen only by inferring the opponent's identity.")


class ScopeQuality(Contract):
    measured_share: float | None = Field(description="Fight time with both fighters measured, share.")
    mean_event_confidence: float | None
    unattributed_share: float | None = Field(
        description="Share of the events with an actor whose attribution is uncertain.")


class RoundFeatures(Contract):
    scope: ScopeKind
    round: int | None = Field(default=None, description="Round number (scope 'round').")
    start_frame: int = Field(ge=0)
    end_frame: int = Field(ge=0, description="Inclusive.")
    fight_s: float = Field(ge=0, description="Seconds of the stretch outside excluded parts.")
    excluded_s: float = Field(ge=0)
    phases: PhaseTimes | None = Field(
        description="Fight time in each grappling state (None: analysed before events version 5).")
    fighters: list[FighterFeatures] = Field(min_length=2, max_length=2, description="Red first.")
    unattributed: UnattributedFeatures
    quality: ScopeQuality
    corrections: int = Field(ge=0, description="User corrections that apply inside the stretch.")
    cache_hit: bool
    compute_ms: float = Field(ge=0)


class FeatureReport(VersionedContract):
    """GET /jobs/{id}/features: the whole bout, every round in effect, and with `until_frame`
    the stretch up to the playback moment."""

    job_id: str = Field(pattern=JOB_ID_PATTERN)
    data_origin: DataOrigin
    features_version: int = Field(ge=1)
    corrections_key: str
    fps: float = Field(gt=0)
    scopes: list[RoundFeatures]
