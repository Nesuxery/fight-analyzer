import { useCallback, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { navigate } from "../../app/router";
import { EmptyState, TabPanel, Tabs } from "../../ui";
import { demoEvents, demoMomentum, demoMomentumSeries, demoStats } from "../../demo/analysis";
import { useDemo } from "../../demo/DemoContext";
import type { DemoState } from "../../demo/DemoContext";
import { DEMO_ROUNDS, demoJudging, demoLive } from "../../demo/judging";
import { renderDemo } from "../../demo/render";
import { DEMO_DURATION_S, DEMO_FPS, DEMO_FRAME } from "../../demo/script";
import { useJob } from "../../hooks/useJob";
import { JOB_STATUS_LABELS, RESULT_LABELS } from "../../labels";
import { roundClockAt } from "../../model/roundClock";
import { roundAt, stripCells, stripTotals } from "../../model/strip";
import { PlaybackClock, formatClock, useClock, useDisposeClock } from "../../player/clock";
import { DEFAULT_LAYERS } from "../../player/draw";
import type { Layers } from "../../player/draw";
import { VideoStage } from "../../player/VideoStage";
import { EventList } from "./EventList";
import { DemoStats } from "./FeaturesPanel";
import { JudgingPanel } from "./JudgingPanel";
import { DecisionLine, evidenceFromTimeline } from "./judgingParts";
import { MomentumBar } from "./MomentumBar";
import { PlaybackBar, SKIP_S } from "./PlaybackBar";
import { RoundCard } from "./RoundCard";
import { ScoreStrip } from "./ScoreStrip";
import { SummaryTab } from "./SummaryTab";
import { Timeline } from "./Timeline";
import { TrackingResult } from "./TrackingResult";
import type { FighterActions, ResultData } from "./types";

const R = RESULT_LABELS.screen;

export function ResultScreen({ demo, jobId }: { demo: boolean; jobId?: string }) {
  return demo ? <DemoResult /> : <JobResult jobId={jobId!} />;
}

function buildDemoResult(state: DemoState): ResultData {
  const { assignment, names } = state;
  return {
    origin: "demo",
    durationS: DEMO_DURATION_S,
    fps: DEMO_FPS,
    frame: DEMO_FRAME,
    names,
    events: demoEvents(assignment),
    momentumAt: (t) => demoMomentum(t, assignment),
    momentumSeries: demoMomentumSeries(assignment),
    statsAt: (side, t) => demoStats(assignment[side], t),
    draw: (ctx, t, layers) => renderDemo(ctx, t, { layers, assignment }),
  };
}

function DemoResult() {
  const { state, rename, swapSides } = useDemo();
  const data = useMemo(() => buildDemoResult(state), [state]);
  const [clock] = useState(() => new PlaybackClock(DEMO_DURATION_S, DEMO_FPS));
  useDisposeClock(clock);
  return (
    <DemoView
      data={data}
      state={state}
      clock={clock}
      actions={{
        onRename: rename,
        onSwap: swapSides,
        onReselect: () => navigate({ mode: "demo", screen: "select" }),
      }}
    />
  );
}

function JobResult({ jobId }: { jobId: string }) {
  // `updated_at` of the job when a recalculation (side swap) was requested: until a newer
  // version arrives, the old result must not be shown as if it were current.
  const [waitFor, setWaitFor] = useState<string | null>(null);
  const job = useJob(jobId, waitFor ? 1000 : 3000);
  const data = job.data;
  const running = data?.status === "queued" || data?.status === "running";
  const stale = waitFor !== null && (!data || data.updated_at === waitFor || running);
  useEffect(() => {
    if (waitFor && data && data.updated_at !== waitFor && !running) setWaitFor(null);
  }, [waitFor, data, running]);
  if (data?.status === "completed" && data.outputs.tracking && data.outputs.analysis_video && !stale) {
    return <TrackingResult job={data} onRecalculate={() => setWaitFor(data.updated_at)} />;
  }
  if (stale || (running && data?.selection)) {
    return (
      <EmptyState tone="loading" title={R.recalculating}
                  action={<a className="btn btn--ghost" href={`#/analyses/${jobId}/processing`}>{R.openProcessing}</a>}>
        {data?.message ?? R.recalcDefault} {R.recalcNote}
        {data && <> (%{Math.round(data.progress * 100)})</>}
      </EmptyState>
    );
  }
  return <JobResultEmpty jobId={jobId} job={job} />;
}

function JobResultEmpty({ jobId, job }: { jobId: string; job: ReturnType<typeof useJob> }) {
  let message: ReactNode;
  if (job.loading) {
    message = <EmptyState tone="loading" title={R.jobLoading} compact />;
  } else if (job.notFound) {
    message = (
      <EmptyState tone="error" title={R.notFound} compact
                  action={<a className="btn btn--ghost" href="#/">{R.backToUpload}</a>} />
    );
  } else if (!job.data) {
    message = <EmptyState tone="error" title={R.unreachable} compact>{R.unreachableText}</EmptyState>;
  } else if (job.data.status !== "completed") {
    message = (
      <EmptyState tone="empty" title={R.notYet} compact
                  action={<a className="btn btn--ghost" href={`#/analyses/${jobId}/processing`}>{R.openProcessing}</a>}>
        {R.notYetText(JOB_STATUS_LABELS[job.data.status])}
      </EmptyState>
    );
  } else {
    message = (
      <EmptyState tone="empty" title={R.unreadable} compact>{R.unreadableText}</EmptyState>
    );
  }
  return (
    <div className="result result--empty">
      <div className="result__stage">
        <div className="stage stage--empty" style={{ aspectRatio: "16 / 9" }}>{message}</div>
      </div>
    </div>
  );
}

/** Keys typed into form controls (or handled by the timeline slider) are not shortcuts. */
function isTyping(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) return false;
  return ["INPUT", "TEXTAREA", "SELECT", "BUTTON"].includes(target.tagName) ||
    target.isContentEditable || target.getAttribute("role") === "slider";
}

type DemoTab = "summary" | "judging" | "stats" | "events";
const DEMO_TABS: readonly { id: DemoTab; label: string }[] = [
  { id: "summary", label: R.tabs.summary },
  { id: "judging", label: R.tabs.judgingDemo },
  { id: "stats", label: R.tabs.stats },
  { id: "events", label: R.tabs.events },
];

/**
 * The Demo's result screen, laid out like a real analysis (v2 Bölüm 5): the synthetic scene, its
 * events, statistics and momentum, and hand-written judging cards. Everything is labelled Demo;
 * the cards say "Demo verisi" wherever they appear.
 */
function DemoView({ data, state, clock, actions }: {
  data: ResultData;
  state: DemoState;
  clock: PlaybackClock;
  actions: FighterActions;
}) {
  const snap = useClock(clock);
  const [layers, setLayers] = useState<Layers>(DEFAULT_LAYERS);
  const [tab, setTab] = useState<DemoTab>("summary");
  const judged = useMemo(() => demoJudging(state.assignment), [state.assignment]);
  const second = Math.floor(snap.time);
  const live = useMemo(() => demoLive(state.assignment, snap.playing ? second : snap.time),
                       [state.assignment, snap.playing, second, snap.time]);
  const index = useMemo(() => evidenceFromTimeline(data.events), [data.events]);
  const frame = Math.min(Math.floor(snap.time * DEMO_FPS), DEMO_DURATION_S * DEMO_FPS - 1);
  const current = roundAt(DEMO_ROUNDS, frame);
  const reading = current ? roundClockAt(snap.time, DEMO_ROUNDS[0], DEMO_DURATION_S, []) : null;
  const red = Math.round(data.momentumAt(snap.time) * 100);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key === " " && !isTyping(e.target)) {
        e.preventDefault();
        clock.toggle();
        return;
      }
      if (isTyping(e.target)) return;
      const k = e.key.toLowerCase();
      if (e.key === "ArrowRight") clock.skip(e.shiftKey ? 1 : SKIP_S);
      else if (e.key === "ArrowLeft") clock.skip(e.shiftKey ? -1 : -SKIP_S);
      else if (e.key === ".") clock.stepFrames(1);
      else if (e.key === ",") clock.stepFrames(-1);
      else if (k === "s") setLayers((l) => ({ ...l, skeleton: !l.skeleton }));
      else if (k === "e") setLayers((l) => ({ ...l, strikes: !l.strikes }));
      else if (k === "d") setLayers((l) => ({ ...l, distance: !l.distance }));
      else return;
      e.preventDefault();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [clock]);

  const draw = useCallback((ctx: CanvasRenderingContext2D, t: number) => data.draw(ctx, t, layers), [data, layers]);
  const getTime = useCallback(() => clock.time, [clock]);
  const series = useMemo(() => {
    const shares = data.momentumSeries;
    if (shares.length < 2) return null;
    return { t: shares.map((_, i) => (i / (shares.length - 1)) * data.durationS), red: shares };
  }, [data]);

  return (
    <div className="result">
      <ScoreStrip names={data.names} cells={stripCells(judged, 1)} totals={stripTotals(judged)} current={current}
                  demo actions={actions} onRound={() => clock.seek(0)} />
      {judged && <DecisionLine result={judged} names={data.names} demo />}
      <div className="result__stage">
        <VideoStage frame={data.frame} getTime={getTime} draw={draw} label={R.demoStage} />
      </div>
      <RoundCard live={live} problem={null} result={judged} reading={reading} names={data.names} demo index={index}
                 clock={clock} />
      <div className="result__controls">
        <PlaybackBar clock={clock} snap={snap} layers={layers} onLayers={setLayers} disabled={false} />
        <Timeline clock={clock} time={snap.time} events={data.events} names={data.names} momentum={series}
                  disabled={false}
                  rounds={DEMO_ROUNDS.map((r) => ({ index: r.index, startS: r.video_start_s, endS: r.video_end_s,
                                                    source: "manual" as const }))} />
      </div>
      <div className="result__tabs">
        <Tabs id="demo-tabs" label={R.demoTabs} tabs={DEMO_TABS} value={tab} onChange={setTab} className="rtabs" />
        <TabPanel id="demo-tabs" tab={tab} className="result__panel">
          {tab === "summary" ? (
            <SummaryTab result={judged} problem={null} names={data.names} index={index} clock={clock} demo frame={frame} />
          ) : tab === "judging" ? (
            <JudgingPanel result={judged} problem={null} names={data.names} index={index} clock={clock} demo
                          noRounds={false} />
          ) : tab === "stats" ? (
            <DemoStats red={data.statsAt("red", snap.time)} blue={data.statsAt("blue", snap.time)}
                       until={`${formatClock(0)} – ${formatClock(snap.time)}`} />
          ) : (
            <div className="evmom">
              <EventList events={data.events} clock={clock} time={snap.time} names={data.names} demo />
              <div className="evmom__side">
                <MomentumBar red={red} demo />
              </div>
            </div>
          )}
        </TabPanel>
      </div>
    </div>
  );
}
