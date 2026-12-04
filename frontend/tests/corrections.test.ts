// Requests of the user's corrections (v2 Bölüm 3.6), the counts that leave out deleted events and
// events of uncertain attribution, and the scope of the round features (3.5).
import assert from "node:assert/strict";
import { test } from "node:test";
import type { CorrectionList, FeatureReport, FightEvent, RoundFeatures } from "../src/contracts/generated";
import {
  addRequest,
  correctionsFor,
  deleteRequest,
  editRequests,
  injuryRequest,
  refOf,
  unmatchedCorrections,
} from "../src/model/corrections.ts";
import { scopeOf, untilFrameFor } from "../src/model/features.ts";
import { isCounted, unattributedUpTo } from "../src/model/measured.ts";

const event = (over: Partial<FightEvent> = {}): FightEvent => ({
  event_id: "punch-a-60", type: "punch", actor: "fighter_a", target: "fighter_b", start_frame: 57, end_frame: 63,
  start_ms: 1900, end_ms: 2100, peak_frame: 60, peak_ms: 2000, limb: null, possible_contact: false, location: null,
  measures: {}, confidence: 0.8, target_zone: "head", outcome: "landed", outcome_confidence: 0.6, significant: true,
  phase: "distance", brief: null, evidence: [], attribution_confidence: 0.9, attribution_uncertain: false,
  data_origin: "measured", note: null, deleted: false, user_added: false, corrections: [], detected: null, ...over,
});

test("a correction refers to the event as it was detected", () => {
  const corrected = event({ actor: "fighter_b", detected: { actor: "fighter_a", target: "fighter_b", outcome: "landed",
                                                            target_zone: "head", attribution_confidence: 0.3,
                                                            attribution_uncertain: true } });
  assert.deepEqual(refOf(corrected), { event_id: "punch-a-60", type: "punch", actor: "fighter_a", frame: 60 });
  assert.equal(refOf(event({ peak_frame: null })).frame, 57);
  const del = deleteRequest(event());
  assert.equal(del.kind, "delete");
  assert.equal(del.actor, null);
  assert.equal(del.frame, null);
});

test("an edit sends only what changed, and confirming the owner of an uncertain event counts", () => {
  const e = event();
  assert.deepEqual(editRequests(e, "fighter_a", "landed", "head"), []);
  assert.deepEqual(editRequests(e, "fighter_b", "landed", "head").map((r) => [r.kind, r.actor]), [["owner", "fighter_b"]]);
  const outcome = editRequests(e, "fighter_a", "blocked", "head");
  assert.deepEqual(outcome.map((r) => [r.kind, r.outcome, r.target_zone]), [["outcome", "blocked", "head"]]);
  const uncertain = event({ attribution_uncertain: true });
  assert.deepEqual(editRequests(uncertain, "fighter_a", "landed", "head").map((r) => r.kind), ["owner"]);
  // a takedown has an owner, no outcome
  const td = event({ type: "takedown", outcome: null, target_zone: null });
  assert.deepEqual(editRequests(td, "fighter_a", "missed", null), []);
});

test("added events and injury flags carry only the fields of their kind", () => {
  const kick = addRequest("kick", "fighter_b", 90, { outcome: "landed", zone: "leg", significant: true, note: "  " });
  assert.deepEqual([kick.kind, kick.type, kick.actor, kick.frame, kick.end_frame, kick.outcome, kick.target_zone,
                    kick.significant, kick.note], ["add", "kick", "fighter_b", 90, null, "landed", "leg", true, null]);
  const control = addRequest("ground_control", "fighter_a", 100, { endFrame: 249, outcome: "landed" });
  assert.deepEqual([control.end_frame, control.outcome, control.significant], [249, null, null]);
  const injury = injuryRequest("fighter_a", 500, " Kaşında kesik ");
  assert.deepEqual([injury.kind, injury.target, injury.frame, injury.note, injury.actor],
                   ["visible_injury", "fighter_a", 500, "Kaşında kesik", null]);
});

test("the correction list tells what applies to an event and what lost its event", () => {
  const c = (id: string, status: "applied" | "unmatched", eventId: string | null) => ({
    correction: { ...deleteRequest(event()), correction_id: id, created_at: "2026-12-04T00:00:00Z" },
    status, event_id: eventId,
  });
  const list: CorrectionList = { schema_version: "1.14.0", job_id: "f".repeat(32), key: "k",
                                 corrections: [c("a".repeat(12), "applied", "punch-a-60"),
                                               c("b".repeat(12), "unmatched", null)] };
  assert.deepEqual(correctionsFor(list, "punch-a-60").map((x) => x.correction.correction_id), ["a".repeat(12)]);
  assert.deepEqual(unmatchedCorrections(list).map((x) => x.correction.correction_id), ["b".repeat(12)]);
  assert.deepEqual(correctionsFor(null, "x"), []);
});

test("deleted events and events of uncertain attribution are counted for nobody", () => {
  const events = [event(), event({ event_id: "d", deleted: true }), event({ event_id: "u", attribution_uncertain: true }),
                  event({ event_id: "h", type: "hidden_grappling", actor: "fighter_a", attribution_uncertain: true })];
  assert.deepEqual(events.map(isCounted), [true, false, false, false]);
  assert.equal(unattributedUpTo(events, 100), 1);
  assert.equal(unattributedUpTo(events, 59), 0);
  assert.equal(unattributedUpTo(events, 100, [{ start_frame: 50, end_frame: 70, reason: "replay", note: null,
                                                source: "manual", auto_id: null, confidence: null, signals: [] }]), 0);
});

test("the playback scope is asked for once a second while playing and the panel picks its scope", () => {
  assert.equal(untilFrameFor(95, 29.97, false), 95);
  assert.equal(untilFrameFor(95, 29.97, true), 89);
  assert.equal(untilFrameFor(119, 30, true), 90);
  const scope = (kind: RoundFeatures["scope"], round: number | null) => ({ scope: kind, round }) as RoundFeatures;
  const report = { scopes: [scope("bout", null), scope("round", 1), scope("round", 2), scope("until", null)] } as FeatureReport;
  assert.equal(scopeOf(report, { kind: "round", index: 2 })?.round, 2);
  assert.equal(scopeOf(report, { kind: "playhead" })?.scope, "until");
  assert.equal(scopeOf(report, { kind: "bout" })?.scope, "bout");
  assert.equal(scopeOf(report, { kind: "round", index: 3 }), null);
  assert.equal(scopeOf(null, { kind: "bout" }), null);
});
