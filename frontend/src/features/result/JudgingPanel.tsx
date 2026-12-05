import { useMemo, useRef, useState } from "react";
import type { ReactNode } from "react";
import type {
  ConfidenceBand,
  ConfidenceCap,
  Corner,
  EventTimeline,
  FighterRound,
  FinishSuggestion,
  JudgedRound,
  JudgingEdge,
  JudgingReason,
  JudgingResult,
  Job,
  MatchEnding,
  MatchOutcome,
} from "../../contracts/generated";
import type { Clock } from "../../player/clock";
import { formatClock } from "../../player/clock";
import { api } from "../../api/client";
import { DAMAGE_LABELS, EVENT_LIST_LABELS, JUDGING_LABELS as J, SELECTION_LABELS, formatDuration } from "../../labels";
import type { CornerNames } from "../../labels";
import {
  CONFIRM_METHODS,
  asksToConfirm,
  confirmedEnding,
  defaultConfirmMethod,
  judgeIds,
  outcomeKind,
  percent,
  roundCell,
  roundClock,
} from "../../model/judging";
import type { ConfirmMethod } from "../../model/judging";
import { MatchSettings } from "../match/MatchSettings";
import { editsOf, removeRound, revertToAuto } from "../match/roundEdit";
import { FINISH_LABELS, MatchEditor, withEnding } from "./MatchEditor";

/** Where an event or damage signal is in the video (seconds), and what it was. */
type Evidence = { time: number; label: string; corner: Corner | null };

function evidenceIndex(events: EventTimeline | null): Map<string, Evidence> {
  const out = new Map<string, Evidence>();
  if (!events) return out;
  for (const e of events.events) {
    const corner = e.actor === "fighter_a" ? "red" : e.actor === "fighter_b" ? "blue" : null;
    out.set(e.event_id, { time: (e.peak_ms ?? e.start_ms) / 1000, label: EVENT_LIST_LABELS.chips[e.type], corner });
  }
  for (const d of events.damage) {
    const corner = d.by_fighter === "fighter_a" ? "red" : "blue";
    out.set(d.signal_id, { time: d.time_ms / 1000, label: DAMAGE_LABELS.types[d.type], corner });
  }
  return out;
}

function Level({ level, p, title }: { level: ConfidenceBand; p: number; title?: string }) {
  return (
    <span className={`jconf jconf--${level}`} title={title ?? J.levelHelp}>
      {J.levels[level]} <small className="num">%{percent(p)}</small>
    </span>
  );
}

function Caps({ caps }: { caps: ConfidenceCap[] }) {
  const shown = caps.filter((c) => c !== "max_level");
  if (shown.length === 0) return null;
  return <p className="jcaps"><span>{J.capsTitle}:</span> {shown.map((c) => J.caps[c]).join(" · ")}</p>;
}

function EvidenceChips({ ids, index, clock }: { ids: string[]; index: Map<string, Evidence>; clock: Clock }) {
  const found = ids.map((id) => index.get(id)).filter((e): e is Evidence => e !== undefined).slice(0, 6);
  if (found.length === 0) return null;
  return (
    <span className="jchips" aria-label={J.details.evidence}>
      {found.map((e, k) => (
        <button key={k} type="button" className="excl__seek jchip" title={J.details.seek(formatClock(e.time))}
                onClick={() => clock.seek(Math.max(0, e.time - 1))}>
          {formatClock(e.time)}
        </button>
      ))}
    </span>
  );
}

function Reasons({ reasons, names, index, clock }: {
  reasons: JudgingReason[];
  names: CornerNames;
  index: Map<string, Evidence>;
  clock: Clock;
}) {
  return (
    <ul className="jreasons">
      {reasons.map((r, k) => (
        <li key={k}>
          {J.reason(r, names)} <EvidenceChips ids={r.evidence_event_ids} index={index} clock={clock} />
        </li>
      ))}
    </ul>
  );
}

/** "Bitiş tespit edildi: R2 3:32, KO/TKO. Onayla / Düzelt" (v2 Bölüm 4.5): the user picks the method. */
function Suggestion({ s, names, busy, onConfirm, onCorrect }: {
  s: FinishSuggestion;
  names: CornerNames;
  busy: boolean;
  onConfirm: (ending: MatchEnding) => void;
  onCorrect: (ending: MatchEnding) => void;
}) {
  const [method, setMethod] = useState<ConfirmMethod>(defaultConfirmMethod(s));
  const [winner, setWinner] = useState<Corner | null>(s.winner);
  const ending = confirmedEnding(s, method, winner);
  return (
    <div className="jsuggest">
      <p className="jsuggest__signals">
        {J.timeSource[s.time_source]} · {s.signals.map((x) => J.signals[x]).join(" · ")}
      </p>
      <p className="jsuggest__winner">{J.outcome.suggestedWinner(s.winner ? names[s.winner] : null)}</p>
      <div className="jsuggest__form">
        <label className="medit__field">
          {J.confirm.method}
          <select value={method} onChange={(e) => setMethod(e.target.value as ConfirmMethod)} title={J.confirm.methodHelp}>
            {CONFIRM_METHODS.map((m) => <option key={m} value={m}>{FINISH_LABELS[m]}</option>)}
          </select>
        </label>
        <label className="medit__field">
          {J.confirm.winner}
          <select value={winner ?? ""} onChange={(e) => setWinner(e.target.value ? e.target.value as Corner : null)}>
            {winner === null && <option value="">{J.confirm.pickWinner}</option>}
            <option value="red">{names.red}</option>
            <option value="blue">{names.blue}</option>
          </select>
        </label>
        <button type="button" className="btn btn--primary btn--sm" disabled={busy || ending === null}
                onClick={() => ending && onConfirm(ending)}>
          {busy ? J.confirm.saving : J.confirm.confirm}
        </button>
        <button type="button" className="btn btn--sm" disabled={busy} title={J.confirm.correctHelp}
                onClick={() => onCorrect(ending ?? { method, winner: null, round: s.round, time_s: s.time_s })}>
          {J.confirm.correct}
        </button>
      </div>
      <p className="jsuggest__help">{J.confirm.methodHelp} {J.outcome.suggestedNote}</p>
    </div>
  );
}

function outcomeTitle(o: MatchOutcome, s: FinishSuggestion | null, names: CornerNames): string {
  const who = (c: Corner | null) => (c ? names[c] : null);
  const type = o.decision_type ? J.decisionTypes[o.decision_type] : "";
  switch (outcomeKind(o)) {
    case "finish":
      return J.outcome.finish(who(o.winner) ?? "—", o.method ? J.method[o.method] : "", o.round, roundClock(o.time_s));
    case "finish_suggested":
      return J.outcome.suggested(o.round ?? s?.round ?? 0, roundClock(o.time_s),
                                 s ? J.suggestedMethod[s.method] : J.suggestedMethod.unknown);
    case "decision":
      return J.outcome.decision(who(o.winner), type);
    case "technical_decision":
      return J.outcome.technical(who(o.winner), type);
    case "no_contest":
      return J.outcome.noContest;
    case "dq":
      return J.outcome.dq(who(o.winner) ?? "—");
    case "incomplete":
      return J.outcome.incomplete(o.through_round, who(o.leader));
    case "withheld": {
      const r = o.summary_reasons.find((x) => x.code === "unmeasured_pivotal");
      return J.outcome.withheld(String(r?.params.rounds ?? ""));
    }
  }
}

function Outcome({ result, names, index, clock, suggestion }: {
  result: JudgingResult;
  names: CornerNames;
  index: Map<string, Evidence>;
  clock: Clock;
  suggestion: ReactNode;
}) {
  const o = result.outcome;
  const kind = outcomeKind(o);
  const ids = judgeIds(result);
  const totals = ids.map((id) => o.judge_totals.find((t) => t.judge_id === id)).filter((t) => t !== undefined);
  return (
    <div className={`jverdict jverdict--${kind}`}>
      <div className="jverdict__row">
        <span className="tag tag--muted tag--plain">{J.outcome.title}</span>
        <span className="tag tag--amber tag--plain">{J.estimate}</span>
        {o.confidence && <Level level={o.confidence.level} p={o.confidence.p_result}
                                title={kind === "finish_suggested" ? J.suggestionLevelHelp : undefined} />}
      </div>
      <p className="jverdict__summary">{outcomeTitle(o, result.finish_suggestion, names)}</p>
      {kind === "finish" && (
        <p className="jverdict__cards">
          {J.outcome.finishSource}{o.time_source && o.time_source !== "user" ? ` · ${J.timeSource[o.time_source]}` : ""}
        </p>
      )}
      {suggestion}
      {totals.length > 0 && (
        <p className="jverdict__cards num">
          {J.outcome.cards}: {totals.map((t) => `${t.judge_id} ${t.red}-${t.blue}`).join(" · ")}
          {o.through_round && o.through_round < result.scheduled_rounds ? ` (${J.outcome.cardsThrough(o.through_round)})` : ""}
        </p>
      )}
      {kind !== "finish_suggested" && <Reasons reasons={o.summary_reasons} names={names} index={index} clock={clock} />}
      {o.confidence && <Caps caps={o.confidence.caps} />}
      {o.confidence && o.confidence.pivotal_rounds.length > 0 && (
        <p className="jcaps">{J.pivotal(o.confidence.pivotal_rounds)}</p>
      )}
    </div>
  );
}

function Edge({ title, edge, names }: { title: string; edge: JudgingEdge | null; names: CornerNames }) {
  if (!edge) return null;
  return (
    <div className="jfact">
      <span className="jfact__label">{title}</span>
      <span>{J.details.edge(edge.side ? names[edge.side] : null, J.details.strength[edge.strength])}</span>
    </div>
  );
}

function FighterFacts({ f, names }: { f: FighterRound; names: CornerNames }) {
  return (
    <div className="jfact">
      <span className={`jfact__label jfact__label--${f.corner}`}>{names[f.corner]}</span>
      <span>
        {J.details.dominance}: {J.details.dominanceLevel[f.dominance_level]}
        {f.significant_damage ? ` · ${J.details.significantDamage}` : ""} · {J.details.timeShare} %{percent(f.effective_time_share)}
      </span>
    </div>
  );
}

function RoundDetails({ round, names, index, clock }: {
  round: JudgedRound;
  names: CornerNames;
  index: Map<string, Evidence>;
  clock: Clock;
}) {
  const q = round.data_quality;
  const c = round.confidence;
  const share = (v: number | null | undefined) => (v === null || v === undefined ? "—" : `%${percent(v)}`);
  return (
    <div className="jround__body">
      <h4 className="jround__title">
        {J.details.title(round.index, J.status[round.status])}
        {round.decided_by && <span className="tag tag--muted tag--plain">{J.decidedBy[round.decided_by]}</span>}
      </h4>
      {round.reasons.length > 0 && <Reasons reasons={round.reasons} names={names} index={index} clock={clock} />}
      {round.judges.length > 0 && (
        <>
          <div className="jround__cols">
            <div className="jfacts">
              <Edge title={J.details.damageEdge} edge={round.damage_edge} names={names} />
              <Edge title={J.details.grapplingEdge} edge={round.grappling_edge} names={names} />
              {round.fighters.map((f) => <FighterFacts key={f.corner} f={f} names={names} />)}
              {c && (
                <div className="jfact">
                  <span className="jfact__label">{J.table.confidence}</span>
                  <span>
                    <Level level={c.level} p={c.p_result} />{" "}
                    {J.probability(names.red, percent(c.p_red))} · {J.probability(names.blue, percent(c.p_blue))} · {J.tenEight(percent(c.p_ten_eight))}
                  </span>
                </div>
              )}
              {c && <Caps caps={c.caps} />}
            </div>
            <div>
              <strong className="jround__sub" title={J.details.topAttacksHelp}>{J.details.topAttacks}</strong>
              <ul className="jkeys">
                {round.top_attacks.map((a) => {
                  const e = index.get(a.event_id);
                  return (
                    <li key={a.event_id}>
                      {e ? (
                        <button type="button" className="excl__seek" title={J.details.seek(formatClock(e.time))}
                                onClick={() => clock.seek(Math.max(0, e.time - 1))}>
                          {formatClock(e.time)}
                        </button>
                      ) : <span className="jkeys__missing">{J.details.unknownEvent}</span>}
                      <span className={`jdot jdot--${a.corner}`} aria-hidden="true" />
                      {e?.label ?? a.event_id} · {names[a.corner]}
                    </li>
                  );
                })}
              </ul>
            </div>
          </div>
          <div className="jjudges">
            {round.judges.map((j) => (
              <div key={j.judge_id} className="jjudge">
                <div className="jjudge__head">
                  <strong title={J.judgesHelp}>{J.table.judge(j.judge_id)}</strong>
                  <small>{J.judges[j.judge_id] ?? ""}</small>
                  <span className="num">{j.red === null ? "—" : `${j.red}-${j.blue}`}</span>
                  <span className="tag tag--muted tag--plain">{J.decidedBy[j.decided_by]}</span>
                </div>
                <Reasons reasons={j.reasons} names={names} index={index} clock={clock} />
              </div>
            ))}
          </div>
        </>
      )}
      {q && (
        <details className="jnotes">
          <summary>{J.details.quality}</summary>
          <ul>
            <li>{J.details.fightTime(formatDuration(q.fight_s))}</li>
            <li>{J.details.qualityLine(share(q.measured_share), share(q.unknown_share), share(q.hidden_share))}</li>
            <li>{J.details.catchLine(`${names.red} ${share(q.catch_red)}`, `${names.blue} ${share(q.catch_blue)}`)}</li>
            <li>{J.details.countsLine(q.unattributed_events, q.unknown_outcome_strikes)}</li>
            {q.legacy_outcomes && <li>{J.details.legacy}</li>}
          </ul>
        </details>
      )}
    </div>
  );
}

function PanelCell({ round, names }: { round: JudgedRound; names: CornerNames }) {
  const cell = roundCell(round);
  switch (cell.kind) {
    case "score":
      return <>{cell.winner ? names[cell.winner] : J.even} <span className="num">{cell.red}-{cell.blue}</span></>;
    case "unmeasured":
      return (
        <>
          <span className="tag tag--amber tag--plain" title={J.unmeasuredHelp}>{J.unmeasured}</span>
          {cell.red !== null && <small> {J.mostLikely(`${cell.red}-${cell.blue}`)}</small>}
        </>
      );
    case "split":
      return <>{J.split}</>;
    case "not_scored":
      return <><span className="tag tag--muted tag--plain">{J.notScored}</span> <small>{J.notScoredWhy[cell.why]}</small></>;
  }
}

/** AI judging under the ABC 2025 criteria (v2 Bölüm 4): never an official result. */
export function JudgingPanel({ job, result, problem, frame, clock, events, onSaved, onJob }: {
  job: Job;
  result: JudgingResult | null;
  problem: string | null;
  frame: number;
  clock: Clock;
  /** The event list on screen: times of the evidence and of the most effective attacks. */
  events: EventTimeline | null;
  /** The result should be fetched again. */
  onSaved: () => void;
  /** The job as saved by the API (bout format, rounds, ending): shown at once. */
  onJob: (job: Job) => void;
}) {
  const [open, setOpen] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const [settingsProblem, setSettingsProblem] = useState<string | null>(null);
  const [prefill, setPrefill] = useState<{ ending: MatchEnding; n: number } | null>(null);
  const settingsRef = useRef<HTMLDivElement>(null);
  const editorRef = useRef<HTMLDivElement>(null);
  const video = job.outputs.analysis_video!.video;
  const edits = editsOf(job.match);
  const auto = job.outputs.broadcast?.rounds ?? [];
  const index = useMemo(() => evidenceIndex(events), [events]);
  const names: CornerNames = {
    red: job.fighters[0]?.display_name ?? SELECTION_LABELS.defaultNames.red,
    blue: job.fighters[1]?.display_name ?? SELECTION_LABELS.defaultNames.blue,
  };
  const saveJob = (p: Promise<Job>) => {
    setBusy(true);
    setSettingsProblem(null);
    p.then((updated) => { onJob(updated); onSaved(); },
           (e: unknown) => setSettingsProblem(e instanceof Error ? e.message : String(e)))
      .finally(() => setBusy(false));
  };
  const reveal = (el: HTMLElement | null) => {
    el?.scrollIntoView({ block: "start", behavior: "smooth" });
    el?.focus({ preventScroll: true });
  };
  const suggestion = result && asksToConfirm(job.match?.ending, result.finish_suggestion) ? result.finish_suggestion : null;
  const ids = result ? judgeIds(result) : [];
  const totalOf = (id: string) => result?.outcome.judge_totals.find((t) => t.judge_id === id);
  const through = result?.outcome.through_round ?? null;
  return (
    <section className="jpanel" aria-label={J.region}>
      <p className="jpanel__disclaimer" role="note"><strong>{J.estimate}.</strong> {J.disclaimer}</p>
      {problem && <p className="inline-warn">{problem}</p>}
      {job.rounds.length === 0 && (
        <div className="jnorounds" role="status">
          <span>{J.noRounds}</span>
          <button type="button" className="btn btn--sm" onClick={() => reveal(settingsRef.current)}>{J.noRoundsAction}</button>
        </div>
      )}
      {!result ? <p className="xpanel__empty">{problem ? J.failed : J.loading}</p> : (
        <>
          <Outcome result={result} names={names} index={index} clock={clock} suggestion={suggestion && (
            <Suggestion key={`${suggestion.round}-${suggestion.time_s}-${suggestion.method}`} s={suggestion} names={names}
                        busy={busy}
                        onConfirm={(ending) => saveJob(api.setMatch(job.job_id, withEnding(job.match ?? null, ending)))}
                        onCorrect={(ending) => {
                          setPrefill((p) => ({ ending, n: (p?.n ?? 0) + 1 }));
                          reveal(editorRef.current);
                        }} />
          )} />

          <table className="jtable">
            <caption>{J.table.caption}</caption>
            <thead>
              <tr>
                <th>{J.table.round}</th>
                {ids.map((id) => <th key={id} title={J.judges[id]}>{J.table.judge(id)}</th>)}
                <th>{J.table.panel}</th>
                <th>{J.table.confidence}</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {result.rounds.map((r) => (
                <tr key={r.index} className={open === r.index ? "is-open" : ""}>
                  <th scope="row">R{r.index} {r.status !== "no_data" && <small>{J.status[r.status]}</small>}</th>
                  {ids.map((id) => {
                    const j = r.judges.find((x) => x.judge_id === id);
                    const text = j && j.red !== null ? `${j.red}-${j.blue}` : "—";
                    return (
                      <td key={id} className={`num${r.unmeasured ? " jtable__unsure" : ""}`}
                          title={r.unmeasured && j ? J.mostLikely(text) : undefined}>{text}</td>
                    );
                  })}
                  <td><PanelCell round={r} names={names} /></td>
                  <td>{r.confidence ? <Level level={r.confidence.level} p={r.confidence.p_result} /> : "—"}</td>
                  <td>
                    <button type="button" className="btn btn--sm btn--ghost" aria-expanded={open === r.index}
                            onClick={() => setOpen(open === r.index ? null : r.index)}>
                      {open === r.index ? J.table.close : J.table.details}
                    </button>
                  </td>
                </tr>
              ))}
              {result.outcome.judge_totals.length > 0 && (
                <tr className="jtable__total">
                  <th scope="row">{through && through < result.rounds.length ? J.table.totalThrough(through) : J.table.total}</th>
                  {ids.map((id) => {
                    const t = totalOf(id);
                    return <td key={id} className="num">{t ? `${t.red}-${t.blue}` : "—"}</td>;
                  })}
                  <td colSpan={3} />
                </tr>
              )}
            </tbody>
          </table>
          {open !== null && result.rounds.some((r) => r.index === open) && (
            <RoundDetails round={result.rounds.find((r) => r.index === open)!} names={names} index={index} clock={clock} />
          )}
          <details className="jnotes">
            <summary>{J.ruleset(result.ruleset, result.weights_version, result.samples)}</summary>
            <p>{J.judgesHelp}</p>
            <p>{J.levelHelp}</p>
          </details>
        </>
      )}
      <div ref={settingsRef} tabIndex={-1} className="jpanel__anchor">
        <MatchSettings bout={job.bout} rounds={job.rounds} broadcast={job.outputs.broadcast ?? null}
                       roundNotes={job.round_notes} headingLevel={3} busy={busy} problem={settingsProblem}
                       onBout={(b) => saveJob(api.setBout(job.job_id, { ...b, names: null }))}
                       actions={{
                         onSeek: (r) => clock.seek((r.start_frame + 0.5) / video.fps),
                         onRemove: (r) => saveJob(api.setRounds(job.job_id, removeRound(edits, r.index, auto))),
                         canRevert: (r) => r.source === "manual" && auto.some((a) => a.index === r.index),
                         onRevert: (r) => saveJob(api.setRounds(job.job_id, revertToAuto(edits, r.index))),
                       }}
                       restore={{
                         numbers: edits.cleared_rounds.filter((n) => !job.rounds.some((r) => r.index === n)),
                         onRestore: (n) => saveJob(api.setRounds(job.job_id, revertToAuto(edits, n))),
                       }} />
      </div>
      <div ref={editorRef} tabIndex={-1} className="jpanel__anchor">
        <MatchEditor jobId={job.job_id} saved={job.match ?? null} scheduled={job.bout.scheduled_rounds} frame={frame}
                     fps={video.fps} frameCount={video.frame_count} names={names} prefill={prefill}
                     onSaved={(updated) => { onJob(updated); onSaved(); }} />
      </div>
    </section>
  );
}
