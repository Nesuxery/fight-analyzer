// The judging tab (v2 Bölüm 4c): what a round's card says ("Ölçülemedi", "Puanlanamadı"), which
// result line the decision card shows, and the ending a confirmed finish suggestion stores
// (KO/TKO by default: a knockdown does not mean a KO).
import assert from "node:assert/strict";
import { test } from "node:test";
import type {
  FinishSuggestion,
  JudgedRound,
  JudgeRound,
  JudgingResult,
  MatchOutcome,
} from "../src/contracts/generated";
import {
  asksToConfirm,
  confirmedEnding,
  defaultConfirmMethod,
  judgeIds,
  outcomeKind,
  roundCell,
  roundClock,
  roundList,
} from "../src/model/judging.ts";

const judge = (judge_id: string, red: number | null, blue: number | null): JudgeRound => ({
  judge_id, red, blue, winner: red === null || blue === null || red === blue ? null : red > blue ? "red" : "blue",
  decided_by: "effective_techniques", margin: 0.2, effectiveness_red: 0.4, effectiveness_blue: 0.2, close: false,
  sensitivity: [], deducted_red: 0, deducted_blue: 0, reasons: [],
});

const round = (over: Partial<JudgedRound> = {}): JudgedRound => ({
  index: 1, status: "complete", unmeasured: false, start_frame: 0, end_frame: 899, phase_split: null, red: 10, blue: 9,
  winner: "red", decided_by: "effective_techniques", margin: 0.26, fighters: [], damage_edge: null, grappling_edge: null,
  top_attacks: [], judges: [judge("A", 10, 9), judge("B", 10, 9), judge("C", 10, 9)], reasons: [], confidence: null,
  data_quality: null, ...over,
});

const notScored = (why: string, status: JudgedRound["status"] = "no_data"): JudgedRound => round({
  status, red: null, blue: null, winner: null, decided_by: null, margin: null, judges: [],
  reasons: [{ code: "no_data", round: null, params: { why }, evidence_event_ids: [] }],
});

const outcome = (over: Partial<MatchOutcome> = {}): MatchOutcome => ({
  type: "decision", winner: "red", withheld: false, method: "decision", round: null, time_s: null, time_source: null,
  user_confirmed: true, decision_type: "unanimous", judge_totals: [], through_round: 3, leader: null,
  summary_reasons: [], confidence: null, ...over,
});

const suggestion = (over: Partial<FinishSuggestion> = {}): FinishSuggestion => ({
  round: 2, time_s: 212, time_source: "clock", method: "ko_tko", winner: "blue", confidence: 0.8, level: "medium",
  signals: ["round_short", "clock_stopped", "post_fight", "late_knockdown"], evidence_event_ids: ["knockdown-b-15837"],
  ...over,
});

test("a round's card: the panel score, 'Ölçülemedi', split judges and 'Puanlanamadı'", () => {
  assert.deepEqual(roundCell(round()), { kind: "score", red: 10, blue: 9, winner: "red" });
  // the most likely score stays for the details only
  assert.deepEqual(roundCell(round({ unmeasured: true })), { kind: "unmeasured", red: 10, blue: 9, winner: "red" });
  assert.deepEqual(roundCell(round({ red: null, blue: null, winner: null })), { kind: "split" });
  assert.deepEqual(roundCell(notScored("not_recorded")), { kind: "not_scored", why: "not_recorded" });
  assert.deepEqual(roundCell(notScored("no_difference")), { kind: "not_scored", why: "no_difference" });
  assert.deepEqual(roundCell(notScored("excluded", "excluded")), { kind: "not_scored", why: "excluded" });
});

test("the result line: a finish comes before the cards, a suggestion waits for the user", () => {
  assert.equal(outcomeKind(outcome()), "decision");
  assert.equal(outcomeKind(outcome({ type: "finish", method: "ko_tko", user_confirmed: true })), "finish");
  assert.equal(outcomeKind(outcome({ type: "finish", method: null, user_confirmed: false })), "finish_suggested");
  assert.equal(outcomeKind(outcome({ type: "incomplete", winner: null, leader: "red" })), "incomplete");
  // "Kesin tahmin yok": an unmeasured round could change the result
  assert.equal(outcomeKind(outcome({ withheld: true, winner: null })), "withheld");
  assert.equal(outcomeKind(outcome({ type: "technical_decision" })), "technical_decision");
  assert.equal(outcomeKind(outcome({ type: "dq", winner: "blue" })), "dq");
});

test("'Onayla / Düzelt' only while the ending is not entered; KO/TKO is preselected", () => {
  const s = suggestion();
  assert.equal(asksToConfirm(null, s), true);
  assert.equal(asksToConfirm({ method: "unknown", winner: null, round: null, time_s: null }, s), true);
  assert.equal(asksToConfirm({ method: "ko", winner: "fighter_b", round: 2, time_s: 212 }, s), false);
  assert.equal(asksToConfirm(null, null), false);
  assert.equal(defaultConfirmMethod(s), "ko_tko");
  assert.equal(defaultConfirmMethod(suggestion({ method: "unknown", winner: null })), "ko_tko");
  assert.equal(defaultConfirmMethod(suggestion({ method: "submission" })), "submission");
  assert.deepEqual(confirmedEnding(s, "ko_tko", "blue"), { method: "ko_tko", winner: "fighter_b", round: 2, time_s: 212 });
  assert.deepEqual(confirmedEnding(s, "tko", "red"), { method: "tko", winner: "fighter_a", round: 2, time_s: 212 });
  // no winner in the suggestion: the user must pick one first
  assert.equal(confirmedEnding(suggestion({ winner: null }), "ko_tko", null), null);
});

test("judge columns, round lists and the round clock", () => {
  const result = { rounds: [notScored("not_recorded"), round({ index: 2 })], outcome: outcome() } as JudgingResult;
  assert.deepEqual(judgeIds(result), ["A", "B", "C"]);
  const none = { rounds: [notScored("not_recorded")], outcome: outcome({ judge_totals: [] }) } as JudgingResult;
  assert.deepEqual(judgeIds(none), ["A", "B", "C"]);
  assert.deepEqual(roundList("1,3"), [1, 3]);
  assert.deepEqual(roundList(null), []);
  assert.equal(roundClock(212), "3:32");
  assert.equal(roundClock(126.5), "2:06"); // whole seconds elapsed, like the fight clock
  assert.equal(roundClock(5.4), "0:05");
  assert.equal(roundClock(null), "—");
});
