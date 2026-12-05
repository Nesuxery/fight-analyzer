import { useEffect, useId, useRef, useState } from "react";
import type { JudgingResult } from "../../contracts/generated";
import { DECISION_LABELS as D, JUDGING_LABELS as J, VERDICT_LABELS as V } from "../../labels";
import type { CornerNames } from "../../labels";
import { percent, roundClock } from "../../model/judging";
import { verdictOf } from "../../model/verdict";
import type { Verdict } from "../../model/verdict";
import { outcomeTitle } from "./outcomeText";

const COUNT_MS = 600;
const reducedMotion = () =>
  typeof window !== "undefined" && (window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false);

/** The scores count up from zero (not with a reduced-motion preference: they are there at once). */
function useCountUp(values: readonly number[]): number[] {
  const key = values.join(",");
  const [shown, setShown] = useState<number[]>(() => (reducedMotion() ? [...values] : values.map(() => 0)));
  useEffect(() => {
    const target = key === "" ? [] : key.split(",").map(Number);
    if (reducedMotion()) {
      setShown(target);
      return;
    }
    let raf = 0;
    const t0 = performance.now();
    const step = (now: number) => {
      const k = Math.min(1, (now - t0) / COUNT_MS);
      const eased = 1 - (1 - k) ** 3;
      setShown(target.map((v) => Math.round(v * eased)));
      if (k < 1) raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [key]);
  return shown;
}

/** The method and the moment under the name. */
function methodLine(v: Verdict, result: JudgingResult): string | null {
  const o = result.outcome;
  const type = o.decision_type ? J.decisionTypes[o.decision_type] : null;
  const at = o.round ? V.at(o.round, o.time_s === null ? null : roundClock(o.time_s)) : null;
  switch (v.kind) {
    case "finish":
      return [o.method ? J.stopMethod[o.method] : null, at].filter(Boolean).join(" · ") || null;
    case "finish_suggested": {
      const s = result.finish_suggestion;
      return D.suggested(o.round ?? s?.round ?? 0, roundClock(o.time_s), s ? J.suggestedMethod[s.method] : J.suggestedMethod.unknown)
        + ` — ${D.awaiting}`;
    }
    case "decision":
      return type;
    case "technical_decision":
      return [V.technical, type].filter(Boolean).join(" · ");
    case "dq":
      return [V.dq, at].filter(Boolean).join(" · ");
    case "no_contest":
      return at;
    default:
      return null;
  }
}

/**
 * The decision card over the video (v2 Bölüm 5.4), opened when the video ends or when the playback
 * reaches a confirmed stoppage: the winner (a thin line in his corner's colour, "KAZANAN", the
 * name) with the method and the time, the three judges' totals counting up (a stoppage: the finish,
 * and the cards only up to the round before it), why, the confidence, and "AI tahmini — resmi sonuç
 * değildir". A draw, a no contest, an incomplete recording, a withheld result and a finish not
 * confirmed yet get a neutral card without the badge. White in both themes, like the video layer
 * it sits on; Esc, "Kapat" or a click beside it closes it.
 */
export function DecisionCard({ result, names, demo, onClose, onReview, onReplay, onExport, onConfirm }: {
  result: JudgingResult;
  names: CornerNames;
  demo: boolean;
  onClose: () => void;
  onReview: () => void;
  onReplay: () => void;
  /** The export tab (not in the Demo). */
  onExport?: () => void;
  /** Confirming a finish found in the recording ("Özet" tab). */
  onConfirm?: () => void;
}) {
  const v = verdictOf(result);
  const o = result.outcome;
  const titleId = useId();
  const kickerId = useId();
  const card = useRef<HTMLDivElement>(null);
  const counts = useCountUp(v.totals.flatMap((t) => [t.red, t.blue]));
  useEffect(() => {
    // the card takes the focus and gives it back when it closes; not from a field being typed in
    // (it opens by itself when the playback reaches the result's moment)
    const before = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    if (before && (before.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(before.tagName))) return;
    card.current?.focus({ preventScroll: true });
    return () => before?.focus({ preventScroll: true });
  }, []);

  const winnerName = v.winner ? names[v.winner] : null;
  const title = winnerName ?? (v.draw ? V.draw : v.kind === "no_contest" ? V.noContest
    : v.kind === "finish_suggested" ? V.suggestion : outcomeTitle(o, result.finish_suggestion, names));
  const long = !winnerName && !v.draw && v.kind !== "no_contest" && v.kind !== "finish_suggested";
  const method = methodLine(v, result);
  const why = v.kind === "finish_suggested" ? [] : o.summary_reasons.slice(0, 3);
  const tone = v.winner ?? "neutral";

  return (
    <div className="stage__verdict-veil" onClick={onClose}>
      <div ref={card} className={`stage__verdict stage__verdict--${tone}`} role="dialog" aria-modal="false"
           aria-labelledby={`${kickerId} ${titleId}`} tabIndex={-1}
           onClick={(e) => e.stopPropagation()}
           onKeyDown={(e) => {
             if (e.key !== "Escape") return;
             e.preventDefault();
             e.stopPropagation();
             onClose();
           }}>
        <button type="button" className="stage__verdict-close" aria-label={V.closeAria} title={V.closeAria}
                onClick={onClose}>×</button>
        <p id={kickerId} className="stage__verdict-kicker">
          {v.winner && <span className={`stage__verdict-dot stage__verdict-dot--${v.winner}`} aria-hidden="true" />}
          {v.winner ? V.kicker : V.result}
        </p>
        <h2 id={titleId} className={`stage__verdict-title display${long ? " stage__verdict-title--long" : ""}`}>{title}</h2>
        {method && <p className="stage__verdict-method">{method}</p>}
        {v.totals.length > 0 && (
          <div className="stage__verdict-cards">
            <p className="stage__verdict-sub">{v.through ? V.cardsThrough(v.through) : V.cards}</p>
            <ul className="stage__verdict-totals num">
              {v.totals.map((t, k) => (
                <li key={t.id}>
                  <span className="stage__verdict-judge">{t.id}</span>
                  {counts[2 * k] ?? t.red}-{counts[2 * k + 1] ?? t.blue}
                </li>
              ))}
            </ul>
          </div>
        )}
        {why.length > 0 && (
          <div className="stage__verdict-why">
            <p className="stage__verdict-sub">{v.winner ? V.why : V.whyNeutral}</p>
            {why.map((r, k) => <p key={k}>{J.reason(r, names)}</p>)}
          </div>
        )}
        <p className="stage__verdict-meta">
          {o.confidence && <span>{V.confidence(J.levels[o.confidence.level], percent(o.confidence.p_result))}</span>}
          <span>{demo ? V.demo : V.estimate}</span>
        </p>
        <div className="stage__verdict-actions">
          {v.kind === "finish_suggested" && onConfirm && (
            <button type="button" className="stage__verdict-btn stage__verdict-btn--main" onClick={onConfirm}>{V.confirm}</button>
          )}
          <button type="button" className={`stage__verdict-btn${v.kind === "finish_suggested" && onConfirm ? "" : " stage__verdict-btn--main"}`}
                  onClick={onReview}>{V.review}</button>
          <button type="button" className="stage__verdict-btn" title={V.replayTitle(v.stop !== null)} onClick={onReplay}>
            {V.replay}
          </button>
          {onExport && <button type="button" className="stage__verdict-btn" onClick={onExport}>{V.export}</button>}
        </div>
      </div>
    </div>
  );
}
