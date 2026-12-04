import { useState } from "react";
import type { ReactNode } from "react";
import { api } from "../../api/client";
import type {
  CorrectionList,
  CorrectionRequest,
  EventType,
  FightEvent,
  FighterId,
  GrapplingState,
  Job,
  StrikeOutcome,
  TargetZone,
} from "../../contracts/generated";
import { CORRECTION_LABELS as C, EVENT_LABELS, SIDE_LABEL, STRIKE_LABELS as S } from "../../labels";
import type { Side } from "../../model/analysis";
import {
  ADDABLE_TYPES,
  OWNED_TYPES,
  STRIKE_TYPES,
  addRequest,
  correctionsFor,
  deleteRequest,
  editRequests,
  injuryRequest,
} from "../../model/corrections";
import { formatClock } from "../../player/clock";
import { Button, Dialog } from "../../ui";

export type CorrectionTarget =
  | { mode: "edit"; event: FightEvent }
  | { mode: "add"; frame: number; phase: GrapplingState | null }
  | { mode: "injury"; frame: number };

const OUTCOMES: StrikeOutcome[] = ["landed", "blocked", "missed", "unknown"];
const ZONES: TargetZone[] = ["head", "body", "leg"];
const FIGHTERS: { id: FighterId; side: Side }[] = [{ id: "fighter_a", side: "red" }, { id: "fighter_b", side: "blue" }];

/**
 * One correction dialog for the event list (v2 Bölüm 3.6): change the owner, the outcome and
 * the target zone of an event, mark it as not an event, add a missed event or a visible-injury
 * flag at the playback moment, and undo corrections. Every save returns the updated job; the
 * corrected events, counts and momentum are fetched again by the result screen.
 */
export function CorrectionDialog({ target, jobId, fps, names, corrections, onClose, onJob }: {
  target: CorrectionTarget;
  jobId: string;
  fps: number;
  names: Record<Side, string>;
  corrections: CorrectionList | null;
  onClose: () => void;
  onJob: (job: Job) => void;
}) {
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const at = (frame: number) => formatClock(frame / fps, true);

  const send = async (requests: CorrectionRequest[], undo: string[] = []) => {
    if (requests.length + undo.length === 0) {
      onClose();
      return;
    }
    setBusy(true);
    setProblem(null);
    try {
      let job: Job | null = null;
      for (const id of undo) job = await api.removeCorrection(jobId, id);
      for (const r of requests) job = await api.addCorrection(jobId, r);
      if (job) onJob(job);
      onClose();
    } catch (e) {
      setProblem(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };

  const common = { busy, problem, names, onClose };
  if (target.mode === "edit") {
    return <EditForm {...common} event={target.event} title={C.editTitle(EVENT_LABELS[target.event.type],
                                                                         at(target.event.peak_frame ?? target.event.start_frame))}
                     applied={correctionsFor(corrections, target.event.event_id)} send={send} />;
  }
  if (target.mode === "add") {
    return <AddForm {...common} frame={target.frame} fps={fps} phase={target.phase} title={C.addTitle(at(target.frame))}
                    send={send} />;
  }
  return <InjuryForm {...common} frame={target.frame} title={C.injuryTitle(at(target.frame))} send={send} />;
}

interface FormProps {
  busy: boolean;
  problem: string | null;
  names: Record<Side, string>;
  title: string;
  onClose: () => void;
  send: (requests: CorrectionRequest[], undo?: string[]) => Promise<void>;
}

function FighterSelect({ label, value, onChange, names, help }: {
  label: string; value: FighterId; onChange: (v: FighterId) => void; names: Record<Side, string>; help?: string;
}) {
  return (
    <label className="medit__field" title={help}>
      {label}
      <select value={value} onChange={(e) => onChange(e.target.value as FighterId)}>
        {FIGHTERS.map((f) => <option key={f.id} value={f.id}>{names[f.side]} ({SIDE_LABEL[f.side]})</option>)}
      </select>
    </label>
  );
}

function StrikeFields({ outcome, zone, onOutcome, onZone }: {
  outcome: StrikeOutcome | null; zone: TargetZone | null;
  onOutcome: (v: StrikeOutcome) => void; onZone: (v: TargetZone | null) => void;
}) {
  return (
    <>
      <label className="medit__field">
        {C.outcome}
        <select value={outcome ?? "unknown"} onChange={(e) => onOutcome(e.target.value as StrikeOutcome)}>
          {OUTCOMES.map((o) => <option key={o} value={o}>{S.outcome[o]}</option>)}
        </select>
      </label>
      <label className="medit__field">
        {C.zone}
        <select value={zone ?? ""} onChange={(e) => onZone(e.target.value ? e.target.value as TargetZone : null)}>
          <option value="">{C.zoneUnknown}</option>
          {ZONES.map((z) => <option key={z} value={z}>{S.zone[z]}</option>)}
        </select>
      </label>
    </>
  );
}

function Actions({ busy, onClose, onSave, extra }: {
  busy: boolean; onClose: () => void; onSave: () => void; extra?: ReactNode;
}) {
  return (
    <>
      <Button variant="ghost" onClick={onClose} disabled={busy}>{C.cancel}</Button>
      {extra}
      <Button variant="primary" onClick={onSave} disabled={busy}>{busy ? C.saving : C.save}</Button>
    </>
  );
}

function EditForm({ event: e, applied, busy, problem, names, title, onClose, send }: FormProps & {
  event: FightEvent; applied: ReturnType<typeof correctionsFor>;
}) {
  const owned = OWNED_TYPES.includes(e.type) && e.actor !== null;
  const strike = STRIKE_TYPES.has(e.type);
  const [actor, setActor] = useState<FighterId>(e.actor ?? "fighter_a");
  const [outcome, setOutcome] = useState<StrikeOutcome | null>(e.outcome);
  const [zone, setZone] = useState<TargetZone | null>(e.target_zone);
  const edits = e.deleted || e.user_added ? [] : editRequests(e, owned ? actor : null, outcome, zone);
  const canDelete = !e.deleted && !e.user_added;
  return (
    <Dialog open onClose={onClose} title={title} actions={
      <Actions busy={busy} onClose={onClose} onSave={() => void send(edits)}
               extra={canDelete && (
                 <Button variant="secondary" className="btn--warn" disabled={busy} title={C.deleteHelp}
                         onClick={() => void send([deleteRequest(e)])}>{C.deleteEvent}</Button>
               )} />
    }>
      <p className="medit__help">{C.intro}</p>
      {!e.deleted && !e.user_added && (owned || strike) && (
        <div className="medit__grid">
          {owned && <FighterSelect label={C.owner} value={actor} onChange={setActor} names={names} help={C.ownerHelp} />}
          {strike && <StrikeFields outcome={outcome} zone={zone} onOutcome={setOutcome} onZone={setZone} />}
        </div>
      )}
      {applied.length > 0 && (
        <div className="cfix">
          <h3 className="cfix__title">{C.applied}</h3>
          <ul className="cfix__list">
            {applied.map((c) => (
              <li key={c.correction.correction_id}>
                <span>{C.kinds[c.correction.kind]}</span>
                <Button size="sm" variant="ghost" disabled={busy}
                        aria-label={C.undoAria(C.kinds[c.correction.kind])}
                        onClick={() => void send([], [c.correction.correction_id])}>{C.undo}</Button>
              </li>
            ))}
          </ul>
        </div>
      )}
      {problem && <p className="inline-warn" role="alert">{problem}</p>}
    </Dialog>
  );
}

function AddForm({ frame, fps, phase, busy, problem, names, title, onClose, send }: FormProps & {
  frame: number; fps: number; phase: GrapplingState | null;
}) {
  const [type, setType] = useState<EventType>("punch");
  const [actor, setActor] = useState<FighterId>("fighter_a");
  const [outcome, setOutcome] = useState<StrikeOutcome | null>("landed");
  const [zone, setZone] = useState<TargetZone | null>("head");
  // significant: every strike at distance; in the clinch and on the ground only power strikes (the user decides)
  const [significant, setSignificant] = useState(phase === null || phase === "distance");
  const [seconds, setSeconds] = useState(5);
  const [note, setNote] = useState("");
  const strike = STRIKE_TYPES.has(type);
  const request = () => addRequest(type, actor, frame, {
    outcome, zone, significant, note,
    endFrame: type === "ground_control" ? frame + Math.max(1, Math.round(seconds * fps)) - 1 : null,
  });
  return (
    <Dialog open onClose={onClose} title={title}
            actions={<Actions busy={busy} onClose={onClose} onSave={() => void send([request()])} />}>
      <p className="medit__help">{C.addIntro}</p>
      <div className="medit__grid">
        <label className="medit__field">
          {C.type}
          <select value={type} onChange={(e) => setType(e.target.value as EventType)}>
            {ADDABLE_TYPES.map((t) => <option key={t} value={t}>{EVENT_LABELS[t]}</option>)}
          </select>
        </label>
        <FighterSelect label={type === "knockdown" ? C.whoKnockdown : C.who} value={actor} onChange={setActor} names={names} />
        {strike && <StrikeFields outcome={outcome} zone={zone} onOutcome={setOutcome} onZone={setZone} />}
        {strike && (
          <label className="medit__check">
            <input type="checkbox" checked={significant} onChange={(e) => setSignificant(e.target.checked)} />
            {C.significant}
          </label>
        )}
        {type === "ground_control" && (
          <label className="medit__field">
            {C.duration}
            <input type="number" min={1} max={600} step={1} value={seconds}
                   onChange={(e) => setSeconds(Math.max(1, Number(e.target.value) || 1))} />
          </label>
        )}
        <label className="medit__field medit__field--wide">
          {C.note}
          <input type="text" maxLength={200} value={note} onChange={(e) => setNote(e.target.value)} />
        </label>
      </div>
      {problem && <p className="inline-warn" role="alert">{problem}</p>}
    </Dialog>
  );
}

function InjuryForm({ frame, busy, problem, names, title, onClose, send }: FormProps & { frame: number }) {
  const [target, setTarget] = useState<FighterId>("fighter_a");
  const [note, setNote] = useState("");
  return (
    <Dialog open onClose={onClose} title={title}
            actions={<Actions busy={busy} onClose={onClose} onSave={() => void send([injuryRequest(target, frame, note)])} />}>
      <p className="medit__help">{C.injuryIntro}</p>
      <div className="medit__grid">
        <FighterSelect label={C.injured} value={target} onChange={setTarget} names={names} />
        <label className="medit__field medit__field--wide">
          {C.note}
          <input type="text" maxLength={200} value={note} onChange={(e) => setNote(e.target.value)} />
        </label>
      </div>
      {problem && <p className="inline-warn" role="alert">{problem}</p>}
    </Dialog>
  );
}
