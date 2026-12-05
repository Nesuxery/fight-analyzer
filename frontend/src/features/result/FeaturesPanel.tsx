import { useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { api } from "../../api/client";
import type { FeatureReport, FighterFeatures, RoundFeatures, ScoredValue } from "../../contracts/generated";
import { FEATURE_LABELS as L, UI_LABELS } from "../../labels";
import { scopeOf, untilFrameFor } from "../../model/features";
import type { FeaturePick } from "../../model/features";
import type { StatsView } from "../../model/analysis";
import { roundNear } from "../../model/scope";
import type { FrameRange, RoundSpan } from "../../model/scope";
import { formatClock } from "../../player/clock";
import { DemoTag, HelpTip, StatPair } from "../../ui";


/** Below this confidence a value is shown as low-confidence data, not as exact. */
const LOW = 0.5;
const pct = (v: number) => `%${Math.round(v * 100)}`;
const score = (v: number) => String(Math.round(v * 100));
const clock = (v: number) => formatClock(v);
/** Under a minute with a tenth of a second (a short control must not read as 00:00). */
const secs = (v: number) => (v < 60 ? L.seconds(v.toFixed(1).replace(".", ",")) : formatClock(v));
const dec = (v: number) => v.toFixed(1).replace(".", ",");
const dec2 = (v: number) => v.toFixed(2).replace(".", ",");

function Group({ title, help, children }: { title: string; help: string; children: ReactNode }) {
  return (
    <div className="fgroup">
      <h3 className="fgroup__title">
        {title}
        <HelpTip label={UI_LABELS.help(title)} align="start">{help}</HelpTip>
      </h3>
      {children}
    </div>
  );
}

/**
 * The "İstatistikler" tab: the round features (v2 Bölüm 3.5) of one round, the whole bout or up
 * to the playback moment, red and blue side by side (StatPair). Every number comes from the
 * server with the user's corrections applied; low-confidence values are marked. The playback
 * scope is asked for again as the video moves: an older request is cancelled and only the
 * latest answer is shown.
 */
/** Movement and pressure of both corners over a stretch (computed in the browser from the frames). */
export type MovementOf = (range: FrameRange) => { red: StatsView; blue: StatsView } | null;

export function FeaturesPanel({ jobId, fps, frame, playing, rounds, dataKey, movement }: {
  jobId: string;
  fps: number;
  frame: number;
  playing: boolean;
  rounds: readonly RoundSpan[];
  /** Changes when the analysis, rounds, excluded parts or corrections change. */
  dataKey: string;
  /** "Hareket ve baskı" for the stretch shown (formerly in the side panels). */
  movement?: MovementOf;
}) {
  const [pick, setPick] = useState<FeaturePick>(() => {
    const n = roundNear(rounds, frame);
    return n === null ? { kind: "bout" } : { kind: "round", index: n };
  });
  const [report, setReport] = useState<FeatureReport | null>(null);
  const [loading, setLoading] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const valid = pick.kind !== "round" || rounds.some((r) => r.index === pick.index);
  const current: FeaturePick = valid ? pick : { kind: "bout" };
  const until = current.kind === "playhead" ? untilFrameFor(frame, fps, playing) : null;

  useEffect(() => {
    const c = new AbortController();
    setLoading(true);
    setProblem(null);
    api.features(jobId, until, c.signal).then((r) => {
      if (!c.signal.aborted) setReport(r);
    }, (e: unknown) => {
      if (!c.signal.aborted) setProblem(e instanceof Error ? e.message : String(e));
    }).finally(() => {
      if (!c.signal.aborted) setLoading(false);
    });
    return () => c.abort();  // a newer request replaces this one: its answer is never shown
  }, [jobId, dataKey, until]);

  const sc = scopeOf(report, current);
  const ordered = useMemo(() => [...rounds].sort((a, b) => a.index - b.index), [rounds]);
  const value = current.kind === "round" ? `r${current.index}` : current.kind;
  const choose = (v: string) => setPick(v === "bout" || v === "playhead" ? { kind: v }
    : { kind: "round", index: Number(v.slice(1)) });

  return (
    <section className="features" aria-label={L.region}>
      <header className="features__head">
        <h2 className="display display--sm">
          {L.title}
          <span className="tag tag--amber" title={L.estimateHelp}>{L.estimate}</span>
        </h2>
        <label className="features__scope">
          {L.scope}
          <select value={value} onChange={(e) => choose(e.target.value)}>
            <option value="bout">{L.bout}</option>
            {ordered.map((r) => <option key={r.index} value={`r${r.index}`}>{L.round(r.index)}</option>)}
            <option value="playhead">{L.untilPlayhead}</option>
          </select>
        </label>
        {sc && <span className="features__range num">{clock(sc.start_frame / fps)} – {clock((sc.end_frame + 1) / fps)}</span>}
        {loading && <span className="features__busy" role="status">{report ? L.updating : L.loading}</span>}
      </header>
      {problem && !sc && <p className="inline-warn" role="alert">{L.failed} {problem}</p>}
      {sc && (sc.fight_s <= 0 ? <p className="features__none">{L.noData}</p>
        : <ScopeView sc={sc} moved={movement?.({ start: sc.start_frame, end: sc.end_frame }) ?? null} />)}
    </section>
  );
}

function pair(sc: RoundFeatures, get: (f: FighterFeatures) => number | null): [number | null, number | null] {
  return [get(sc.fighters[0]!), get(sc.fighters[1]!)];
}

function ScoredRow({ sc, label, get, format }: {
  sc: RoundFeatures; label: string; get: (f: FighterFeatures) => ScoredValue; format: (v: number) => string;
}) {
  const [r, b] = [get(sc.fighters[0]!), get(sc.fighters[1]!)];
  return <StatPair label={label} red={r.value} blue={b.value} format={format}
                   uncertain={Math.min(r.confidence, b.confidence) < LOW} />;
}

/** "Hareket ve baskı": shares of the stretch in percent, from the frames (not scored). */
export function MovementRows({ moved }: { moved: { red: StatsView; blue: StatsView } }) {
  const R = L.rows;
  const p = (v: number) => `%${Math.round(v)}`;
  return (
    <Group title={L.groups.movement} help={L.help.movement}>
      <StatPair label={R.pressure} red={moved.red.pressure} blue={moved.blue.pressure} format={p} max={100} />
      <StatPair label={R.advance} red={moved.red.advance} blue={moved.blue.advance} format={p} max={100} />
      <StatPair label={R.retreat} red={moved.red.retreat} blue={moved.blue.retreat} format={p} max={100} />
    </Group>
  );
}

/** Significant attempts per fight minute (what replaced "Aktivite /100", v2 Bölüm 5.7). */
const perMinute = (sc: RoundFeatures) => (f: FighterFeatures) =>
  (sc.fight_s > 0 ? f.strikes.significant_attempts / (sc.fight_s / 60) : null);

function ScopeView({ sc, moved }: { sc: RoundFeatures; moved: { red: StatsView; blue: StatsView } | null }) {
  const R = L.rows;
  const row = (label: string, get: (f: FighterFeatures) => number | null, format?: (v: number) => string,
               uncertain = false) => {
    const [red, blue] = pair(sc, get);
    return <StatPair label={label} red={red} blue={blue} format={format} uncertain={uncertain} />;
  };
  const zone = (z: "head" | "body" | "leg") => (f: FighterFeatures) =>
    f.strikes.significant_by_zone.find((x) => x.zone === z)?.landed ?? 0;
  const ph = sc.phases;
  return (
    <div className="features__body">
      <Group title={L.groups.striking} help={L.help.striking}>
        {row(R.sigLanded, (f) => f.strikes.significant_landed)}
        {row(R.sigAttempts, (f) => f.strikes.significant_attempts)}
        {row(R.perMinute, perMinute(sc), dec)}
        {row(R.head, zone("head"))}
        {row(R.body, zone("body"))}
        {row(R.leg, zone("leg"))}
        {row(R.landed, (f) => f.strikes.landed)}
        {row(R.attempts, (f) => f.strikes.attempts)}
        {row(R.accuracy, (f) => f.strikes.accuracy, pct)}
        {row(R.knockdowns, (f) => f.strikes.knockdowns)}
      </Group>
      <Group title={L.groups.damage} help={L.help.damage}>
        {row(R.immediate, (f) => f.damage.immediate_score, dec2, true)}
        {row(R.cumulative, (f) => f.damage.cumulative_score, dec2, true)}
      </Group>
      <Group title={L.groups.grappling} help={L.help.grappling}>
        {row(R.takedowns, (f) => f.grappling.takedowns)}
        {row(R.takedownAttempts, (f) => f.grappling.takedown_attempts)}
        {row(R.control, (f) => f.grappling.control_s, secs)}
        {row(R.activeControl, (f) => f.grappling.active_control_s, secs)}
        {row(R.clinchControl, (f) => f.grappling.clinch_control_s, secs, true)}
        {row(R.submissions, (f) => f.grappling.submission_attempts.length, undefined, true)}
        {row(R.reversals, (f) => f.grappling.reversals)}
        {row(R.getUps, (f) => f.grappling.get_ups)}
      </Group>
      <Group title={L.groups.dominance} help={L.help.dominance}>
        <ScoredRow sc={sc} label={R.oneSided} get={(f) => f.dominance.one_sided_s} format={secs} />
        <ScoredRow sc={sc} label={R.pace} get={(f) => f.dominance.offensive_pace} format={dec} />
        <ScoredRow sc={sc} label={R.effective} get={(f) => f.dominance.effective_time_share} format={pct} />
      </Group>
      <Group title={L.groups.lastResort} help={L.help.lastResort}>
        <ScoredRow sc={sc} label={R.aggressiveness} get={(f) => f.last_resort.aggressiveness} format={score} />
        <ScoredRow sc={sc} label={R.area} get={(f) => f.last_resort.area_control} format={score} />
      </Group>
      {moved && <MovementRows moved={moved} />}
      <Group title={L.groups.quality} help={L.help.quality}>
        {row(R.measured, (f) => f.quality.measured_share, pct)}
        {row(R.eventConfidence, (f) => f.quality.mean_event_confidence, pct)}
        {row(R.facingAway, (f) => f.visibility.facing_away_share, pct)}
      </Group>
      <div className="features__notes">
        {ph && (
          <p>
            <strong>{L.groups.phases}.</strong>{" "}
            {L.phaseLine(clock(ph.distance_s), clock(ph.clinch_s), clock(ph.ground_s), clock(ph.scramble_s),
                         clock(ph.unknown_s), clock(ph.hidden_s))}
            <HelpTip label={UI_LABELS.help(L.groups.phases)} align="start">{L.help.phases}</HelpTip>
          </p>
        )}
        {sc.unattributed.events > 0 && <p className="features__warn">{L.unattributed(sc.unattributed.events,
                                                                                   sc.unattributed.strikes)}</p>}
        {sc.corrections > 0 && <p>{L.corrections(sc.corrections)}</p>}
        <p className="features__timing">{L.timing(sc.compute_ms, sc.cache_hit)}</p>
      </div>
    </div>
  );
}

/**
 * The "İstatistikler" tab of the Demo: the synthetic scene's counts from the start up to the playback
 * moment, red and blue side by side. Hand-written script, labelled Demo; not round features.
 */
export function DemoStats({ red, blue, until }: { red: StatsView; blue: StatsView; until: string }) {
  const R = L.rows;
  return (
    <section className="features" aria-label={L.region}>
      <header className="features__head">
        <h2 className="display display--sm">
          {L.title}
          <DemoTag small />
        </h2>
        <span className="features__range num">{L.playhead} · {until}</span>
      </header>
      <div className="features__body">
        <Group title={L.groups.striking} help={L.help.demo}>
          <StatPair label={R.strikeAttempts} red={red.strikeAttempts} blue={blue.strikeAttempts} />
          <StatPair label={R.kicks} red={red.kicks} blue={blue.kicks} />
          <StatPair label={R.majorEvents} red={red.significant} blue={blue.significant} />
        </Group>
        <Group title={L.groups.grappling} help={L.help.demo}>
          <StatPair label={R.controlEstimate} red={red.controlS} blue={blue.controlS} format={secs} />
        </Group>
        <MovementRows moved={{ red, blue }} />
      </div>
    </section>
  );
}
