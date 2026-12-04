/**
 * Requests for the user's corrections of the events (v2 Bölüm 3.6) and what the event list
 * shows about them. The server applies the corrections (backend fight_analyzer/corrections.py)
 * and serves the corrected events; this module only builds the request bodies and reads the
 * correction list. No texts here (labels.ts), so the Node unit tests can import it.
 */
import type {
  CorrectionList,
  CorrectionRequest,
  CorrectionState,
  EventRef,
  EventType,
  FightEvent,
  FighterId,
  StrikeOutcome,
  TargetZone,
} from "../contracts/generated";

/** Strike types: they have an outcome and a target zone. */
export const STRIKE_TYPES: ReadonlySet<EventType> = new Set(["punch", "kick", "knee", "elbow", "ground_strike"]);
/** Events whose owner can be corrected; the same types can be added (contracts/corrections.py). */
export const OWNED_TYPES: readonly EventType[] = [
  "punch", "kick", "knee", "elbow", "ground_strike", "knockdown", "takedown", "takedown_attempt", "reversal",
  "get_up", "submission_attempt", "ground_control",
];
export const ADDABLE_TYPES = OWNED_TYPES;

const EMPTY: Omit<CorrectionRequest, "kind"> = {
  ref: null, type: null, actor: null, target: null, frame: null, end_frame: null, outcome: null, target_zone: null,
  significant: null, note: null,
};

/** The event as it was detected (the server stores this, so the correction finds it after processing again). */
export function refOf(e: FightEvent): EventRef {
  return { event_id: e.event_id, type: e.type, actor: e.detected ? e.detected.actor : e.actor,
           frame: e.peak_frame ?? e.start_frame };
}

export const deleteRequest = (e: FightEvent): CorrectionRequest => ({ ...EMPTY, kind: "delete", ref: refOf(e) });

export const ownerRequest = (e: FightEvent, actor: FighterId): CorrectionRequest =>
  ({ ...EMPTY, kind: "owner", ref: refOf(e), actor });

export const outcomeRequest = (e: FightEvent, outcome: StrikeOutcome | null, zone: TargetZone | null): CorrectionRequest =>
  ({ ...EMPTY, kind: "outcome", ref: refOf(e), outcome, target_zone: zone });

export interface AddOptions {
  outcome?: StrikeOutcome | null;
  zone?: TargetZone | null;
  significant?: boolean | null;
  /** Ground control: last frame on top. */
  endFrame?: number | null;
  note?: string | null;
}

export function addRequest(type: EventType, actor: FighterId, frame: number, o: AddOptions = {}): CorrectionRequest {
  const strike = STRIKE_TYPES.has(type);
  return {
    ...EMPTY, kind: "add", type, actor, frame,
    end_frame: type === "ground_control" ? (o.endFrame ?? null) : null,
    outcome: strike ? (o.outcome ?? null) : null,
    target_zone: strike ? (o.zone ?? null) : null,
    significant: strike ? (o.significant ?? null) : null,
    note: o.note?.trim() ? o.note.trim() : null,
  };
}

export const injuryRequest = (target: FighterId, frame: number, note: string | null = null): CorrectionRequest =>
  ({ ...EMPTY, kind: "visible_injury", target, frame, note: note?.trim() ? note.trim() : null });

/** What the user changed in an edit, as requests: only the parts that differ from the event now. */
export function editRequests(e: FightEvent, actor: FighterId | null, outcome: StrikeOutcome | null,
                             zone: TargetZone | null): CorrectionRequest[] {
  const out: CorrectionRequest[] = [];
  // setting the same owner is meaningful for an event of uncertain attribution: it confirms it
  if (actor && (actor !== e.actor || e.attribution_uncertain)) out.push(ownerRequest(e, actor));
  if (STRIKE_TYPES.has(e.type) && ((outcome ?? null) !== (e.outcome ?? null) || (zone ?? null) !== (e.target_zone ?? null))) {
    out.push(outcomeRequest(e, outcome, zone));
  }
  return out;
}

/** The corrections that apply to an event (or a user damage signal) now. */
export const correctionsFor = (list: CorrectionList | null, id: string): CorrectionState[] =>
  (list?.corrections ?? []).filter((c) => c.status === "applied" && c.event_id === id);

/** Corrections whose event is not among the current events (kept, they change nothing). */
export const unmatchedCorrections = (list: CorrectionList | null): CorrectionState[] =>
  (list?.corrections ?? []).filter((c) => c.status === "unmatched");
