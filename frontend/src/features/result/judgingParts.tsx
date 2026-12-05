// Pieces of the judging result shared by the score strip, the decision line, the round card, the
// "Özet" tab and the "Hakem kartları (AI)" tab (v2 Bölüm 5). Texts come from labels.ts.
import { useState } from "react";
import type { ReactNode } from "react";
import type {
  ConfidenceBand,
  ConfidenceCap,
  Corner,
  EventTimeline,
  FinishMethod,
  FinishSuggestion,
  JudgingReason,
  JudgingResult,
  MatchEnding,
} from "../../contracts/generated";
import {
  DAMAGE_LABELS,
  DECISION_LABELS as D,
  DEMO_LABELS,
  EVENT_LIST_LABELS,
  JUDGING_LABELS as J,
  REVEAL_LABELS,
  VERDICT_LABELS,
} from "../../labels";
import type { CornerNames } from "../../labels";
import type { TimelineEvent } from "../../model/analysis";
import {
  CONFIRM_METHODS,
  confirmedEnding,
  defaultConfirmMethod,
  judgeIds,
  outcomeKind,
  percent,
  roundClock,
  totalsText,
} from "../../model/judging";
import type { ConfirmMethod } from "../../model/judging";
import { outcomeTitle } from "./outcomeText";
export { outcomeLine, outcomeTitle } from "./outcomeText";
import type { Clock } from "../../player/clock";
import { formatClock } from "../../player/clock";
import { FINISH_LABELS } from "./MatchEditor";

/** "KO/TKO 3:32": the method of a stoppage and, when known, its time into the round. */
export function stopText(s: { method: FinishMethod; time_s: number | null }): string {
  return J.stopped(J.stopMethod[s.method], s.time_s === null ? null : roundClock(s.time_s));
}

/** Where an event or damage signal is in the video (seconds; its frame when known), and what it was. */
export type Evidence = { time: number; label: string; corner: Corner | null; frame?: number };
export type EvidenceIndex = Map<string, Evidence>;

export function evidenceIndex(events: EventTimeline | null): EvidenceIndex {
  const out: EvidenceIndex = new Map();
  if (!events) return out;
  for (const e of events.events) {
    const corner = e.actor === "fighter_a" ? "red" : e.actor === "fighter_b" ? "blue" : null;
    out.set(e.event_id, { time: (e.peak_ms ?? e.start_ms) / 1000, label: EVENT_LIST_LABELS.chips[e.type], corner,
                          frame: e.peak_frame ?? e.start_frame });
  }
  for (const d of events.damage) {
    const corner = d.by_fighter === "fighter_a" ? "red" : "blue";
    out.set(d.signal_id, { time: d.time_ms / 1000, label: DAMAGE_LABELS.types[d.type], corner, frame: d.frame });
  }
  return out;
}

/** The same from the events the timeline shows (the Demo has no event timeline of the API). */
export function evidenceFromTimeline(events: readonly TimelineEvent[]): EvidenceIndex {
  return new Map(events.map((e) => [e.id, { time: e.startS, label: EVENT_LIST_LABELS.chips[e.type], corner: e.side }]));
}

/** "AI tahmini", or "Demo verisi" on the hand-written cards of the Demo. */
export function EstimateTag({ demo }: { demo: boolean }) {
  return demo
    ? <span className="tag tag--muted tag--plain tag--demo" title={DEMO_LABELS.dataHelp}>{DEMO_LABELS.data}</span>
    : <span className="tag tag--amber tag--plain" title={J.disclaimer}>{J.estimate}</span>;
}

export function Level({ level, p, title, demo = false }: { level: ConfidenceBand; p: number; title?: string; demo?: boolean }) {
  return (
    <span className={`jconf jconf--${level}`} title={demo ? DEMO_LABELS.dataHelp : title ?? J.levelHelp}>
      {J.levels[level]} <small className="num">%{percent(p)}</small>
    </span>
  );
}

export function Caps({ caps }: { caps: ConfidenceCap[] }) {
  const shown = caps.filter((c) => c !== "max_level");
  if (shown.length === 0) return null;
  return <p className="jcaps"><span>{J.capsTitle}:</span> {shown.map((c) => J.caps[c]).join(" · ")}</p>;
}

export function EvidenceChips({ ids, index, clock }: { ids: string[]; index: EvidenceIndex; clock: Clock }) {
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

export function Reasons({ reasons, names, index, clock }: {
  reasons: JudgingReason[];
  names: CornerNames;
  index: EvidenceIndex;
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
export function Suggestion({ s, names, busy, onConfirm, onCorrect }: {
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

/** The parts of the decision line: "Ilia Topuria kazandı · KO/TKO · R2 3:32",
 * "Kırmızı kazandı · Bölünmüş karar · 29-28, 28-29, 29-28" (v2 Bölüm 5.1). */
export function decisionParts(result: JudgingResult, names: CornerNames): { parts: string[]; awaiting: boolean } {
  const o = result.outcome;
  const s = result.finish_suggestion;
  const who = (c: Corner | null) => (c ? names[c] : null);
  const type = o.decision_type ? J.decisionTypes[o.decision_type] : null;
  const totals = totalsText(o).join(", ");
  const at = o.round ? `R${o.round} ${roundClock(o.time_s)}`.trim() : null;
  const keep = (xs: (string | null | false | undefined)[]) => xs.filter((x): x is string => !!x);
  switch (outcomeKind(o)) {
    case "finish":
      return { parts: keep([who(o.winner) && D.won(who(o.winner)!), o.method && J.method[o.method], at]), awaiting: false };
    case "finish_suggested":
      return { parts: [D.suggested(o.round ?? s?.round ?? 0, roundClock(o.time_s),
                                   s ? J.suggestedMethod[s.method] : J.suggestedMethod.unknown)], awaiting: true };
    case "decision":
      return { parts: keep([who(o.winner) && D.won(who(o.winner)!), type, totals]), awaiting: false };
    case "technical_decision":
      return { parts: keep([who(o.winner) && D.won(who(o.winner)!), D.technical, type, totals]), awaiting: false };
    case "dq":
      return { parts: keep([who(o.winner) && D.won(who(o.winner)!), D.dq]), awaiting: false };
    default:
      return { parts: [outcomeTitle(o, s, names)], awaiting: false };
  }
}

/** "Sonucu gizle" on the decision line: the state and its switch. */
export interface RevealControl {
  /** The whole result may be shown (off, or watched to its moment). */
  whole: boolean;
  onShow: () => void;
  onHide: () => void;
}

/** The decision line while the result is hidden: what it waits for, and "Sonucu göster". */
function HiddenLine({ reveal }: { reveal: RevealControl }) {
  return (
    <section className="decision decision--hidden" aria-label={D.region}>
      <p className="decision__text">
        <span>{REVEAL_LABELS.hidden}</span>
        <span className="decision__help"> — {REVEAL_LABELS.hiddenHelp}</span>
      </p>
      <span className="decision__tags">
        <button type="button" className="btn btn--sm" onClick={reveal.onShow}>{REVEAL_LABELS.show}</button>
      </span>
    </section>
  );
}

/** The line under the score strip once the result is known ("Sonuç gizli" while it is hidden). */
export function DecisionLine({ result, names, demo, onConfirm, reveal, onCard }: {
  result: JudgingResult;
  names: CornerNames;
  demo: boolean;
  /** Opens the confirmation of a finish found in the recording ("Özet" tab). */
  onConfirm?: () => void;
  reveal?: RevealControl;
  /** Opens the decision card over the video. */
  onCard?: () => void;
}) {
  if (reveal && !reveal.whole) return <HiddenLine reveal={reveal} />;
  const o = result.outcome;
  const { parts, awaiting } = decisionParts(result, names);
  const kind = outcomeKind(o);
  const won = o.winner && (kind === "finish" || kind === "decision" || kind === "technical_decision" || kind === "dq");
  const totals = judgeIds(result).length > 0 && o.judge_totals.length > 0;
  return (
    <section className={`decision${won ? ` decision--${o.winner}` : ""}`} aria-label={D.region}>
      {won && <span className={`decision__dot decision__dot--${o.winner}`} aria-hidden="true" />}
      <p className="decision__text">
        {parts.map((x, k) => (
          <span key={k} className={k === parts.length - 1 && totals && kind !== "finish" ? "num" : undefined}>
            {k > 0 && <span className="decision__sep" aria-hidden="true"> · </span>}{x}
          </span>
        ))}
        {awaiting && <span className="decision__sep"> — {D.awaiting}</span>}
      </p>
      <span className="decision__tags">
        <EstimateTag demo={demo} />
        {o.confidence && <Level level={o.confidence.level} p={o.confidence.p_result} demo={demo}
                                title={kind === "finish_suggested" ? J.suggestionLevelHelp : undefined} />}
        {awaiting && onConfirm && (
          <button type="button" className="btn btn--sm" onClick={onConfirm}>{D.confirm}</button>
        )}
        {onCard && (
          <button type="button" className="btn btn--sm btn--ghost" title={VERDICT_LABELS.openTitle} onClick={onCard}>
            {VERDICT_LABELS.open}
          </button>
        )}
        {reveal && (
          <button type="button" className="btn btn--sm btn--ghost" title={REVEAL_LABELS.hideTitle} onClick={reveal.onHide}>
            {REVEAL_LABELS.hide}
          </button>
        )}
      </span>
    </section>
  );
}

/** The match result with its reasons (the "Özet" tab). */
export function Outcome({ result, names, index, clock, suggestion, demo }: {
  result: JudgingResult;
  names: CornerNames;
  index: EvidenceIndex;
  clock: Clock;
  suggestion: ReactNode;
  demo: boolean;
}) {
  const o = result.outcome;
  const kind = outcomeKind(o);
  const ids = judgeIds(result);
  const totals = ids.map((id) => o.judge_totals.find((t) => t.judge_id === id)).filter((t) => t !== undefined);
  return (
    <div className={`jverdict jverdict--${kind}`}>
      <div className="jverdict__row">
        <span className="tag tag--muted tag--plain">{J.outcome.title}</span>
        <EstimateTag demo={demo} />
        {o.confidence && <Level level={o.confidence.level} p={o.confidence.p_result} demo={demo}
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
