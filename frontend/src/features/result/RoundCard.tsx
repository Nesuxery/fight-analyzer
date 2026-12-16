import { useState } from "react";
import type { JudgedRound, JudgingResult, LiveRound, LiveThresholds } from "../../contracts/generated";
import { DEDUCTION_LABELS as D, JUDGING_LABELS as J, ROUND_CARD_LABELS as L } from "../../labels";
import type { CornerNames } from "../../labels";
import { roundClock, stoppage } from "../../model/judging";
import { MARK, liveBars } from "../../model/liveBars";
import type { ClockReading } from "../../model/roundClock";
import { scoreText } from "../../model/strip";
import type { Clock } from "../../player/clock";
import { HelpTip } from "../../ui";
import { EstimateTag, Level, Reasons, stopText } from "./judgingParts";
import type { EvidenceIndex } from "./judgingParts";

function Bars({ round, thresholds, names }: { round: JudgedRound; thresholds: LiveThresholds; names: CornerNames }) {
  const bars = liveBars(round, thresholds);
  if (!bars) return null;
  const pct = (v: number) => Math.round(v * 100);
  return (
    <div className="rcard__bars">
      <p className="rcard__subtitle">
        {L.barsTitle}
        <HelpTip label={L.barsTitle} align="end">{L.barsHelp}</HelpTip>
      </p>
      {bars.map((b) => (
        <div key={b.key} className="rbar" role="img"
             aria-label={`${L.bars[b.key]}: ${L.barValue(names.red, pct(b.red.level))}, ${L.barValue(names.blue, pct(b.blue.level))}`}>
          <span className="rbar__label">{L.bars[b.key]}</span>
          <span className="rbar__track">
            <span className="rbar__half rbar__half--red">
              <span className="rbar__fill rbar__fill--red" style={{ width: `${b.red.fill * 100}%` }} />
              <span className="rbar__mark" style={{ right: `${MARK * 100}%` }} />
            </span>
            <span className="rbar__half rbar__half--blue">
              <span className="rbar__fill rbar__fill--blue" style={{ width: `${b.blue.fill * 100}%` }} />
              <span className="rbar__mark" style={{ left: `${MARK * 100}%` }} />
            </span>
          </span>
        </div>
      ))}
    </div>
  );
}

/** The three judges' scores of a finished round and what decided it. */
function Cards({ round, names, index, clock, demo }: {
  round: JudgedRound; names: CornerNames; index: EvidenceIndex; clock: Clock; demo: boolean;
}) {
  const [why, setWhy] = useState(false);
  const lead = round.judges[0];
  if (round.judges.length === 0) {
    const reason = round.reasons[0];
    return <p className="rcard__note">{reason ? J.reason(reason, names) : L.noData}</p>;
  }
  return (
    <div className="rcard__cards">
      <p className="rcard__subtitle">{L.cards}</p>
      <p className="rcard__scores num">
        {round.judges.map((j) => scoreText(j) ?? "—").join(" · ")}
        {round.unmeasured && <span className="tag tag--amber tag--plain" title={J.unmeasuredHelp}>{J.unmeasured}</span>}
      </p>
      {round.decided_by && <p className="rcard__by">{L.decidedBy(J.decidedBy[round.decided_by])}</p>}
      {round.confidence && <Level level={round.confidence.level} p={round.confidence.p_result} demo={demo} />}
      {lead && lead.reasons.length > 0 && (
        <>
          <button type="button" className="btn btn--sm btn--ghost rcard__why" aria-expanded={why} onClick={() => setWhy(!why)}>
            {why ? L.hideWhy : L.why}
          </button>
          {why && <Reasons reasons={[...round.reasons, ...lead.reasons]} names={names} index={index} clock={clock} />}
        </>
      )}
    </div>
  );
}

/** "Şu an önde: X" with the bars, for a round still going on. */
function Live({ live, names, index, clock, demo }: {
  live: LiveRound; names: CornerNames; index: EvidenceIndex; clock: Clock; demo: boolean;
}) {
  const [why, setWhy] = useState(false);
  const round = live.judged!;
  const c = round.confidence;
  const leader = round.winner;
  const p = c ? (leader === "red" ? c.p_red : leader === "blue" ? c.p_blue : null) : null;
  const lead = round.judges[0];
  if (round.judges.length === 0) {
    return <p className="rcard__note">{round.status === "excluded" ? L.excluded : L.noData}</p>;
  }
  return (
    <div className="rcard__live">
      <p className="rcard__leading">
        {leader ? (
          <>
            <span className="rcard__leadlabel">{L.leading}</span>
            <span className={`rcard__leader rcard__leader--${leader}`}>{names[leader]}</span>
            {c && p !== null && <Level level={c.level} p={p} demo={demo} />}
          </>
        ) : <span className="rcard__leadlabel" title={L.evenHelp}>{L.even}</span>}
      </p>
      {round.unmeasured && <p className="rcard__note">{L.unmeasured}</p>}
      <Bars round={round} thresholds={live.thresholds} names={names} />
      <p className="rcard__hint">{demo ? L.liveDemo : L.live}</p>
      {lead && lead.reasons.length > 0 && (
        <>
          <button type="button" className="btn btn--sm btn--ghost rcard__why" aria-expanded={why} onClick={() => setWhy(!why)}>
            {why ? L.hideWhy : L.why}
          </button>
          {why && <Reasons reasons={lead.reasons} names={names} index={index} clock={clock} />}
        </>
      )}
    </div>
  );
}

/** The user's entries from the round card (v2 Bölüm 5.6): a point deduction in the round being
 * played (or the last one that ended) and a visible-injury flag at the playback moment. */
export interface RoundEntries {
  /** The round a deduction goes to; null outside every round (before the first one, no rounds). */
  round: number | null;
  onDeduction: (round: number) => void;
  onInjury: () => void;
}

/**
 * "Raunt kartı" beside the video (v2 Bölüm 5.2), live with the playback: the round being played
 * and the time left (scorebug clock, else counted from the round's start), who leads so far and by
 * what (an AI estimate from what happened up to the playback moment), and once the round is over
 * the three judges' cards with what decided them. "Neden?" opens the reasons; a time in them
 * moves the video there.
 */
export function RoundCard({ live, problem, unavailable = null, result, reading, names, demo, index, clock, onSettings,
                            entries }: {
  live: LiveRound | null;
  problem: string | null;
  /** No estimate can be made (e.g. the analysis has no motion data): said instead of the card. */
  unavailable?: string | null;
  /** The cards of the rounds that ended. */
  result: JudgingResult | null;
  reading: ClockReading | null;
  names: CornerNames;
  demo: boolean;
  index: EvidenceIndex;
  clock: Clock;
  /** Opens "Maç bilgileri" to enter round boundaries. */
  onSettings?: () => void;
  /** "Kesinti ekle" and "Görünür hasar ekle" (a real analysis). */
  entries?: RoundEntries;
}) {
  const ended = live && (live.phase === "between" || live.phase === "after"
    || (live.phase === "round" && !live.ongoing));
  const finished = ended && live.round !== null
    ? (live.phase === "round" ? live.judged : result?.rounds.find((r) => r.index === live.round) ?? null) : null;
  // the round a stoppage the user entered ended the bout in is not scored: the stoppage instead
  const stop = result ? stoppage(result) : null;
  const stopped = finished && stop?.round === finished.index ? stop : null;
  const clockText = reading ? (reading.source === "scorebug" ? L.left : L.leftApprox)(roundClock(reading.leftS)) : null;
  let head: string = L.loading;
  if (live) {
    if (live.phase === "no_rounds") head = L.noRounds;
    else if (live.phase === "before") head = L.before(live.round ?? 1);
    else if (live.phase === "between") head = `${L.ended(live.round ?? 0)} · ${L.between}`;
    else if (live.phase === "after") head = `${L.ended(live.round ?? 0)} · ${L.after}`;
    else if (live.round !== null) head = live.ongoing ? L.round(live.round) : L.ended(live.round);
  } else if (unavailable) head = unavailable;
  else if (problem) head = L.failed;

  return (
    <aside className="rcard" aria-label={L.region}>
      <header className="rcard__head">
        <h2 className="rcard__title display">{head}</h2>
        {live?.phase === "round" && live.ongoing && clockText && (
          <span className="rcard__clock num" title={reading?.source === "scorebug" ? L.clockScorebug : L.clockDerived}>
            {clockText}
          </span>
        )}
        <EstimateTag demo={demo} />
      </header>
      {problem && !live && <p className="inline-warn">{problem}</p>}
      {live?.phase === "no_rounds" && onSettings && (
        <button type="button" className="btn btn--sm" onClick={onSettings}>{L.noRoundsAction}</button>
      )}
      {live?.phase === "round" && live.ongoing && live.judged && (
        <Live live={live} names={names} index={index} clock={clock} demo={demo} />
      )}
      {finished && !result ? (
        // the cards of a round that ended wait for the judging result: it alone says whether a
        // stoppage the user entered ended the bout in this round (then it is not scored)
        <p className="rcard__note">{L.loading}</p>
      ) : stopped ? (
        <div className="rcard__cards">
          <p className="rcard__scores">{L.stopped(stopText(stopped))}</p>
          <p className="rcard__note">{J.stoppedHelp}</p>
        </div>
      ) : finished && <Cards key={finished.index} round={finished} names={names} index={index} clock={clock} demo={demo} />}
      {entries && (
        <div className="rcard__entries" role="group" aria-label={D.add}>
          <button type="button" className="btn btn--sm" disabled={entries.round === null}
                  title={D.addTitle(entries.round)} onClick={() => entries.round !== null && entries.onDeduction(entries.round)}>
            {D.add}
          </button>
          <button type="button" className="btn btn--sm btn--ghost" title={D.injuryTitle} onClick={entries.onInjury}>
            {D.injury}
          </button>
        </div>
      )}
    </aside>
  );
}
