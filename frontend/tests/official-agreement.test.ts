// "AI ile uyum" (model/official.ts) and the evaluation of v2 Bölüm 6 (backend fight_analyzer/eval/metrics.py)
// compare an AI result with an official result by one rule: shared/fixtures/official-agreement.json, checked by
// backend tests/test_eval_metrics.py too.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import type {
  FinishMethod, JudgedRound, JudgeRound, JudgingResult, MatchOutcome, OfficialJudge, OfficialResult,
} from "../src/contracts/generated";
import { agreement, methodGroup, officialRound, scoreOf } from "../src/model/official.ts";

type Score = [number, number];
interface FixtureRound { index: number; status: JudgedRound["status"]; judges: Score[]; panel: Score | null;
  unmeasured?: boolean; why?: string }
interface CompareCase { name: string; scheduled: number; outcome: Partial<MatchOutcome>; rounds: FixtureRound[];
  official_cards: Record<string, Score[]>; expect: number[] }
const fixture = JSON.parse(readFileSync(new URL("../../shared/fixtures/official-agreement.json", import.meta.url),
  "utf8")) as {
  methods: [FinishMethod, string | null][];
  official_rounds: { name: string; cards: Score[]; winner: "red" | "blue" | null | "no_cards" }[];
  compared: CompareCase[];
};

const corner = (red: number | null, blue: number | null) =>
  (red === null || blue === null || red === blue ? null : red > blue ? "red" as const : "blue" as const);

const judge = (judge_id: string, [red, blue]: Score): JudgeRound => ({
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
    judges: r.judges.map((s, k) => judge("ABC"[k]!, s)),
    reasons: r.why ? [{ code: "no_data", round: null, params: { why: r.why }, evidence_event_ids: [] }] : [],
    confidence: null, data_quality: null,
  };
}

function result(c: CompareCase): JudgingResult {
  return {
    schema_version: "2.3.0", job_id: "f".repeat(32), data_origin: "measured", ai_estimate: true, disclaimer: "AI",
    ruleset: "abc_2025", engine_version: 4, weights_version: "t", seed: 1, samples: 10, scheduled_rounds: c.scheduled,
    round_length_s: 300, rounds: c.rounds.map(judged), finish_suggestion: null, stopped_round: null,
    outcome: {
      type: "decision", winner: null, withheld: false, method: null, round: null, time_s: null, time_source: null,
      user_confirmed: false, decision_type: null, through_round: null, leader: null, summary_reasons: [],
      confidence: null, judge_totals: ["A", "B", "C"].map((judge_id) => ({ judge_id, red: 29, blue: 28, winner: "red" as const })),
      ...c.outcome,
    },
  };
}

/** Official cards by round -> the judges' cards (judge k scored the rounds with a k-th score). */
function official(cards: Record<string, Score[]>): OfficialResult {
  const count = Math.max(0, ...Object.values(cards).map((c) => c.length));
  const judges: OfficialJudge[] = Array.from({ length: count }, (_, k) => ({
    name: null,
    rounds: Object.entries(cards).flatMap(([n, c]) => (c[k] ? [scoreOf(Number(n), { red: c[k][0], blue: c[k][1] })] : [])),
  }));
  return { method: "decision", winner: "fighter_a", decision_type: "unanimous", round: null, time_s: null, judges };
}

test("method groups are the evaluation's (shared fixture)", () => {
  for (const [method, group] of fixture.methods) assert.equal(methodGroup(method), group, method);
});

test("the official round winner is the evaluation's (shared fixture)", () => {
  assert.ok(fixture.official_rounds.length >= 8);
  for (const c of fixture.official_rounds) {
    const got = officialRound(official({ 1: c.cards }), 1);
    assert.equal(got === undefined ? "no_cards" : got, c.winner, c.name);
  }
});

test("the rounds compared are the evaluation's (shared fixture)", () => {
  assert.ok(fixture.compared.length >= 5);
  for (const c of fixture.compared) {
    const rounds = agreement(official(c.official_cards), result(c)).rounds.map((r) => r.index);
    assert.deepEqual(rounds, c.expect, c.name);
  }
});
