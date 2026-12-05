import { useState } from "react";
import { DEMO_LABELS, JUDGING_LABELS as J, RESULT_LABELS, SIDE_LABEL, STRIP_LABELS as L, UI_LABELS } from "../../labels";
import type { CornerNames } from "../../labels";
import type { Side } from "../../model/analysis";
import type { StripCell, StripTotal } from "../../model/strip";
import { scoreText } from "../../model/strip";
import { IconEdit, IconSwap, IconTarget } from "../../ui/icons";
import { EstimateTag } from "./judgingParts";
import type { FighterActions } from "./types";

const H = RESULT_LABELS.header;
const MAX_NAME = 40;

function Name({ side, name, onRename }: { side: Side; name: string; onRename?: (side: Side, name: string) => void }) {
  const [draft, setDraft] = useState<string | null>(null);
  const save = () => {
    const value = draft?.trim();
    if (value && onRename) onRename(side, value);
    setDraft(null);
  };
  return (
    <div className={`strip__name strip__name--${side}`}>
      <span className={`strip__corner strip__corner--${side}`} aria-hidden="true" />
      {draft === null ? (
        <>
          <span className="strip__who">
            <span className="strip__side">{H.corner(SIDE_LABEL[side])}</span>
            <span className="strip__fighter display" title={name}>{name}</span>
          </span>
          {onRename && (
            <button type="button" className="btn btn--icon btn--quiet" onClick={() => setDraft(name)}
                    aria-label={H.rename(SIDE_LABEL[side])} title={H.renameTitle}>
              <IconEdit size={16} />
            </button>
          )}
        </>
      ) : (
        <input className="strip__input display" value={draft} maxLength={MAX_NAME} autoFocus
               aria-label={H.nameInput(SIDE_LABEL[side])}
               onChange={(e) => setDraft(e.target.value)} onBlur={save}
               onKeyDown={(e) => {
                 if (e.key === "Enter") save();
                 if (e.key === "Escape") setDraft(null);
               }} />
      )}
    </div>
  );
}

function cellText(cell: StripCell, names: CornerNames): string {
  switch (cell.kind) {
    case "score":
      return cell.winner ? L.winner(names[cell.winner]) : J.even;
    case "unmeasured":
      return J.unmeasured;
    case "split":
      return J.split;
    case "not_scored":
      return `${J.notScored} (${J.notScoredWhy[cell.why]})`;
    case "not_fought":
      return L.notFought;
    case "pending":
      return L.loading;
  }
}

function Cell({ cell, names, current, onRound }: {
  cell: StripCell;
  names: CornerNames;
  current: boolean;
  onRound?: (index: number) => void;
}) {
  const judges = "judges" in cell ? cell.judges : [];
  const winner = cell.kind === "score" || cell.kind === "unmeasured" ? cell.winner : null;
  const scores = judges.map((j) => scoreText(j) ?? UI_LABELS.noValue);
  const title = L.cellTitle(cell.index, judges.map((j, k) => `${j.id} ${scores[k]}`).join(", ") || UI_LABELS.noValue,
                            cellText(cell, names)) + (current ? ` · ${L.current}` : "");
  const body = (
    <>
      <span className="strip__r">
        {L.round(cell.index)}
        {winner && <span className={`strip__dot strip__dot--${winner}`} aria-hidden="true" />}
      </span>
      {judges.length > 0 ? (
        <span className={`strip__scores num${cell.kind === "unmeasured" ? " is-unsure" : ""}`}>
          {scores.map((s, k) => <span key={k}>{s}</span>)}
        </span>
      ) : <span className="strip__none">{cell.kind === "pending" ? "…" : UI_LABELS.noValue}</span>}
      {cell.kind === "unmeasured" && <span className="strip__flag">{J.unmeasured}</span>}
      <span className="sr-only">{title}</span>
    </>
  );
  const cls = `strip__cell strip__cell--${cell.kind}${current ? " is-current" : ""}`;
  return (
    <li className="strip__item">
      {onRound && cell.kind !== "not_fought" && cell.kind !== "pending" ? (
        <button type="button" className={cls} title={`${title} · ${L.seekRound(cell.index)}`} aria-current={current || undefined}
                onClick={() => onRound(cell.index)}>
          {body}
        </button>
      ) : <span className={cls} title={title} aria-current={current || undefined}>{body}</span>}
    </li>
  );
}

/**
 * The score strip on top of the result screen (v2 Bölüm 5.1): the red corner on the left, the
 * blue corner on the right, a column per scheduled round with the three virtual judges' scores
 * and the round winner's dot, and the judges' totals at the right end. An AI estimate (or the
 * Demo's hand-written cards, "Demo verisi"); never an official result.
 */
export function ScoreStrip({ names, cells, totals, current, demo, status, actions, onRound }: {
  names: CornerNames;
  cells: StripCell[];
  totals: { totals: StripTotal[]; through: number | null };
  /** The round being played. */
  current: number | null;
  demo: boolean;
  /** Loading or failed: shown instead of the cards' state. */
  status?: string | null;
  actions: FighterActions;
  /** Goes to the start of a round. */
  onRound?: (index: number) => void;
}) {
  return (
    <section className="strip on-ink" aria-label={L.region}>
      <Name side="red" name={names.red} onRename={actions.onRename} />
      <ol className="strip__rounds" aria-label={L.title}>
        {cells.map((c) => <Cell key={c.index} cell={c} names={names} current={current === c.index} onRound={onRound} />)}
      </ol>
      <Name side="blue" name={names.blue} onRename={actions.onRename} />
      <div className="strip__total" title={L.totalsTitle(totals.through)}>
        <span className="strip__r">{L.total}{totals.through ? <small> {L.round(totals.through)}</small> : null}</span>
        {totals.totals.length > 0 ? (
          <span className="strip__scores num">
            {totals.totals.map((t) => <span key={t.id}>{t.red}-{t.blue}</span>)}
          </span>
        ) : <span className="strip__none">{UI_LABELS.noValue}</span>}
      </div>
      <div className="strip__foot">
        <EstimateTag demo={demo} />
        <span className="strip__note">{status ?? (demo ? DEMO_LABELS.dataHelp : L.estimateHelp)}</span>
        <span className="strip__actions" role="group" aria-label={L.actions}>
          <button type="button" className="btn btn--ghost btn--sm" onClick={actions.onSwap} disabled={!actions.onSwap}>
            <IconSwap size={16} /> {H.swap}
          </button>
          <button type="button" className="btn btn--ghost btn--sm" onClick={actions.onReselect} disabled={!actions.onReselect}>
            <IconTarget size={16} /> {H.reselect}
          </button>
        </span>
      </div>
    </section>
  );
}
