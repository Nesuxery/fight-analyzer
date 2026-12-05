import { useState } from "react";
import type { FighterRound, JudgedRound, JudgingEdge, JudgingResult } from "../../contracts/generated";
import type { Clock } from "../../player/clock";
import { formatClock } from "../../player/clock";
import { JUDGING_LABELS as J, formatDuration } from "../../labels";
import type { CornerNames } from "../../labels";
import { judgeIds, percent, roundCell, stoppage } from "../../model/judging";
import type { Stoppage } from "../../model/judging";
import { Caps, EstimateTag, Level, Reasons, stopText } from "./judgingParts";
import type { EvidenceIndex } from "./judgingParts";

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

function RoundDetails({ round, names, index, clock, demo, stop = null }: {
  round: JudgedRound;
  names: CornerNames;
  index: EvidenceIndex;
  clock: Clock;
  demo: boolean;
  /** The bout was stopped in this round: what happened up to the stoppage, without the cards. */
  stop?: Stoppage | null;
}) {
  const q = round.data_quality;
  const c = stop ? null : round.confidence;
  const share = (v: number | null | undefined) => (v === null || v === undefined ? "—" : `%${percent(v)}`);
  return (
    <div className="jround__body">
      <h4 className="jround__title">
        {J.details.title(round.index, stop ? stopText(stop) : J.status[round.status])}
        {!stop && round.decided_by && <span className="tag tag--muted tag--plain">{J.decidedBy[round.decided_by]}</span>}
      </h4>
      {stop && <p className="jround__note">{J.stoppedDetails}</p>}
      {!stop && round.reasons.length > 0 && <Reasons reasons={round.reasons} names={names} index={index} clock={clock} />}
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
                    <Level level={c.level} p={c.p_result} demo={demo} />{" "}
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
          {!stop && <div className="jjudges">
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
          </div>}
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

/** "Hakem kartları (AI)": the three virtual judges' cards of every round under the ABC 2025 criteria
 * (v2 Bölüm 4), never an official result. The match result and "Maç bilgileri" are in "Özet". */
export function JudgingPanel({ result, problem, names, index, clock, demo, noRounds, onSettings }: {
  result: JudgingResult | null;
  problem: string | null;
  names: CornerNames;
  /** Times of the evidence and of the most effective attacks. */
  index: EvidenceIndex;
  clock: Clock;
  /** The hand-written cards of the Demo ("Demo verisi"). */
  demo: boolean;
  /** No round boundaries: every round is "Puanlanamadı". */
  noRounds: boolean;
  /** Opens "Maç bilgileri" (round boundaries). */
  onSettings?: () => void;
}) {
  const [open, setOpen] = useState<number | null>(null);
  const ids = result ? judgeIds(result) : [];
  // a stoppage the user entered: its round shows the method and the time, the rounds after it
  // "Yapılmadı" (the score strip's rule)
  const stop = result ? stoppage(result) : null;
  const notFought = result && stop
    ? Array.from({ length: Math.max(0, result.scheduled_rounds - stop.round) }, (_, k) => stop.round + 1 + k) : [];
  const totalOf = (id: string) => result?.outcome.judge_totals.find((t) => t.judge_id === id);
  const through = result?.outcome.through_round ?? null;
  return (
    <section className="jpanel" aria-label={J.region}>
      <p className="jpanel__disclaimer" role="note"><EstimateTag demo={demo} /> {J.disclaimer}</p>
      {problem && <p className="inline-warn">{problem}</p>}
      {noRounds && (
        <div className="jnorounds" role="status">
          <span>{J.noRounds}</span>
          {onSettings && <button type="button" className="btn btn--sm" onClick={onSettings}>{J.noRoundsAction}</button>}
        </div>
      )}
      {!result ? <p className="xpanel__empty">{problem ? J.failed : J.loading}</p> : (
        <>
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
              {result.rounds.map((r) => stop?.round === r.index ? (
                <tr key={r.index} className={open === r.index ? "is-open" : ""} title={J.stoppedHelp}>
                  <th scope="row">R{r.index}</th>
                  {ids.map((id) => <td key={id} className="num">—</td>)}
                  <td><strong>{stopText(stop)}</strong> <small>{J.stoppedLine}</small></td>
                  <td>—</td>
                  <td>
                    <button type="button" className="btn btn--sm btn--ghost" aria-expanded={open === r.index}
                            onClick={() => setOpen(open === r.index ? null : r.index)}>
                      {open === r.index ? J.table.close : J.table.details}
                    </button>
                  </td>
                </tr>
              ) : (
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
                  <td>{r.confidence ? <Level level={r.confidence.level} p={r.confidence.p_result} demo={demo} /> : "—"}</td>
                  <td>
                    <button type="button" className="btn btn--sm btn--ghost" aria-expanded={open === r.index}
                            onClick={() => setOpen(open === r.index ? null : r.index)}>
                      {open === r.index ? J.table.close : J.table.details}
                    </button>
                  </td>
                </tr>
              ))}
              {notFought.map((n) => (
                <tr key={n} className="jtable__off" title={J.notFoughtHelp}>
                  <th scope="row">R{n}</th>
                  <td colSpan={ids.length + 3}>{J.notFought}</td>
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
            <RoundDetails round={result.rounds.find((r) => r.index === open)!} names={names} index={index} clock={clock}
                          demo={demo} stop={stop?.round === open ? stop : null} />
          )}
          {/* the Demo's cards are hand-written: no ruleset, weights or Monte Carlo behind them */}
          {!demo && (
            <details className="jnotes">
              <summary>{J.ruleset(result.ruleset, result.weights_version, result.samples)}</summary>
              <p>{J.judgesHelp}</p>
              <p>{J.levelHelp}</p>
            </details>
          )}
        </>
      )}
    </section>
  );
}
