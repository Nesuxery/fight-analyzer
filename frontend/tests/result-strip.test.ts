// The result screen of v2 Bölüm 5: the score strip's cells and totals, the time left on the round
// card (scorebug clock, else counted down without the excluded parts), the 10-8 bars, and the
// Demo's hand-written cards (always data_origin "demo").
import assert from "node:assert/strict";
import { test } from "node:test";
import type { FighterRound, JudgedRound, JudgeRound, JudgingResult, MatchOutcome } from "../src/contracts/generated";
import { BAR_MAX, MARK, liveBars } from "../src/model/liveBars.ts";
import { fightSeconds, roundClockAt } from "../src/model/roundClock.ts";
import { roundAt, scoreText, stripCells, stripTotals } from "../src/model/strip.ts";

const judge = (judge_id: string, red: number | null, blue: number | null): JudgeRound => ({
  judge_id, red, blue, winner: red === null || blue === null || red === blue ? null : red > blue ? "red" : "blue",
  decided_by: "effective_techniques", margin: 0.2, effectiveness_red: 0.4, effectiveness_blue: 0.2, close: false,
  sensitivity: [], deducted_red: 0, deducted_blue: 0, reasons: [],
});

const fighter = (corner: "red" | "blue", over: Partial<FighterRound> = {}): FighterRound => ({
  corner, significant_damage: false, dominance_level: "none", effective_time_share: 0.3, damage_immediate: 0,
  damage_cumulative: 0, dominance: 0, landed: 0, ...over,
});

const round = (index: number, over: Partial<JudgedRound> = {}): JudgedRound => ({
  index, status: "complete", unmeasured: false, start_frame: 0, end_frame: 899, phase_split: null, red: 10, blue: 9,
  winner: "red", decided_by: "effective_techniques", margin: 0.26, fighters: [fighter("red"), fighter("blue")],
  damage_edge: null, grappling_edge: null, top_attacks: [],
  judges: [judge("A", 10, 9), judge("B", 10, 9), judge("C", 9, 10)], reasons: [], confidence: null,
  data_quality: null, ...over,
});

const outcome = (over: Partial<MatchOutcome> = {}): MatchOutcome => ({
  type: "finish", winner: "blue", withheld: false, method: "ko_tko", round: 2, time_s: 212, time_source: "clock",
  user_confirmed: true, decision_type: null,
  judge_totals: [{ judge_id: "C", red: 18, blue: 20, winner: "blue" }, { judge_id: "A", red: 19, blue: 19, winner: null },
                 { judge_id: "B", red: 19, blue: 19, winner: null }],
  through_round: 2, leader: null, summary_reasons: [], confidence: null, ...over,
});

const result = (rounds: JudgedRound[], over: Partial<JudgingResult> = {}): JudgingResult => ({
  schema_version: "2.1.0", job_id: "f".repeat(32), data_origin: "measured", ai_estimate: true, disclaimer: "AI tahmini",
  ruleset: "abc_2025", engine_version: 1, weights_version: "abc_2025_v1", seed: 2025, samples: 300, scheduled_rounds: 3,
  round_length_s: 300, rounds, outcome: outcome(), finish_suggestion: null, stopped_round: null, ...over,
});

const r2Blue = () =>
  round(2, { status: "partial", red: 9, blue: 10, winner: "blue",
             judges: [judge("A", 9, 10), judge("B", 9, 10), judge("C", 9, 10)] });

test("the strip has a cell per scheduled round; a confirmed stoppage's round shows the stoppage", () => {
  // the default outcome: KO/TKO in R2 at 3:32, entered by the user
  const cells = stripCells(result([round(1), r2Blue()]), 3);
  assert.deepEqual(cells.map((c) => c.kind), ["score", "stopped", "not_fought"]);
  const r1 = cells[0]!;
  assert.ok(r1.kind === "score");
  assert.deepEqual(r1.judges.map(scoreText), ["10-9", "10-9", "9-10"]); // card order A, B, C
  assert.equal(r1.winner, "red");
  // R2 is not scored: the method and the time (user decision, 5 Dec 2026); R3 "yapılmadı"
  assert.deepEqual(cells[1], { index: 2, kind: "stopped", method: "ko_tko", winner: "blue", time_s: 212 });
  assert.deepEqual(cells[2], { index: 3, kind: "not_fought", confirmed: true });
  // disqualification and no contest the same way; a no contest by an accidental foul has no method
  const nc = stripCells(result([round(1), r2Blue()], { outcome: outcome({ type: "no_contest", winner: null, method: null }) }), 3);
  assert.deepEqual(nc[1], { index: 2, kind: "stopped", method: "no_contest", winner: null, time_s: 212 });
  // a stoppage entered without its round: the engine lists up to the round it ended in
  const noRound = stripCells(result([round(1), r2Blue()], { outcome: outcome({ round: null, time_s: null }) }), 3);
  assert.deepEqual(noRound.map((c) => c.kind), ["score", "stopped", "not_fought"]);
  // no result yet: one pending cell per scheduled round
  assert.deepEqual(stripCells(null, 3).map((c) => c.kind), ["pending", "pending", "pending"]);
});

test("a finish only found in the recording and a technical decision keep the stopped round scored", () => {
  const suggested = result([round(1), r2Blue()], { outcome: outcome({ user_confirmed: false, method: null }) });
  const cells = stripCells(suggested, 3);
  assert.deepEqual(cells.map((c) => c.kind), ["score", "score", "not_fought"]);
  assert.deepEqual(cells[2], { index: 3, kind: "not_fought", confirmed: false }); // not "yapılmadı" until confirmed
  const technical = result([round(1), r2Blue(), round(3, { status: "partial" })], {
    outcome: outcome({ type: "technical_decision", winner: "red", method: null, round: 3, decision_type: "split",
                       through_round: 3 }),
  });
  assert.deepEqual(stripCells(technical, 3).map((c) => c.kind), ["score", "score", "score"]);
});

test("unmeasured, split and unscored rounds keep their own kinds", () => {
  const res = result([
    round(1, { unmeasured: true }),
    round(2, { red: null, blue: null, winner: null }),
    round(3, { status: "no_data", red: null, blue: null, winner: null, judges: [],
               reasons: [{ code: "no_data", round: null, params: { why: "not_recorded" }, evidence_event_ids: [] }] }),
  ], { outcome: outcome({ type: "incomplete", winner: null, method: null, round: null, time_s: null, user_confirmed: false }) });
  const cells = stripCells(res, 3);
  assert.deepEqual(cells.map((c) => c.kind), ["unmeasured", "split", "not_scored"]);
  const r3 = cells[2]!;
  assert.ok(r3.kind === "not_scored" && r3.why === "not_recorded");
});

test("the totals come in card order and say when they stop before the scheduled rounds", () => {
  const { totals, through } = stripTotals(result([round(1), round(2)], { outcome: outcome({ type: "decision", method: null,
                                                                                            round: null, user_confirmed: false }) }));
  assert.deepEqual(totals.map((t) => [t.id, t.red, t.blue]), [["A", 19, 19], ["B", 19, 19], ["C", 18, 20]]);
  assert.equal(through, 2);
  // a stoppage in R2: the engine's totals count R1 only ("R1 sonuna kadar")
  const stopped = stripTotals(result([round(1), r2Blue()], { outcome: outcome({
    judge_totals: [{ judge_id: "A", red: 10, blue: 9, winner: "red" }], through_round: 1 }) }));
  assert.equal(stopped.through, 1);
  assert.equal(stripTotals(result([round(1)], { outcome: outcome({ through_round: 3 }) })).through, null);
});

test("the round being played", () => {
  const rounds = [{ index: 1, start_frame: 100, end_frame: 999 }, { index: 2, start_frame: 1200, end_frame: 1999 }];
  assert.equal(roundAt(rounds, 50), null);
  assert.equal(roundAt(rounds, 100), 1);
  assert.equal(roundAt(rounds, 1100), null); // between rounds
  assert.equal(roundAt(rounds, 1999), 2);
});

test("time left: the scorebug clock where it was read, else counted down without the excluded parts", () => {
  const r2 = { index: 2, video_start_s: 100, video_end_s: 400, clock_start: 300 };
  const samples = { sample_hz: 1, t_s: [140, 141, 142], round: [2, 2, null], remaining_s: [260, 259, null] };
  assert.deepEqual(roundClockAt(141.6, r2, 300, [], samples), { leftS: 259, source: "scorebug" });
  // no read at 142: counted from the start, a 10 s replay inside left out
  assert.deepEqual(roundClockAt(142.5, r2, 300, [[110, 120]], samples), { leftS: 300 - 32.5, source: "derived" });
  // a read of another round is not this round's clock
  assert.equal(roundClockAt(140.2, r2, 300, [], { ...samples, round: [1, 1, 1] })!.source, "derived");
  // without a clock start the scheduled round length counts down
  assert.deepEqual(roundClockAt(160, { ...r2, clock_start: null }, 300, []), { leftS: 240, source: "derived" });
  assert.equal(roundClockAt(99, r2, 300, []), null);
  assert.equal(roundClockAt(400, r2, 300, []), null);
  assert.equal(fightSeconds(0, 10, [[2, 4], [8, 20]]), 6);
});

test("the bars measure each fighter against the 10-8 line of the weights file", () => {
  const t = { damage_immediate: 0.8, damage_cumulative: 1.0, dominance: 0.8, time_share: 0.5 };
  const r = round(1, { fighters: [
    fighter("red", { damage_immediate: 0.4, damage_cumulative: 0.9, dominance: 1.6, effective_time_share: 0.25 }),
    fighter("blue", { damage_immediate: 0.1, significant_damage: true }),
  ] });
  const bars = liveBars(r, t)!;
  assert.deepEqual(bars.map((b) => b.key), ["damage", "dominance", "duration"]);
  const [damage, dominance, duration] = bars as [typeof bars[0], typeof bars[0], typeof bars[0]];
  assert.equal(damage.red.level, 0.9); // the nearer line: cumulative 0.9 / 1.0
  assert.equal(damage.blue.level, 1); // a significant damage (e.g. a knockdown) reaches the line
  assert.equal(dominance.red.level, 2);
  assert.equal(dominance.red.fill, 1); // past the end of the half bar
  assert.equal(duration.red.level, 0.5);
  assert.equal(duration.red.fill, 0.5 / BAR_MAX);
  assert.equal(MARK, 1 / BAR_MAX);
  assert.equal(liveBars(round(1, { fighters: [] }), t), null); // not scored: no bars
});
