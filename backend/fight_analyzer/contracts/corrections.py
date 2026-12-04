"""User corrections of the detected events (v2 Bölüm 3.6).

The detection stays as it was (cached events are never changed): corrections are
stored apart, one row each (SQLite table `corrections`), and applied on top of the
detected events in one place (fight_analyzer/corrections.py). The counts, the round
features, the AI scorecards, the momentum and the exports all use that one effective
event list.

A correction of a detected event refers to it by id and also by type, fighter and
frame, so that it finds the event again after the analysis is processed again (ids
can change). A correction whose event is not there any more is kept and shown as
"unmatched", never dropped silently.

Kinds:
- delete          not an event (a false detection): listed as deleted, counted nowhere
- owner           whose it is; the other fighter becomes the target. Also confirms the
                  owner of an event of uncertain attribution ("Kime ait belirsiz")
- outcome         strike outcome and / or target zone
- add             an event the detector missed, at a frame
- visible_injury  visible damage (cut, swelling...) on a fighter at a frame: a damage
                  signal only the user sets, never detected
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import Field, model_validator

from .common import JOB_ID_PATTERN, Contract, VersionedContract
from .events import EventType, StrikeOutcome, TargetZone
from .fighters import FighterId

STRIKE_TYPES = frozenset({EventType.punch, EventType.kick, EventType.knee, EventType.elbow, EventType.ground_strike})
# events whose owner can be corrected (an actor is credited with them)
OWNED_TYPES = STRIKE_TYPES | {EventType.knockdown, EventType.takedown, EventType.takedown_attempt,
                              EventType.reversal, EventType.get_up, EventType.submission_attempt,
                              EventType.ground_control}
ADDABLE_TYPES = OWNED_TYPES  # the same set can be added when the detector missed one
SPAN_TYPES = frozenset({EventType.ground_control})  # added with an end frame


class CorrectionKind(StrEnum):
    delete = "delete"  # not an event (a false detection)
    owner = "owner"  # whose it is
    outcome = "outcome"  # strike outcome and / or target zone
    add = "add"  # an event the detector missed
    visible_injury = "visible_injury"  # visible damage on a fighter (a user flag, never detected)


EVENT_KINDS = frozenset({CorrectionKind.delete, CorrectionKind.owner, CorrectionKind.outcome})


class EventRef(Contract):
    """The detected event a correction refers to, as it was detected (not as corrected)."""

    event_id: str = Field(min_length=1, max_length=80)
    type: EventType
    actor: FighterId | None = None
    frame: int = Field(ge=0, description="Peak frame (start frame when it has no peak).")


class CorrectionRequest(Contract):
    """Request body of POST /jobs/{id}/corrections. One correction of each kind per event:
    a new one of the same kind replaces the previous one."""

    kind: CorrectionKind
    ref: EventRef | None = Field(default=None, description="delete, owner, outcome: the detected event.")
    type: EventType | None = Field(default=None, description="add: the event type.")
    actor: FighterId | None = Field(
        default=None, description="owner: the fighter it belongs to; add: the fighter who did it.")
    target: FighterId | None = Field(default=None, description="visible_injury: the injured fighter.")
    frame: int | None = Field(default=None, ge=0, description="add, visible_injury: the moment (peak frame).")
    end_frame: int | None = Field(default=None, ge=0, description="add ground_control: the last frame on top.")
    outcome: StrikeOutcome | None = Field(default=None, description="outcome, add (strikes).")
    target_zone: TargetZone | None = Field(default=None, description="outcome, add (strikes).")
    significant: bool | None = Field(
        default=None, description="add (strikes): a significant strike; None: from the grappling state at the frame.")
    note: str | None = Field(default=None, max_length=200)

    @model_validator(mode="after")
    def _fits_kind(self) -> CorrectionRequest:
        k = self.kind
        strike_fields = (self.outcome, self.target_zone, self.significant)
        if k in EVENT_KINDS:
            if self.ref is None:
                raise ValueError(f"{k.value} needs the event (ref)")
            if any(v is not None for v in (self.type, self.target, self.frame, self.end_frame)):
                raise ValueError(f"{k.value} takes no type, target or frames")
        else:
            if self.ref is not None:
                raise ValueError(f"{k.value} refers to no detected event")
            if self.frame is None:
                raise ValueError(f"{k.value} needs a frame")
        if k == CorrectionKind.delete and (self.actor is not None or any(v is not None for v in strike_fields)):
            raise ValueError("delete takes nothing but the event")
        if k == CorrectionKind.owner:
            if self.actor is None:
                raise ValueError("owner needs the fighter (actor)")
            if self.ref.type not in OWNED_TYPES:
                raise ValueError(f"the owner of a {self.ref.type.value} event cannot be corrected")
            if any(v is not None for v in strike_fields):
                raise ValueError("owner takes no outcome")
        if k == CorrectionKind.outcome:
            if self.ref.type not in STRIKE_TYPES:
                raise ValueError("only strikes have an outcome")
            if self.outcome is None and self.target_zone is None:
                raise ValueError("outcome needs an outcome or a target zone")
            if self.actor is not None or self.significant is not None:
                raise ValueError("outcome takes only the outcome and the target zone")
        if k == CorrectionKind.add:
            if self.type is None or self.type not in ADDABLE_TYPES:
                raise ValueError("add needs an event type that can be added")
            if self.actor is None:
                raise ValueError("add needs the fighter who did it (actor)")
            if self.target is not None:
                raise ValueError("add: the target is the other fighter")
            if self.type in SPAN_TYPES:
                if self.end_frame is None or self.end_frame <= self.frame:
                    raise ValueError(f"{self.type.value} needs an end frame after its frame")
            elif self.end_frame is not None:
                raise ValueError(f"{self.type.value} is a moment: no end frame")
            if self.type not in STRIKE_TYPES and any(v is not None for v in strike_fields):
                raise ValueError("only strikes have an outcome")
        if k == CorrectionKind.visible_injury:
            if self.target is None:
                raise ValueError("visible_injury needs the injured fighter (target)")
            if any(v is not None for v in (self.type, self.actor, self.end_frame, *strike_fields)):
                raise ValueError("visible_injury takes only the fighter, the frame and a note")
        return self


class EventCorrection(CorrectionRequest):
    """A stored correction."""

    correction_id: str = Field(pattern=r"^[0-9a-f]{12,32}$")
    created_at: datetime


class CorrectionStatus(StrEnum):
    applied = "applied"
    unmatched = "unmatched"  # its event is not among the current events (e.g. after processing again)


class CorrectionState(Contract):
    correction: EventCorrection
    status: CorrectionStatus
    event_id: str | None = Field(
        default=None, description="The event it applies to now (added events and injury flags: their own id).")


class CorrectionList(VersionedContract):
    """GET /jobs/{id}/corrections: the user's corrections in the order they apply, each with
    the event it applies to now."""

    job_id: str = Field(pattern=JOB_ID_PATTERN)
    key: str = Field(description="Digest of the corrections ('' when there are none); part of the cache keys.")
    corrections: list[CorrectionState] = Field(default_factory=list)
