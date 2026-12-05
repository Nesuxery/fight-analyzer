"""Versioned weights and thresholds of the judging engine (ruleset abc_2025).

Every weight and every threshold that a commission or the calibration (Bölüm 6) may change
lives in a JSON file next to this module, never in the code. The file is validated on load:
an unknown key, a missing one or a broken rule (w1 > w2 > w3 for the base weights and for
every judge profile) is an error, not a silent default.

    load("abc_2025_v1.json")  # -> Weights (cached)
"""

from __future__ import annotations

from enum import StrEnum
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, model_validator

from fight_analyzer.contracts import DamageType

WEIGHTS_DIR = Path(__file__).resolve().parent


class _Part(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Effectiveness(_Part):
    """E = w1 * immediate damage + w2 * cumulative damage + w3 * dominance x duration."""

    w1: float = Field(gt=0)
    w2: float = Field(gt=0)
    w3: float = Field(gt=0)

    @model_validator(mode="after")
    def _ordered(self) -> Effectiveness:
        if not self.w1 > self.w2 > self.w3:
            raise ValueError("the weights must keep w1 > w2 > w3")
        return self


class JudgeFocus(StrEnum):
    rule_text = "rule_text"  # A: the rule text, the base weights
    damage = "damage"  # B: damage first
    volume_control = "volume_control"  # C: volume and control


class Profile(_Part):
    """A virtual judge: the base weights scaled by these factors (the rules stay the same)."""

    judge_id: str = Field(pattern=r"^[A-Z]$")
    focus: JudgeFocus
    w1: float = Field(gt=0, description="Factor on the base w1.")
    w2: float = Field(gt=0)
    w3: float = Field(gt=0)


class ZoneWeights(_Part):
    head: float = Field(gt=0)
    body: float = Field(gt=0)
    leg: float = Field(gt=0)
    unknown: float = Field(gt=0, description="Target zone not measured.")


class Strikes(_Part):
    """How a strike adds to the cumulative damage: the chance that it landed, its weight."""

    landed_confidence: float = Field(ge=0, le=1, description="'landed' without an outcome confidence.")
    blocked_leak: float = Field(ge=0, le=1, description="Chance of landing of a 'blocked' strike: (1 - conf) x this.")
    unknown_zone_contact: float = Field(ge=0, le=1, description="'unknown': reached the zone, reaction too small.")
    unknown_unmeasured: float = Field(ge=0, le=1, description="'unknown': the opponent could not be measured.")
    unknown_near: float = Field(ge=0, le=1, description="'unknown': passed close to a zone or the guard.")
    unknown_legacy: float = Field(ge=0, le=1, description="No outcome at all (analysed before schema 1.11.0).")
    significant_weight: float = Field(gt=0)
    minor_weight: float = Field(gt=0, description="Light strikes in the clinch and on the ground.")
    zone_weights: ZoneWeights
    cumulative_scale: float = Field(gt=0, description="D_cum of strikes = scale x sqrt(weighted landed strikes).")


class DamageWeights(_Part):
    type_weights: dict[str, float] = Field(description="By DamageType; severity x confidence x this.")


class Dominance(_Part):
    """Dominance x duration: control with strikes or submission threats, one-sided time,
    successful grappling actions, an overwhelming pace; scaled by the effective time share."""

    active_control_per_min: float = Field(ge=0)
    passive_control_per_min: float = Field(ge=0, description="Holding a position without strikes or threats.")
    one_sided_per_min: float = Field(ge=0)
    takedown: float = Field(ge=0)
    brief_takedown: float = Field(ge=0)
    reversal: float = Field(ge=0)
    submission_attempt: float = Field(ge=0)
    pace_ratio: float = Field(ge=1, description="Pace counts only at this multiple of the opponent's ...")
    pace_min: float = Field(ge=0, description="... and from this many offensive actions per minute.")
    pace_bonus: float = Field(ge=0)
    time_share_floor: float = Field(ge=0, le=1, description="Dom = base x (floor + (1 - floor) x time share).")

    @model_validator(mode="after")
    def _passive_is_low(self) -> Dominance:
        if self.passive_control_per_min > self.active_control_per_min:
            raise ValueError("holding a position must weigh less than active control")
        return self


class Decision(_Part):
    marginal: float = Field(ge=0, le=1, description="|margin| from which effective techniques decide.")
    min_effective_diff: float = Field(ge=0, description="... and the smallest absolute difference of E.")
    last_resort_min: float = Field(ge=0, le=1, description="Aggressiveness / area control difference that decides.")
    epsilon: float = Field(gt=0)


class TenEight(_Part):
    knockdown_min_confidence: float = Field(ge=0, le=1, description="A knockdown is significant damage from here.")
    immediate: float = Field(gt=0, description="D_imm that is significant damage.")
    cumulative: float = Field(gt=0, description="D_cum that is significant damage.")
    damage_margin: float = Field(ge=0, le=1, description="Path (a) also needs this round margin.")
    dominance: float = Field(gt=0, description="Path (b): serious dominance ...")
    dominance_time_share: float = Field(ge=0, le=1, description="... over this effective time share ...")
    some_damage: float = Field(gt=0, description="... with at least this much damage (never without) ...")
    loser_pace_max: float = Field(ge=0, description="... while the loser's offensive pace stays at most this ...")
    loser_share_max: float = Field(ge=0, le=1, description="... and his E at most this share of the winner's.")


class TenSeven(_Part):
    dominance: float = Field(gt=0)
    time_share: float = Field(ge=0, le=1)
    loser_share_max: float = Field(ge=0, le=1)


class DominanceLevels(_Part):
    some: float = Field(gt=0, description="From here 'some'; 'serious' and 'overwhelming' are the 10-8 / 10-7 levels.")


class Edges(_Part):
    """Damage and grappling edge: relative difference of the two fighters' scores."""

    min_score: float = Field(ge=0, description="Below this neither fighter showed anything.")
    slight: float = Field(ge=0, le=1)
    clear: float = Field(ge=0, le=1)
    large: float = Field(ge=0, le=1)


class Eligibility(_Part):
    min_measured_share: float = Field(ge=0, le=1, description="Both fighters measured: less is insufficient data.")
    grappling_unknown_share: float = Field(ge=0, le=1, description="Grappling state unknown: more is 'unmeasured'.")
    grappling_hidden_share: float = Field(ge=0, le=1, description="Estimated tied up (hidden opponent): more is too.")
    unmeasured_unknown_share: float = Field(
        ge=0, le=1, description="From this grappling unknown share the cards show the round as 'Ölçülemedi'.")

    @model_validator(mode="after")
    def _levels(self) -> Eligibility:
        if self.unmeasured_unknown_share < self.grappling_unknown_share:
            raise ValueError("'Ölçülemedi' must not start below the 'grappling unmeasured' flag")
        return self


class DataQualityGrades(_Part):
    """The data quality badge of a round (İyi / Orta / Düşük, v2 Bölüm 5.5): shown beside the
    cards, never part of the score. 'measured' is the fight time with both fighters measured.
    Below `fair_measured_share`, with too little data or a round 'Ölçülemedi' it is 'Düşük'; below
    `good_measured_share` or with the grappling mostly unknown 'Orta'; otherwise 'İyi'. A reason
    is listed from `issue_min_share` of the fight time."""

    good_measured_share: float = Field(ge=0, le=1)
    fair_measured_share: float = Field(ge=0, le=1)
    issue_min_share: float = Field(gt=0, le=1)

    @model_validator(mode="after")
    def _levels(self) -> DataQualityGrades:
        if self.fair_measured_share > self.good_measured_share:
            raise ValueError("data_quality: 'Orta' must not start above 'İyi'")
        return self


class Visibility(_Part):
    """Sensitivity to how well the camera saw each fighter (confidence only, never the score)."""

    facing_away_factor: float = Field(ge=0, description="Catch estimate = (1 - this x back-to-camera share) x wrists.")
    min_gap: float = Field(ge=1, description="Checked when the catch estimates differ at least this much (ratio).")
    max_factor: float = Field(ge=1)


class MonteCarlo(_Part):
    """Confidence of the point estimate (Bölüm 4.4): the same items drawn with their probabilities."""

    seed: int = Field(ge=0)
    samples: int = Field(ge=10, le=5000)
    severity_spread: float = Field(ge=0, le=1, description="A damage sign's severity drawn within +- this share.")


class Unseen(_Part):
    """Strikes the camera did not catch (confidence only): a fighter's strike volume gets a relative
    uncertainty sqrt((1 - c) / (n + 1)), c = base_catch x his visibility catch estimate, n = his
    expected landed strikes. Centred on what was seen: nothing unmeasured is added to anyone."""

    base_catch: float = Field(gt=0, le=1, description="Share of the official landed strikes the engine sees at full visibility.")
    unmeasured_visibility: float = Field(gt=0, le=1, description="Visibility catch estimate when it was not measured.")
    max_sigma: float = Field(gt=0)


class ConfidenceLevels(_Part):
    """Probability of the result -> level (below `low`: very close). `max_level` holds the level
    until the validation of Bölüm 6 (user decision, 4 Dec 2026: at most 'medium')."""

    low: float = Field(ge=0.5, le=1)
    medium: float = Field(ge=0.5, le=1)
    high: float = Field(ge=0.5, le=1)
    max_level: str = Field(pattern=r"^(very_close|low|medium|high)$")

    @model_validator(mode="after")
    def _rising(self) -> ConfidenceLevels:
        if not self.low <= self.medium <= self.high:
            raise ValueError("confidence levels must rise")
        return self


class Outcome(_Part):
    unmeasured_swing: int = Field(ge=1, le=3, description="Points an unmeasured round may swing either way.")
    technical_decision_min_completed: dict[str, int] = Field(
        description="Scheduled rounds -> completed rounds a stoppage by an accidental foul needs for a technical "
                    "decision (otherwise no contest). Commissions differ.")

    @model_validator(mode="after")
    def _all_formats(self) -> Outcome:
        t = self.technical_decision_min_completed
        if set(t) != {str(n) for n in range(1, 6)} or any(not 0 <= v <= int(k) for k, v in t.items()):
            raise ValueError("technical_decision_min_completed must give 0..n for every format 1..5")
        return self


class Finish(_Part):
    """Finish suggestion from the recording (never applied before the user confirms it)."""

    late_s: float = Field(gt=0, description="Signals this close to the stop name the method and the winner.")
    knockdown_min_confidence: float = Field(ge=0, le=1)
    damage_min_severity: float = Field(ge=0, le=1)
    continues_s: float = Field(ge=0, description="Video after the stop without fighting that counts as evidence.")
    base: float = Field(ge=0, le=1)
    post_fight: float = Field(ge=0, le=1)
    continues: float = Field(ge=0, le=1)
    clock: float = Field(ge=0, le=1)
    knockdown: float = Field(ge=0, le=1)
    damage: float = Field(ge=0, le=1)
    submission: float = Field(ge=0, le=1)
    max_confidence: float = Field(ge=0, le=1)


class Weights(_Part):
    ruleset: str = Field(pattern=r"^[a-z0-9_]+$")
    version: str = Field(pattern=r"^[a-z0-9_]+$")
    note: str
    effectiveness: Effectiveness
    profiles: list[Profile] = Field(min_length=3, max_length=3)
    strikes: Strikes
    damage: DamageWeights
    dominance: Dominance
    decision: Decision
    ten_eight: TenEight
    ten_seven: TenSeven
    dominance_levels: DominanceLevels
    edges: Edges
    eligibility: Eligibility
    data_quality: DataQualityGrades
    visibility: Visibility
    monte_carlo: MonteCarlo
    unseen: Unseen
    confidence: ConfidenceLevels
    outcome: Outcome
    finish: Finish

    @model_validator(mode="after")
    def _rules(self) -> Weights:
        ids = [p.judge_id for p in self.profiles]
        if len(set(ids)) != len(ids):
            raise ValueError("judge ids must differ")
        e = self.effectiveness
        for p in self.profiles:
            if not e.w1 * p.w1 > e.w2 * p.w2 > e.w3 * p.w3:
                raise ValueError(f"judge {p.judge_id} breaks w1 > w2 > w3")
        if set(self.damage.type_weights) != {t.value for t in DamageType}:
            raise ValueError("damage.type_weights must name every damage type")
        if not self.ten_seven.dominance >= self.ten_eight.dominance > self.dominance_levels.some:
            raise ValueError("dominance levels must rise: some < 10-8 <= 10-7")
        if not self.edges.slight <= self.edges.clear <= self.edges.large:
            raise ValueError("edge levels must rise")
        return self

    def judge(self, judge_id: str) -> tuple[float, float, float]:
        """The three weights of a judge."""
        p = next(p for p in self.profiles if p.judge_id == judge_id)
        e = self.effectiveness
        return e.w1 * p.w1, e.w2 * p.w2, e.w3 * p.w3


@lru_cache(maxsize=8)
def load(name: str) -> Weights:
    path = WEIGHTS_DIR / name
    if path.parent != WEIGHTS_DIR or path.suffix != ".json":
        raise ValueError(f"weights file must be a .json next to {WEIGHTS_DIR.name}/: {name!r}")
    return Weights.model_validate_json(path.read_text(encoding="utf-8"))
