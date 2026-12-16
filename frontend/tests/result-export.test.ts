// Stage (c) of v2 Bölüm 5 in the browser: the stoppage rule and the strip's cells shared with the
// exports (shared/fixtures/stoppage.json, checked by backend tests/test_scorecard_export.py too),
// "Kendi kartın" (picks, deductions, totals, comparison with the AI panel) and "Resmi sonuç" (score
// fields, official panel, agreement, the ending it applies, the form's checks).
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import type {
  JudgedRound, JudgeRound, JudgingResult, MatchOutcome, OfficialResult, PointDeduction, UserScorecard,
} from "../src/contracts/generated";
import { stoppage } from "../src/model/judging.ts";
import {
  agreement, canApply, endingOf, judgeTotal, normalized, officialProblem, officialRound, parseScore, scoreOf,
} from "../src/model/official.ts";
import { emptySetup, rebase, withDeduction, withEnding } from "../src/model/matchDraft.ts";
import { endFrame } from "../src/model/reveal.ts";
import { stripCells } from "../src/model/strip.ts";
import type { StripCell } from "../src/model/strip.ts";
import {
  USER_CHOICES, choiceKey, choiceOf, compareRound, countedRounds, parseChoice, userRound, userTotal, withChoice,
} from "../src/model/userCard.ts";

interface FixtureRound { index: number; status: JudgedRound["status"]; judges: [number, number][];
  panel: [number, number] | null; unmeasured?: boolean; why?: string }
interface FixtureCase { name: string; scheduled: number; outcome: Partial<MatchOutcome>; rounds: FixtureRound[];
  expect: { stoppage: unknown; cells: string[]; end: number } }
const fixture = JSON.parse(readFileSync(new URL("../../shared/fixtures/stoppage.json", import.meta.url), "utf8")) as {
  last_frame: number; tail: number; spans: { index: number; start_frame: number; end_frame: number }[];
  cases: FixtureCase[];
};

const corner = (red: number | null, blue: number | null) =>
  (red === null || blue === null || red === blue ? null : red > blue ? "red" as const : "blue" as const);

const judge = (judge_id: string, red: number | null, blue: number | null): JudgeRound => ({
  judge_id, red, blue, winner: corner(red, blue), decided_by: "effective_techniques", margin: 0.1,
  effectiveness_red: 0.2, effectiveness_blue: 0.1, close: false, sensitivity: [], deducted_red: 0, deducted_blue: 0,
  reasons: [],
});

function judged(r: FixtureRound): JudgedRound {
  const [red, blue] = r.panel ?? [null, null];
  return {
    index: r.index, status: r.status, unmeasured: r.unmeasured ?? false, start_frame: null, end_frame: null,
    phase_split: null, red, blue, winner: corner(red, blue), decided_by: r.panel ? "effective_techniques" : null,
    margin: null, fighters: [], damage_edge: null, grappling_edge: null, top_attacks: [],
    judges: r.judges.map(([a, b], k) => judge("ABC"[k]!, a, b)),
    reasons: r.why ? [{ code: "no_data", round: null, params: { why: r.why }, evidence_event_ids: [] }] : [],
    confidence: null, data_quality: null,
  };
}

function result(c: { scheduled: number; outcome: Partial<MatchOutcome>; rounds: JudgedRound[] }): JudgingResult {
  return {
    schema_version: "2.3.0", job_id: "f".repeat(32), data_origin: "measured", ai_estimate: true, disclaimer: "AI",
    ruleset: "abc_2025", engine_version: 4, weights_version: "t", seed: 1, samples: 10, scheduled_rounds: c.scheduled,
    round_length_s: 300, rounds: c.rounds, finish_suggestion: null, stopped_round: null,
    outcome: {
      type: "decision", winner: null, withheld: false, method: null, round: null, time_s: null, time_source: null,
      user_confirmed: false, decision_type: null, through_round: null, leader: null, summary_reasons: [],
      confidence: null, judge_totals: ["A", "B", "C"].map((judge_id) => ({ judge_id, red: 29, blue: 28, winner: "red" as const })),
      ...c.outcome,
    },
  };
}

const kind = (c: StripCell) => (c.kind === "not_scored" ? `not_scored:${c.why}`
  : c.kind === "not_fought" && c.confirmed ? "not_fought:confirmed" : c.kind);

test("the stoppage rule and the strip's cells are the exports' (shared fixture)", () => {
  assert.ok(fixture.cases.length >= 9);
  for (const c of fixture.cases) {
    const res = result({ scheduled: c.scheduled, outcome: c.outcome, rounds: c.rounds.map(judged) });
    assert.deepEqual(stoppage(res), c.expect.stoppage, c.name);
    assert.deepEqual(stripCells(res, c.scheduled).map(kind), c.expect.cells, c.name);
    assert.equal(endFrame(res, fixture.spans, fixture.last_frame, fixture.tail), c.expect.end, c.name);
  }
});

// ---- "Kendi kartın" ----------------------------------------------------------------------------------------

const ded = (round: number, fighter_id: "fighter_a" | "fighter_b", points: number): PointDeduction =>
  ({ round, fighter_id, points, note: null });

test("the user's picks are stored by fighter id and read back", () => {
  assert.equal(USER_CHOICES.length, 7);
  for (const c of USER_CHOICES) assert.deepEqual(parseChoice(choiceKey(c)), c);
  assert.equal(parseChoice(""), null);
  let card: UserScorecard = withChoice(null, 2, { winner: "blue", loser: 8 });
  card = withChoice(card, 1, { winner: null, loser: 10 });
  assert.deepEqual(card.rounds, [
    { round: 1, winner: null, winner_points: 10, loser_points: 10 },
    { round: 2, winner: "fighter_b", winner_points: 10, loser_points: 8 },
  ]);
  assert.deepEqual(choiceOf(card, 2), { winner: "blue", loser: 8 });
  assert.equal(choiceOf(card, 3), null);
  assert.deepEqual(withChoice(card, 1, null).rounds.map((r) => r.round), [2]);
});

test("deductions come off the user's card like off the AI cards, and the total counts the AI's rounds", () => {
  const card: UserScorecard = { rounds: [
    { round: 1, winner: "fighter_a", winner_points: 10, loser_points: 9 },
    { round: 2, winner: null, winner_points: 10, loser_points: 10 },
    { round: 3, winner: "fighter_b", winner_points: 10, loser_points: 8 },
  ] };
  const deds = [ded(1, "fighter_a", 1), ded(3, "fighter_a", 2)];
  assert.deepEqual(userRound(card, 1, deds), { red: 9, blue: 9 });
  assert.deepEqual(userRound(card, 3, deds), { red: 6, blue: 10 });
  const scored = (n: number) => judged({ index: n, status: "complete", judges: [[10, 9], [10, 9], [10, 9]], panel: [10, 9] });
  const decision = result({ scheduled: 3, rounds: [1, 2, 3].map(scored), outcome: { type: "decision", through_round: 3 } });
  assert.deepEqual(userTotal(card, deds, countedRounds(decision, true)), { points: { red: 25, blue: 29 }, rounds: [1, 2, 3] });
  // a stoppage in R2 (whole result shown): the total counts R1 only, as the AI totals
  const ko = result({ scheduled: 3, rounds: [1, 2].map(scored), outcome: {
    type: "finish", user_confirmed: true, method: "ko", winner: "blue", round: 2, time_s: 60, through_round: 1 } });
  assert.deepEqual(countedRounds(ko, true), [1]);
  assert.deepEqual(userTotal(card, deds, countedRounds(ko, true)), { points: { red: 9, blue: 9 }, rounds: [1] });
  // hidden: every scheduled round the user scored (nothing tells where the bout ended)
  assert.deepEqual(countedRounds(ko, false), [1, 2, 3]);
  // an incomplete recording and a finish suggestion: the rounds the AI totals count, never one not fought
  const incomplete = result({ scheduled: 3, rounds: [1, 2].map(scored), outcome: { type: "incomplete", through_round: 1 } });
  assert.deepEqual(countedRounds(incomplete, true), [1]);
  const suggested = result({ scheduled: 3, rounds: [1, 2].map(scored), outcome: {
    type: "finish", user_confirmed: false, winner: "blue", round: 2, time_s: 60, through_round: 2 } });
  assert.deepEqual(countedRounds(suggested, true), [1, 2]);
  // no totals at all: the rounds the engine lists
  assert.deepEqual(countedRounds(result({ scheduled: 3, rounds: [1, 2, 3].map(scored), outcome: { type: "incomplete" } }), true),
                   [1, 2, 3]);
  assert.equal(userTotal({ rounds: [] }, [], [1, 2, 3]), null);
});

test("a setup made from nothing takes the bout's format; the form keeps the user's edits", () => {
  const five = { scheduled_rounds: 5, round_length_s: 300 };
  const d = withDeduction(null, ded(4, "fighter_b", 1), five);
  assert.equal(d.scheduled_rounds, 5);  // a deduction in R4 is valid against a 5-round bout
  assert.deepEqual(d.deductions, [ded(4, "fighter_b", 1)]);
  const stored = { ...emptySetup(five), deductions: [ded(1, "fighter_a", 1)] };
  assert.deepEqual(withDeduction(stored, ded(2, "fighter_a", 2), five).deductions.map((x) => x.round), [1, 2]);
  const ko = { method: "ko" as const, winner: "fighter_a" as const, round: 2, time_s: 30 };
  assert.deepEqual(withEnding(stored, ko, five).deductions, stored.deductions);
  // a deduction added elsewhere while an unsaved ending is in the form: the ending stays, the deduction comes in
  const before = { ending: emptySetup(five).ending, deductions: [] };
  const after = { ending: before.ending, deductions: [ded(1, "fighter_a", 1)] };
  const edited = { ending: ko, deductions: [] };
  assert.deepEqual(rebase(before, after, edited), { draft: { ending: ko, deductions: after.deductions }, conflict: false });
  // the user also edited the deductions: theirs stay and the form says it changed elsewhere
  const mine = { ending: before.ending, deductions: [ded(3, "fighter_b", 2)] };
  assert.deepEqual(rebase(before, after, mine), { draft: mine, conflict: true });
  // nothing edited: the form takes the stored values
  assert.deepEqual(rebase(before, after, before), { draft: after, conflict: false });
});

test("a user's round is compared with the AI panel only where the panel scored it", () => {
  const ai = judged({ index: 1, status: "complete", judges: [[10, 9], [10, 9], [10, 9]], panel: [10, 9] });
  assert.equal(compareRound({ red: 10, blue: 9 }, ai), "same");
  assert.equal(compareRound({ red: 10, blue: 8 }, ai), "score");
  assert.equal(compareRound({ red: 9, blue: 10 }, ai), "winner");
  assert.equal(compareRound({ red: 10, blue: 10 }, ai), "winner");
  assert.equal(compareRound(null, ai), null);
  const unmeasured = judged({ index: 1, status: "complete", judges: [[10, 9], [10, 9], [10, 9]], panel: [10, 9],
                              unmeasured: true });
  assert.equal(compareRound({ red: 9, blue: 10 }, unmeasured), null);
  const split = judged({ index: 1, status: "complete", judges: [[10, 9], [9, 10], [10, 10]], panel: null });
  assert.equal(compareRound({ red: 9, blue: 10 }, split), null);
});

// ---- "Resmi sonuç" -----------------------------------------------------------------------------------------

test("official round scores are typed red first and stored by fighter id", () => {
  assert.deepEqual(parseScore("10-9"), { red: 10, blue: 9 });
  assert.deepEqual(parseScore(" 9 – 10 "), { red: 9, blue: 10 });
  assert.equal(parseScore(""), "empty");
  assert.equal(parseScore("11-9"), null);
  assert.equal(parseScore("10"), null);
  // only the scores a judge gives a round, for either fighter (user decision, 16 Dec 2026)
  for (const ok of ["10-10", "10-9", "10-8", "10-7", "9-10", "8-10", "7-10"]) assert.notEqual(parseScore(ok), null, ok);
  for (const bad of ["9-9", "9-8", "10-6", "6-10", "8-8", "0-10"]) assert.equal(parseScore(bad), null, bad);
  assert.deepEqual(scoreOf(2, { red: 9, blue: 10 }), { round: 2, winner: "fighter_b", winner_points: 10, loser_points: 9 });
  assert.deepEqual(scoreOf(1, { red: 9, blue: 9 }), { round: 1, winner: null, winner_points: 9, loser_points: 9 });
  assert.deepEqual(judgeTotal({ name: null, rounds: [scoreOf(1, { red: 10, blue: 9 }), scoreOf(2, { red: 9, blue: 10 }),
                                                     scoreOf(3, { red: 10, blue: 8 })] }), { red: 29, blue: 27 });
  assert.equal(judgeTotal({ name: "A", rounds: [] }), null);
});

const official = (over: Partial<OfficialResult> = {}): OfficialResult => ({
  method: "decision", winner: "fighter_a", decision_type: "split", round: null, time_s: null,
  judges: [
    { name: "A", rounds: [scoreOf(1, { red: 10, blue: 9 }), scoreOf(2, { red: 9, blue: 10 }), scoreOf(3, { red: 10, blue: 9 })] },
    { name: "B", rounds: [scoreOf(1, { red: 10, blue: 9 }), scoreOf(2, { red: 9, blue: 10 }), scoreOf(3, { red: 9, blue: 10 })] },
    { name: null, rounds: [scoreOf(1, { red: 9, blue: 10 }), scoreOf(2, { red: 9, blue: 10 }), scoreOf(3, { red: 10, blue: 9 })] },
  ],
  ...over,
});

test("the official panel of a round is the majority of the judges who scored it", () => {
  const o = official();
  assert.equal(officialRound(o, 1), "red");
  assert.equal(officialRound(o, 2), "blue");
  assert.equal(officialRound(o, 4), undefined);
  const two = official({ judges: [{ name: null, rounds: [scoreOf(1, { red: 10, blue: 9 })] },
                                  { name: null, rounds: [scoreOf(1, { red: 9, blue: 10 })] }] });
  assert.equal(officialRound(two, 1), null);  // no majority
});

test("the agreement with the AI: winner, method, rounds and totals", () => {
  const rounds = [
    judged({ index: 1, status: "complete", judges: [[10, 9], [10, 9], [10, 9]], panel: [10, 9] }),
    judged({ index: 2, status: "complete", judges: [[10, 9], [10, 9], [9, 10]], panel: [10, 9] }),
    judged({ index: 3, status: "complete", judges: [[10, 9], [10, 9], [10, 9]], panel: [10, 9] }),
  ];
  const ai = result({ scheduled: 3, rounds, outcome: { type: "decision", winner: "red", decision_type: "unanimous" } });
  const a = agreement(official(), ai);
  assert.equal(a.winner, "same");
  assert.equal(a.method, "same");
  assert.deepEqual(a.rounds.map((r) => [r.index, r.same]), [[1, true], [2, false], [3, true]]);
  assert.deepEqual(a.officialTotals.map((t) => t.total), [{ red: 29, blue: 28 }, { red: 28, blue: 29 }, { red: 28, blue: 29 }]);
  assert.deepEqual(a.totalsRounds, [1, 2, 3]);
  assert.deepEqual(a.aiTotals, [{ red: 30, blue: 27 }, { red: 30, blue: 27 }, { red: 29, blue: 28 }]);
  // official cards of R1 only: both sides' totals over R1 only (like with like)
  const r1 = agreement(official({ judges: [{ name: "A", rounds: [scoreOf(1, { red: 9, blue: 10 })] }] }), ai);
  assert.deepEqual([r1.totalsRounds, r1.officialTotals.map((t) => t.total), r1.aiTotals],
                   [[1], [{ red: 9, blue: 10 }], [{ red: 10, blue: 9 }, { red: 10, blue: 9 }, { red: 10, blue: 9 }]]);

  // the AI says decision, officially a KO by the other fighter
  const ko = agreement(official({ method: "ko", winner: "fighter_b", decision_type: null, round: 2, time_s: 200 }), ai);
  assert.deepEqual([ko.winner, ko.method], ["different", "different"]);
  // an ending the user entered is no estimate
  const entered = result({ scheduled: 3, rounds: rounds.slice(0, 2), outcome: {
    type: "finish", winner: "blue", method: "ko", round: 2, time_s: 200, user_confirmed: true } });
  const e = agreement(official({ method: "ko", winner: "fighter_b", decision_type: null, round: 2, time_s: 200 }), entered);
  assert.deepEqual([e.winner, e.method], ["input", "input"]);
  assert.deepEqual(e.rounds.map((r) => r.index), [1]);  // the stopped round is off the cards
  // no estimate: "Kesin tahmin yok", an incomplete recording
  const none = agreement(official(), result({ scheduled: 3, rounds, outcome: { type: "incomplete" } }));
  assert.deepEqual([none.winner, none.method], ["none", "none"]);
  const withheld = agreement(official(), result({ scheduled: 3, rounds, outcome: { type: "decision", withheld: true } }));
  assert.equal(withheld.winner, "none");
  // a finish found in the recording that names no winner: nothing to compare
  const noWinner = agreement(official({ method: "ko", winner: "fighter_b", decision_type: null, round: 2, time_s: 200 }),
                             result({ scheduled: 3, rounds, outcome: { type: "finish", winner: null, round: 2, time_s: 200 } }));
  assert.deepEqual([noWinner.winner, noWinner.method], ["none", "none"]);
});

test("the ending the official result applies, and when it is offered", () => {
  assert.deepEqual(endingOf(official()), { method: "decision", winner: null, round: null, time_s: null });
  assert.deepEqual(endingOf(official({ method: "tko", winner: "fighter_b", decision_type: null, round: 2, time_s: 95 })),
                   { method: "tko", winner: "fighter_b", round: 2, time_s: 95 });
  assert.deepEqual(endingOf(official({ method: "accidental_foul", winner: "fighter_a", round: 3, time_s: 10 })),
                   { method: "accidental_foul", winner: null, round: 3, time_s: 10 });
  assert.equal(canApply(null, official()), true);
  assert.equal(canApply({ method: "unknown", winner: null, round: null, time_s: null }, official()), true);
  assert.equal(canApply({ method: "decision", winner: null, round: null, time_s: null }, official()), false);
  assert.equal(canApply(null, null), false);
});

test("the official form says what it lacks and sends only what the method uses", () => {
  assert.equal(officialProblem(official(), false), null);
  assert.equal(officialProblem(official(), true), "scores");
  assert.equal(officialProblem(official({ method: "ko", winner: null, decision_type: null }), false), "winner");
  assert.equal(officialProblem(official({ method: "accidental_foul", round: null }), false), "round");
  assert.equal(officialProblem(official({ decision_type: "split_draw" }), false), "draw");
  assert.equal(officialProblem(official({ winner: null, decision_type: "majority_draw" }), false), null);
  const sent = normalized(official({ method: "no_contest", winner: "fighter_a", decision_type: "split", round: 1 }));
  assert.deepEqual([sent.winner, sent.decision_type, sent.round], [null, null, 1]);
  const ko = normalized(official({ method: "ko", decision_type: "split", round: 2 }));
  assert.equal(ko.decision_type, null);
  const decision = normalized(official({ round: 3, time_s: 300 }));
  assert.deepEqual([decision.round, decision.time_s], [null, null]);
});
