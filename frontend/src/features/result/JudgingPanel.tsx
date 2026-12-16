import { useId } from "react";
import type { ReactNode } from "react";
import type {
  DataGrade, FighterRound, JudgedRound, JudgingEdge, JudgingResult, PointDeduction, UserScorecard,
} from "../../contracts/generated";
import type { Clock } from "../../player/clock";
import { formatClock } from "../../player/clock";
import {
  FEATURE_LABELS as F, JUDGING_LABELS as J, REVEAL_LABELS, ROUND_CARD_LABELS, UI_LABELS, USER_CARD_LABELS as U,
  formatDuration,
} from "../../labels";
import type { CornerNames } from "../../labels";
import { judgeIds, percent, roundCell, stoppage } from "../../model/judging";
import type { Stoppage } from "../../model/judging";
import { phaseShares } from "../../model/mirror";
import type { MirrorRow } from "../../model/mirror";
import {
  USER_CHOICES, choiceKey, choiceOf, compareRound, countedRounds, hasDeduction, parseChoice, pointsText, userRound,
  userTotal, winnerOf,
} from "../../model/userCard";
import type { RoundDiff, UserChoice } from "../../model/userCard";
import { HelpTip, StatPair } from "../../ui";
import { Caps, EstimateTag, Level, Reasons, stopText } from "./judgingParts";
import type { Evidence, EvidenceIndex } from "./judgingParts";

const T = J.tab;

/** "Sonucu gizle" in the tab: which rounds' cards may be shown (model/reveal.ts). */
export interface RevealView {
  whole: boolean;
  round: (index: number) => boolean;
  onShow: () => void;
}

/** "Kendi kartın" in the table: the user's card, the deductions it is shown with, and its saving. */
export interface UserCardView {
  card: UserScorecard | null;
  deductions: PointDeduction[];
  busy: boolean;
  problem: string | null;
  onChange: (round: number, choice: UserChoice | null) => void;
}

const DIFF_TONE: Record<RoundDiff, string> = { same: "ok", score: "muted", winner: "amber" };

/** The user's pick of a round, with its score after the deductions when there are any. */
function UserPick({ n, view, names }: { n: number; view: UserCardView; names: CornerNames }) {
  const choice = choiceOf(view.card, n);
  const after = hasDeduction(n, view.deductions) ? userRound(view.card, n, view.deductions) : null;
  return (
    <span className="juser">
      <select className="juser__select" value={choiceKey(choice)} aria-label={U.select(n)} title={U.columnHelp}
              onChange={(e) => view.onChange(n, parseChoice(e.target.value))}>
        <option value="">{U.none}</option>
        {USER_CHOICES.map((c) => (
          <option key={choiceKey(c)} value={choiceKey(c)}>{U.choice(c.winner ? names[c.winner] : null, c.loser)}</option>
        ))}
      </select>
      {after && <small className="juser__after num">{pointsText(after)} · {U.deducted}</small>}
    </span>
  );
}

/** How the user's pick compares with the AI panel (shown only with the round's cards). */
function DiffTag({ diff }: { diff: RoundDiff | null }) {
  if (diff === null) return null;
  return <span className={`tag tag--${DIFF_TONE[diff]} tag--plain`} title={U.diffHelp[diff]}>{U.diff[diff]}</span>;
}

/** A round's mirror statistics: the rows, still loading, or none. */
export type MirrorOf = (round: number) => MirrorRow[] | "loading" | null;

const secs = (v: number) => (v < 60 ? F.seconds(v.toFixed(1).replace(".", ",")) : formatClock(v));
const GRADE_TONE: Record<DataGrade, string> = { good: "ok", fair: "amber", poor: "danger" };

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

/** "Veri kalitesi: İyi / Orta / Düşük" and why (the engine's badge, v2 Bölüm 5.5). */
export function GradeBadge({ round }: { round: JudgedRound }) {
  const q = round.data_quality;
  if (!q?.grade) return null;
  const reasons = q.issues.map((i) => T.issue[i.code]?.(percent(i.share))).filter(Boolean).join(" · ");
  return (
    <span className="jgrade">
      <span className={`tag tag--${GRADE_TONE[q.grade]} tag--plain`} title={T.gradeHelp}>{T.gradeLabel(T.grade[q.grade]!)}</span>
      <span className="jgrade__why">{reasons || T.noIssues}</span>
    </span>
  );
}

/** Distance, clinch, ground (and scramble, unknown) as one bar with its legend. */
function PhaseBar({ round }: { round: JudgedRound }) {
  const parts = phaseShares(round.phase_split);
  const text = (x: (typeof parts)[number]) => T.phaseValue(T.phase[x.key], formatDuration(x.seconds), percent(x.share));
  return (
    <div className="jphase">
      <p className="jsec__sub">
        {T.phases}
        <HelpTip label={UI_LABELS.help(T.phases)} align="start">{T.phasesHelp}</HelpTip>
      </p>
      {parts.length === 0 ? <p className="jsec__note">{T.phasesNone}</p> : (
        <>
          <div className="jphase__bar" role="img" aria-label={parts.map(text).join(", ")}>
            {parts.map((x) => <span key={x.key} className={`jphase__seg jphase__seg--${x.key}`} style={{ flexGrow: x.share }} />)}
          </div>
          <ul className="jphase__legend">
            {parts.map((x) => (
              <li key={x.key}>
                <span className={`jphase__swatch jphase__seg--${x.key}`} aria-hidden="true" />
                {text(x)}
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}

function Mirror({ rows }: { rows: MirrorRow[] | "loading" | null }) {
  return (
    <div className="jmirror">
      <p className="jsec__sub">
        {T.mirror}
        <HelpTip label={UI_LABELS.help(T.mirror)} align="start">{T.mirrorHelp}</HelpTip>
      </p>
      {rows === "loading" ? <p className="jsec__note">{T.mirrorLoading}</p>
        : !rows || rows.length === 0 ? <p className="jsec__note">{T.mirrorNone}</p>
          : rows.map((r) => (
            <StatPair key={r.key} label={F.rows[r.key]} red={r.red} blue={r.blue} format={r.seconds ? secs : undefined}
                      uncertain={r.uncertain} />
          ))}
    </div>
  );
}

/** The most effective attacks with a small picture; a click moves the video there. */
function Moments({ round, names, index, clock, thumb }: {
  round: JudgedRound; names: CornerNames; index: EvidenceIndex; clock: Clock; thumb?: (e: Evidence) => ReactNode;
}) {
  return (
    <div className="jmoments">
      <p className="jsec__sub">
        {T.moments}
        <HelpTip label={UI_LABELS.help(T.moments)} align="start">{T.momentsHelp}</HelpTip>
      </p>
      {round.top_attacks.length === 0 ? <p className="jsec__note">{T.momentsNone}</p> : (
        <ul className="jmoments__list">
          {round.top_attacks.map((a) => {
            const e = index.get(a.event_id);
            const text = T.moment(e?.label ?? J.details.unknownEvent, names[a.corner],
                                  e ? formatClock(e.time) : UI_LABELS.noValue);
            return (
              <li key={a.event_id}>
                {e ? (
                  <button type="button" className={`jmoment jmoment--${a.corner}`} title={T.seekMoment(formatClock(e.time))}
                          onClick={() => clock.seek(Math.max(0, e.time - 1))}>
                    {thumb && <span className="jmoment__pic">{thumb(e)}</span>}
                    <span className="jmoment__text">{text}</span>
                  </button>
                ) : <span className={`jmoment jmoment--${a.corner}`}><span className="jmoment__text">{text}</span></span>}
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}

/** What the panel says of a round in the table and in its section's header. */
function PanelCell({ round, names, stop }: { round: JudgedRound; names: CornerNames; stop: Stoppage | null }) {
  if (stop) return <><strong>{stopText(stop)}</strong> <small>{J.stoppedLine}</small></>;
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

/** One round of the bout (v2 Bölüm 5.5): the phase split, the mirror statistics, the criterion that
 * decided it, the three judges with their reasons, the damage and grappling edges, the key moments
 * and the data quality badge. A stopped round shows what happened up to the stoppage, no cards. */
function RoundSection({ id, round, names, index, clock, demo, stop, mirror, thumb }: {
  id: string; round: JudgedRound; names: CornerNames; index: EvidenceIndex; clock: Clock; demo: boolean;
  stop: Stoppage | null; mirror: MirrorRow[] | "loading" | null; thumb?: (e: Evidence) => ReactNode;
}) {
  const q = round.data_quality;
  const c = stop ? null : round.confidence;
  const scored = round.judges.length > 0;
  const share = (v: number | null | undefined) => (v === null || v === undefined ? "—" : `%${percent(v)}`);
  return (
    <article id={id} className="jsec" aria-labelledby={`${id}-title`} tabIndex={-1}>
      <header className="jsec__head">
        <h4 id={`${id}-title`} className="jsec__title display">R{round.index}</h4>
        {!stop && round.status !== "no_data" && <small className="jsec__status">{J.status[round.status]}</small>}
        <span className="jsec__panel"><PanelCell round={round} names={names} stop={stop} /></span>
        {c && <Level level={c.level} p={c.p_result} demo={demo} />}
        <GradeBadge round={round} />
      </header>
      {stop && <p className="jsec__note">{J.stoppedDetails}</p>}
      {!stop && round.reasons.length > 0 && <Reasons reasons={round.reasons} names={names} index={index} clock={clock} />}
      <div className="jsec__grid">
        <div className="jsec__col">
          <PhaseBar round={round} />
          <Mirror rows={mirror} />
        </div>
        {scored && (
          <div className="jsec__col">
            {!stop && round.decided_by && (
              <p className="jsec__by">{ROUND_CARD_LABELS.decidedBy(J.decidedBy[round.decided_by])}</p>
            )}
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
            {!stop && (
              <div className="jjudges">
                {round.judges.map((j) => (
                  <div key={j.judge_id} className="jjudge">
                    <div className="jjudge__head">
                      <strong title={J.judgesHelp}>{J.table.judge(j.judge_id)}</strong>
                      <small>{J.judges[j.judge_id] ?? ""}</small>
                      <span className="num">{j.red === null ? "—" : `${j.red}-${j.blue}`}</span>
                      <span className="tag tag--muted tag--plain">{J.decidedBy[j.decided_by]}</span>
                    </div>
                    {j.reasons.length > 0 && (
                      <details className="jjudge__why">
                        <summary>{T.reasons}</summary>
                        <Reasons reasons={j.reasons} names={names} index={index} clock={clock} />
                      </details>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
      {scored && <Moments round={round} names={names} index={index} clock={clock} thumb={thumb} />}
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
    </article>
  );
}

/** "Hakem kartları (AI)" (v2 Bölüm 5.5): the three virtual judges' cards of every round under the ABC
 * 2025 criteria in one table, and below it a section per round. Never an official result. The
 * match result and "Maç bilgileri" are in "Özet". With "Sonucu gizle" on, only watched rounds show
 * their cards; the totals, the stopped round and the rounds after it wait for the whole result. */
export function JudgingPanel({ result, problem, names, index, clock, demo, noRounds, onSettings, mirror, thumb,
                               reveal, userCard }: {
  result: JudgingResult | null;
  problem: string | null;
  names: CornerNames;
  /** Times (and frames) of the evidence and of the most effective attacks. */
  index: EvidenceIndex;
  clock: Clock;
  /** The hand-written cards of the Demo ("Demo verisi"). */
  demo: boolean;
  /** No round boundaries: every round is "Puanlanamadı". */
  noRounds: boolean;
  /** Opens "Maç bilgileri" (round boundaries). */
  onSettings?: () => void;
  mirror?: MirrorOf;
  /** A small picture of a key moment. */
  thumb?: (e: Evidence) => ReactNode;
  reveal?: RevealView;
  /** "Kendi kartın": a column next to the AI judges (a real analysis). */
  userCard?: UserCardView;
}) {
  const base = useId();
  const ids = result ? judgeIds(result) : [];
  const whole = reveal?.whole ?? true;
  const shown = (n: number) => reveal?.round(n) ?? true;
  const totalOf = (id: string) => result?.outcome.judge_totals.find((t) => t.judge_id === id);
  const through = result?.outcome.through_round ?? null;
  // a stoppage the user entered: its round shows the method and the time, the rounds after it
  // "Yapılmadı" (the score strip's rule); both only with the whole result
  const stop = result && whole ? stoppage(result) : null;
  const notFought = result && stop
    ? Array.from({ length: Math.max(0, result.scheduled_rounds - stop.round) }, (_, k) => stop.round + 1 + k) : [];
  const sectionId = (n: number) => `${base}-r${n}`;
  // while hidden every scheduled round has its line: the engine lists rounds only up to a stoppage,
  // and the missing ones would tell it
  const numbers = !result ? [] : whole ? result.rounds.map((r) => r.index)
    : Array.from({ length: Math.max(result.scheduled_rounds, result.rounds.length) }, (_, k) => k + 1);
  const roundOf = (n: number) => result?.rounds.find((r) => r.index === n) ?? null;
  // the user's own card: always shown (it is the user's input); its comparison with the AI panel only
  // with the round's cards, its total over the rounds the AI totals count once the whole result is shown
  const diffOf = (r: JudgedRound) => (userCard ? compareRound(userRound(userCard.card, r.index, userCard.deductions), r)
    : null);
  const userCols = userCard ? 1 : 0;
  const userSum = result && userCard
    ? userTotal(userCard.card, userCard.deductions, countedRounds(result, whole)) : null;
  const differ = result && userCard
    ? result.rounds.filter((r) => shown(r.index) && !(stop && r.index >= stop.round) && diffOf(r) === "winner").length
    : 0;
  const goTo = (n: number) => {
    const el = document.getElementById(sectionId(n));
    el?.scrollIntoView({ block: "start", behavior: "smooth" });
    el?.focus({ preventScroll: true });
  };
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
      {result && reveal && !whole && (
        <div className="jhidden" role="status">
          <span>{REVEAL_LABELS.tab}</span>
          <button type="button" className="btn btn--sm" onClick={reveal.onShow}>{REVEAL_LABELS.show}</button>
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
                {userCard && <th title={U.columnHelp}>{U.column}</th>}
                <th>{J.table.confidence}</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {numbers.map((n) => {
                const r = roundOf(n);
                if (!r || !shown(n)) {
                  return (
                    <tr key={n} className="jtable__off" title={REVEAL_LABELS.cell}>
                      <th scope="row">R{n}</th>
                      {ids.map((id) => <td key={id} className="num">—</td>)}
                      <td>{REVEAL_LABELS.round}</td>
                      {userCard && <td className="jtable__user"><UserPick n={n} view={userCard} names={names} /></td>}
                      <td>—</td>
                      <td />
                    </tr>
                  );
                }
                const stopped = stop?.round === r.index ? stop : null;
                const diff = stopped ? null : diffOf(r);
                return (
                  <tr key={r.index} title={stopped ? J.stoppedHelp : undefined}
                      className={diff === "winner" ? "jtable__row--diff" : undefined}>
                    <th scope="row">
                      R{r.index} {!stopped && r.status !== "no_data" && <small>{J.status[r.status]}</small>}
                    </th>
                    {ids.map((id) => {
                      const j = r.judges.find((x) => x.judge_id === id);
                      const text = !stopped && j && j.red !== null ? `${j.red}-${j.blue}` : "—";
                      return (
                        <td key={id} className={`num${r.unmeasured ? " jtable__unsure" : ""}`}
                            title={r.unmeasured && j ? J.mostLikely(text) : undefined}>{text}</td>
                      );
                    })}
                    <td><PanelCell round={r} names={names} stop={stopped} /></td>
                    {userCard && (
                      <td className="jtable__user">
                        {stopped ? <span title={U.stopped}>—</span> : (
                          <>
                            <UserPick n={r.index} view={userCard} names={names} />
                            <DiffTag diff={diff} />
                          </>
                        )}
                      </td>
                    )}
                    <td>
                      {!stopped && r.confidence
                        ? <Level level={r.confidence.level} p={r.confidence.p_result} demo={demo} /> : "—"}
                    </td>
                    <td>
                      <button type="button" className="btn btn--sm btn--ghost" aria-label={T.goTo(r.index)}
                              onClick={() => goTo(r.index)}>
                        {J.table.details}
                      </button>
                    </td>
                  </tr>
                );
              })}
              {notFought.map((n) => (
                <tr key={n} className="jtable__off" title={J.notFoughtHelp}>
                  <th scope="row">R{n}</th>
                  <td colSpan={ids.length + 3 + userCols}>{J.notFought}</td>
                </tr>
              ))}
              {whole && result.outcome.judge_totals.length > 0 && (
                <tr className="jtable__total">
                  <th scope="row">{through && through < result.rounds.length ? J.table.totalThrough(through) : J.table.total}</th>
                  {ids.map((id) => {
                    const t = totalOf(id);
                    return <td key={id} className="num">{t ? `${t.red}-${t.blue}` : "—"}</td>;
                  })}
                  <td />
                  {userCard && <td className="num">{userSum ? pointsText(userSum.points) : "—"}</td>}
                  <td colSpan={2} />
                </tr>
              )}
            </tbody>
          </table>
          {userCard && (
            <p className="juser__summary" role="status">
              {userSum ? U.total(winnerOf(userSum.points) ? names[winnerOf(userSum.points)!] : null,
                                 pointsText(userSum.points), userSum.rounds.length) : U.totalNone}
              {differ > 0 && <span className="tag tag--amber tag--plain">{U.differ(differ)}</span>}
              {userCard.busy && <span className="juser__busy">{U.saving}</span>}
              {userCard.problem && <span className="inline-warn" role="alert">{U.failed} {userCard.problem}</span>}
            </p>
          )}
          <h3 className="jpanel__rounds">{T.rounds}</h3>
          {numbers.map((n) => {
            const r = roundOf(n);
            return r && shown(n) ? (
              <RoundSection key={n} id={sectionId(n)} round={r} names={names} index={index} clock={clock}
                            demo={demo} stop={stop?.round === n ? stop : null} mirror={mirror?.(n) ?? null}
                            thumb={thumb} />
            ) : (
              <article key={n} className="jsec jsec--hidden">
                <header className="jsec__head">
                  <h4 className="jsec__title display">R{n}</h4>
                  <span className="jsec__panel">{REVEAL_LABELS.round}</span>
                </header>
              </article>
            );
          })}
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
