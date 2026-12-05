import { useEffect, useRef, useState } from "react";
import type { Job, JudgingResult, MatchEnding } from "../../contracts/generated";
import { api } from "../../api/client";
import { JUDGING_LABELS as J, SUMMARY_LABELS as S } from "../../labels";
import type { CornerNames } from "../../labels";
import { asksToConfirm, roundCell } from "../../model/judging";
import type { Clock } from "../../player/clock";
import { MatchSettings } from "../match/MatchSettings";
import { editsOf, removeRound, revertToAuto } from "../match/roundEdit";
import { Level, Outcome, Suggestion } from "./judgingParts";
import type { EvidenceIndex } from "./judgingParts";
import { MatchEditor, withEnding } from "./MatchEditor";

/** What a round's line says in the summary: the panel's score or why there is none. */
function RoundLine({ r, names, demo }: { r: JudgingResult["rounds"][number]; names: CornerNames; demo: boolean }) {
  const cell = roundCell(r);
  const panel = cell.kind === "score" ? `${cell.winner ? names[cell.winner] : J.even} ${cell.red}-${cell.blue}`
    : cell.kind === "unmeasured" ? J.unmeasured
      : cell.kind === "split" ? J.split : `${J.notScored} (${J.notScoredWhy[cell.why]})`;
  return (
    <li className={`sround${cell.kind === "score" && cell.winner ? ` sround--${cell.winner}` : ""}`}>
      <strong className="sround__n">{S.roundLine(r.index)}</strong>
      <span className="sround__panel num">{panel}</span>
      {r.decided_by && cell.kind !== "not_scored" && <span className="sround__by">{J.decidedBy[r.decided_by]}</span>}
      {r.confidence && <Level level={r.confidence.level} p={r.confidence.p_result} demo={demo} />}
    </li>
  );
}

/**
 * "Özet": the match result and why (an AI estimate, or the Demo's hand-written cards), the finish
 * found in the recording to confirm, one line per round, and "Maç bilgileri" (bout format, round
 * boundaries, how the bout ended, point deductions) for a real analysis.
 */
export function SummaryTab({ result, problem, names, index, clock, demo, frame, editing, focusSettings = 0,
                             onSettingsShown }: {
  result: JudgingResult | null;
  problem: string | null;
  names: CornerNames;
  index: EvidenceIndex;
  clock: Clock;
  demo: boolean;
  frame: number;
  /** A real analysis: its match details can be edited here. */
  editing?: { job: Job; onJob: (job: Job) => void; onSaved: () => void };
  /** Above 0: show "Maç bilgileri" (e.g. "Raunt sınırlarını gir"); onSettingsShown resets it. */
  focusSettings?: number;
  onSettingsShown?: () => void;
}) {
  const [busy, setBusy] = useState(false);
  const [settingsProblem, setSettingsProblem] = useState<string | null>(null);
  const [prefill, setPrefill] = useState<{ ending: MatchEnding; n: number } | null>(null);
  const settingsRef = useRef<HTMLDivElement>(null);
  const editorRef = useRef<HTMLDivElement>(null);
  const job = editing?.job ?? null;
  const reveal = (el: HTMLElement | null) => {
    el?.scrollIntoView({ block: "start", behavior: "smooth" });
    el?.focus({ preventScroll: true });
  };
  useEffect(() => {
    if (focusSettings <= 0) return;
    reveal(settingsRef.current);
    onSettingsShown?.();  // once: coming back to the tab later does not scroll again
  }, [focusSettings, onSettingsShown]);
  const saveJob = (p: Promise<Job>) => {
    if (!editing) return;
    setBusy(true);
    setSettingsProblem(null);
    p.then((updated) => { editing.onJob(updated); editing.onSaved(); },
           (e: unknown) => setSettingsProblem(e instanceof Error ? e.message : String(e)))
      .finally(() => setBusy(false));
  };
  const suggestion = result && job && asksToConfirm(job.match?.ending, result.finish_suggestion)
    ? result.finish_suggestion : null;

  return (
    <section className="summary" aria-label={S.region}>
      {problem && <p className="inline-warn">{problem}</p>}
      {job && job.rounds.length === 0 && (
        <div className="jnorounds" role="status">
          <span>{J.noRounds}</span>
          <button type="button" className="btn btn--sm" onClick={() => reveal(settingsRef.current)}>{J.noRoundsAction}</button>
        </div>
      )}
      {!result ? <p className="xpanel__empty">{problem ? J.failed : demo ? S.noResult : J.loading}</p> : (
        <div className="summary__top">
          <Outcome result={result} names={names} index={index} clock={clock} demo={demo} suggestion={suggestion && job && (
            <Suggestion key={`${suggestion.round}-${suggestion.time_s}-${suggestion.method}`} s={suggestion} names={names}
                        busy={busy}
                        onConfirm={(ending) => saveJob(api.setMatch(job.job_id, withEnding(job.match ?? null, ending)))}
                        onCorrect={(ending) => {
                          setPrefill((p) => ({ ending, n: (p?.n ?? 0) + 1 }));
                          reveal(editorRef.current);
                        }} />
          )} />
          <div className="summary__rounds">
            <h3 className="summary__title">{S.rounds}</h3>
            <ul className="srounds">{result.rounds.map((r) => <RoundLine key={r.index} r={r} names={names} demo={demo} />)}</ul>
          </div>
        </div>
      )}
      {job && editing && (
        <>
          <div ref={settingsRef} tabIndex={-1} className="jpanel__anchor">
            <MatchSettings bout={job.bout} rounds={job.rounds} broadcast={job.outputs.broadcast ?? null}
                           roundNotes={job.round_notes} headingLevel={3} busy={busy} problem={settingsProblem}
                           onBout={(b) => saveJob(api.setBout(job.job_id, { ...b, names: null }))}
                           actions={{
                             onSeek: (r) => clock.seek((r.start_frame + 0.5) / job.outputs.analysis_video!.video.fps),
                             onRemove: (r) => saveJob(api.setRounds(job.job_id, removeRound(editsOf(job.match), r.index,
                                                                                            job.outputs.broadcast?.rounds ?? []))),
                             canRevert: (r) => r.source === "manual"
                               && (job.outputs.broadcast?.rounds ?? []).some((a) => a.index === r.index),
                             onRevert: (r) => saveJob(api.setRounds(job.job_id, revertToAuto(editsOf(job.match), r.index))),
                           }}
                           restore={{
                             numbers: editsOf(job.match).cleared_rounds.filter((n) => !job.rounds.some((r) => r.index === n)),
                             onRestore: (n) => saveJob(api.setRounds(job.job_id, revertToAuto(editsOf(job.match), n))),
                           }} />
          </div>
          <div ref={editorRef} tabIndex={-1} className="jpanel__anchor">
            <MatchEditor jobId={job.job_id} saved={job.match ?? null} scheduled={job.bout.scheduled_rounds} frame={frame}
                         fps={job.outputs.analysis_video!.video.fps} frameCount={job.outputs.analysis_video!.video.frame_count}
                         names={names} prefill={prefill}
                         onSaved={(updated) => { editing.onJob(updated); editing.onSaved(); }} />
          </div>
        </>
      )}
    </section>
  );
}
