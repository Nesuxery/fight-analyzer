/**
 * DEMO judging result (v2 Bölüm 5): hand-written cards for the synthetic 5-minute round, so the
 * score strip, the round card and the judging tabs can be seen in Demo mode. Nothing here comes
 * from the judging engine; `data_origin` is "demo" and every place that shows it says "Demo verisi"
 * (user decision, 5 Dec 2026). The story follows the demo script: the left fighter presses and
 * drops the right one late in the round (possible knockdown), the right one wins the clinch, the
 * takedown and the ground control; judges A and B give the round to the left fighter, C to the
 * right one (a split decision).
 */
import type {
  Corner,
  DecidedBy,
  FighterRound,
  JudgedRound,
  JudgeRound,
  JudgingReason,
  JudgingResult,
  LiveRound,
} from "../contracts/generated";
import { SCHEMA_VERSION } from "../contracts/generated";
import { DEMO_LABELS } from "../labels";
import type { Assignment, Side, StatsView } from "../model/analysis";
import type { MirrorRow } from "../model/mirror";
import { sideOf } from "./analysis";
import { DEMO_DURATION_S, DEMO_FPS, LEFT, RIGHT, SCRIPT_EVENTS } from "./script";

const LAST_FRAME = DEMO_DURATION_S * DEMO_FPS - 1;
const THRESHOLDS = { damage_immediate: 0.8, damage_cumulative: 1.0, dominance: 0.8, time_share: 0.5 };
const DISCLAIMER = DEMO_LABELS.dataHelp;

/** What each demo fighter shows at time t of the round (hand-written curves, not measured). */
interface Shown {
  dImm: number;
  dCum: number;
  dom: number;
  share: number;
  landed: number;
}

function shownAt(who: "left" | "right", t: number): Shown {
  const f = Math.min(Math.max(t, 0), DEMO_DURATION_S) / DEMO_DURATION_S;
  if (who === "left") {
    return { dImm: t >= 234 ? 0.42 : 0.06 * f, dCum: 0.48 * f, dom: 0.21 * f,
             share: t < 120 ? 0.38 : t < 188 ? 0.27 : 0.34, landed: 9.2 * f };
  }
  const ground = t < 141 ? 0.06 * (t / 141) : t < 188 ? 0.06 + 0.42 * ((t - 141) / 47) : 0.48 + 0.04 * ((t - 188) / 112);
  return { dImm: t >= 78 ? 0.12 : 0, dCum: 0.36 * f, dom: ground, share: t < 120 ? 0.22 : t < 188 ? 0.36 : 0.31,
           landed: 6.8 * f };
}

const effect = (s: Shown) => 1.0 * s.dImm + 0.6 * s.dCum + 0.35 * s.dom;
const round3 = (v: number) => Math.round(v * 1000) / 1000;

function fighter(corner: Corner, s: Shown): FighterRound {
  return { corner, significant_damage: false, dominance_level: s.dom >= 0.3 ? "some" : "none",
           effective_time_share: round3(s.share), damage_immediate: round3(s.dImm), damage_cumulative: round3(s.dCum),
           dominance: round3(s.dom), landed: round3(s.landed) };
}

function judge(id: string, red: number, blue: number, decided: DecidedBy, eRed: number, eBlue: number,
               reasons: JudgingReason[]): JudgeRound {
  return { judge_id: id, red, blue, winner: red > blue ? "red" : blue > red ? "blue" : null, decided_by: decided,
           margin: round3((eRed - eBlue) / Math.max(eRed + eBlue, 1e-6)), effectiveness_red: round3(eRed),
           effectiveness_blue: round3(eBlue), close: false, sensitivity: [], deducted_red: 0, deducted_blue: 0, reasons };
}

const reason = (code: JudgingReason["code"], params: JudgingReason["params"], ids: string[] = []): JudgingReason =>
  ({ code, round: null, params, evidence_event_ids: ids });

/** Ids of the scripted moments the cards point to. */
function scripted() {
  const find = (pred: (e: (typeof SCRIPT_EVENTS)[number]) => boolean) => SCRIPT_EVENTS.find(pred)?.id ?? null;
  return {
    knockdown: find((e) => e.actor === LEFT && e.significant),
    kick: find((e) => e.actor === RIGHT && e.significant),
    takedown: find((e) => e.type === "takedown"),
  };
}

/** Both demo fighters at time t, in corner order, or null before the fighters are picked. */
function sides(assignment: Assignment): { left: Side; right: Side } | null {
  const left = sideOf(LEFT, assignment);
  const right = sideOf(RIGHT, assignment);
  return left && right ? { left, right } : null;
}

function judgedAt(t: number, s: { left: Side; right: Side }, final: boolean): JudgedRound {
  const L = shownAt("left", t);
  const R = shownAt("right", t);
  const byCorner = (c: Corner) => (s.left === c ? L : R);
  const eRed = effect(byCorner("red"));
  const eBlue = effect(byCorner("blue"));
  const ids = scripted();
  const damage = reason("damage", {
    red_immediate: round3(byCorner("red").dImm), red_cumulative: round3(byCorner("red").dCum),
    blue_immediate: round3(byCorner("blue").dImm), blue_cumulative: round3(byCorner("blue").dCum),
  }, [ids.knockdown, ids.kick].filter((x): x is string => x !== null));
  const techniques = reason("effective_techniques", { red: round3(eRed), blue: round3(eBlue),
                                                     margin: round3((eRed - eBlue) / Math.max(eRed + eBlue, 1e-6)) });
  // the cards: A and B follow the effectiveness; C (volume and control) gives the round to the right
  // fighter once his ground work is in
  const leader: Corner | null = Math.abs(eRed - eBlue) < 0.01 ? null : eRed > eBlue ? "red" : "blue";
  const card = (winner: Corner | null): [number, number] => (winner === null ? [10, 10] : winner === "red" ? [10, 9] : [9, 10]);
  const cWinner: Corner | null = t >= 188 ? s.right : leader;
  const judges = [
    judge("A", ...card(leader), "effective_techniques", eRed, eBlue, [techniques, damage]),
    judge("B", ...card(leader), "effective_techniques", eRed * 1.05, eBlue * 0.97, [techniques, damage]),
    judge("C", ...card(cWinner), "effective_techniques", eRed * 0.95, eBlue * 1.08, [techniques]),
  ];
  const panel = leader;
  const [red, blue] = card(panel);
  const pLeader = final ? 0.62 : Math.min(0.9, 0.5 + Math.abs(eRed - eBlue) / Math.max(eRed + eBlue, 0.05) * 0.9);
  const pRed = panel === "red" ? pLeader : panel === "blue" ? round3((1 - pLeader) * 0.8) : 0.4;
  const pBlue = panel === "blue" ? pLeader : panel === "red" ? round3((1 - pLeader) * 0.8) : 0.4;
  const knock = t >= 234 && ids.knockdown ? [{ event_id: ids.knockdown, corner: s.left, contribution: 0.42 }] : [];
  const ground = t >= 141 && ids.takedown ? [{ event_id: ids.takedown, corner: s.right, contribution: 0.18 }] : [];
  const kick = t >= 78 && ids.kick ? [{ event_id: ids.kick, corner: s.right, contribution: 0.12 }] : [];
  return {
    index: 1, status: final ? "complete" : "partial", unmeasured: false, start_frame: 0,
    end_frame: final ? LAST_FRAME : Math.min(LAST_FRAME, Math.floor(t * DEMO_FPS)),
    phase_split: { distance_s: round3(Math.min(t, 120) + Math.max(0, t - 188)), clinch_s: round3(Math.max(0, Math.min(t, 138.5) - 120)),
                   ground_s: round3(Math.max(0, Math.min(t, 188) - 141)), scramble_s: round3(Math.max(0, Math.min(t, 141) - 138.5)),
                   unknown_s: 0, hidden_s: 0 },
    red, blue, winner: panel, decided_by: panel === null ? "even" : "effective_techniques",
    margin: round3((eRed - eBlue) / Math.max(eRed + eBlue, 1e-6)),
    fighters: [fighter("red", byCorner("red")), fighter("blue", byCorner("blue"))],
    damage_edge: { side: s.left, strength: t >= 234 ? "clear" : "slight", red: round3(byCorner("red").dImm),
                   blue: round3(byCorner("blue").dImm) },
    grappling_edge: { side: t >= 141 ? s.right : null, strength: t >= 141 ? "clear" : "none",
                      red: round3(byCorner("red").dom), blue: round3(byCorner("blue").dom) },
    top_attacks: [...knock, ...ground, ...kick],
    judges, reasons: [],
    confidence: { p_red: round3(pRed), p_blue: round3(pBlue), p_ten_eight: 0.02, p_result: round3(pLeader),
                  level: final ? "low" : pLeader >= 0.75 ? "medium" : pLeader >= 0.6 ? "low" : "very_close",
                  caps: final ? ["judges_split"] : [] },
    data_quality: null,
  };
}

/** The demo's judging result: one scheduled 5-minute round, a split decision. Null before the
 * fighters are picked. */
export function demoJudging(assignment: Assignment): JudgingResult | null {
  const s = sides(assignment);
  if (!s) return null;
  const r1 = judgedAt(DEMO_DURATION_S, s, true);
  const totals = r1.judges.map((j) => ({ judge_id: j.judge_id, red: j.red!, blue: j.blue!, winner: j.winner }));
  const cards = totals.map((t) => `${t.red}-${t.blue}`).join(", ");
  return {
    schema_version: SCHEMA_VERSION, job_id: "0".repeat(32), data_origin: "demo", ai_estimate: true, disclaimer: DISCLAIMER,
    ruleset: "abc_2025", engine_version: 1, weights_version: "demo", seed: 0, samples: 1, scheduled_rounds: 1,
    round_length_s: DEMO_DURATION_S, rounds: [r1],
    outcome: {
      type: "decision", winner: s.left, withheld: false, method: null, round: null, time_s: null, time_source: null,
      user_confirmed: false, decision_type: "split", judge_totals: totals, through_round: 1, leader: null,
      summary_reasons: [
        reason("rounds_won", { side: s.left, rounds: "1", other_rounds: "", cards }),
        { ...r1.judges[0]!.reasons[1]!, code: "round_reason", round: 1, params: { ...r1.judges[0]!.reasons[1]!.params, of: "damage" } },
      ],
      confidence: { p_red: s.left === "red" ? 0.62 : 0.3, p_blue: s.left === "blue" ? 0.62 : 0.3, p_draw: 0.08,
                    p_result: 0.62, level: "low", caps: ["judges_split"], pivotal_rounds: [1] },
    },
    finish_suggestion: null,
    stopped_round: null,
  };
}

/** The demo's live round card at media time t (hand-written curves, labelled "Demo verisi"). */
export function demoLive(assignment: Assignment, t: number): LiveRound | null {
  const s = sides(assignment);
  if (!s) return null;
  const frame = Math.min(LAST_FRAME, Math.max(0, Math.floor(t * DEMO_FPS)));
  const ended = frame >= LAST_FRAME;
  return {
    schema_version: SCHEMA_VERSION, job_id: "0".repeat(32), data_origin: "demo", ai_estimate: true, disclaimer: DISCLAIMER,
    frame, phase: "round", round: 1, start_frame: 0, end_frame: LAST_FRAME, until_frame: frame, ongoing: !ended,
    fight_s: frame / DEMO_FPS, judged: judgedAt(ended ? DEMO_DURATION_S : Math.floor(t), s, ended),
    thresholds: THRESHOLDS,
  };
}

/** The mirror statistics of the demo's round in the judging tab: what the hand-written script has
 * (strike and kick attempts, possible major events, estimated control), labelled Demo. */
export function demoMirror(red: StatsView, blue: StatsView): MirrorRow[] {
  return [
    { key: "strikeAttempts", red: red.strikeAttempts, blue: blue.strikeAttempts },
    { key: "kicks", red: red.kicks, blue: blue.kicks },
    { key: "majorEvents", red: red.significant, blue: blue.significant },
    { key: "controlEstimate", red: red.controlS, blue: blue.controlS, seconds: true },
  ];
}

/** The demo's one round, for the timeline, the strip and the round card. */
export const DEMO_ROUNDS = [{ index: 1, start_frame: 0, end_frame: LAST_FRAME, video_start_s: 0,
                              video_end_s: DEMO_DURATION_S, clock_start: DEMO_DURATION_S }] as const;
