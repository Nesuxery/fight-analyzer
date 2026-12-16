"""Shareable output of an analysis: MP4 with the overlay burned in, per-frame
metrics as CSV and events + settings as JSON.

An export is its own job (job_type "export") so the analysis stays usable while
it renders. It reads exactly the cached analysis data the browser shows (the
cache keys are copied into the export when it is requested).
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import Field

from .common import JOB_ID_PATTERN, Contract, DataOrigin, VersionedContract
from .corrections import CorrectionState
from .events import DamageSignal, FightEvent
from .features import FeatureReport
from .fighters import Fighter
from .broadcast import BoutConfig
from .judging import JudgingResult, MatchSetup, OfficialResult, UserScorecard
from .motion import ExcludedSegment, FighterEventCounts, MomentumContribution, MomentumParameters
from .tracking import FighterSelection
from .video import VideoInfo


class ExportOptions(Contract):
    """What is drawn on the exported video (CSV and JSON always contain everything)."""

    skeleton: bool = True
    effects: bool = Field(default=True, description="Strike flashes, possible-contact rings, major-event warnings.")
    momentum: bool = Field(default=True, description="Momentum bar with names and shares at the top.")
    counters: bool = Field(default=True, description="Attempt counters under the names.")
    distance: bool = False
    others: bool = Field(default=False, description="Other people (referee, spectators) in grey.")
    scoreboard: bool = Field(default=False, description=(
        "The AI score strip under the top band: a round's cell fills once its end has played, the totals and the "
        "ending at the result's moment (as 'Sonucu gizle' opens them; a bout the cards decided at the end of its "
        "last round). Off by default (schema 2.3.0)."))


class ExportRequest(Contract):
    options: ExportOptions = Field(default_factory=ExportOptions)


class ExportFileKind(StrEnum):
    video = "video"  # MP4 with overlay (audio kept when present)
    metrics = "metrics"  # CSV, one row per frame
    bundle = "bundle"  # JSON: events, momentum ledger, settings


class ExportFile(Contract):
    kind: ExportFileKind
    name: str
    bytes: int = Field(ge=0)
    content_type: str


class SourceKeys(Contract):
    """Cache entries the export was made from (the same ones the browser reads)."""

    pose: str
    tracking: str
    events: str
    scoring: str


class ExportSummary(Contract):
    source_job_id: str = Field(pattern=JOB_ID_PATTERN)
    options: ExportOptions
    source_keys: SourceKeys
    frames: int = Field(ge=0)
    has_audio: bool
    events: int = Field(ge=0)
    final_red_share: float = Field(ge=0, le=100, description="Displayed share on the last frame.")
    files: list[ExportFile]


class AnalysisExport(VersionedContract):
    """The JSON file of an export."""

    job_id: str = Field(pattern=JOB_ID_PATTERN, description="The analysis this was exported from.")
    exported_at: datetime
    data_origin: DataOrigin
    video: VideoInfo
    fighters: list[Fighter]
    selection: FighterSelection | None
    source_keys: SourceKeys
    settings: dict[str, Any] = Field(description="Pose, tracking, motion and momentum settings used.")
    events: list[FightEvent]
    damage: list[DamageSignal] = Field(default_factory=list, description="Damage signals (estimates), as on screen.")
    momentum_parameters: MomentumParameters
    momentum_contributions: list[MomentumContribution]
    counts: list[FighterEventCounts] = Field(description="Whole video, before exclusions.")
    exclusions: list[ExcludedSegment] = Field(default_factory=list)
    excluded_event_ids: list[str] = Field(default_factory=list, description="Listed but not counted or scored.")
    csv_columns: dict[str, str] = Field(description="Meaning of each column of the CSV file.")
    judging: JudgingResult | None = Field(
        default=None, description="The ABC 2025 judging engine as on screen (AI estimate, not official). Schema "
                                  "2.0.0 on; earlier files carry `scorecards` of the Aşama 9 engine.")
    corrections: list[CorrectionState] = Field(
        default_factory=list, description="The user's corrections applied to `events` (schema 1.14.0 on).")
    features: FeatureReport | None = Field(
        default=None, description="Round features of the whole bout and every round (schema 1.14.0 on).")
    user_card: UserScorecard | None = Field(
        default=None, description="The user's own card (user input, schema 2.3.0 on).")
    official: OfficialResult | None = Field(
        default=None, description="The official result as the user entered it (user input, schema 2.3.0 on).")


class JudgingExport(VersionedContract):
    """GET /jobs/{id}/judging.json ("Hakem sonucu (JSON)", v2 Bölüm 5.8): the AI judging result as on
    screen with what it is compared with: the fighters, the bout format, the match details the user
    entered (ending, deductions), the user's own card and the official result. Written at once, no
    export job. The judging is an AI estimate, never an official result."""

    job_id: str = Field(pattern=JOB_ID_PATTERN)
    exported_at: datetime
    data_origin: DataOrigin
    fighters: list[Fighter] = Field(description="Names and colours, red first.")
    bout: BoutConfig
    match: MatchSetup | None = Field(description="Ending and deductions entered by the user.")
    judging: JudgingResult
    user_card: UserScorecard | None = None
    official: OfficialResult | None = None
