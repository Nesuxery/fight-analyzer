import { useState } from "react";
import { api } from "../../api/client";
import type { FighterId, Job } from "../../contracts/generated";
import { DEDUCTION_LABELS as L, SIDE_LABEL } from "../../labels";
import type { CornerNames } from "../../labels";
import { withDeduction } from "../../model/matchDraft";
import { Button, Dialog } from "../../ui";

/** The most deductions the match details hold (MatchSetup.deductions). */
export const MAX_DEDUCTIONS = 20;

/**
 * "Kesinti ekle" from the round card (v2 Bölüm 5.6): the fighter, the points and a note; the round is
 * the one being played (it can be changed). Saved into the match details, like the deductions of
 * "Maç bilgileri"; the AI cards and the user's own card take it off.
 */
export function DeductionDialog({ job, round, names, onClose, onJob }: {
  job: Job;
  round: number;
  names: CornerNames;
  onClose: () => void;
  onJob: (job: Job) => void;
}) {
  const [n, setN] = useState(round);
  const [fighter, setFighter] = useState<FighterId>("fighter_a");
  const [points, setPoints] = useState(1);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const full = (job.match?.deductions.length ?? 0) >= MAX_DEDUCTIONS;
  const save = () => {
    setBusy(true);
    setProblem(null);
    api.setMatch(job.job_id, withDeduction(job.match, { round: n, fighter_id: fighter, points, note: note.trim() || null },
                                           job.bout))
      .then((updated) => {
        onJob(updated);
        onClose();
      }, (e: unknown) => setProblem(e instanceof Error ? e.message : String(e)))
      .finally(() => setBusy(false));
  };
  return (
    <Dialog open onClose={onClose} title={L.title(n)}
            actions={
              <>
                <Button variant="ghost" onClick={onClose}>{L.cancel}</Button>
                <Button variant="primary" disabled={busy || full} onClick={save}>{busy ? L.saving : L.save}</Button>
              </>
            }>
      <p className="medit__help">{L.intro}</p>
      <div className="medit__grid">
        <label className="medit__field">
          {L.round}
          <select value={n} onChange={(e) => setN(Number(e.target.value))}>
            {Array.from({ length: job.bout.scheduled_rounds }, (_, k) => k + 1).map((x) => (
              <option key={x} value={x}>R{x}</option>
            ))}
          </select>
        </label>
        <label className="medit__field">
          {L.fighter}
          <select value={fighter} onChange={(e) => setFighter(e.target.value as FighterId)}>
            <option value="fighter_a">{names.red} ({SIDE_LABEL.red})</option>
            <option value="fighter_b">{names.blue} ({SIDE_LABEL.blue})</option>
          </select>
        </label>
        <label className="medit__field">
          {L.points}
          <select value={points} onChange={(e) => setPoints(Number(e.target.value))}>
            <option value={1}>−1</option>
            <option value={2}>−2</option>
          </select>
        </label>
        <label className="medit__field medit__field--wide">
          {L.note}
          <input type="text" maxLength={80} value={note} placeholder={L.notePlaceholder}
                 onChange={(e) => setNote(e.target.value)} />
        </label>
      </div>
      {full && <p className="inline-warn">{L.full}</p>}
      {problem && <p className="inline-warn" role="alert">{problem}</p>}
    </Dialog>
  );
}
