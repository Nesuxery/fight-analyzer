import { useMemo, useState } from "react";
import type { ReactNode } from "react";
import { DemoTag, EmptyState } from "../../ui";
import type { EventType, StrikeOutcome } from "../../contracts/generated";
import {
  CORRECTION_LABELS as C,
  DAMAGE_LABELS as D,
  EVENT_LABELS,
  EVENT_LIST_LABELS as L,
  EVENT_TAG_LABELS,
  EXCLUSION_LABELS,
  SIDE_LABEL,
  STRIKE_LABELS as S,
} from "../../labels";
import type { DamageView, DetectedView, Side, TimelineEvent } from "../../model/analysis";
import type { Clock } from "../../player/clock";
import { formatClock } from "../../player/clock";

/** Selecting an event jumps this long before its moment, so the build-up is visible. */
export const EVENT_PRE_ROLL_S = 1;

type SideFilter = "all" | Side;
type Row = { kind: "event"; at: number; e: TimelineEvent } | { kind: "damage"; at: number; d: DamageView };

const TYPE_ORDER = Object.keys(L.chips) as EventType[];
const OUTCOMES: StrikeOutcome[] = ["landed", "blocked", "missed", "unknown"];
const OUTCOME_TONE: Record<StrikeOutcome, string> = { landed: "ok", blocked: "muted", missed: "muted", unknown: "muted" };

/** Corrections of the events (real analyses only; the Demo has none). */
export interface EventEditing {
  onEdit: (id: string) => void;
  onAdd: () => void;
  onInjury: () => void;
  /** Undo a correction behind a damage row the user set (visible injury). */
  onUndo: (correctionId: string) => void;
  disabled?: boolean;
}

function StrikeTags({ e }: { e: TimelineEvent }) {
  if (!e.outcome) return null;
  return (
    <>
      <span className={`tag tag--${OUTCOME_TONE[e.outcome]}`} title={S.outcomeHelp[e.outcome]}>{S.outcome[e.outcome]}</span>
      {e.zone && <span className="tag tag--plain" title={S.zoneHelp}>{S.zone[e.zone]}</span>}
      {e.significantStrike && <span className="tag tag--plain" title={S.significantHelp}>{S.significant}</span>}
    </>
  );
}

/** What was detected before the user's correction, in words (the "Düzeltildi" tag explains it). */
function detectedText(d: DetectedView, names: Record<Side, string> | null): string {
  const parts = [d.unattributed ? C.detectedUnattributed
    : C.detectedOwner(d.side ? (names ? names[d.side] : SIDE_LABEL[d.side]) : "—")];
  if (d.outcome) parts.push(S.outcome[d.outcome]);
  if (d.zone) parts.push(S.zone[d.zone]);
  return parts.join(", ");
}

function CorrectionTags({ e, names }: { e: TimelineEvent; names: Record<Side, string> | null }) {
  return (
    <>
      {e.deleted && <span className="tag tag--danger" title={C.tagDeletedHelp}>{C.tagDeleted}</span>}
      {e.userAdded && <span className="tag tag--plain" title={C.tagAddedHelp}>{C.tagAdded}</span>}
      {e.detected && !e.deleted && (
        <span className="tag tag--plain" title={C.tagCorrectedHelp(detectedText(e.detected, names))}>{C.tagCorrected}</span>
      )}
    </>
  );
}

export function EventList({ events, damage = [], clock, time, names, demo, selectedId = null, onSelect, emptyText,
                            editing, foot }: {
  events: TimelineEvent[];
  /** Damage signals (real analyses only), listed in time order with the events. */
  damage?: DamageView[];
  clock: Clock;
  time: number;
  names: Record<Side, string> | null;
  demo: boolean;
  /** Selected event (its momentum effect is explained elsewhere). */
  selectedId?: string | null;
  onSelect?: (id: string) => void;
  emptyText?: string;
  /** "Düzelt" next to every event, "Olay ekle" and "Görünür hasar" in the head (real analyses). */
  editing?: EventEditing;
  /** Shown under the list (e.g. corrections whose event is gone). */
  foot?: ReactNode;
}) {
  const [side, setSide] = useState<SideFilter>("all");
  // Types and outcomes the user switched off; new ones (e.g. after a recalculation) are shown.
  const [hidden, setHidden] = useState<ReadonlySet<EventType>>(new Set());
  const [hiddenOutcomes, setHiddenOutcomes] = useState<ReadonlySet<StrikeOutcome>>(new Set());
  const [hideDamage, setHideDamage] = useState(false);
  const present = useMemo(() => TYPE_ORDER.filter((t) => events.some((e) => e.type === t)), [events]);
  const outcomes = useMemo(() => OUTCOMES.filter((o) => events.some((e) => e.outcome === o)), [events]);
  const all = useMemo<Row[]>(() => [
    ...events.map((e) => ({ kind: "event" as const, at: e.startS, e })),
    ...damage.map((d) => ({ kind: "damage" as const, at: d.startS, d })),
  ].sort((a, b) => a.at - b.at), [events, damage]);
  const shown = useMemo(() => all.filter((r) => {
    if (r.kind === "damage") return !hideDamage && (side === "all" || r.d.side === side);
    const e = r.e;
    return !hidden.has(e.type) && (!e.outcome || !hiddenOutcomes.has(e.outcome)) && (side === "all" || e.side === side);
  }), [all, hidden, hiddenOutcomes, hideDamage, side]);
  const rowId = (r: Row) => (r.kind === "event" ? r.e.id : r.d.id);
  // Most recent row that has happened at the current time.
  const currentId = useMemo(() => {
    let id: string | null = null;
    for (const r of shown) if (r.at <= time) id = rowId(r);
    return id;
  }, [shown, time]);

  const toggle = <T,>(set: (f: (h: ReadonlySet<T>) => ReadonlySet<T>) => void, v: T) => set((h) => {
    const next = new Set(h);
    if (next.has(v)) next.delete(v);
    else next.add(v);
    return next;
  });
  const sides: { id: SideFilter; label: string }[] = [
    { id: "all", label: L.bothCorners },
    { id: "red", label: names?.red ?? SIDE_LABEL.red },
    { id: "blue", label: names?.blue ?? SIDE_LABEL.blue },
  ];
  const seek = (at: number, id: string) => {
    onSelect?.(id);
    clock.seek(Math.max(0, at - EVENT_PRE_ROLL_S));
  };
  const total = events.length + damage.length;
  const who = (s: Side) => (names ? names[s] : SIDE_LABEL[s]);

  return (
    <section className="events" aria-label={L.region}>
      <header className="events__head">
        <h2 className="display display--sm">
          {L.title} {demo && <DemoTag small />}
          <span className="events__count num">{shown.length}/{total}</span>
        </h2>
        {editing && (
          <div className="events__edit">
            <button type="button" className="btn btn--sm" disabled={editing.disabled} onClick={editing.onAdd}>
              {C.add}
            </button>
            <button type="button" className="btn btn--sm btn--ghost" disabled={editing.disabled} onClick={editing.onInjury}>
              {C.injury}
            </button>
          </div>
        )}
        <div className="events__filters">
          <div className="chips" role="group" aria-label={L.cornerFilter}>
            {sides.map((f) => (
              <button key={f.id} type="button" className={`chipbtn chipbtn--${f.id}`} aria-pressed={side === f.id}
                      onClick={() => setSide(f.id)} disabled={total === 0}>
                {f.label}
              </button>
            ))}
          </div>
          {(present.length > 1 || damage.length > 0) && (
            <div className="chips" role="group" aria-label={L.typeFilter}>
              {present.map((t) => (
                <button key={t} type="button" className={`chipbtn chipbtn--type chipbtn--${t}`}
                        aria-pressed={!hidden.has(t)} onClick={() => toggle(setHidden, t)}>
                  {L.chips[t]}
                  <span className="chipbtn__n num">{events.filter((e) => e.type === t).length}</span>
                </button>
              ))}
              {damage.length > 0 && (
                <button type="button" className="chipbtn chipbtn--type chipbtn--damage" aria-pressed={!hideDamage}
                        onClick={() => setHideDamage((v) => !v)}>
                  {L.damageChip}
                  <span className="chipbtn__n num">{damage.length}</span>
                </button>
              )}
            </div>
          )}
          {outcomes.length > 1 && (
            <div className="chips" role="group" aria-label={L.outcomeFilter}>
              {outcomes.map((o) => (
                <button key={o} type="button" className="chipbtn chipbtn--type" aria-pressed={!hiddenOutcomes.has(o)}
                        title={S.outcomeHelp[o]} onClick={() => toggle(setHiddenOutcomes, o)}>
                  {S.outcome[o]}
                  <span className="chipbtn__n num">{events.filter((e) => e.outcome === o).length}</span>
                </button>
              ))}
            </div>
          )}
        </div>
      </header>
      {total === 0 ? (
        <EmptyState tone="empty" title={L.emptyTitle} compact>
          {emptyText ?? L.emptyText}
        </EmptyState>
      ) : shown.length === 0 ? (
        <p className="events__none">{L.noneInFilter}</p>
      ) : (
        <>
        {/* column heads, on the rows' own grid; the confidence column says what its percentages are */}
        <div className="evtrow evtrow--head" aria-hidden="true">
          <div className="evt evt--head">
            <span className="evt__time">{L.columns.time}</span>
            <span className="evt__side">{L.columns.corner}</span>
            <span className="evt__type">{L.columns.event}</span>
            <span className="evt__conf" title={L.confidenceTitle}>{L.columns.confidence}</span>
          </div>
          {editing && <span className="evt__edit" />}
        </div>
        <ol className="events__list">
          {shown.map((r) => {
            const id = rowId(r);
            const state = `${id === currentId ? " is-current" : ""}${id === selectedId ? " is-selected" : ""}`;
            const title = L.seekTitle(formatClock(Math.max(0, r.at - EVENT_PRE_ROLL_S), true), EVENT_PRE_ROLL_S);
            if (r.kind === "damage") {
              const d = r.d;
              const undo = editing && d.userAdded && d.type === "visible_injury" ? d.corrections[0] : undefined;
              return (
                <li key={id} className="evtrow">
                  <button type="button" className={`evt evt--damage${state}${d.excluded ? " is-excluded" : ""}`}
                          aria-pressed={onSelect ? id === selectedId : undefined} title={title}
                          onClick={() => seek(d.startS, id)}>
                    <span className="evt__time num">{formatClock(d.startS, true)}</span>
                    <span className={`evt__side evt__side--${d.side}`}>{who(d.side)}</span>
                    <span className="evt__type">
                      {D.row(D.types[d.type], who(d.target))}
                      {d.userAdded ? <span className="tag tag--plain" title={C.tagAddedHelp}>{C.tagAdded}</span>
                        : <span className="tag tag--amber" title={`${D.help[d.type]} ${D.estimateHelp}`}>{D.estimate}</span>}
                      {d.kind === "cumulative" && <span className="tag tag--muted">{D.cumulative}</span>}
                      {d.inferred && <span className="tag tag--muted" title={D.inferredHelp}>{D.inferred}</span>}
                      {d.uncertain && <span className="tag tag--amber">{EVENT_TAG_LABELS.unattributed}</span>}
                      {d.excluded && <span className="tag tag--muted">{EXCLUSION_LABELS.excludedTag}</span>}
                      {d.note && d.userAdded && <span className="evt__note">{d.note}</span>}
                    </span>
                    <span className="evt__conf num" title={D.confidenceTitle}>%{Math.round(d.confidence * 100)}</span>
                  </button>
                  {editing && (undo ? (
                    <button type="button" className="btn btn--sm btn--ghost evt__edit" disabled={editing.disabled}
                            aria-label={C.undoAria(D.types[d.type])} onClick={() => editing.onUndo(undo)}>
                      {C.undo}
                    </button>
                  ) : <span className="evt__edit" aria-hidden="true" />)}
                </li>
              );
            }
            const e = r.e;
            const name = EVENT_LABELS[e.type];
            return (
              <li key={id} className="evtrow">
                <button type="button"
                        className={`evt${e.significant ? " evt--big" : ""}${state}${e.excluded ? " is-excluded" : ""}` +
                          `${e.deleted ? " is-deleted" : ""}`}
                        aria-pressed={onSelect ? id === selectedId : undefined} title={title}
                        onClick={() => seek(e.startS, id)}>
                  <span className="evt__time num">{formatClock(e.startS, true)}</span>
                  <span className={`evt__side evt__side--${e.side ?? "none"}`}>
                    {e.side && names ? names[e.side] : "—"}
                  </span>
                  <span className="evt__type">
                    <span className="evt__name">{name}</span>
                    <StrikeTags e={e} />
                    <CorrectionTags e={e} names={names} />
                    {e.brief && <span className="tag tag--muted" title={EVENT_TAG_LABELS.briefHelp}>{EVENT_TAG_LABELS.brief}</span>}
                    {e.inferred && <span className="tag tag--muted" title={EVENT_TAG_LABELS.inferredHelp}>{EVENT_TAG_LABELS.inferred}</span>}
                    {e.hidden && <span className="tag tag--muted" title={EVENT_TAG_LABELS.hiddenHelp}>{EVENT_TAG_LABELS.hidden}</span>}
                    {e.tags?.map((t) => (
                      <span key={t.label} className={`tag tag--${t.tone}`} title={t.title}>{t.label}</span>
                    ))}
                    {!e.tags && e.significant && <span className="tag tag--amber">{L.possible}</span>}
                    {e.note && <span className="evt__note">{e.note}</span>}
                  </span>
                  <span className="evt__conf num" title={L.confidenceTitle}>%{Math.round(e.confidence * 100)}</span>
                </button>
                {editing && (e.hidden || e.type === "clinch" || e.type === "stance_change" || e.type === "other" ? (
                  <span className="evt__edit" aria-hidden="true" />
                ) : (
                  <button type="button" className="btn btn--sm btn--ghost evt__edit" disabled={editing.disabled}
                          aria-label={C.editAria(name)} onClick={() => editing.onEdit(e.id)}>
                    {C.edit}
                  </button>
                ))}
              </li>
            );
          })}
        </ol>
        </>
      )}
      {foot}
    </section>
  );
}
