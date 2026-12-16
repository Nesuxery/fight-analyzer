import { useId, useState } from "react";
import { api } from "../../api/client";
import type {
  DecisionType, FighterId, FinishMethod, Job, JudgingResult, OfficialResult,
} from "../../contracts/generated";
import { JUDGING_LABELS as J, OFFICIAL_LABELS as L, REVEAL_LABELS } from "../../labels";
import type { CornerNames } from "../../labels";
import { roundClock } from "../../model/judging";
import {
  OFFICIAL_FINISHES, OFFICIAL_METHODS, agreement, canApply, endingOf, judgeTotal, normalized,
  officialProblem, officialWinner, parseScore, scoreOf,
} from "../../model/official";
import type { Match } from "../../model/official";
import { pointsOf, pointsText } from "../../model/userCard";
import { withEnding } from "../../model/matchDraft";

const JUDGES = 3;
const EMPTY: OfficialResult = { method: "decision", winner: null, decision_type: null, round: null, time_s: null, judges: [] };
const DECISION_TYPES: DecisionType[] = ["unanimous", "split", "majority", "unanimous_draw", "majority_draw", "split_draw"];

/** The form: the result, the time and every judge's name and round scores as typed ("3:32", "10-9");
 * all controlled, so saving with Enter keeps what was typed. */
interface Draft {
  result: OfficialResult;
  time: string;
  names: string[];
  scores: string[][];
}

/** "3:32" as seconds; "empty" for a blank field; null when it cannot be read. */
function parseTime(text: string): number | "empty" | null {
  const t = text.trim();
  if (t === "") return "empty";
  const m = /^(\d{1,2}):([0-5]\d)$/.exec(t);
  return m ? Number(m[1]) * 60 + Number(m[2]) : null;
}

function draftOf(o: OfficialResult | null, scheduled: number): Draft {
  const base = o ?? EMPTY;
  return {
    result: base,
    time: base.time_s !== null ? roundClock(base.time_s) : "",
    names: Array.from({ length: JUDGES }, (_, k) => base.judges[k]?.name ?? ""),
    scores: Array.from({ length: JUDGES }, (_, k) => Array.from({ length: scheduled }, (_, r) => {
      const s = base.judges[k]?.rounds.find((x) => x.round === r + 1);
      return s ? pointsText(pointsOf(s)) : "";
    })),
  };
}

/** The result the form stores, and whether a typed score or the time could not be read. */
function resultOf(d: Draft): { result: OfficialResult; bad: boolean; badTime: boolean } {
  const time = parseTime(d.time);
  let bad = false;
  const judges = d.names.map((name, k) => ({
    name: name.trim() || null,
    rounds: d.scores[k]!.flatMap((text, r) => {
      const p = parseScore(text);
      if (p === null) bad = true;
      return p === null || p === "empty" ? [] : [scoreOf(r + 1, p)];
    }),
  })).filter((j) => j.name !== null || j.rounds.length > 0);
  return { result: normalized({ ...d.result, judges, time_s: typeof time === "number" ? time : null }), bad,
           badTime: time === null };
}

function OfficialLine({ o, names }: { o: OfficialResult; names: CornerNames }) {
  const who = officialWinner(o);
  const at = o.round ? `R${o.round}${o.time_s !== null ? ` ${roundClock(o.time_s)}` : ""}` : null;
  const dtype = o.decision_type ? J.decisionTypes[o.decision_type] : null;
  const parts = o.method === "decision" ? (who ? [L.line.won(names[who]), dtype ?? L.line.decision] : [dtype ?? L.line.draw])
    : o.method === "no_contest" ? [L.line.noContest, at]
      : o.method === "accidental_foul" ? [L.line.technical, who ? L.line.won(names[who]) : (dtype ?? L.line.technicalNone), at]
        : [who ? L.line.won(names[who]) : null, J.stopMethod[o.method], at];
  return (
    <p className={`official__line${who ? ` official__line--${who}` : ""}`}>
      {who && <span className={`decision__dot decision__dot--${who}`} aria-hidden="true" />}
      {parts.filter(Boolean).join(" · ")}
    </p>
  );
}

function MatchTag({ m }: { m: Match }) {
  const tone = m === "same" ? "ok" : m === "different" ? "amber" : "muted";
  return <span className={`tag tag--${tone} tag--plain`}>{L.agreement.match[m]}</span>;
}

function AgreementBox({ o, result }: { o: OfficialResult; result: JudgingResult }) {
  const a = agreement(o, result);
  const same = a.rounds.filter((r) => r.same).length;
  const differ = a.rounds.filter((r) => !r.same).map((r) => `R${r.index}`).join(", ");
  return (
    <div className="official__agree" aria-label={L.agreement.title}>
      <h4 className="official__sub">{L.agreement.title}</h4>
      <dl className="official__facts">
        <dt>{L.agreement.winner}</dt><dd><MatchTag m={a.winner} /></dd>
        <dt>{L.agreement.method}</dt><dd><MatchTag m={a.method} /></dd>
        <dt>{L.agreement.rounds}</dt>
        <dd>{a.rounds.length > 0 ? L.agreement.roundsLine(same, a.rounds.length, differ) : L.agreement.roundsNone}</dd>
        {a.totalsRounds.length > 0 && (a.officialTotals.length > 0 || a.aiTotals.length > 0) && (
          <>
            <dt>{L.agreement.totalsOver(a.totalsRounds.map((n) => `R${n}`).join(", "))}</dt>
            <dd className="num">
              {a.officialTotals.length > 0 && <span>{L.agreement.officialTotals(a.officialTotals.map((t) => pointsText(t.total)).join(" · "))}</span>}
              {a.aiTotals.length > 0 && <span>{L.agreement.aiTotals(a.aiTotals.map(pointsText).join(" · "))}</span>}
            </dd>
          </>
        )}
      </dl>
      <p className="official__note">{L.agreement.note}</p>
    </div>
  );
}

/**
 * "Resmi sonuç" (v2 Bölüm 5.6): the official result the user enters (method, winner, round, time and
 * up to three official cards), how the AI estimate agrees with it, and "Bitişi resmi sonuçtan uygula"
 * while no ending is entered. A record of its own: it never changes the AI cards. With "Sonucu gizle"
 * on it waits for the whole result like the AI result (user decision, 16 Dec 2026).
 */
export function OfficialPanel({ job, result, names, whole, onShow, onJob, onSaved }: {
  job: Job;
  result: JudgingResult | null;
  names: CornerNames;
  /** The whole result may be shown ("Sonucu gizle"). */
  whole: boolean;
  onShow: () => void;
  onJob: (job: Job) => void;
  /** The match details changed (the AI cards are computed again). */
  onSaved: () => void;
}) {
  const scheduled = job.bout.scheduled_rounds;
  const saved = job.official ?? null;
  const [draft, setDraft] = useState<Draft | null>(null);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const [note, setNote] = useState<string | null>(null);
  const errId = useId();
  const run = (p: Promise<Job>, after?: () => void) => {
    setBusy(true);
    setProblem(null);
    setNote(null);
    p.then((updated) => { onJob(updated); after?.(); },
           (e: unknown) => setProblem(e instanceof Error ? e.message : String(e)))
      .finally(() => setBusy(false));
  };

  let body;
  if (!whole) {
    body = (
      <div className="jhidden" role="status">
        <span>{L.hidden}</span>
        <button type="button" className="btn btn--sm" onClick={onShow}>{REVEAL_LABELS.show}</button>
      </div>
    );
  } else if (draft) {
    const { result: value, bad, badTime } = resultOf(draft);
    const why = badTime ? "time" : officialProblem(value, bad);
    const r = draft.result;
    const set = (patch: Partial<OfficialResult>) => setDraft({ ...draft, result: { ...r, ...patch } });
    const finish = OFFICIAL_FINISHES.includes(r.method);
    const foul = r.method === "accidental_foul";
    const decision = r.method === "decision";
    body = (
      <form className="official__form" onSubmit={(e) => {
        e.preventDefault();
        if (!why) run(api.setOfficial(job.job_id, value), () => setDraft(null));
      }}>
        <div className="medit__grid">
          <label className="medit__field">
            {L.method}
            <select value={r.method} onChange={(e) => set({ method: e.target.value as FinishMethod })}>
              {OFFICIAL_METHODS.map((m) => <option key={m} value={m}>{L.methods[m]}</option>)}
            </select>
          </label>
          {r.method !== "no_contest" && (
            <label className="medit__field">
              {L.winner}
              <select value={r.winner ?? ""} onChange={(e) => set({ winner: e.target.value ? e.target.value as FighterId : null })}>
                <option value="">{finish ? L.pickWinner : foul ? L.noWinnerFoul : L.noWinner}</option>
                <option value="fighter_a">{names.red}</option>
                <option value="fighter_b">{names.blue}</option>
              </select>
            </label>
          )}
          {(decision || foul) && (
            <label className="medit__field">
              {L.decisionType}
              <select value={r.decision_type ?? ""}
                      onChange={(e) => set({ decision_type: e.target.value ? e.target.value as DecisionType : null })}>
                <option value="">{L.decisionTypeNone}</option>
                {DECISION_TYPES.map((t) => <option key={t} value={t}>{J.decisionTypes[t]}</option>)}
              </select>
            </label>
          )}
          {!decision && (
            <>
              <label className="medit__field">
                {L.round}
                <select value={r.round ?? ""} onChange={(e) => set({ round: e.target.value ? Number(e.target.value) : null })}>
                  <option value="">—</option>
                  {Array.from({ length: scheduled }, (_, k) => k + 1).map((n) => <option key={n} value={n}>{n}</option>)}
                </select>
              </label>
              <label className="medit__field">
                {L.time}
                <input type="text" inputMode="numeric" placeholder="3:32" value={draft.time}
                       aria-invalid={badTime || undefined} className={badTime ? "is-bad" : undefined}
                       onChange={(e) => setDraft({ ...draft, time: e.target.value })} />
              </label>
            </>
          )}
        </div>
        <fieldset className="official__judges">
          <legend>{L.judges}</legend>
          <p className="medit__help">{L.judgesHelp}</p>
          <div className="official__grid" style={{ gridTemplateColumns: `minmax(8rem, 1.4fr) repeat(${scheduled}, minmax(3.6rem, 1fr))` }}>
            <span />
            {Array.from({ length: scheduled }, (_, k) => <span key={k} className="official__head">R{k + 1}</span>)}
            {draft.names.map((name, k) => (
              <div key={k} className="official__row">
                <input type="text" maxLength={60} value={name} placeholder={L.judgeLabel(k + 1)} aria-label={L.judgeName(k + 1)}
                       onChange={(e) => setDraft({ ...draft, names: draft.names.map((x, i) => (i === k ? e.target.value : x)) })} />
                {draft.scores[k]!.map((text, rr) => {
                  // only the scores a judge gives a round; an invalid one says so right under its box
                  const bad = parseScore(text) === null;
                  const id = `${errId}-${k}-${rr}`;
                  return (
                    <span key={rr} className="official__cell">
                      <input type="text" inputMode="numeric" className={`official__score num${bad ? " is-bad" : ""}`}
                             value={text} aria-label={L.judgeScore(k + 1, rr + 1)} aria-invalid={bad || undefined}
                             aria-describedby={bad ? id : undefined}
                             onChange={(e) => setDraft({ ...draft, scores: draft.scores.map((row, i) => (i !== k ? row
                               : row.map((x, j) => (j === rr ? e.target.value : x)))) })} />
                      {bad && <small id={id} className="official__err">{L.badScore}</small>}
                    </span>
                  );
                })}
              </div>
            ))}
          </div>
        </fieldset>
        <div className="medit__actions">
          <button type="submit" className="btn btn--primary btn--sm" disabled={busy || why !== null}>
            {busy ? L.saving : L.save}
          </button>
          <button type="button" className="btn btn--ghost btn--sm" onClick={() => setDraft(null)}>{L.cancel}</button>
        </div>
        {why && <p className="inline-warn">{L.problems[why]}</p>}
      </form>
    );
  } else if (!saved) {
    body = (
      <div className="official__empty">
        <p className="medit__help">{L.empty}</p>
        <button type="button" className="btn btn--sm" onClick={() => setDraft(draftOf(null, scheduled))}>{L.add}</button>
      </div>
    );
  } else {
    const judges = saved.judges.filter((j) => j.rounds.length > 0 || j.name);
    body = (
      <>
        <OfficialLine o={saved} names={names} />
        {judges.length > 0 && (
          <ul className="official__cards num">
            {judges.map((j, k) => {
              const total = judgeTotal(j);
              return (
                <li key={k}>
                  {L.judgeLine(j.name ?? L.judgeLabel(k + 1),
                               j.rounds.map((s) => `R${s.round} ${pointsText(pointsOf(s))}`).join("  ") || "—",
                               total ? pointsText(total) : "—")}
                </li>
              );
            })}
          </ul>
        )}
        {result && <AgreementBox o={saved} result={result} />}
        <div className="medit__actions">
          {canApply(job.match?.ending, saved) && (
            <button type="button" className="btn btn--sm btn--primary" disabled={busy} title={L.applyHelp}
                    onClick={() => run(api.setMatch(job.job_id, withEnding(job.match, endingOf(saved), job.bout)), () => {
                      setNote(L.applied);
                      onSaved();
                    })}>
              {L.apply}
            </button>
          )}
          <button type="button" className="btn btn--sm" disabled={busy} onClick={() => setDraft(draftOf(saved, scheduled))}>{L.edit}</button>
          <button type="button" className="btn btn--sm btn--ghost" disabled={busy} aria-label={L.removeConfirm}
                  onClick={() => run(api.clearOfficial(job.job_id))}>{L.remove}</button>
        </div>
        {note && <p className="medit__note" role="status">{note}</p>}
      </>
    );
  }

  return (
    <section className="medit official" aria-label={L.region}>
      <header className="medit__head">
        <h3 className="medit__title">{L.title} <span className="tag tag--muted">{L.userInput}</span></h3>
        <p className="medit__help">{L.lead}</p>
      </header>
      {body}
      {problem && <p className="inline-warn" role="alert">{problem}</p>}
    </section>
  );
}
