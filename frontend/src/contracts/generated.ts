/* Generated from shared/schemas/fight-analyzer.v2.schema.json by `npm run gen:types`. Do not edit by hand. */

/**
 * Stable identity of the two fighters chosen by the user.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "FighterId".
 */
export type FighterId = "fighter_a" | "fighter_b";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "CorrectionKind".
 */
export type CorrectionKind = "delete" | "owner" | "outcome" | "add" | "visible_injury";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "StrikeOutcome".
 */
export type StrikeOutcome = "landed" | "blocked" | "missed" | "unknown";
/**
 * Event categories. Adding a member is a minor schema version bump.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "EventType".
 */
export type EventType =
  | "punch"
  | "kick"
  | "knee"
  | "elbow"
  | "ground_strike"
  | "clinch"
  | "takedown"
  | "takedown_attempt"
  | "ground_control"
  | "reversal"
  | "get_up"
  | "submission_attempt"
  | "hidden_grappling"
  | "knockdown"
  | "stance_change"
  | "other";
/**
 * Where a strike was aimed: the opponent's zone the striking limb came closest to.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "TargetZone".
 */
export type TargetZone = "head" | "body" | "leg";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "CorrectionStatus".
 */
export type CorrectionStatus = "applied" | "unmatched";
/**
 * Where analysis values come from. Demo data must never be shown as measured.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "DataOrigin".
 */
export type DataOrigin = "measured" | "demo";
/**
 * What an estimate (strike outcome, damage signal, knockdown) rests on.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "EvidenceSignal".
 */
export type EvidenceSignal =
  | "zone_contact"
  | "guard_contact"
  | "no_reach"
  | "head_snap"
  | "body_push"
  | "leg_buckle"
  | "target_unmeasured"
  | "strike_before"
  | "hip_drop"
  | "base_change"
  | "knee_buckle"
  | "unsteady_steps"
  | "hand_on_floor"
  | "retreat"
  | "no_offense"
  | "pace_drop"
  | "mobility_drop"
  | "identity_inferred"
  | "close_contact"
  | "level_change"
  | "top_position"
  | "position_change"
  | "neck_wrap"
  | "escape_fade"
  | "opponent_hidden";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "DamageKind".
 */
export type DamageKind = "immediate" | "cumulative";
/**
 * Damage signals, after the ABC definition of damage (2025 criteria).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "DamageType".
 */
export type DamageType =
  | "knockdown"
  | "heavy_head_strike"
  | "wobble"
  | "forced_retreat"
  | "output_drop"
  | "submission_danger"
  | "visible_injury";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "Limb".
 */
export type Limb =
  "left_hand" | "right_hand" | "left_foot" | "right_foot" | "left_knee" | "right_knee";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "FightPhase".
 */
export type FightPhase = "distance" | "clinch" | "ground";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "ExclusionReason".
 */
export type ExclusionReason =
  "replay" | "slow_motion" | "break" | "intro" | "post_fight" | "stoppage" | "timeout" | "other";
/**
 * What an automatic excluded part rests on.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "ExclusionSignal".
 */
export type ExclusionSignal =
  "outside_rounds" | "scorebug_missing" | "replay_label" | "clock_stopped" | "wipe" | "slow_motion";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "ExclusionSource".
 */
export type ExclusionSource = "manual" | "auto";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "ScopeKind".
 */
export type ScopeKind = "round" | "bout" | "until";
/**
 * How sure the AI estimate is, lowest first. 'high' stays off until the Bölüm 6 validation
 * (weights file, confidence.max_level); the probability is shown either way.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "ConfidenceBand".
 */
export type ConfidenceBand = "very_close" | "low" | "medium" | "high";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "SuggestedFinish".
 */
export type SuggestedFinish = "ko_tko" | "submission" | "unknown";
/**
 * What in the recording says the bout was stopped (a suggestion; the user confirms it).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "FinishSignal".
 */
export type FinishSignal =
  | "round_short"
  | "between_rounds"
  | "clock_stopped"
  | "post_fight"
  | "recording_continues"
  | "late_knockdown"
  | "late_damage"
  | "late_submission";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "TimeSource".
 */
export type TimeSource = "clock" | "video" | "round_end" | "user";
/**
 * Corner-named fields of the new engine use red / blue (fighter_a is always red).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "Corner".
 */
export type Corner = "red" | "blue";
/**
 * Why a confidence level is lower than its probability alone would give.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "ConfidenceCap".
 */
export type ConfidenceCap =
  | "close"
  | "judges_split"
  | "visibility"
  | "unknown_outcomes"
  | "unattributed"
  | "grappling_unmeasured"
  | "insufficient_data"
  | "unmeasured"
  | "legacy_outcomes"
  | "max_level"
  | "close_rounds"
  | "low_data_rounds"
  | "suggested";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "DecisionType".
 */
export type DecisionType =
  "unanimous" | "split" | "majority" | "unanimous_draw" | "majority_draw" | "split_draw";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "FinishMethod".
 */
export type FinishMethod =
  | "unknown"
  | "decision"
  | "ko_tko"
  | "ko"
  | "tko"
  | "submission"
  | "disqualification"
  | "referee_stoppage"
  | "no_contest"
  | "accidental_foul";
/**
 * Why a judge scored a round as he did. The text comes from a template in the interface
 * (labels.ts); a reason carries only its code, its numbers and the evidence.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "ReasonCode".
 */
export type ReasonCode =
  | "effective_techniques"
  | "aggressiveness"
  | "area_control"
  | "tie_break"
  | "even_partial"
  | "tie_unbroken"
  | "damage"
  | "strikes"
  | "dominance"
  | "ten_eight_damage"
  | "ten_eight_dominance"
  | "ten_seven"
  | "ten_eight_margin_short"
  | "no_ten_eight_without_damage"
  | "deduction"
  | "insufficient_data"
  | "grappling_unmeasured"
  | "round_unmeasured"
  | "no_data"
  | "finish"
  | "rounds_won"
  | "round_reason"
  | "draw"
  | "recording_incomplete"
  | "rounds_unscored"
  | "unmeasured_pivotal"
  | "assumed_decision"
  | "technical_decision"
  | "no_contest"
  | "disqualification";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "OutcomeType".
 */
export type OutcomeType =
  "finish" | "decision" | "technical_decision" | "no_contest" | "dq" | "incomplete";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "EdgeStrength".
 */
export type EdgeStrength = "none" | "slight" | "clear" | "large" | "unmeasured";
/**
 * The data quality badge of a round (v2 Bölüm 5.5): how far its measurements can be trusted.
 * Shown next to the cards, never part of the score (weights file, data_quality).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "DataGrade".
 */
export type DataGrade = "good" | "fair" | "poor";
/**
 * Why a round's data quality is lower (the badge's reasons).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "DataIssueCode".
 */
export type DataIssueCode =
  "unmeasured_time" | "no_footage" | "camera" | "overlap" | "image" | "grappling_unknown";
/**
 * What lowers the confidence of a fighter's data on a frame.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "QualityCause".
 */
export type QualityCause = "no_footage" | "camera" | "overlap" | "image";
/**
 * What decided a judge's round (ABC 2025).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "DecidedBy".
 */
export type DecidedBy =
  "effective_techniques" | "aggressiveness" | "area_control" | "tie_break" | "even";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "DominanceLevel".
 */
export type DominanceLevel = "none" | "some" | "serious" | "overwhelming";
/**
 * What could turn a judge's round to the other fighter (lowers the confidence, never the score).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "Sensitivity".
 */
export type Sensitivity = "visibility" | "unknown_outcomes" | "unattributed";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "RoundStatus".
 */
export type RoundStatus = "complete" | "partial" | "excluded" | "no_data";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "MomentumSource".
 */
export type MomentumSource =
  | "strike_attempt"
  | "kick_attempt"
  | "contact_bonus"
  | "advance"
  | "control"
  | "knockdown"
  | "takedown";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "Ruleset".
 */
export type Ruleset = "abc_2025";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "RoiSource".
 */
export type RoiSource = "auto" | "manual";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "RoundSource".
 */
export type RoundSource = "ocr" | "break" | "manual";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "CheckStatus".
 */
export type CheckStatus = "ok" | "degraded" | "unavailable";
/**
 * Analysis stages in execution order.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "PipelineStage".
 */
export type PipelineStage =
  | "video_prep"
  | "pose"
  | "tracking_prep"
  | "broadcast"
  | "tracking"
  | "events"
  | "scoring"
  | "export";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "JobType".
 */
export type JobType = "analysis" | "export";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "OutdatedReason".
 */
export type OutdatedReason =
  "broadcast_missing" | "broadcast_outdated" | "identity_outdated" | "events_outdated";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "BroadcastNoteCode".
 */
export type BroadcastNoteCode =
  | "ocr_unavailable"
  | "clock_not_found"
  | "roi_unreadable"
  | "no_rounds"
  | "round_number_inferred"
  | "rounds_from_breaks";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "ExportFileKind".
 */
export type ExportFileKind = "video" | "metrics" | "bundle";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "UncertainReason".
 */
export type UncertainReason = "camera_cut" | "overlap" | "lost" | "ambiguous" | "anchor_conflict";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "ProgressUnit".
 */
export type ProgressUnit = "frames" | "seconds" | "bytes";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "RoundNoteCode".
 */
export type RoundNoteCode = "auto_conflicts_manual" | "beyond_scheduled" | "out_of_order";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "JobStatus".
 */
export type JobStatus =
  "queued" | "running" | "awaiting_selection" | "completed" | "failed" | "cancelled";
/**
 * Where the playback moment is in the bout.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "LivePhase".
 */
export type LivePhase = "no_rounds" | "before" | "round" | "between" | "after";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "Movement".
 */
export type Movement = "advancing" | "retreating" | "neutral";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "Posture".
 */
export type Posture = "standing" | "grounded" | "transition";
/**
 * Where the fight is, frame by frame (motion/grappling.py). An estimate from 2D joints;
 * a frame on which a fighter is not measured has no state (null), never a guessed one.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "GrapplingState".
 */
export type GrapplingState =
  "distance" | "clinch" | "ground_red_top" | "ground_blue_top" | "scramble" | "tied_up";
/**
 * COCO-17 keypoints in model output order: index k of every keypoint list
 * is the k-th member below (0 = nose ... 16 = right_ankle). This is the
 * order predicted by the Ultralytics YOLO pose models (see
 * https://docs.ultralytics.com/tasks/pose/#keypoint-index-map).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "KeypointName".
 */
export type KeypointName =
  | "nose"
  | "left_eye"
  | "right_eye"
  | "left_ear"
  | "right_ear"
  | "left_shoulder"
  | "right_shoulder"
  | "left_elbow"
  | "right_elbow"
  | "left_wrist"
  | "right_wrist"
  | "left_hip"
  | "right_hip"
  | "left_knee"
  | "right_knee"
  | "left_ankle"
  | "right_ankle";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "TrackState".
 */
export type TrackState = "tracked" | "occluded" | "uncertain";
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "SkeletonFormat".
 */
export type SkeletonFormat = "coco17";

/**
 * MMA Fight Analyzer data contracts, schema version 2.3.0.
 */
export interface FightAnalyzerContracts {
  AnalysisExport?: AnalysisExport;
  AutoExclusionEdits?: AutoExclusionEdits;
  BoutConfig?: BoutConfig;
  BroadcastTimeline?: BroadcastTimeline;
  CorrectionList?: CorrectionList;
  CorrectionRequest?: CorrectionRequest;
  ErrorResponse?: ErrorResponse;
  EventTimeline?: EventTimeline;
  ExportRequest?: ExportRequest;
  FeatureReport?: FeatureReport;
  FighterNames?: FighterNames;
  FighterSelection?: FighterSelection;
  HealthResponse?: HealthResponse;
  Job?: Job;
  JobList?: JobList;
  JudgingExport?: JudgingExport;
  JudgingOutcome?: JudgingOutcome;
  JudgingResult?: JudgingResult;
  LiveRound?: LiveRound;
  MatchSetup?: MatchSetup;
  MomentumTimeline?: MomentumTimeline;
  MotionTimeline?: MotionTimeline;
  OfficialResult?: OfficialResult;
  PoseCacheManifest?: PoseCacheManifest;
  PoseChunk?: PoseChunk;
  PosePreview?: PosePreview;
  PoseSequence?: PoseSequence;
  RoundEdits?: RoundEdits;
  ScorebugRegion?: ScorebugRegion;
  SegmentExclusions?: SegmentExclusions;
  SelectionCandidates?: SelectionCandidates;
  TrackQualityReport?: TrackQualityReport;
  TrackingTimeline?: TrackingTimeline;
  UploadLimits?: UploadLimits;
  UserScorecard?: UserScorecard;
}
/**
 * The JSON file of an export.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "AnalysisExport".
 */
export interface AnalysisExport {
  /**
   * The user's corrections applied to `events` (schema 1.14.0 on).
   */
  corrections: CorrectionState[];
  /**
   * Whole video, before exclusions.
   */
  counts: FighterEventCounts[];
  /**
   * Meaning of each column of the CSV file.
   */
  csv_columns: {
    [k: string]: string;
  };
  /**
   * Damage signals (estimates), as on screen.
   */
  damage: DamageSignal[];
  data_origin: DataOrigin;
  events: FightEvent[];
  /**
   * Listed but not counted or scored.
   */
  excluded_event_ids: string[];
  exclusions: ExcludedSegment[];
  exported_at: string;
  /**
   * Round features of the whole bout and every round (schema 1.14.0 on).
   */
  features: FeatureReport | null;
  fighters: Fighter[];
  /**
   * The analysis this was exported from.
   */
  job_id: string;
  /**
   * The ABC 2025 judging engine as on screen (AI estimate, not official). Schema 2.0.0 on; earlier files carry `scorecards` of the Aşama 9 engine.
   */
  judging: JudgingResult | null;
  momentum_contributions: MomentumContribution[];
  momentum_parameters: MomentumParameters;
  /**
   * The official result as the user entered it (user input, schema 2.3.0 on).
   */
  official: OfficialResult | null;
  /**
   * Semantic version of the contract this document follows.
   */
  schema_version: string;
  selection: FighterSelection | null;
  /**
   * Pose, tracking, motion and momentum settings used.
   */
  settings: {
    [k: string]: unknown;
  };
  source_keys: SourceKeys;
  /**
   * The user's own card (user input, schema 2.3.0 on).
   */
  user_card: UserScorecard | null;
  video: VideoInfo;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "CorrectionState".
 */
export interface CorrectionState {
  correction: EventCorrection;
  /**
   * The event it applies to now (added events and injury flags: their own id).
   */
  event_id: string | null;
  status: CorrectionStatus;
}
/**
 * A stored correction.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "EventCorrection".
 */
export interface EventCorrection {
  /**
   * owner: the fighter it belongs to; add: the fighter who did it.
   */
  actor: FighterId | null;
  correction_id: string;
  created_at: string;
  /**
   * add ground_control: the last frame on top.
   */
  end_frame: number | null;
  /**
   * add, visible_injury: the moment (peak frame).
   */
  frame: number | null;
  kind: CorrectionKind;
  note: string | null;
  /**
   * outcome, add (strikes).
   */
  outcome: StrikeOutcome | null;
  /**
   * delete, owner, outcome: the detected event.
   */
  ref: EventRef | null;
  /**
   * add (strikes): a significant strike; None: from the grappling state at the frame.
   */
  significant: boolean | null;
  /**
   * visible_injury: the injured fighter.
   */
  target: FighterId | null;
  /**
   * outcome, add (strikes).
   */
  target_zone: TargetZone | null;
  /**
   * add: the event type.
   */
  type: EventType | null;
}
/**
 * The detected event a correction refers to, as it was detected (not as corrected).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "EventRef".
 */
export interface EventRef {
  actor: FighterId | null;
  event_id: string;
  /**
   * Peak frame (start frame when it has no peak).
   */
  frame: number;
  type: EventType;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "FighterEventCounts".
 */
export interface FighterEventCounts {
  /**
   * Control time (ground or clinch) during which he kept striking or threatening a submission.
   */
  active_control_s: number;
  advance_s: number;
  /**
   * Landed takedowns the opponent got up from at once.
   */
  brief_takedowns: number;
  /**
   * Estimated clinch control: time in the clinch after this fighter drove the opponent back (low confidence; the cage is not measured).
   */
  clinch_control_s: number;
  /**
   * Estimated time on top on the ground.
   */
  control_s: number;
  fighter_id: FighterId;
  get_ups: number;
  kick_attempts: number;
  /**
   * Strikes estimated as landed (events version 4 on).
   */
  landed_strikes: number;
  /**
   * Time with valid measurements of this fighter.
   */
  measured_s: number;
  possible_contacts: number;
  /**
   * Knockdowns scored by this fighter.
   */
  possible_knockdowns: number;
  /**
   * Takedowns landed by this fighter (brief ones included).
   */
  possible_takedowns: number;
  retreat_s: number;
  reversals: number;
  /**
   * Significant strike attempts.
   */
  significant_attempts: number;
  significant_landed: number;
  /**
   * Punch, knee, elbow and ground strike attempts.
   */
  strike_attempts: number;
  /**
   * Possible submission attempts (low confidence).
   */
  submission_attempts: number;
  /**
   * Takedown attempts, landed ones included (events version 5 on).
   */
  takedown_attempts: number;
}
/**
 * A sign that a fighter was damaged. An estimate with its confidence, never a fact.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "DamageSignal".
 */
export interface DamageSignal {
  attribution_confidence: number | null;
  attribution_uncertain: boolean;
  by_fighter: FighterId;
  confidence: number;
  /**
   * Ids of the user corrections behind it.
   */
  corrections: string[];
  data_origin: DataOrigin;
  /**
   * Signals that last (retreat, output drop).
   */
  end_ms: number | null;
  evidence: EvidenceSignal[];
  frame: number;
  kind: DamageKind;
  /**
   * The strike or knockdown it comes from.
   */
  linked_event_id: string | null;
  measures: {
    [k: string]: number;
  };
  note: string | null;
  severity: number;
  signal_id: string;
  target_fighter: FighterId;
  time_ms: number;
  type: DamageType;
  /**
   * Set by the user (visible injury, or the knockdown of an added knockdown event).
   */
  user_added: boolean;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "FightEvent".
 */
export interface FightEvent {
  /**
   * Fighter performing the action.
   */
  actor: FighterId | null;
  /**
   * How sure the identity of the fighter(s) is over the event's frames (the actor; both for an event without one). None: analysed before identities carried it.
   */
  attribution_confidence: number | null;
  /**
   * Below the attribution threshold: 'Kime ait belirsiz'. Counted for nobody (not in the fighters' counts, the round features or the momentum) until the user sets the owner.
   */
  attribution_uncertain: boolean;
  /**
   * Takedowns: the attacker stayed on top for less than the hold time because the opponent got up or came out on top at once. None: not a takedown, or it could not be told (measurement ended first).
   */
  brief: boolean | null;
  /**
   * Detector confidence, not ground truth.
   */
  confidence: number;
  /**
   * Ids of the user corrections applied to it.
   */
  corrections: string[];
  data_origin: DataOrigin;
  /**
   * Removed by the user as not an event ('Silindi'): listed, counted nowhere.
   */
  deleted: boolean;
  /**
   * The detector's values that a correction replaced (owner, outcome, target zone).
   */
  detected: DetectedValues | null;
  end_frame: number;
  end_ms: number;
  event_id: string;
  /**
   * Signals behind the estimate.
   */
  evidence: EvidenceSignal[];
  limb: Limb | null;
  /**
   * Striking joint at the peak.
   */
  location: ImagePoint | null;
  /**
   * Measured values behind the detection (body units, seconds, cosines).
   */
  measures: {
    [k: string]: number;
  };
  note: string | null;
  /**
   * Strikes: estimated result. None: not a strike, or analysed before schema 1.11.0.
   */
  outcome: StrikeOutcome | null;
  /**
   * How sure the outcome is (None for unknown).
   */
  outcome_confidence: number | null;
  /**
   * Fastest moment of a strike / the fall.
   */
  peak_frame: number | null;
  peak_ms: number | null;
  /**
   * Strikes: where the fight was at the peak.
   */
  phase: FightPhase | null;
  /**
   * The striking limb overlapped the opponent in 2D; contact is not certain.
   */
  possible_contact: boolean;
  /**
   * Strikes: a significant strike (every strike at distance, power strikes in the clinch and on the ground). Says nothing about landing.
   */
  significant: boolean | null;
  start_frame: number;
  start_ms: number;
  /**
   * Fighter receiving the action.
   */
  target: FighterId | null;
  /**
   * Strikes: the opponent's zone the limb came closest to. None: not measurable.
   */
  target_zone: TargetZone | null;
  type: EventType;
  /**
   * Added by the user (the detector missed it): not a detection.
   */
  user_added: boolean;
}
/**
 * What the detector said before a user correction replaced it (schema 1.14.0 on).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "DetectedValues".
 */
export interface DetectedValues {
  actor: FighterId | null;
  attribution_confidence: number | null;
  attribution_uncertain: boolean;
  outcome: StrikeOutcome | null;
  target: FighterId | null;
  target_zone: TargetZone | null;
}
/**
 * A point in analysis-video pixels.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "ImagePoint".
 */
export interface ImagePoint {
  x: number;
  y: number;
}
/**
 * Part of the video that is not live fight time: marked by the user, or found
 * automatically (replays, stoppages, everything outside the rounds).
 *
 * An excluded part is not fight time: events whose moment (peak frame, else start
 * frame) lies in it are listed but neither counted nor scored, time-based points
 * (advancing, control) and measured time do not accrue in it, and the momentum
 * holds its value through it (decay runs on fight time).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "ExcludedSegment".
 */
export interface ExcludedSegment {
  /**
   * Automatic parts: id used to turn it off.
   */
  auto_id: string | null;
  /**
   * Automatic parts only.
   */
  confidence: number | null;
  /**
   * Last excluded frame (inclusive).
   */
  end_frame: number;
  note: string | null;
  reason: ExclusionReason;
  /**
   * Automatic parts: the evidence.
   */
  signals: ExclusionSignal[];
  source: ExclusionSource;
  start_frame: number;
}
/**
 * GET /jobs/{id}/features: the whole bout, every round in effect, and with `until_frame`
 * the stretch up to the playback moment.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "FeatureReport".
 */
export interface FeatureReport {
  corrections_key: string;
  data_origin: DataOrigin;
  features_version: number;
  fps: number;
  job_id: string;
  /**
   * Semantic version of the contract this document follows.
   */
  schema_version: string;
  scopes: RoundFeatures[];
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "RoundFeatures".
 */
export interface RoundFeatures {
  cache_hit: boolean;
  compute_ms: number;
  /**
   * User corrections that apply inside the stretch.
   */
  corrections: number;
  /**
   * Inclusive.
   */
  end_frame: number;
  excluded_s: number;
  /**
   * Seconds of the stretch outside excluded parts.
   */
  fight_s: number;
  /**
   * Red first.
   *
   * @minItems 2
   * @maxItems 2
   */
  fighters: FighterFeatures[];
  /**
   * Fight time in each grappling state (None: analysed before events version 5).
   */
  phases: PhaseTimes | null;
  quality: ScopeQuality;
  /**
   * Round number (scope 'round').
   */
  round: number | null;
  scope: ScopeKind;
  start_frame: number;
  unattributed: UnattributedFeatures;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "FighterFeatures".
 */
export interface FighterFeatures {
  damage: DamageFeatures;
  dominance: DominanceFeatures;
  fighter_id: FighterId;
  grappling: GrapplingFeatures;
  last_resort: LastResortFeatures;
  quality: FighterQuality;
  strikes: StrikeFeatures;
  visibility: VisibilityFeatures;
}
/**
 * Damage this fighter caused (signals credited to him).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "DamageFeatures".
 */
export interface DamageFeatures {
  /**
   * Signal counts by DamageType.
   */
  by_type: {
    [k: string]: number;
  };
  /**
   * The same for the cumulative signals (output drop, visible injury set by the user).
   */
  cumulative_score: number;
  /**
   * Sum of severity x confidence of the immediate signals (knockdown, heavy head strike, wobble, forced retreat, submission danger). A measurement, not a judging weight.
   */
  immediate_score: number;
  signal_ids: string[];
}
/**
 * Dominance and duration (ABC 2025), from motion/dominance.py.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "DominanceFeatures".
 */
export interface DominanceFeatures {
  effective_time_share: ScoredValue;
  offensive_pace: ScoredValue;
  one_sided_s: ScoredValue;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "ScoredValue".
 */
export interface ScoredValue {
  confidence: number;
  /**
   * None: not measurable in the stretch.
   */
  value: number | null;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "GrapplingFeatures".
 */
export interface GrapplingFeatures {
  /**
   * Control during which he kept striking or held a submission attempt.
   */
  active_control_s: number;
  brief_takedowns: number;
  /**
   * Clinch control (low confidence; the cage is not measured).
   */
  clinch_control_s: number;
  /**
   * On top on the ground (estimated; user spans included).
   */
  control_s: number;
  get_ups: number;
  reversals: number;
  /**
   * Possible submission attempts with their danger.
   */
  submission_attempts: SubmissionFeature[];
  /**
   * Attempts, landed ones included.
   */
  takedown_attempts: number;
  /**
   * Landed takedowns (brief ones included).
   */
  takedowns: number;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "SubmissionFeature".
 */
export interface SubmissionFeature {
  confidence: number;
  /**
   * Severity of its submission-danger signal (None: none was found).
   */
  danger: number | null;
  event_id: string;
  time_s: number;
}
/**
 * The last-resort criteria: aggressiveness and fighting area control (0..1 each).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "LastResortFeatures".
 */
export interface LastResortFeatures {
  aggressiveness: ScoredValue;
  area_control: ScoredValue;
  /**
   * What the dominance and last-resort values are made of.
   */
  components: {
    [k: string]: number;
  };
  /**
   * Parts that one camera cannot measure (e.g. the octagon centre).
   */
  not_measured: string[];
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "FighterQuality".
 */
export interface FighterQuality {
  /**
   * His counted events.
   */
  events: number;
  /**
   * Mean detector confidence of his counted events.
   */
  mean_event_confidence: number | null;
  /**
   * Fight time with valid measurements of him.
   */
  measured_s: number;
  /**
   * measured_s / fight time; None without fight time.
   */
  measured_share: number | null;
  /**
   * Events detected as his but of uncertain attribution (counted for nobody).
   */
  unattributed_events: number;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "StrikeFeatures".
 */
export interface StrikeFeatures {
  /**
   * landed / attempts; None without attempts.
   */
  accuracy: number | null;
  /**
   * Strike attempts of every kind (punch, kick, knee, elbow, ground strike).
   */
  attempts: number;
  blocked: number;
  /**
   * Knockdowns scored (possible ones included).
   */
  knockdowns: number;
  /**
   * Estimated as landed.
   */
  landed: number;
  missed: number;
  significant_accuracy: number | null;
  significant_attempts: number;
  /**
   * Significant strikes by target zone (head, body, leg).
   */
  significant_by_zone: ZoneStrikes[];
  significant_landed: number;
  /**
   * Outcome not told (not 'missed'); analyses before 1.11.0 count here too.
   */
  unknown: number;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "ZoneStrikes".
 */
export interface ZoneStrikes {
  attempts: number;
  landed: number;
  /**
   * None: the target zone could not be measured.
   */
  zone: TargetZone | null;
}
/**
 * How well the camera saw this fighter's strikes: a fighter seen from behind loses attempts.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "VisibilityFeatures".
 */
export interface VisibilityFeatures {
  /**
   * Share of his measured samples with his back to the camera.
   */
  facing_away_share: number | null;
  /**
   * Mean share of frames with his wrists measured.
   */
  wrists_measured_share: number | null;
}
/**
 * Seconds in each grappling state: of the whole video before exclusions (EventsSummary), or of
 * the fight time of a stretch (RoundFeatures).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "PhaseTimes".
 */
export interface PhaseTimes {
  clinch_s: number;
  distance_s: number;
  /**
   * On the ground with a clear top.
   */
  ground_s: number;
  /**
   * Part of unknown_s estimated as tied up while one fighter was not measured (gizli rakip çıkarımı; an inference, events version 6 on).
   */
  hidden_s: number;
  scramble_s: number;
  /**
   * A fighter was not measured.
   */
  unknown_s: number;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "ScopeQuality".
 */
export interface ScopeQuality {
  mean_event_confidence: number | null;
  /**
   * Fight time with both fighters measured, share.
   */
  measured_share: number | null;
  /**
   * Share of the events with an actor whose attribution is uncertain.
   */
  unattributed_share: number | null;
}
/**
 * 'Kime ait belirsiz': events below the attribution threshold, counted for nobody.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "UnattributedFeatures".
 */
export interface UnattributedFeatures {
  events: number;
  /**
   * Of these, seen only by inferring the opponent's identity.
   */
  inferred_only: number;
  landed: number;
  strikes: number;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "Fighter".
 */
export interface Fighter {
  /**
   * Skeleton/overlay colour.
   */
  color: string;
  display_name: string;
  fighter_id: FighterId;
}
/**
 * GET /jobs/{id}/judging: the ABC 2025 judging engine (v2 Bölüm 4). An AI estimate, never an
 * official result. The cards are the deterministic point estimate; the Monte Carlo only gives
 * their confidence.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "JudgingResult".
 */
export interface JudgingResult {
  /**
   * Always true: not an official result.
   */
  ai_estimate: boolean;
  data_origin: DataOrigin;
  disclaimer: string;
  engine_version: number;
  finish_suggestion: FinishSuggestion | null;
  job_id: string;
  outcome: MatchOutcome;
  round_length_s: number;
  /**
   * @maxItems 5
   */
  rounds: JudgedRound[];
  ruleset: string;
  samples: number;
  scheduled_rounds: number;
  /**
   * Semantic version of the contract this document follows.
   */
  schema_version: string;
  seed: number;
  /**
   * The round a stoppage the user entered or confirmed (finish, disqualification, no contest) ended the bout in: off the cards, its estimate stays in `rounds` for the details only (engine 4, schema 2.3.0). None without one; a technical decision scores its stopped round.
   */
  stopped_round: number | null;
  weights_version: string;
}
/**
 * 'Bitiş tespit edildi: R2 3:32, KO/TKO. Onayla / Düzelt': found in the recording, never applied
 * as fact until the user confirms it (MatchEnding).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "FinishSuggestion".
 */
export interface FinishSuggestion {
  confidence: number;
  evidence_event_ids: string[];
  level: ConfidenceBand;
  method: SuggestedFinish;
  round: number;
  signals: FinishSignal[];
  /**
   * Into the round.
   */
  time_s: number;
  time_source: TimeSource;
  winner: Corner | null;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "MatchOutcome".
 */
export interface MatchOutcome {
  /**
   * None: the ending is the user's input.
   */
  confidence: OutcomeConfidence | null;
  decision_type: DecisionType | null;
  /**
   * @maxItems 3
   */
  judge_totals: JudgeTotal[];
  /**
   * Incomplete: who leads on the cards (None: level, or withheld).
   */
  leader: Corner | null;
  /**
   * Finishes: as confirmed by the user (None while suggested).
   */
  method: FinishMethod | null;
  round: number | null;
  /**
   * Why the winner won (the decision card's text).
   */
  summary_reasons: JudgingReason[];
  /**
   * The cards count up to this round (incomplete: who leads at its end).
   */
  through_round: number | null;
  time_s: number | null;
  time_source: TimeSource | null;
  type: OutcomeType;
  /**
   * The ending was entered or confirmed by the user.
   */
  user_confirmed: boolean;
  /**
   * None: draw, no contest, incomplete, withheld, or unknown.
   */
  winner: Corner | null;
  /**
   * 'Kesin tahmin yok': an unmeasured round could change the result.
   */
  withheld: boolean;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "OutcomeConfidence".
 */
export interface OutcomeConfidence {
  caps: ConfidenceCap[];
  level: ConfidenceBand;
  p_blue: number;
  p_draw: number;
  p_red: number;
  /**
   * The result as announced (or, unconfirmed finish: its suggestion).
   */
  p_result: number;
  /**
   * Uncertain rounds that could change the result.
   */
  pivotal_rounds: number[];
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "JudgeTotal".
 */
export interface JudgeTotal {
  blue: number;
  judge_id: string;
  red: number;
  winner: Corner | null;
}
/**
 * A reason as code, numbers and evidence; the text comes from a template (labels.ts).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "JudgingReason".
 */
export interface JudgingReason {
  code: ReasonCode;
  /**
   * Event ids (or damage signal ids).
   */
  evidence_event_ids: string[];
  params: {
    [k: string]: number | string | null;
  };
  /**
   * The round it is about (match reasons).
   */
  round: number | null;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "JudgedRound".
 */
export interface JudgedRound {
  blue: number | null;
  confidence: RoundConfidence | null;
  damage_edge: JudgingEdge | null;
  data_quality: RoundDataQuality | null;
  /**
   * Of the first judge (A, B, C) that agrees with the panel.
   */
  decided_by: DecidedBy | null;
  end_frame: number | null;
  /**
   * Red first; empty when not scored.
   *
   * @maxItems 2
   */
  fighters: FighterRound[];
  grappling_edge: JudgingEdge | null;
  index: number;
  /**
   * @maxItems 3
   */
  judges: JudgeRound[];
  margin: number | null;
  phase_split: PhaseTimes | null;
  /**
   * Round-level notes (not scored, unmeasured).
   */
  reasons: JudgingReason[];
  /**
   * The panel's score: the most common among the majority.
   */
  red: number | null;
  start_frame: number | null;
  status: RoundStatus;
  /**
   * @maxItems 5
   */
  top_attacks: TopAttack[];
  /**
   * 'Ölçülemedi': grappling unknown share over the threshold. The cards show 'Ölçülemedi'; the most likely score stays in the details with a low confidence.
   */
  unmeasured: boolean;
  /**
   * Two or three judges agree; None: 10-10, split, or not scored.
   */
  winner: Corner | null;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "RoundConfidence".
 */
export interface RoundConfidence {
  caps: ConfidenceCap[];
  level: ConfidenceBand;
  p_blue: number;
  /**
   * Monte Carlo: the panel gives the round to red.
   */
  p_red: number;
  /**
   * The panel gives the round as the cards do.
   */
  p_result: number;
  /**
   * A majority of the cards has 10-8 or wider.
   */
  p_ten_eight: number;
}
/**
 * Who was ahead on damage (or on the ground and in the clinch) and how clearly.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "JudgingEdge".
 */
export interface JudgingEdge {
  blue: number;
  red: number;
  side: Corner | null;
  strength: EdgeStrength;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "RoundDataQuality".
 */
export interface RoundDataQuality {
  catch_blue: number | null;
  /**
   * Estimated share of red's strikes the camera can catch (visibility; None: not measured).
   */
  catch_red: number | null;
  /**
   * Fight time: excluded parts removed.
   */
  fight_s: number;
  /**
   * 'İyi' / 'Orta' / 'Düşük' (engine 3, schema 2.2.0; data_quality.py); None only in older results.
   */
  grade: DataGrade | null;
  grappling_unmeasured: boolean;
  /**
   * Part of the unknown time estimated as tied up (gizli rakip çıkarımı): evidence, not a measurement.
   */
  hidden_share: number | null;
  insufficient_data: boolean;
  /**
   * Its reasons, largest share first.
   */
  issues: DataIssue[];
  /**
   * Analysed before strike outcomes existed (schema 1.11.0).
   */
  legacy_outcomes: boolean;
  /**
   * Fight time with both fighters measured.
   */
  measured_share: number | null;
  /**
   * Video seconds of the round, excluded parts included.
   */
  recorded_s: number;
  /**
   * Tracking quality of both fighters in the round.
   *
   * @maxItems 2
   */
  track: TrackQuality[];
  /**
   * 'Kime ait belirsiz': counted for nobody.
   */
  unattributed_events: number;
  unknown_outcome_strikes: number;
  /**
   * Grappling state unknown (None: analysed before the states).
   */
  unknown_share: number | null;
  volume_uncertainty_blue: number;
  /**
   * Relative uncertainty of red's unseen strike volume used by the Monte Carlo.
   */
  volume_uncertainty_red: number;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "DataIssue".
 */
export interface DataIssue {
  code: DataIssueCode;
  /**
   * Share of the round's fight time it concerns (a tracking cause: the worse of the two fighters).
   */
  share: number;
}
/**
 * Data quality of one fighter in a frame range (excluded parts are not fight time).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "TrackQuality".
 */
export interface TrackQuality {
  /**
   * Largest first; a frame can have several causes.
   */
  causes: CauseShare[];
  fighter_id: FighterId;
  /**
   * Frames of fight time in the range.
   */
  frames: number;
  /**
   * Times the temporary tracker id under the fighter changed.
   */
  identity_changes: number;
  longest_uncertain_ms: number;
  measurable_share: number;
  /**
   * Overlap frames carried by tracker continuity.
   */
  occluded_share: number;
  uncertain_ms: number;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "CauseShare".
 */
export interface CauseShare {
  cause: QualityCause;
  /**
   * Share of the fight time in the range with this cause.
   */
  share: number;
}
/**
 * What the round shows of one fighter (the same for every judge).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "FighterRound".
 */
export interface FighterRound {
  corner: Corner;
  /**
   * D_cum.
   */
  damage_cumulative: number;
  /**
   * D_imm.
   */
  damage_immediate: number;
  /**
   * Dom: dominance x duration.
   */
  dominance: number;
  dominance_level: DominanceLevel;
  effective_time_share: number;
  /**
   * Weighted expected landed strikes.
   */
  landed: number;
  significant_damage: boolean;
}
/**
 * One virtual judge's score of one round (after the referee's deductions).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "JudgeRound".
 */
export interface JudgeRound {
  blue: number | null;
  /**
   * A completed round decided by the tie-break.
   */
  close: boolean;
  decided_by: DecidedBy;
  deducted_blue: number;
  deducted_red: number;
  effectiveness_blue: number;
  effectiveness_red: number;
  judge_id: string;
  /**
   * (E_red - E_blue) / (E_red + E_blue).
   */
  margin: number;
  /**
   * @maxItems 4
   */
  reasons: JudgingReason[];
  /**
   * None: the round could not be scored.
   */
  red: number | null;
  sensitivity: Sensitivity[];
  /**
   * None: 10-10, level after deductions, or not scored.
   */
  winner: Corner | null;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "TopAttack".
 */
export interface TopAttack {
  /**
   * Its share of the fighter's effectiveness E (judge A).
   */
  contribution: number;
  corner: Corner;
  event_id: string;
}
/**
 * One entry of the momentum ledger: where points came from.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "MomentumContribution".
 */
export interface MomentumContribution {
  contribution_id: string;
  /**
   * Equals start_ms for one-off points.
   */
  end_ms: number;
  /**
   * Event the points come from, if any.
   */
  event_id: string | null;
  fighter_id: FighterId;
  /**
   * Points before decay (weight x quantity).
   */
  points: number;
  /**
   * 1 per attempt/event, seconds for time-based sources.
   */
  quantity: number;
  source: MomentumSource;
  start_ms: number;
}
/**
 * Starting design parameters of the experimental model (not validated weights).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "MomentumParameters".
 */
export interface MomentumParameters {
  advance_per_s: number;
  contact_bonus: number;
  control_per_s: number;
  half_life_s: number;
  kick_attempt: number;
  knockdown: number;
  min_major_confidence: number;
  /**
   * Added to both sides; 4 gives 50/50 without data.
   */
  prior: number;
  strike_attempt: number;
  takedown: number;
}
/**
 * 'Resmi sonuç' (v2 Bölüm 5.6): the official result of the bout as the user entered it from an
 * official source. A record of its own: it never changes the AI cards ('Bitişi resmi sonuçtan
 * uygula' copies its ending into the match details when none is entered). Stored by fighter id
 * (it stays with the person when the corners are swapped); exported for the validation of the AI
 * estimate (v2 Bölüm 6).
 *
 * method: a finish (ko_tko, ko, tko, submission, disqualification, referee_stoppage) names its
 * winner; 'decision' names the winner or none (a draw); 'accidental_foul' is a technical decision
 * (a winner, or none: a technical draw) or a no contest by an accidental foul, with its round;
 * 'no_contest' names none.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "OfficialResult".
 */
export interface OfficialResult {
  /**
   * Decisions: how the judges split.
   */
  decision_type: DecisionType | null;
  /**
   * Official cards (optional).
   *
   * @maxItems 3
   */
  judges: OfficialJudge[];
  method: FinishMethod;
  /**
   * The round the bout ended in.
   */
  round: number | null;
  /**
   * Time into that round.
   */
  time_s: number | null;
  winner: FighterId | null;
}
/**
 * One official judge's card as published: every round 10-10, 10-9, 10-8 or 10-7 for either fighter
 * (user decision, 16 Dec 2026), every round optional.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "OfficialJudge".
 */
export interface OfficialJudge {
  name: string | null;
  /**
   * @maxItems 5
   */
  rounds: RoundScore[];
}
/**
 * One round on a card: the winner's and the loser's points. Stored by fighter id, so it stays
 * with the person when the corners are swapped (contracts/fighters.py swap_fighter_ids).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "RoundScore".
 */
export interface RoundScore {
  /**
   * The other fighter's points (even: the same as the winner's).
   */
  loser_points: number;
  round: number;
  /**
   * None: even (10-10, or level after deductions: 9-9).
   */
  winner: FighterId | null;
  winner_points: number;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "FighterSelection".
 */
export interface FighterSelection {
  /**
   * @minItems 1
   * @maxItems 50
   */
  anchors: FighterAnchor[];
}
/**
 * A user selection: on `frame_index`, detection ids (as in that frame's
 * FrameRecord) of the red and blue corner fighters. `None` means the user
 * marked that fighter as not in the picture on this frame (close-ups).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "FighterAnchor".
 */
export interface FighterAnchor {
  blue_detection_id: number | null;
  frame_index: number;
  red_detection_id: number | null;
}
/**
 * Cache entries the export was made from (the same ones the browser reads).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "SourceKeys".
 */
export interface SourceKeys {
  events: string;
  pose: string;
  scoring: string;
  tracking: string;
}
/**
 * 'Kendi kartın' (v2 Bölüm 5.6): the user's own score of the rounds, as a judge scores them:
 * 10-10, 10-9, 10-8 or 10-7, before the referee's deductions (the interface takes those off like
 * on the AI cards). The user's input; it never changes the AI cards.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "UserScorecard".
 */
export interface UserScorecard {
  /**
   * @maxItems 5
   */
  rounds: RoundScore[];
}
/**
 * Properties of the prepared (analysis) video that all frame indices and
 * pixel coordinates refer to. Width/height are the displayed size, i.e.
 * after applying the container rotation.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "VideoInfo".
 */
export interface VideoInfo {
  /**
   * Video codec name, e.g. 'h264'.
   */
  codec: string | null;
  /**
   * Duration in milliseconds.
   */
  duration_ms: number;
  /**
   * Frames per second (exact = fps_num / fps_den).
   */
  fps: number;
  /**
   * Constant frame rate denominator.
   */
  fps_den: number | null;
  /**
   * Constant frame rate numerator.
   */
  fps_num: number | null;
  /**
   * Number of decodable frames.
   */
  frame_count: number;
  has_audio: boolean;
  /**
   * Frame height in pixels.
   */
  height: number;
  /**
   * Rotation that was applied to reach width/height.
   */
  rotation_deg: 0 | 90 | 180 | 270;
  /**
   * Frame width in pixels.
   */
  width: number;
}
/**
 * Request body of PUT /jobs/{id}/exclusions/auto: the automatic parts the user turned
 * off, by auto_id (the complete list; the others apply).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "AutoExclusionEdits".
 */
export interface AutoExclusionEdits {
  /**
   * @maxItems 200
   */
  dismissed: string[];
}
/**
 * Bout format confirmed by the user ("Maç ayarları").
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "BoutConfig".
 */
export interface BoutConfig {
  /**
   * Corner names. Always filled in Job.bout; in a request null keeps them.
   */
  names: FighterNames | null;
  /**
   * Break between rounds.
   */
  rest_s: number;
  round_length_s: number;
  ruleset: Ruleset;
  /**
   * 3 for most bouts, 5 for title fights.
   */
  scheduled_rounds: number;
  title_fight: boolean;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "FighterNames".
 */
export interface FighterNames {
  blue: string;
  red: string;
}
/**
 * The fight clock read from the scorebug, one sample per second of video
 * (null: no usable read and no safe interpolation).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "BroadcastTimeline".
 */
export interface BroadcastTimeline {
  confidence: number[];
  fps: number;
  job_id: string;
  remaining_s: (number | null)[];
  roi: ScorebugRoi | null;
  round: (number | null)[];
  /**
   * Automatic rounds (before the user's edits).
   */
  rounds: RoundSegment[];
  sample_hz: number;
  /**
   * Semantic version of the contract this document follows.
   */
  schema_version: string;
  t_s: number[];
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "ScorebugRoi".
 */
export interface ScorebugRoi {
  clock: ScreenRect;
  /**
   * Automatic: share of reads there that parsed as a clock in the frames searched; manual: share of seconds of video it read as a clock.
   */
  confidence: number;
  source: RoiSource;
}
/**
 * Rectangle in the analysis video as shares of its width and height (0..1).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "ScreenRect".
 */
export interface ScreenRect {
  h: number;
  w: number;
  x: number;
  y: number;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "RoundSegment".
 */
export interface RoundSegment {
  /**
   * Seconds left at the end: 0 = ran out; more = stopped early or cut off.
   */
  clock_end: number | null;
  /**
   * Fight clock (seconds left) when the round starts in the video.
   */
  clock_start: number | null;
  confidence: number;
  /**
   * Last frame of the round (inclusive).
   */
  end_frame: number;
  /**
   * Round number.
   */
  index: number;
  /**
   * Not the full round length in the recording (finish, or cut off).
   */
  partial: boolean;
  source: RoundSource;
  /**
   * Clock rounds: the clock was not readable at the start (covered by a graphic, or the scorebug came late), so the start was extrapolated back from the first clock read this many seconds later; the confidence is lower. None: the start was read on the clock (or entered, or found otherwise).
   */
  start_extrapolated_s: number | null;
  start_frame: number;
  /**
   * End of the last frame: (end_frame + 1) / fps.
   */
  video_end_s: number;
  video_start_s: number;
}
/**
 * GET /jobs/{id}/corrections: the user's corrections in the order they apply, each with
 * the event it applies to now.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "CorrectionList".
 */
export interface CorrectionList {
  corrections: CorrectionState[];
  job_id: string;
  /**
   * Digest of the corrections ('' when there are none); part of the cache keys.
   */
  key: string;
  /**
   * Semantic version of the contract this document follows.
   */
  schema_version: string;
}
/**
 * Request body of POST /jobs/{id}/corrections. One correction of each kind per event:
 * a new one of the same kind replaces the previous one.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "CorrectionRequest".
 */
export interface CorrectionRequest {
  /**
   * owner: the fighter it belongs to; add: the fighter who did it.
   */
  actor: FighterId | null;
  /**
   * add ground_control: the last frame on top.
   */
  end_frame: number | null;
  /**
   * add, visible_injury: the moment (peak frame).
   */
  frame: number | null;
  kind: CorrectionKind;
  note: string | null;
  /**
   * outcome, add (strikes).
   */
  outcome: StrikeOutcome | null;
  /**
   * delete, owner, outcome: the detected event.
   */
  ref: EventRef | null;
  /**
   * add (strikes): a significant strike; None: from the grappling state at the frame.
   */
  significant: boolean | null;
  /**
   * visible_injury: the injured fighter.
   */
  target: FighterId | null;
  /**
   * outcome, add (strikes).
   */
  target_zone: TargetZone | null;
  /**
   * add: the event type.
   */
  type: EventType | null;
}
/**
 * Body of every 4xx/5xx response produced by the API itself.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "ErrorResponse".
 */
export interface ErrorResponse {
  code: string;
  message: string;
  /**
   * Semantic version of the contract this document follows.
   */
  schema_version: string;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "EventTimeline".
 */
export interface EventTimeline {
  /**
   * Digest of the corrections applied ('' when there are none).
   */
  corrections_key: string;
  /**
   * Damage signals (schema 1.11.0 on).
   */
  damage: DamageSignal[];
  data_origin: DataOrigin;
  /**
   * The events with the user's corrections applied (schema 1.14.0 on): deleted ones are listed with `deleted`, added ones with `user_added`.
   */
  events: FightEvent[];
  /**
   * @maxItems 2
   */
  fighters: Fighter[];
  job_id: string;
  /**
   * Semantic version of the contract this document follows.
   */
  schema_version: string;
  video: VideoInfo;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "ExportRequest".
 */
export interface ExportRequest {
  options: ExportOptions;
}
/**
 * What is drawn on the exported video (CSV and JSON always contain everything).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "ExportOptions".
 */
export interface ExportOptions {
  /**
   * Attempt counters under the names.
   */
  counters: boolean;
  distance: boolean;
  /**
   * Strike flashes, possible-contact rings, major-event warnings.
   */
  effects: boolean;
  /**
   * Momentum bar with names and shares at the top.
   */
  momentum: boolean;
  /**
   * Other people (referee, spectators) in grey.
   */
  others: boolean;
  /**
   * The AI score strip under the top band: a round's cell fills once its end has played, the totals and the ending at the result's moment (as 'Sonucu gizle' opens them; a bout the cards decided at the end of its last round). Off by default (schema 2.3.0).
   */
  scoreboard: boolean;
  skeleton: boolean;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "HealthResponse".
 */
export interface HealthResponse {
  api_version: "v1";
  app_version: string;
  database: ComponentCheck;
  ffmpeg: FfmpegInfo;
  jobs: JobCounts;
  pose_model: PoseModelInfo;
  /**
   * Semantic version of the contract this document follows.
   */
  schema_version: string;
  server_time: string;
  status: CheckStatus;
  worker: WorkerInfo;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "ComponentCheck".
 */
export interface ComponentCheck {
  detail: string | null;
  status: CheckStatus;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "FfmpegInfo".
 */
export interface FfmpegInfo {
  path: string | null;
  source: ("env" | "path" | "imageio-ffmpeg") | null;
  status: CheckStatus;
  version: string | null;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "JobCounts".
 */
export interface JobCounts {
  awaiting_selection: number;
  cancelled: number;
  completed: number;
  failed: number;
  queued: number;
  running: number;
  total: number;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "PoseModelInfo".
 */
export interface PoseModelInfo {
  name: string;
  /**
   * Whether the weights file exists locally.
   */
  present: boolean;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "WorkerInfo".
 */
export interface WorkerInfo {
  compute: ComputeInfo | null;
  last_heartbeat: string | null;
  pid: number | null;
  status: CheckStatus;
  worker_id: string | null;
}
/**
 * Inference device chosen by the worker (detected with PyTorch).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "ComputeInfo".
 */
export interface ComputeInfo {
  cpu_threads: number;
  cuda_available: boolean;
  cuda_version: string | null;
  device: "cpu" | "cuda";
  device_name: string;
  note: string | null;
  requested: "auto" | "cpu" | "cuda";
  torch_version: string;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "Job".
 */
export interface Job {
  /**
   * How many times a worker started this job.
   */
  attempts: number;
  /**
   * Automatic excluded parts: time outside the rounds in effect, detected replays and stoppages. Those not dismissed apply together with `exclusions`; the list in use is outputs.scoring.exclusions.
   */
  auto_exclusions: AutoExclusion[];
  bout: BoutConfig;
  cancel_requested: boolean;
  created_at: string;
  error: JobError | null;
  /**
   * Parts excluded from the analysis by the user (e.g. replays).
   */
  exclusions: ExcludedSegment[];
  /**
   * Names and colours, red first.
   */
  fighters: Fighter[];
  finished_at: string | null;
  job_id: string;
  job_type: JobType;
  /**
   * Rounds, ending and deductions entered by the user.
   */
  match: MatchSetup | null;
  message: string | null;
  /**
   * The official result as the user entered it; never changes the AI cards (2.3.0).
   */
  official: OfficialResult | null;
  /**
   * Parts made by an older version of the analysis ('yeniden işle').
   */
  outdated: OutdatedReason[];
  outputs: JobOutputs;
  /**
   * Overall progress, 0..1.
   */
  progress: number;
  progress_detail: StageProgress | null;
  /**
   * Automatic rounds left out, and why.
   */
  round_notes: RoundNote[];
  /**
   * Effective rounds: the user's marks over the automatic ones.
   */
  rounds: RoundSegment[];
  /**
   * Semantic version of the contract this document follows.
   */
  schema_version: string;
  selection: FighterSelection | null;
  source: SourceVideo | null;
  /**
   * Stage currently/last running.
   */
  stage: PipelineStage | null;
  started_at: string | null;
  status: JobStatus;
  updated_at: string;
  /**
   * The user's own card (schema 2.3.0).
   */
  user_card: UserScorecard | null;
  /**
   * Analysis video properties.
   */
  video: VideoInfo | null;
}
/**
 * An automatic excluded part and whether the user turned it off ("Geri al").
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "AutoExclusion".
 */
export interface AutoExclusion {
  /**
   * Automatic parts: id used to turn it off.
   */
  auto_id: string | null;
  /**
   * Automatic parts only.
   */
  confidence: number | null;
  /**
   * Turned off by the user: not applied.
   */
  dismissed: boolean;
  /**
   * Last excluded frame (inclusive).
   */
  end_frame: number;
  note: string | null;
  reason: ExclusionReason;
  /**
   * Automatic parts: the evidence.
   */
  signals: ExclusionSignal[];
  source: ExclusionSource;
  start_frame: number;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "JobError".
 */
export interface JobError {
  /**
   * Machine-readable error code, e.g. 'stage_not_implemented'.
   */
  code: string;
  message: string;
  stage: PipelineStage | null;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "MatchSetup".
 */
export interface MatchSetup {
  /**
   * Automatic rounds the user removed (by number).
   *
   * @maxItems 5
   */
  cleared_rounds: number[];
  /**
   * @maxItems 20
   */
  deductions: PointDeduction[];
  ending: MatchEnding;
  /**
   * Mirrors BoutConfig.
   */
  round_length_s: number;
  /**
   * The user's round marks; each replaces the automatic round of the same number. Effective rounds: Job.rounds.
   *
   * @maxItems 5
   */
  rounds: RoundMark[];
  /**
   * Mirrors BoutConfig (Job.bout), which is the source since 1.7.0.
   */
  scheduled_rounds: number;
}
/**
 * A point taken by the referee (fouls cannot be detected from video: user input).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "PointDeduction".
 */
export interface PointDeduction {
  fighter_id: FighterId;
  note: string | null;
  points: number;
  round: number;
}
/**
 * How the bout ended, as entered by the user (official information).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "MatchEnding".
 */
export interface MatchEnding {
  method: FinishMethod;
  round: number | null;
  /**
   * Time into the final round.
   */
  time_s: number | null;
  /**
   * Required for finishes and disqualifications.
   */
  winner: FighterId | null;
}
/**
 * A round in the analysis video, marked by the user.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "RoundMark".
 */
export interface RoundMark {
  /**
   * Last frame of the round (inclusive).
   */
  end_frame: number;
  number: number;
  start_frame: number;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "JobOutputs".
 */
export interface JobOutputs {
  analysis_video: AnalysisVideo | null;
  broadcast: BroadcastSummary | null;
  events: EventsSummary | null;
  export: ExportSummary | null;
  pose: PoseSummary | null;
  scoring: ScoringSummary | null;
  tracking: TrackingSummary | null;
  tracking_prep: TrackingPrepSummary | null;
}
/**
 * Constant-frame-rate, browser-playable H.264 copy used by both the
 * analysis engine and the browser.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "AnalysisVideo".
 */
export interface AnalysisVideo {
  cache_hit: boolean;
  cache_key: string;
  sha256: string;
  size_bytes: number;
  transcode: TranscodeInfo;
  video: VideoInfo;
}
/**
 * Settings used to produce the analysis copy (part of its cache key).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "TranscodeInfo".
 */
export interface TranscodeInfo {
  audio_bitrate_k: number;
  crf: number;
  ffmpeg_version: string | null;
  max_fps: number;
  max_short_side: number;
  preset: string;
  /**
   * Bumped whenever the FFmpeg recipe changes.
   */
  version: number;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "BroadcastSummary".
 */
export interface BroadcastSummary {
  cache_hit: boolean;
  cache_key: string;
  /**
   * Share of seconds with a usable clock read.
   */
  clock_share: number;
  method: string;
  names: NameSuggestion | null;
  notes: BroadcastNote[];
  ocr_available: boolean;
  ocr_model: string | null;
  processing_s: number;
  roi: ScorebugRoi | null;
  /**
   * Automatic rounds; Job.rounds applies the user's edits.
   */
  rounds: RoundSegment[];
  /**
   * A frame that shows the scorebug (for drawing the clock rectangle).
   */
  scorebug_frame: number | null;
  /**
   * Parts found from the broadcast signals: replays, stoppages, and the stretches before the first / after the last clock round without a scorebug. Job.auto_exclusions combines them with the rounds in effect.
   */
  segments: ExcludedSegment[];
  /**
   * Version of the broadcast analysis that made this (1: rounds only; 2: replays, stoppages, non-fight parts).
   */
  version: number;
}
/**
 * Names read from the scorebug. A suggestion only: never applied without the user.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "NameSuggestion".
 */
export interface NameSuggestion {
  blue: string | null;
  confidence: number;
  /**
   * As read left of the clock, e.g. 'VOLKANOVSKI'.
   */
  left: string | null;
  /**
   * Suggested red corner name (left by broadcast convention), title case.
   */
  red: string | null;
  right: string | null;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "BroadcastNote".
 */
export interface BroadcastNote {
  code: BroadcastNoteCode;
  round: number | null;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "EventsSummary".
 */
export interface EventsSummary {
  cache_hit: boolean;
  cache_key: string;
  /**
   * Frames whose camera motion is known.
   */
  camera_known_share: number;
  damage_signals: number;
  events: number;
  /**
   * @maxItems 2
   */
  fighters: FighterEventCounts[];
  method: string;
  /**
   * Grappling states (events version 5 on).
   */
  phases: PhaseTimes | null;
  /**
   * EVENTS_VERSION of the result (0: stored before it was kept).
   */
  version: number;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "ExportSummary".
 */
export interface ExportSummary {
  events: number;
  files: ExportFile[];
  /**
   * Displayed share on the last frame.
   */
  final_red_share: number;
  frames: number;
  has_audio: boolean;
  options: ExportOptions;
  source_job_id: string;
  source_keys: SourceKeys;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "ExportFile".
 */
export interface ExportFile {
  bytes: number;
  content_type: string;
  kind: ExportFileKind;
  name: string;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "PoseSummary".
 */
export interface PoseSummary {
  cache_hit: boolean;
  cache_key: string;
  detection_count: number;
  frame_count: number;
  /**
   * Most people detected in a single frame.
   */
  max_persons: number;
  model: ModelInfo;
  /**
   * Inference wall time.
   */
  processing_s: number | null;
  settings: PoseAnalysisSettings;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "ModelInfo".
 */
export interface ModelInfo {
  /**
   * 'cpu' or 'cuda:0'.
   */
  device: string | null;
  /**
   * e.g. ultralytics version.
   */
  framework_version: string | null;
  /**
   * Model file name, e.g. 'yolo26s-pose.pt'.
   */
  name: string;
  /**
   * Official download location.
   */
  source_url: string | null;
  weights_sha256: string | null;
}
/**
 * Inference settings; part of the pose cache key.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "PoseAnalysisSettings".
 */
export interface PoseAnalysisSettings {
  /**
   * Minimum person detection confidence.
   */
  conf: number;
  /**
   * 1 = every frame is analysed.
   */
  frame_step: number;
  /**
   * Model input size in pixels.
   */
  imgsz: number;
  /**
   * NMS IoU threshold (ignored by NMS-free models).
   */
  iou: number;
  /**
   * Maximum people per frame.
   */
  max_det: number;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "ScoringSummary".
 */
export interface ScoringSummary {
  cache_hit: boolean;
  cache_key: string;
  contributions: number;
  /**
   * Number of user corrections applied.
   */
  corrections: number;
  /**
   * Digest of the user corrections applied to the events ('' when there are none).
   */
  corrections_key: string;
  /**
   * Excluded parts applied: the user's and the automatic ones in effect, merged.
   */
  exclusions: ExcludedSegment[];
  final_red_share: number;
  parameters: MomentumParameters;
  /**
   * Events left out because it is uncertain whose they are ('Kime ait belirsiz').
   */
  unattributed_events: number;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "TrackingSummary".
 */
export interface TrackingSummary {
  anchor_conflicts: number;
  anchors: FighterAnchor[];
  /**
   * None: not enough confident stretches.
   */
  appearance: AppearanceSummary | null;
  cache_hit: boolean;
  cache_key: string;
  /**
   * Camera cuts the preparation missed, found by the identity layer (frames).
   */
  extra_cuts: number[];
  fighters: FighterTrackStats[];
  /**
   * Times a fighter's identity moved directly onto a track another person held.
   */
  identity_switches: number;
  method: string;
  review_points: ReviewPoint[];
  shots: ShotInfo[];
  /**
   * Tracker continuations rejected because appearance pointed to someone else.
   */
  swap_corrections: number;
  uncertain_segments: UncertainSegment[];
  /**
   * Version of the identity layer (0: before version 6).
   */
  version: number;
}
/**
 * The appearance model the identities were assigned with (v2 Bölüm 2c): samples of each
 * fighter's shorts and torso from confident stretches all over the video, and of the third
 * persons (referee, corner staff) seen next to both fighters.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "AppearanceSummary".
 */
export interface AppearanceSummary {
  blue_samples: number;
  blue_shots: number;
  /**
   * Red / blue box height while both stand apart (median). Reported only: it is not used to tell the fighters apart.
   */
  height_ratio: number | null;
  red_samples: number;
  /**
   * Camera shots the red corner's samples come from.
   */
  red_shots: number;
  /**
   * Samples of people who are neither fighter.
   */
  third_samples: number;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "FighterTrackStats".
 */
export interface FighterTrackStats {
  fighter_id: FighterId;
  longest_uncertain_ms: number;
  mean_confidence: number;
  occluded_frames: number;
  /**
   * Identity re-found after loss or a camera cut.
   */
  reacquisitions: number;
  /**
   * Times the temporary tracker id under this fighter changed.
   */
  track_changes: number;
  tracked_frames: number;
  uncertain_frames: number;
  uncertain_ms: number;
}
/**
 * Moment worth checking by eye (identity re-found with a small margin,
 * a tracker swap that was overridden, ...).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "ReviewPoint".
 */
export interface ReviewPoint {
  fighter_id: FighterId;
  frame_index: number;
  /**
   * reacquired_low_margin | swap_corrected | after_cut
   */
  kind: string;
  margin: number | null;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "ShotInfo".
 */
export interface ShotInfo {
  end_frame: number;
  index: number;
  start_frame: number;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "UncertainSegment".
 */
export interface UncertainSegment {
  end_frame: number;
  fighter_id: FighterId;
  reason: UncertainReason;
  start_frame: number;
}
/**
 * Selection-independent preparation (cuts, tracklets, appearance).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "TrackingPrepSummary".
 */
export interface TrackingPrepSummary {
  cache_hit: boolean;
  cache_key: string;
  candidates: number;
  /**
   * Frames where a new camera shot starts.
   */
  cuts: number[];
  shots: number;
  /**
   * Short-term tracker used inside shots.
   */
  tracker: string;
  tracklets: number;
}
/**
 * Measured progress of the current stage.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "StageProgress".
 */
export interface StageProgress {
  /**
   * Units processed so far (e.g. frames).
   */
  done: number;
  /**
   * Estimated seconds left; null until enough measurements.
   */
  eta_s: number | null;
  note: string | null;
  /**
   * Latest preview number.
   */
  preview_seq: number | null;
  /**
   * Measured units per second.
   */
  rate_per_s: number | null;
  stage: PipelineStage;
  total: number | null;
  unit: ProgressUnit;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "RoundNote".
 */
export interface RoundNote {
  code: RoundNoteCode;
  /**
   * The other round involved, if any.
   */
  other: number | null;
  round: number;
}
/**
 * The file the user uploaded, as probed by FFmpeg.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "SourceVideo".
 */
export interface SourceVideo {
  codec: string | null;
  container: string | null;
  duration_ms: number;
  filename: string;
  /**
   * Average frame rate reported by FFmpeg.
   */
  fps: number | null;
  has_audio: boolean;
  /**
   * Displayed height (rotation applied).
   */
  height: number;
  rotation_deg: 0 | 90 | 180 | 270;
  sha256: string;
  size_bytes: number;
  /**
   * Displayed width (rotation applied).
   */
  width: number;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "JobList".
 */
export interface JobList {
  jobs: Job[];
  /**
   * Semantic version of the contract this document follows.
   */
  schema_version: string;
  /**
   * Number of jobs in the store (may exceed len(jobs)).
   */
  total: number;
}
/**
 * GET /jobs/{id}/judging.json ("Hakem sonucu (JSON)", v2 Bölüm 5.8): the AI judging result as on
 * screen with what it is compared with: the fighters, the bout format, the match details the user
 * entered (ending, deductions), the user's own card and the official result. Written at once, no
 * export job. The judging is an AI estimate, never an official result.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "JudgingExport".
 */
export interface JudgingExport {
  bout: BoutConfig;
  data_origin: DataOrigin;
  exported_at: string;
  /**
   * Names and colours, red first.
   */
  fighters: Fighter[];
  job_id: string;
  judging: JudgingResult;
  /**
   * Ending and deductions entered by the user.
   */
  match: MatchSetup | null;
  official: OfficialResult | null;
  /**
   * Semantic version of the contract this document follows.
   */
  schema_version: string;
  user_card: UserScorecard | null;
}
/**
 * GET /jobs/{id}/judging/outcome: only the match outcome of GET /judging (the same cached
 * result), for the history list. An AI estimate, never an official result.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "JudgingOutcome".
 */
export interface JudgingOutcome {
  /**
   * Always true: not an official result.
   */
  ai_estimate: boolean;
  data_origin: DataOrigin;
  disclaimer: string;
  engine_version: number;
  job_id: string;
  outcome: MatchOutcome;
  /**
   * Semantic version of the contract this document follows.
   */
  schema_version: string;
}
/**
 * GET /jobs/{id}/judging/live?frame=N: the round at the playback moment as the cards would
 * score it from what is known by then (the live round card). Inside a round it is scored as a
 * round still going on ('partial') from the events and damage signals that ended by the frame;
 * on the round's last frame its cards and confidence are those of that round of GET /judging
 * (its data quality has no tracking summary). An AI estimate, never an official result.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "LiveRound".
 */
export interface LiveRound {
  /**
   * Always true: not an official result.
   */
  ai_estimate: boolean;
  data_origin: DataOrigin;
  disclaimer: string;
  /**
   * The round's last frame in effect.
   */
  end_frame: number | null;
  /**
   * Fight time of the round so far (excluded parts removed).
   */
  fight_s: number | null;
  frame: number;
  job_id: string;
  /**
   * Inside a round on the cards only; between rounds GET /judging has the card.
   */
  judged: JudgedRound | null;
  /**
   * Inside a round that goes on after the frame: the estimate can change.
   */
  ongoing: boolean;
  phase: LivePhase;
  /**
   * Inside: the round; between / after: the last round that ended; before: the first round.
   */
  round: number | null;
  /**
   * Semantic version of the contract this document follows.
   */
  schema_version: string;
  start_frame: number | null;
  thresholds: LiveThresholds;
  /**
   * The round was judged up to this frame (inclusive).
   */
  until_frame: number | null;
}
/**
 * The 10-8 lines the round card marks on its bars (weights file, ten_eight).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "LiveThresholds".
 */
export interface LiveThresholds {
  /**
   * D_cum that is significant damage.
   */
  damage_cumulative: number;
  /**
   * D_imm that is significant damage.
   */
  damage_immediate: number;
  /**
   * Dom of serious dominance.
   */
  dominance: number;
  /**
   * Effective time share of the dominance path.
   */
  time_share: number;
}
/**
 * Red share(t) = 100 x (m_red + prior) / (m_red + m_blue + 2 x prior); blue = 100 - red.
 * m(t) = sum of ledger points, each halved every half_life_s seconds after it was earned.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "MomentumTimeline".
 */
export interface MomentumTimeline {
  contributions: MomentumContribution[];
  data_origin: DataOrigin;
  /**
   * Excluded parts the ledger was computed with (already applied).
   */
  exclusions: ExcludedSegment[];
  /**
   * Experimental index, not a win probability.
   */
  experimental: boolean;
  /**
   * A fighter could not be measured at the sample.
   */
  insufficient: boolean[];
  job_id: string;
  m_blue: number[];
  m_red: number[];
  parameters: MomentumParameters;
  /**
   * 0..100; the blue share is 100 minus this.
   */
  red_share: number[];
  sample_hz: number;
  sample_ms: number[];
  /**
   * Semantic version of the contract this document follows.
   */
  schema_version: string;
  /**
   * Events left out of the ledger because it is uncertain whose they are (outside excluded parts).
   */
  unattributed_event_ids: string[];
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "MotionTimeline".
 */
export interface MotionTimeline {
  /**
   * Camera motion could be estimated from the background.
   */
  camera_known: boolean[];
  data_origin: DataOrigin;
  /**
   * Distance between the fighters' hip centres, body units.
   */
  distance: (number | null)[];
  /**
   * @maxItems 2
   */
  fighters: FighterSignals[];
  job_id: string;
  /**
   * Grappling state at the sample (most of its frames; null: not measured). Empty: analysed before events version 5.
   */
  phase: (GrapplingState | null)[];
  /**
   * Hidden-opponent estimate at the sample where `phase` is not measured (gizli rakip çıkarımı: one fighter unmeasured, the two estimated to be tied up): tied_up (standing or on the ground, not told apart), or the state measured right before and after when both are the same tied-up state. An inference with low confidence, never a measurement. Empty: analysed before events version 6.
   */
  phase_hidden: (GrapplingState | null)[];
  sample_hz: number;
  sample_ms: number[];
  /**
   * Semantic version of the contract this document follows.
   */
  schema_version: string;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "FighterSignals".
 */
export interface FighterSignals {
  /**
   * Hand and foot motion relative to the body, 0..1.
   */
  activity: (number | null)[];
  /**
   * Hip centre toward (+) / away from (-) the opponent, camera motion removed, body units/s.
   */
  approach_speed: (number | null)[];
  /**
   * Back to the camera on most frames of the sample (nose and eyes not measured while both shoulders are). How well his strikes can be seen depends on it. Empty: analysed before events version 5.
   */
  facing_away: (boolean | null)[];
  fighter_id: FighterId;
  /**
   * Ankles relative to the hips, body units/s.
   */
  foot_speed: (number | null)[];
  /**
   * Wrists relative to the hips, body units/s.
   */
  hand_speed: (number | null)[];
  movement: (Movement | null)[];
  posture: (Posture | null)[];
  /**
   * Fighter verified with usable joints at the sample.
   */
  valid: boolean[];
  /**
   * Share of the sample's frames on which his wrists are measured, 0..1.
   */
  wrists_measured: (number | null)[];
}
/**
 * manifest.json of a pose cache entry. Per-frame data lives next to it in
 * NumPy .npy files (loaded with allow_pickle=False):
 * frame_index[F] int32, timestamp_ms[F] float64, det_offsets[F+1] int64
 * (detections of frame i are rows det_offsets[i]:det_offsets[i+1]),
 * boxes[N,4] float32 (x1,y1,x2,y2), box_conf[N] float32,
 * keypoints[N,17,3] float32 (x, y, confidence in KeypointName order).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "PoseCacheManifest".
 */
export interface PoseCacheManifest {
  arrays: {
    [k: string]: PoseArrayInfo;
  };
  cache_key: string;
  created_at: string;
  detection_count: number;
  frame_count: number;
  key_inputs: {
    [k: string]: unknown;
  };
  keypoint_names: KeypointName[];
  max_persons: number;
  model: ModelInfo;
  processing_s: number | null;
  /**
   * Semantic version of the contract this document follows.
   */
  schema_version: string;
  settings: PoseAnalysisSettings;
  video: VideoInfo;
  video_sha256: string;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "PoseArrayInfo".
 */
export interface PoseArrayInfo {
  dtype: string;
  file: string;
  sha256: string;
  shape: number[];
}
/**
 * A window of consecutive frames served to the UI.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "PoseChunk".
 */
export interface PoseChunk {
  data_origin: DataOrigin;
  frames: FrameRecord[];
  job_id: string;
  keypoint_names: KeypointName[];
  /**
   * Semantic version of the contract this document follows.
   */
  schema_version: string;
  start_frame: number;
  video: VideoInfo;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "FrameRecord".
 */
export interface FrameRecord {
  detections: PersonDetection[];
  /**
   * Identity state per fighter once tracking has run.
   */
  fighters: FighterFrameState[];
  /**
   * 0-based index into the analysis video.
   */
  frame_index: number;
  /**
   * Presentation time: frame_index / fps.
   */
  timestamp_ms: number;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "PersonDetection".
 */
export interface PersonDetection {
  bbox: BoundingBox;
  /**
   * Person detection confidence.
   */
  confidence: number;
  /**
   * Index of this detection within its frame.
   */
  detection_id: number;
  /**
   * Resolved fighter identity, null for referee/others/unknown.
   */
  fighter_id: FighterId | null;
  /**
   * Joints in KeypointName order.
   *
   * @minItems 17
   * @maxItems 17
   */
  keypoints: Keypoint[];
  /**
   * Raw tracker id; may change after occlusions.
   */
  track_id: number | null;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "BoundingBox".
 */
export interface BoundingBox {
  x1: number;
  x2: number;
  y1: number;
  y2: number;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "Keypoint".
 */
export interface Keypoint {
  /**
   * Model confidence for this joint.
   */
  confidence: number;
  /**
   * Horizontal pixel coordinate.
   */
  x: number;
  /**
   * Vertical pixel coordinate.
   */
  y: number;
}
/**
 * Identity state of one fighter in one frame.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "FighterFrameState".
 */
export interface FighterFrameState {
  confidence: number;
  /**
   * Detection in this frame, if any.
   */
  detection_id: number | null;
  fighter_id: FighterId;
  state: TrackState;
}
/**
 * Latest processed frame while pose extraction runs (sent at low rate).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "PosePreview".
 */
export interface PosePreview {
  frame: FrameRecord;
  height: number;
  job_id: string;
  /**
   * Semantic version of the contract this document follows.
   */
  schema_version: string;
  /**
   * Increments with every new preview.
   */
  seq: number;
  /**
   * Analysis frame width the coordinates refer to.
   */
  width: number;
}
/**
 * Pose output of one job (export format).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "PoseSequence".
 */
export interface PoseSequence {
  data_origin: DataOrigin;
  frames: FrameRecord[];
  job_id: string;
  keypoint_names: KeypointName[];
  model: ModelInfo;
  /**
   * Semantic version of the contract this document follows.
   */
  schema_version: string;
  skeleton: SkeletonFormat;
  video: VideoInfo;
}
/**
 * Request body of PUT /jobs/{id}/rounds. A mark replaces the automatic round of
 * the same number; cleared numbers are automatic rounds the user removed.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "RoundEdits".
 */
export interface RoundEdits {
  /**
   * @maxItems 5
   */
  cleared_rounds: number[];
  /**
   * @maxItems 5
   */
  rounds: RoundMark[];
}
/**
 * Request body of PUT /jobs/{id}/scorebug: the user's clock rectangle; null = automatic.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "ScorebugRegion".
 */
export interface ScorebugRegion {
  clock: ScreenRect | null;
}
/**
 * Request body: the complete list of the user's excluded parts (replaces the previous one).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "SegmentExclusions".
 */
export interface SegmentExclusions {
  /**
   * @maxItems 100
   */
  segments: ExcludedSegment[];
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "SelectionCandidates".
 */
export interface SelectionCandidates {
  frames: SelectionCandidate[];
  job_id: string;
  /**
   * Semantic version of the contract this document follows.
   */
  schema_version: string;
  video: VideoInfo;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "SelectionCandidate".
 */
export interface SelectionCandidate {
  detections: PersonDetection[];
  frame_index: number;
  /**
   * How well both fighters are visible and separated.
   */
  score: number;
  shot_index: number;
  timestamp_ms: number;
}
/**
 * Data quality for the whole bout and for every round in effect.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "TrackQualityReport".
 */
export interface TrackQualityReport {
  fps: number;
  job_id: string;
  /**
   * Semantic version of the contract this document follows.
   */
  schema_version: string;
  scopes: QualityScope[];
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "QualityScope".
 */
export interface QualityScope {
  end_frame: number;
  /**
   * @maxItems 2
   */
  fighters: TrackQuality[];
  /**
   * Round number; None: the whole bout.
   */
  round: number | null;
  start_frame: number;
}
/**
 * Run-length encoded identity states for the whole video (for the UI timeline).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "TrackingTimeline".
 */
export interface TrackingTimeline {
  cuts: number[];
  fighters: FighterTimeline[];
  fps: number;
  frame_count: number;
  job_id: string;
  /**
   * Semantic version of the contract this document follows.
   */
  schema_version: string;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "FighterTimeline".
 */
export interface FighterTimeline {
  /**
   * Frames at which the temporary tracker id under the fighter changed.
   */
  changes: number[];
  fighter_id: FighterId;
  /**
   * None: analysed before the quality data existed (process again).
   */
  quality: QualityRun[] | null;
  runs: TrackStateRun[];
}
/**
 * A stretch of frames that is not measurable or has causes that lower the confidence.
 * Frames in no run are measurable without a known cause.
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "QualityRun".
 */
export interface QualityRun {
  causes: QualityCause[];
  end_frame: number;
  /**
   * Identity verified with a detection and enough of the body measured.
   */
  measurable: boolean;
  start_frame: number;
}
/**
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "TrackStateRun".
 */
export interface TrackStateRun {
  end_frame: number;
  start_frame: number;
  state: TrackState;
}
/**
 * Server-side upload limits (also checked by the UI before uploading).
 *
 * This interface was referenced by `FightAnalyzerContracts`'s JSON-Schema
 * via the `definition` "UploadLimits".
 */
export interface UploadLimits {
  extensions: string[];
  max_bytes: number;
  max_duration_s: number;
  max_long_side: number;
  max_short_side: number;
  min_duration_s: number;
  min_short_side: number;
  /**
   * Semantic version of the contract this document follows.
   */
  schema_version: string;
}

/** Contract version this UI was built against. */
export const SCHEMA_VERSION = "2.3.0";
