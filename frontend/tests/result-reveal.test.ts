// "Sonucu gizle" (v2 Bölüm 5.3, model/reveal.ts): a round's cards appear once its end was shown,
// the whole result once its moment was shown (a confirmed stoppage's round end, else the video's
// last frame); stored per analysis and read back defensively.
import assert from "node:assert/strict";
import { test } from "node:test";
import type { JudgedRound, JudgingResult, MatchOutcome } from "../src/contracts/generated";
import {
  DEFAULT_REVEAL,
  endFrame,
  gateCells,
  parseReveal,
  passGuard,
  rehide,
  rehideAt,
  revealKey,
  revealRoundStart,
  revealSteps,
  roundShown,
  serializeReveal,
  shownWhole,
  storedRoundShown,
  watch,
} from "../src/model/reveal.ts";
import { stripCells } from "../src/model/strip.ts";

const round = (index: number, over: Partial<JudgedRound> = {}): JudgedRound => ({
  index, status: "complete", unmeasured: false, start_frame: 0, end_frame: 899, phase_split: null, red: 10, blue: 9,
  winner: "red", decided_by: "effective_techniques", margin: 0.2, fighters: [], damage_edge: null, grappling_edge: null,
  top_attacks: [], judges: [{ judge_id: "A", red: 10, blue: 9, winner: "red", decided_by: "effective_techniques", margin: 0.2,
                               effectiveness_red: 0.4, effectiveness_blue: 0.2, close: false, sensitivity: [],
                               deducted_red: 0, deducted_blue: 0, reasons: [] }],
  reasons: [], confidence: null, data_quality: null, ...over,
});

const outcome = (over: Partial<MatchOutcome> = {}): MatchOutcome => ({
  type: "decision", winner: "red", withheld: false, method: "decision", round: null, time_s: null, time_source: null,
  user_confirmed: false, decision_type: "unanimous", judge_totals: [], through_round: 3, leader: null,
  summary_reasons: [], confidence: null, ...over,
});

const result = (rounds: JudgedRound[], o: Partial<MatchOutcome> = {}): JudgingResult => ({
  schema_version: "2.2.0", job_id: "f".repeat(32), data_origin: "measured", ai_estimate: true, disclaimer: "AI tahmini",
  ruleset: "abc_2025", engine_version: 3, weights_version: "abc_2025_v1", seed: 2025, samples: 300, scheduled_rounds: 3,
  round_length_s: 300, rounds, outcome: outcome(o), finish_suggestion: null, stopped_round: null,
});

const SPANS = [{ index: 1, start_frame: 100, end_frame: 999 }, { index: 2, start_frame: 1200, end_frame: 1999 },
               { index: 3, start_frame: 2200, end_frame: 2999 }];
const LAST = 3299;

test("the result is known at the video's end, or at the end of a confirmed stoppage's round", () => {
  const decision = result([round(1), round(2), round(3)]);
  assert.equal(endFrame(decision, SPANS, LAST), LAST);
  const ko = result([round(1), round(2, { status: "partial" })],
                    { type: "finish", winner: "blue", method: "ko_tko", round: 2, time_s: 212, user_confirmed: true });
  assert.equal(endFrame(ko, SPANS, LAST), 1999);
  // a finish only found in the recording is not the end yet
  assert.equal(endFrame(result([round(1), round(2)], { type: "finish", round: 2, user_confirmed: false }), SPANS, LAST), LAST);
  assert.equal(endFrame(null, SPANS, LAST), LAST);
  assert.equal(endFrame(decision, SPANS, LAST, 15), LAST - 15); // the last half second counts as the end
  assert.equal(endFrame(ko, SPANS, LAST, 15), 1999); // a stoppage's moment is exact
});

test("while hidden, a round shows once its end was watched and the rest waits for the whole result", () => {
  const ko = result([round(1), round(2, { status: "partial" })],
                    { type: "finish", winner: "blue", method: "ko_tko", round: 2, time_s: 212, user_confirmed: true });
  const end = endFrame(ko, SPANS, LAST);
  const cells = stripCells(ko, 3);
  const at = (watched: number) => gateCells(cells, SPANS, { ...DEFAULT_REVEAL, watched }, end).map((c) => c.kind);
  assert.deepEqual(at(0), ["hidden", "hidden", "hidden"]);
  assert.deepEqual(at(998), ["hidden", "hidden", "hidden"]);
  assert.deepEqual(at(999), ["score", "hidden", "hidden"]); // R1's last frame shown
  // the stopped round and "yapılmadı" only with the whole result: neither tells the finish early
  assert.deepEqual(at(1998), ["score", "hidden", "hidden"]);
  assert.deepEqual(at(1999), ["score", "stopped", "not_fought"]);
  // off: everything at once
  assert.deepEqual(gateCells(cells, SPANS, { hide: false, watched: 0, end: null }, end).map((c) => c.kind),
                   ["score", "stopped", "not_fought"]);
  assert.equal(shownWhole({ ...DEFAULT_REVEAL, watched: 1998 }, end), false);
  assert.equal(shownWhole({ ...DEFAULT_REVEAL, watched: 1999 }, end), true);
  // a round without boundaries waits for the whole result
  assert.equal(roundShown(3, SPANS.slice(0, 2), { ...DEFAULT_REVEAL, watched: 3000 }, LAST), false);
  // pending cells stay pending
  assert.deepEqual(gateCells(stripCells(null, 3), SPANS, DEFAULT_REVEAL, LAST).map((c) => c.kind),
                   ["pending", "pending", "pending"]);
});

test("watching moves the furthest frame forward and says when a step was passed", () => {
  const steps = revealSteps(SPANS, LAST);
  assert.deepEqual(steps, [999, 1999, 2999, LAST]);
  // a stoppage's round end is the result's moment: rounds after it are no step of their own
  assert.deepEqual(revealSteps(SPANS, 1999), [999, 1999]);
  let r = DEFAULT_REVEAL;
  let w = watch(r, 500, steps);
  assert.deepEqual([w.reveal.watched, w.stepped], [500, false]);
  r = w.reveal;
  w = watch(r, 1000, steps);
  assert.deepEqual([w.reveal.watched, w.stepped], [1000, true]);
  r = w.reveal;
  w = watch(r, 400, steps); // going back changes nothing
  assert.equal(w.reveal, r);
  assert.equal(w.stepped, false);
  // a jump over several steps
  assert.equal(watch(DEFAULT_REVEAL, LAST, steps).stepped, true);
  // hiding again forgets what was watched, not the end
  assert.deepEqual(rehide({ hide: false, watched: 2500, end: LAST }), { hide: true, watched: 0, end: LAST });
});

test("the stored preference is read back defensively, per analysis", () => {
  assert.equal(revealKey("abc"), "fight-analyzer.reveal.abc");
  const r = { hide: false, watched: 1200, end: 3299 };
  assert.deepEqual(parseReveal(serializeReveal(r)), r);
  assert.deepEqual(parseReveal(null), DEFAULT_REVEAL);
  assert.deepEqual(parseReveal("{bad json"), DEFAULT_REVEAL);
  assert.deepEqual(parseReveal('{"hide":"no","watched":-4,"end":1.5}'), { hide: true, watched: 0, end: null });
  assert.deepEqual(DEFAULT_REVEAL, { hide: true, watched: 0, end: null }); // hidden by default
  // another screen reads it back: an analysis never opened shows nothing; then as on its result screen
  const r1 = SPANS[0]!;
  assert.equal(storedRoundShown(DEFAULT_REVEAL, r1), false);
  assert.equal(storedRoundShown({ hide: true, watched: 999, end: LAST }, r1), true);
  assert.equal(storedRoundShown({ hide: true, watched: 998, end: LAST }, r1), false);
  assert.equal(storedRoundShown({ hide: false, watched: 0, end: null }, r1), true);
});

test("the decision card: a winner badge only for a named winner, a stoppage's cards up to the round before", async () => {
  const { verdictOf, replayFrame } = await import("../src/model/verdict.ts");
  const totals = [{ judge_id: "B", red: 29, blue: 28, winner: "red" as const },
                  { judge_id: "A", red: 29, blue: 28, winner: "red" as const },
                  { judge_id: "C", red: 28, blue: 29, winner: "blue" as const }];
  const judge = round(1).judges[0]!;
  const three = round(1, { judges: ["A", "B", "C"].map((judge_id) => ({ ...judge, judge_id })) });
  const split = verdictOf(result([three, round(2), round(3)], { decision_type: "split", judge_totals: totals }));
  assert.equal(split.winner, "red");
  assert.deepEqual(split.totals.map((t) => t.id), ["A", "B", "C"]); // card order of the rounds
  assert.equal(split.through, null);
  const draw = verdictOf(result([round(1)], { winner: null, decision_type: "split_draw", judge_totals: totals }));
  assert.deepEqual([draw.winner, draw.draw], [null, true]);
  const ko = verdictOf(result([round(1), round(2, { status: "partial" })], {
    type: "finish", winner: "blue", method: "ko_tko", round: 2, time_s: 212, user_confirmed: true,
    judge_totals: [{ judge_id: "A", red: 10, blue: 9, winner: "red" }], through_round: 1 }));
  assert.deepEqual([ko.kind, ko.winner, ko.through, ko.stop?.round], ["finish", "blue", 1, 2]);
  // a finish only found in the recording, an incomplete recording, a withheld result: neutral
  for (const o of [{ type: "finish" as const, user_confirmed: false, round: 2 },
                   { type: "incomplete" as const, winner: null, leader: "red" as const },
                   { type: "decision" as const, withheld: true, winner: null },
                   { type: "no_contest" as const, winner: null, user_confirmed: true, round: 2 }]) {
    assert.equal(verdictOf(result([round(1), round(2)], o)).winner, null, o.type);
  }
  // the replay: a stoppage from 10 s before it (not before its round), else the first round's start
  assert.equal(replayFrame(SPANS, ko.stop, 300), 1699);
  assert.equal(replayFrame(SPANS, ko.stop, 5000), 1200);
  assert.equal(replayFrame(SPANS, null, 300), 100);
  assert.equal(replayFrame([], null, 300), 0);
});

test("the judging tab: mirror rows from the round's features, the phase split as shares", async () => {
  const { mirrorOf, phaseShares, roundScope } = await import("../src/model/mirror.ts");
  const fighter = (sig: number, zones: [number, number, number], td: number, ctl: number, subs: number) => ({
    strikes: { significant_landed: sig, significant_attempts: sig * 2, knockdowns: 1,
               significant_by_zone: [{ zone: "head", attempts: 9, landed: zones[0] }, { zone: "body", attempts: 3, landed: zones[1] },
                                     { zone: "leg", attempts: 2, landed: zones[2] }, { zone: null, attempts: 4, landed: 2 }] },
    grappling: { takedowns: td, takedown_attempts: td + 1, control_s: ctl, active_control_s: ctl / 2,
                 submission_attempts: Array.from({ length: subs }, () => ({})) },
  });
  const scope = { scope: "round", round: 2, fighters: [fighter(12, [7, 3, 2], 1, 61.5, 0), fighter(9, [5, 2, 2], 0, 0, 2)] };
  const rows = mirrorOf(scope as never);
  const row = (k: string) => rows.find((r) => r.key === k)!;
  assert.deepEqual([row("sigLanded").red, row("sigLanded").blue], [12, 9]);
  assert.deepEqual([row("head").red, row("body").red, row("leg").red], [7, 3, 2]); // the unmeasured zone is no zone
  assert.deepEqual([row("takedownAttempts").red, row("control").red, row("control").seconds], [2, 61.5, true]);
  assert.deepEqual([row("submissions").blue, row("submissions").uncertain], [2, true]);
  assert.equal(roundScope([scope as never], 2), scope);
  assert.equal(roundScope([scope as never], 1), null);
  const shares = phaseShares({ distance_s: 120, clinch_s: 30, ground_s: 90, scramble_s: 0, unknown_s: 60, hidden_s: 20 });
  assert.deepEqual(shares.map((s) => [s.key, s.share]), [["distance", 0.4], ["clinch", 0.1], ["ground", 0.3], ["unknown", 0.2]]);
  assert.deepEqual(phaseShares(null), []);
  assert.deepEqual(phaseShares({ distance_s: 0, clinch_s: 0, ground_s: 0, scramble_s: 0, unknown_s: 0, hidden_s: 0 }), []);
});

test("hiding again past the result's moment goes back to the start of the round it opens in", () => {
  const seen = { hide: false, watched: 3200, end: LAST };
  // a decision: the result opens at the video's end, in the last round (R3 starts at 2200)
  assert.equal(revealRoundStart(SPANS, LAST), 2200);
  assert.deepEqual(rehideAt(seen, LAST, SPANS, LAST), { reveal: { hide: true, watched: 0, end: LAST }, rewind: 2200 });
  // a stoppage in R2 (its end 1999 is the moment): back to R2's start, also from the post-fight footage
  assert.equal(rehideAt(seen, 1999, SPANS, 1999).rewind, 1200);
  assert.equal(rehideAt(seen, 3000, SPANS, 1999).rewind, 1200);
  // before the moment the playhead stays: the result opens only when it is played through anyway
  assert.equal(rehideAt(seen, 1500, SPANS, LAST).rewind, null);
  assert.equal(rehideAt(seen, 1998, SPANS, 1999).rewind, null);
  // without rounds: from the video's start
  assert.equal(rehideAt(seen, LAST, [], LAST).rewind, 0);
  assert.equal(revealRoundStart([], LAST), 0);
});

test("after the rewind a frame still shown from before it does not open the result again", () => {
  const steps = revealSteps(SPANS, 1999); // a stoppage in R2
  let guard: number | null = 1999; // set by hiding again past the moment
  let r = rehide({ hide: true, watched: 2400, end: 1999 });
  const show = (frame: number) => {
    const g = passGuard(guard, frame);
    guard = g.guard;
    if (g.counts) r = watch(r, frame, steps).reveal;
  };
  show(2401); // the video presents one more frame of the old position before the seek lands
  assert.equal(r.watched, 0);
  assert.equal(shownWhole(r, 1999), false);
  show(1200); // the rewind: R2's start
  assert.equal(guard, null);
  assert.equal(r.watched, 1200);
  assert.deepEqual(gateCells(stripCells(result([round(1), round(2, { status: "partial" })], {
    type: "finish", winner: "blue", method: "ko_tko", round: 2, time_s: 212, user_confirmed: true }), 3),
    SPANS, r, 1999).map((c) => c.kind), ["score", "hidden", "hidden"]); // R1 stays, R2 and the result wait
  show(1998);
  assert.equal(shownWhole(r, 1999), false);
  show(1999); // played through: open again
  assert.equal(shownWhole(r, 1999), true);
  // once back before the moment, skipping past it counts again (a skip is watching, answer 1)
  guard = null;
  r = rehide(r);
  show(1500);
  show(3000);
  assert.equal(shownWhole(r, 1999), true);
});
