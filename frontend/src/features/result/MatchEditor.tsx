import { useState } from "react";
import { api } from "../../api/client";
import type { FighterId, FinishMethod, Job, MatchEnding, MatchSetup, PointDeduction } from "../../contracts/generated";
import { MATCH_EDITOR_LABELS as L, REVEAL_LABELS } from "../../labels";
import { baseSetup, draftOf, rebase } from "../../model/matchDraft";
import type { MatchDraft } from "../../model/matchDraft";

export const FINISH_LABELS: Record<FinishMethod, string> = L.finish;
const FINISHES = new Set<FinishMethod>(["ko_tko", "ko", "tko", "submission", "disqualification", "referee_stoppage"]);
/** Endings stopped in a round: its round and time are asked (a winner only for finishes). */
const STOPPED = new Set<FinishMethod>([...FINISHES, "accidental_foul", "no_contest"]);

/**
 * "Maç bilgileri": how the bout ended and point deductions (official information the video cannot
 * give; saved with the button). Round count, length and boundaries are edited in "Maç ayarları"
 * and on the timeline (user decision, 5 Dec 2026: no round marking here any more; the stored marks
 * stay as they are). A finish suggestion the user wants to correct ("Düzelt") is put into the form
 * with `prefill` (a new `n` each time).
 */
export function MatchEditor({ jobId, saved, scheduled, roundLength, names, onSaved, prefill = null, endingHidden = false }: {
  jobId: string;
  saved: MatchSetup | null;
  scheduled: number;
  roundLength: number;
  names: Record<"red" | "blue", string>;
  /** "Sonucu gizle": the entered ending tells the result; the deductions stay editable. */
  endingHidden?: boolean;
  onSaved: (job: Job) => void;
  prefill?: { ending: MatchEnding; n: number } | null;
}) {
  const [draft, setDraft] = useState<MatchDraft>(draftOf(saved));
  const [conflict, setConflict] = useState(false);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  // The job is polled: the draft follows only when the stored ending/deductions really change, and
  // then only in the fields the user has not edited (a deduction added from the round card, an ending
  // applied from the official result keep an unsaved edit here; a clash is said).
  const savedKey = JSON.stringify(draftOf(saved));
  const [base, setBase] = useState(savedKey);
  if (savedKey !== base) {
    const next = rebase(JSON.parse(base) as MatchDraft, draftOf(saved), draft);
    setBase(savedKey);
    setDraft(next.draft);
    setConflict(next.conflict);
  }
  const [prefilled, setPrefilled] = useState(0);
  if (prefill && prefill.n !== prefilled) {
    setPrefilled(prefill.n);
    setDraft((d) => ({ ...d, ending: prefill.ending }));
  }
  const fighterName = (id: FighterId) => (id === "fighter_a" ? names.red : names.blue);
  const dirty = JSON.stringify(draft) !== savedKey;
  const missingRound = draft.ending.method === "accidental_foul" && draft.ending.round === null;
  const missingWinner = FINISHES.has(draft.ending.method) && draft.ending.winner === null;
  const roundNumbers = Array.from({ length: scheduled }, (_, k) => k + 1);

  const run = (p: Promise<Job>) => {
    setConflict(false);
    setBusy(true);
    setProblem(null);
    p.then(onSaved, (e: unknown) => setProblem(e instanceof Error ? e.message : String(e)))
      .finally(() => setBusy(false));
  };
  const save = () => run(api.setMatch(jobId, { ...baseSetup(saved, { scheduled_rounds: scheduled, round_length_s: roundLength }),
                                              ...draft }));
  const ending = draft.ending;
  const setEnding = (patch: Partial<MatchSetup["ending"]>) => setDraft((d) => {
    const next = { ...d.ending, ...patch };
    if (!FINISHES.has(next.method)) next.winner = null;
    if (!STOPPED.has(next.method)) {
      next.round = null;
      next.time_s = null;
    }
    return { ...d, ending: next };
  });
  const addDeduction = () => setDraft((d) => ({
    ...d, deductions: [...d.deductions, { round: 1, fighter_id: "fighter_a", points: 1, note: null }],
  }));
  const setDeduction = (i: number, patch: Partial<PointDeduction>) => setDraft((d) => ({
    ...d, deductions: d.deductions.map((x, k) => (k === i ? { ...x, ...patch } : x)),
  }));
  return (
    <section className="medit" aria-label={L.region}>
      <header className="medit__head">
        <h3 className="medit__title">{L.title} <span className="tag tag--muted">{L.userInput}</span></h3>
        <p className="medit__help">{L.help}</p>
      </header>

      {endingHidden ? <p className="medit__help">{REVEAL_LABELS.ending}</p> : (
      <div className="medit__grid">
        <label className="medit__field">
          {L.ending}
          <select value={ending.method} onChange={(e) => setEnding({ method: e.target.value as FinishMethod })}>
            {(Object.keys(FINISH_LABELS) as FinishMethod[]).map((m) => <option key={m} value={m}>{FINISH_LABELS[m]}</option>)}
          </select>
        </label>
        {STOPPED.has(ending.method) && (
          <>
            {FINISHES.has(ending.method) && (
              <label className="medit__field">
                {L.winner}
                <select value={ending.winner ?? ""}
                        onChange={(e) => setEnding({ winner: e.target.value ? e.target.value as FighterId : null })}>
                  {ending.winner === null && <option value="">{L.pickWinner}</option>}
                  <option value="fighter_a">{names.red}</option>
                  <option value="fighter_b">{names.blue}</option>
                </select>
              </label>
            )}
            <label className="medit__field">
              {L.endRound}
              <select value={ending.round ?? ""} onChange={(e) => setEnding({ round: e.target.value ? Number(e.target.value) : null })}>
                <option value="">—</option>
                {roundNumbers.map((n) => <option key={n} value={n}>{n}</option>)}
              </select>
            </label>
            <label className="medit__field">
              {L.endTime}
              <input key={String(ending.time_s)} type="text" inputMode="numeric" placeholder="3:32" defaultValue={ending.time_s != null
                ? `${Math.floor(ending.time_s / 60)}:${String(Math.floor(ending.time_s % 60)).padStart(2, "0")}` : ""}
                     onBlur={(e) => {
                       const m = /^(\d{1,2}):(\d{2})$/.exec(e.target.value.trim());
                       setEnding({ time_s: m ? Number(m[1]) * 60 + Number(m[2]) : null });
                     }} />
            </label>
          </>
        )}
      </div>
      )}
      {!endingHidden && ending.method === "accidental_foul" && <p className="medit__help">{L.foulHelp}</p>}
      {prefill && prefill.n === prefilled && dirty && <p className="medit__note" role="status">{L.prefilled}</p>}

      <div className="medit__deds">
        <span className="medit__sub">{L.deductions}</span>
        {draft.deductions.length === 0 && <span className="medit__none">{L.noDeductions}</span>}
        {draft.deductions.map((d, i) => (
          <div key={i} className="medit__ded">
            <select value={d.round} onChange={(e) => setDeduction(i, { round: Number(e.target.value) })} aria-label={L.deductionRound}>
              {roundNumbers.map((n) => <option key={n} value={n}>R{n}</option>)}
            </select>
            <select value={d.fighter_id} onChange={(e) => setDeduction(i, { fighter_id: e.target.value as FighterId })}
                    aria-label={L.deductionFighter}>
              <option value="fighter_a">{fighterName("fighter_a")}</option>
              <option value="fighter_b">{fighterName("fighter_b")}</option>
            </select>
            <select value={d.points} onChange={(e) => setDeduction(i, { points: Number(e.target.value) })} aria-label={L.deductionPoints}>
              <option value={1}>−1</option>
              <option value={2}>−2</option>
            </select>
            <button type="button" className="excl__remove" aria-label={L.removeDeduction}
                    onClick={() => setDraft((x) => ({ ...x, deductions: x.deductions.filter((_, k) => k !== i) }))}>×</button>
          </div>
        ))}
        <button type="button" className="btn btn--sm btn--ghost" onClick={addDeduction}>{L.addDeduction}</button>
      </div>

      <div className="medit__actions">
        <button type="button" className="btn btn--primary btn--sm" disabled={!dirty || busy || missingRound || missingWinner} onClick={save}>
          {busy ? L.saving : L.save}
        </button>
        {dirty && <button type="button" className="btn btn--ghost btn--sm" onClick={() => { setDraft(draftOf(saved)); setConflict(false); }}>{L.cancel}</button>}
      </div>
      {conflict && dirty && <p className="medit__note" role="status">{L.changedElsewhere}</p>}
      {missingRound && <p className="inline-warn">{L.foulRoundNeeded}</p>}
      {missingWinner && <p className="inline-warn">{L.winnerNeeded}</p>}
      {problem && <p className="inline-warn">{problem}</p>}
    </section>
  );
}
