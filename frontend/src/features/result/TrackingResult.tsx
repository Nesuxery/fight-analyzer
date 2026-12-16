import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api, urls } from "../../api/client";
import { navigate } from "../../app/router";
import type {
  BroadcastTimeline,
  CorrectionList,
  EventTimeline,
  FeatureReport,
  Job,
  JudgingResult,
  LiveRound,
  MomentumTimeline,
  MotionTimeline,
  RoundEdits,
  TrackingTimeline,
} from "../../contracts/generated";
import { usePoseFrames } from "../../hooks/usePoseFrames";
import { useReveal } from "../../hooks/useReveal";
import { useUserCard } from "../../hooks/useUserCard";
import {
  CORRECTION_LABELS,
  EVENT_TAG_LABELS,
  EXCLUSION_LABELS,
  OUTDATED_LABELS,
  RESULT_LABELS,
  REVEAL_LABELS,
  ROUND_EDIT_LABELS,
  SCOPE_LABELS,
  SELECTION_LABELS,
  STRIP_LABELS,
} from "../../labels";
import type { CornerNames } from "../../labels";
import { Button, TabPanel, Tabs } from "../../ui";
import { IconAlert } from "../../ui/icons";
import { addRound, editsOf, moveEdge, removeRound } from "../match/roundEdit";
import type { Side } from "../../model/analysis";
import { untilFrameFor } from "../../model/features";
import { stoppage } from "../../model/judging";
import { mirrorOf, roundScope } from "../../model/mirror";
import { endFrame, gateCells, revealSteps, roundShown } from "../../model/reveal";
import { replayFrame } from "../../model/verdict";
import { roundClockAt } from "../../model/roundClock";
import { roundAt, stripCells, stripTotals } from "../../model/strip";
import { OVERLAY_STYLE } from "../../contracts/overlayStyle";
import {
  eventFrame,
  exclusionIntervals,
  frameMs,
  isFrameExcluded,
  measuredStats,
  motionSums,
  redShare,
  sampleAt,
  shownShare,
  sideOfFighter,
  toDamageViews,
  toTimelineEvents,
  totals,
} from "../../model/measured";
import { unmatchedCorrections } from "../../model/corrections";
import { qualityIn, qualityIndex } from "../../model/quality";
import { scopeRange, validScope } from "../../model/scope";
import type { Scope } from "../../model/scope";
import { VideoClock, formatClock, useClock, useDisposeClock } from "../../player/clock";
import type { Layers } from "../../player/draw";
import { effectsAt } from "../../player/effects";
import { frameAt } from "../../player/geometry";
import { OverlayCanvas } from "../../player/OverlayCanvas";
import { bodyCenter } from "../../player/overlay";
import type { OverlayFlash, OverlayPerson, OverlayRing, OverlayScene } from "../../player/overlay";
import { CorrectionDialog } from "./CorrectionDialog";
import { DecisionCard } from "./DecisionCard";
import { DeductionDialog } from "./DeductionDialog";
import type { CorrectionTarget } from "./CorrectionDialog";
import { EventList } from "./EventList";
import type { EventEditing } from "./EventList";
import { ExclusionEditor } from "./ExclusionEditor";
import { ExportPanel } from "./ExportPanel";
import { FeaturesPanel } from "./FeaturesPanel";
import type { MovementOf } from "./FeaturesPanel";
import { JudgingPanel } from "./JudgingPanel";
import type { MirrorOf, RevealView } from "./JudgingPanel";
import { DecisionLine, evidenceIndex } from "./judgingParts";
import type { Evidence } from "./judgingParts";
import { MomentumBar } from "./MomentumBar";
import { MomentumPanel } from "./MomentumPanel";
import { PlaybackBar, SKIP_S } from "./PlaybackBar";
import { QualityTab } from "./QualityTab";
import { RoundCard } from "./RoundCard";
import { ScopeBar } from "./ScopeBar";
import { ScoreStrip } from "./ScoreStrip";
import { SummaryTab } from "./SummaryTab";
import { Timeline } from "./Timeline";
import type { MomentumSeries, RoundEditing } from "./Timeline";
import { TrackingLanes } from "./TrackingLanes";
import { TrackingLog } from "./TrackingLog";
import { TrackQuality } from "./TrackQuality";

const R = RESULT_LABELS.screen;
const UNATTRIBUTED_TAG = (pct: number) => ({
  label: EVENT_TAG_LABELS.unattributed, tone: "amber" as const, title: EVENT_TAG_LABELS.unattributedHelp(pct),
});
const STATE_TEXT = RESULT_LABELS.quality.state;

function isTyping(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) return false;
  return ["INPUT", "TEXTAREA", "SELECT", "BUTTON"].includes(target.tagName) ||
    target.isContentEditable || target.getAttribute("role") === "slider";
}

type Tab = "summary" | "judging" | "stats" | "events" | "quality" | "export";
/** Paused, the live card asks once the playhead has rested this long (dragging, frame stepping). */
const LIVE_PAUSED_DELAY_MS = 200;
/** "Tekrar izle" on the decision card starts a stoppage this long before it. */
const REPLAY_LEAD_S = 10;
const TABS: readonly { id: Tab; label: string }[] = [
  { id: "summary", label: R.tabs.summary },
  { id: "judging", label: R.tabs.judging },
  { id: "stats", label: R.tabs.stats },
  { id: "events", label: R.tabs.events },
  { id: "quality", label: R.tabs.quality },
  { id: "export", label: R.tabs.export },
];

/** Fullscreen on the stage (video + overlay together), not on the bare <video>. */
function toggleFullscreen(el: HTMLElement | null) {
  if (document.fullscreenElement) void document.exitFullscreen();
  else void el?.requestFullscreen?.();
}

/** Result screen for a real analysis (v2 Bölüm 5): the score strip and the decision line on top,
 * the video with the live round card beside it, the timeline under it and the tabs below.
 * Identities, measured events, statistics and the experimental momentum on the real video;
 * missing measurements show "—". */
export function TrackingResult({ job: polled, onRecalculate }: { job: Job; onRecalculate?: () => void }) {
  // A save (bout format, rounds) returns the updated job: shown at once, until polling brings it too.
  const [fresh, setFresh] = useState<Job | null>(null);
  const job = fresh && fresh.job_id === polled.job_id && Date.parse(fresh.updated_at) >= Date.parse(polled.updated_at)
    ? fresh : polled;
  const av = job.outputs.analysis_video!;
  const tracking = job.outputs.tracking!;
  const video = av.video;
  const [clock] = useState(() => new VideoClock(video.frame_count / video.fps, video.fps));
  useDisposeClock(clock);
  const snap = useClock(clock);
  const [layers, setLayers] = useState<Layers>({ skeleton: true, strikes: true, distance: false });
  const stageRef = useRef<HTMLDivElement>(null);
  const [others, setOthers] = useState(true);
  const [timeline, setTimeline] = useState<TrackingTimeline | null>(null);
  const [events, setEvents] = useState<EventTimeline | null>(null);
  const [motion, setMotion] = useState<MotionTimeline | null>(null);
  const [momentum, setMomentum] = useState<MomentumTimeline | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [tab, setTab] = useState<Tab>("summary");
  const [focusSettings, setFocusSettings] = useState(0);
  // Which stretch of the bout the data quality refers to (the momentum is always the playhead value).
  const [wantedScope, setScope] = useState<Scope>({ kind: "playhead" });
  const [problem, setProblem] = useState<string | null>(null);
  const [judged, setJudged] = useState<JudgingResult | null>(null);
  const [judgingProblem, setJudgingProblem] = useState<string | null>(null);
  const [judgingVersion, setJudgingVersion] = useState(0);
  // Everything below refers to the presented frame: snap.time is its media time.
  const frame = frameAt(snap.time, video.fps, video.frame_count);
  const poses = usePoseFrames(job.job_id, video.frame_count, tracking.cache_key);
  const posesRef = useRef(poses);
  posesRef.current = poses;
  const names: CornerNames = useMemo(() => ({
    red: job.fighters[0]?.display_name ?? SELECTION_LABELS.defaultNames.red,
    blue: job.fighters[1]?.display_name ?? SELECTION_LABELS.defaultNames.blue,
  }), [job.fighters]);
  const eventsKey = job.outputs.events?.cache_key;
  const scoringKey = job.outputs.scoring?.cache_key;
  // the user's corrections of the events: the served events, counts and momentum follow them
  const correctionsKey = job.outputs.scoring?.corrections_key ?? "";
  const [corrections, setCorrections] = useState<CorrectionList | null>(null);
  const [correcting, setCorrecting] = useState<CorrectionTarget | null>(null);
  const [fixProblem, setFixProblem] = useState<string | null>(null);

  const { ensure } = poses;
  useEffect(() => ensure(frame), [ensure, frame]);
  useEffect(() => {
    const c = new AbortController();
    api.trackingTimeline(job.job_id, c.signal).then(setTimeline, () => undefined);
    return () => c.abort();
  }, [job.job_id, tracking.cache_key]);
  useEffect(() => {
    if (!eventsKey) return;
    const c = new AbortController();
    const fail = (e: unknown) => { if (!c.signal.aborted) setProblem(e instanceof Error ? e.message : String(e)); };
    api.motion(job.job_id, c.signal).then(setMotion, fail);
    return () => c.abort();
  }, [job.job_id, eventsKey]);
  useEffect(() => {
    if (!eventsKey) return;
    const c = new AbortController();
    const fail = (e: unknown) => { if (!c.signal.aborted) setProblem(e instanceof Error ? e.message : String(e)); };
    api.events(job.job_id, c.signal).then(setEvents, fail);
    api.corrections(job.job_id, c.signal).then(setCorrections, fail);
    return () => c.abort();
  }, [job.job_id, eventsKey, correctionsKey]);
  useEffect(() => {
    if (!scoringKey) return;
    const c = new AbortController();
    api.momentum(job.job_id, c.signal).then(setMomentum, (e: unknown) => {
      if (!c.signal.aborted) setProblem(e instanceof Error ? e.message : String(e));
    });
    return () => c.abort();
  }, [job.job_id, scoringKey]);

  // AI judging (ABC 2025): computed by the server from the effective analysis, the match details and the
  // rounds in effect (from memory when none of them changed)
  const matchKey = JSON.stringify([job.match ?? null, job.bout.scheduled_rounds, job.bout.round_length_s,
                                   job.rounds.map((r) => [r.index, r.start_frame, r.end_frame])]);
  useEffect(() => {
    if (!eventsKey) return;
    const c = new AbortController();
    setJudgingProblem(null);
    api.judging(job.job_id, c.signal).then(setJudged, (e: unknown) => {
      if (c.signal.aborted) return;
      setJudged(null);  // an older result must not stand as if it were current
      setJudgingProblem(e instanceof Error ? e.message : String(e));
    });
    return () => c.abort();
  }, [job.job_id, eventsKey, scoringKey, correctionsKey, matchKey, judgingVersion]);

  // The live round card: the round at the playback moment from what is known by then (asked at most
  // once a second while playing; paused, once the playhead rests for a moment, so scrubbing does not
  // queue requests; an older answer is never shown).
  const [live, setLive] = useState<LiveRound | null>(null);
  const [liveProblem, setLiveProblem] = useState<string | null>(null);
  const liveFrame = untilFrameFor(frame, video.fps, snap.playing);
  useEffect(() => {
    if (!eventsKey) return;
    const c = new AbortController();
    const ask = () => api.judgingLive(job.job_id, liveFrame, c.signal).then((r) => {
      setLive(r);
      setLiveProblem(null);
    }, (e: unknown) => {
      if (c.signal.aborted) return;
      setLive(null);
      setLiveProblem(e instanceof Error ? e.message : String(e));
    });
    const wait = window.setTimeout(ask, snap.playing ? 0 : LIVE_PAUSED_DELAY_MS);
    return () => {
      window.clearTimeout(wait);
      c.abort();
    };
  }, [job.job_id, eventsKey, scoringKey, correctionsKey, matchKey, judgingVersion, liveFrame, snap.playing]);
  // The fight clock the OCR read (time left in the round); without it the card counts it down.
  const [broadcast, setBroadcast] = useState<BroadcastTimeline | null>(null);
  useEffect(() => {
    const c = new AbortController();
    api.broadcast(job.job_id, c.signal).then(setBroadcast, () => setBroadcast(null));
    return () => c.abort();
  }, [job.job_id]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key === "Escape") {
        // the decision card; not when another popup (a dialog, a menu) already took this Esc
        if (cardOpenRef.current && !e.defaultPrevented && !document.querySelector("dialog[open]")) {
          e.preventDefault();
          setCardOpen(false);
        }
        return;
      }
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
      else if (k === "o") setOthers((v) => !v);
      else if (k === "f") toggleFullscreen(stageRef.current);
      else return;
      e.preventDefault();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [clock]);

  // Excluded parts the momentum was computed with; statistics, effects and the list follow them.
  const segments = useMemo(() => momentum?.exclusions ?? [], [momentum]);
  const iv = useMemo(() => exclusionIntervals(segments, video.fps), [segments, video.fps]);
  const excludedIds = useMemo(() => new Set((events?.events ?? [])
    .filter((e) => isFrameExcluded(eventFrame(e), segments)).map((e) => e.event_id)), [events, segments]);
  const eventFrames = useMemo(() => (events?.events ?? []).map(eventFrame), [events]);
  const sums = useMemo(() => (motion ? motionSums(motion, iv) : null), [motion, iv]);
  const tEvents = useMemo(
    () => (events ? toTimelineEvents(events.events, momentum?.contributions ?? null, timeline, segments,
                                     UNATTRIBUTED_TAG) : []),
    [events, momentum, timeline, segments]);
  const damage = useMemo(() => (events ? toDamageViews(events.damage, segments) : []), [events, segments]);
  const series = useMemo<MomentumSeries | null>(() => (momentum ? {
    t: momentum.sample_ms.map((ms) => ms / 1000),
    red: momentum.red_share.map((v) => v / 100),
    insufficient: momentum.insufficient,
  } : null), [momentum]);
  // Statistics and momentum refer to the presented frame (the MP4 export computes the same).
  const tMs = frameMs(frame, video.fps);
  const red = momentum
    ? shownShare(redShare(totals(momentum.contributions, tMs, momentum.parameters, iv), momentum.parameters.prior))
    : null;
  const insufficient = momentum ? (momentum.insufficient[sampleAt(momentum.sample_ms, tMs)] ?? false) : false;
  // Scope of the side panels: one frame range for the statistics and the data quality of both sides.
  const scope = validScope(wantedScope, job.rounds);
  const range = scopeRange(scope, job.rounds, frame, video.frame_count);
  const clockOf = (f: number) => formatClock(f / video.fps);
  const rangeText = range ? SCOPE_LABELS.range(clockOf(range.start), clockOf(range.end)) : null;
  const scopeNote = !range ? null
    : scope.kind === "round" ? SCOPE_LABELS.note.round(scope.index, clockOf(range.start), clockOf(range.end))
      : SCOPE_LABELS.note[scope.kind](clockOf(range.start), clockOf(range.end));
  const qualityIndexed = useMemo(() => (timeline ? qualityIndex(timeline, segments) : null), [timeline, segments]);
  // "Hareket ve baskı" of the stretch the "İstatistikler" tab shows (computed here from the frames)
  const movement: MovementOf = (r) => (events && sums ? {
    red: measuredStats("red", r.end, frameMs(r.end, video.fps), events.events, sums, segments, iv, r.start,
                       frameMs(r.start, video.fps)),
    blue: measuredStats("blue", r.end, frameMs(r.end, video.fps), events.events, sums, segments, iv, r.start,
                        frameMs(r.start, video.fps)),
  } : null);
  const excludedNow = isFrameExcluded(frame, segments);
  const shownEvents = useMemo(() => tEvents.filter((e) => !e.deleted), [tEvents]);
  const savedCorrection = (updated: Job) => {
    setFresh(updated);
    setJudgingVersion((n) => n + 1);
  };
  const editing: EventEditing = {
    onEdit: (id) => {
      const e = events?.events.find((x) => x.event_id === id);
      if (e) setCorrecting({ mode: "edit", event: e });
    },
    onAdd: () => setCorrecting({ mode: "add", frame,
                                 phase: motion?.phase[sampleAt(motion.sample_ms, frameMs(frame, video.fps))] ?? null }),
    onInjury: () => setCorrecting({ mode: "injury", frame }),
    onUndo: (id) => {
      setFixProblem(null);
      api.removeCorrection(job.job_id, id).then(savedCorrection,
                                                (e: unknown) => setFixProblem(e instanceof Error ? e.message : String(e)));
    },
  };
  // "Kendi kartın" (saved in order, shown at once) and "Kesinti ekle" from the round card
  const savedMatch = useCallback((updated: Job) => {
    setFresh(updated);
    setJudgingVersion((n) => n + 1);
  }, []);
  const userCard = useUserCard(job, setFresh);
  const [deducting, setDeducting] = useState<number | null>(null);
  const unmatched = unmatchedCorrections(corrections);
  const selected = events?.events.find((e) => e.event_id === selectedId) ?? null;
  const index = useMemo(() => evidenceIndex(events), [events]);
  const cells = useMemo(() => stripCells(judged, job.bout.scheduled_rounds), [judged, job.bout.scheduled_rounds]);
  const totalsOf = useMemo(() => stripTotals(judged), [judged]);
  const current = roundAt(job.rounds, frame);
  const playing = job.rounds.find((r) => r.index === current) ?? null;
  const reading = playing ? roundClockAt(snap.time, playing, job.bout.round_length_s,
                                         segments.map((x) => [x.start_frame / video.fps, (x.end_frame + 1) / video.fps] as const),
                                         broadcast) : null;
  // a deduction goes to the round being played, between rounds to the one that just ended
  const entryRound = current ?? (live && (live.phase === "between" || live.phase === "after") ? live.round : null);
  const openSettings = () => {
    setTab("summary");
    setFocusSettings((n) => n + 1);
  };

  // "Sonucu gizle" (v2 Bölüm 5.3): the result shows only what was watched, per analysis
  const lastFrame = video.frame_count - 1;
  const end = useMemo(() => endFrame(judged, job.rounds, lastFrame, Math.round(video.fps / 2)),
                      [judged, job.rounds, lastFrame, video.fps]);
  const steps = useMemo(() => revealSteps(job.rounds, end), [job.rounds, end]);
  const { reveal, whole, show: showResult, hide: hideResult } = useReveal(job.job_id, frame, steps, end, job.rounds);
  // hiding again past the result's moment goes back to the start of the round it opens in
  const rehideResult = () => {
    setCardOpen(false);
    const rewind = hideResult();
    if (rewind !== null) clock.seek((rewind + 0.5) / video.fps);
  };
  const shownCells = useMemo(() => gateCells(cells, job.rounds, reveal, end), [cells, job.rounds, reveal, end]);
  const revealView: RevealView = { whole, round: (n) => roundShown(n, job.rounds, reveal, end), onShow: showResult };

  // the decision card (v2 Bölüm 5.4): opens when the playback reaches the result's moment
  const [cardOpen, setCardOpen] = useState(false);
  const cardOpenRef = useRef(false);
  cardOpenRef.current = cardOpen;
  const passed = useRef({ frame, playing: snap.playing });
  useEffect(() => {
    const before = passed.current;
    // a pause that comes with the end (before the last frame is presented) is still the playback
    passed.current = { frame, playing: snap.playing || (before.playing && frame === before.frame) };
    if (!judged || !(before.playing || snap.playing) || before.frame >= end || frame < end) return;
    setCardOpen(true);
    if (end < lastFrame - Math.round(video.fps / 2)) clock.pause(); // a stoppage: the moment stays on screen
  }, [frame, snap.playing, end, judged, lastFrame, video.fps, clock]);
  const tabsRef = useRef<HTMLDivElement>(null);
  const toTab = (t: Tab) => {
    setCardOpen(false);
    setTab(t);
    requestAnimationFrame(() => {
      tabsRef.current?.scrollIntoView({ block: "start", behavior: "smooth" });
      document.getElementById(`result-tabs-tab-${t}`)?.focus({ preventScroll: true });
    });
  };
  const replay = () => {
    setCardOpen(false);
    const stop = judged ? stoppage(judged) : null;
    clock.seek((replayFrame(job.rounds, stop, Math.round(REPLAY_LEAD_S * video.fps)) + 0.5) / video.fps);
    clock.play();
  };

  // the browser tab's title: the names at most, never the result
  useEffect(() => {
    document.title = REVEAL_LABELS.title(names.red, names.blue);
    return () => { document.title = REVEAL_LABELS.appTitle; };
  }, [names.red, names.blue]);

  // the mirror statistics of the judging tab: the round features (GET /features), asked when it opens
  const featuresKey = `${eventsKey ?? ""}|${scoringKey ?? ""}|${correctionsKey}|${matchKey}`;
  const [report, setReport] = useState<{ key: string; report: FeatureReport | null } | null>(null);
  useEffect(() => {
    if (tab !== "judging" || !eventsKey || report?.key === featuresKey) return;
    const c = new AbortController();
    api.features(job.job_id, null, c.signal).then((r) => setReport({ key: featuresKey, report: r }), () => {
      if (!c.signal.aborted) setReport({ key: featuresKey, report: null });
    });
    return () => c.abort();
  }, [tab, job.job_id, eventsKey, featuresKey, report?.key]);
  const mirror: MirrorOf = (n) => {
    if (report?.key !== featuresKey) return "loading";
    const sc = report.report ? roundScope(report.report.scopes, n) : null;
    return sc ? mirrorOf(sc) : null;
  };
  const thumb = (e: Evidence) => (e.frame === undefined ? null
    : <img src={urls.frame(job.job_id, e.frame, av.cache_key)} alt="" loading="lazy" decoding="async" width={160} height={90} />);
  const warnings = events && layers.strikes ? effectsAt(events.events, snap.time, excludedIds).warnings : [];

  // What the overlay draws for the frame presented at `time` (called per video frame).
  const sceneAt = useCallback((time: number): OverlayScene | null => {
    const f = frameAt(time, video.fps, video.frame_count);
    posesRef.current.ensure(f); // also prefetches the next chunk
    const rec = posesRef.current.get(f);
    if (!rec || rec === "loading") return null; // no data: draw nothing rather than guess
    const people: OverlayPerson[] = rec.detections.map((d) => {
      // fighter_id is only set when the identity is verified on this detection
      const side = sideOfFighter(d.fighter_id);
      const state = side ? rec.fighters.find((x) => x.fighter_id === d.fighter_id)?.state : undefined;
      return { keypoints: d.keypoints, role: side ?? "other", label: side ? names[side] : undefined,
               state: state === "occluded" ? "occluded" : "tracked" };
    });
    // Effects at this video time: the striking limb of the actor's current skeleton is
    // highlighted; without a visible limb only the measured joint position is marked.
    const fx = effectsAt(events?.events ?? [], time, excludedIds);
    const flashes: OverlayFlash[] = fx.flashes.map(({ event: e, strength }) => {
      const side = sideOfFighter(e.actor);
      const actor = side ? people.find((x) => x.role === side) : undefined;
      const joints = e.limb ? OVERLAY_STYLE.limbs[e.limb] : null;
      return { limb: actor && joints ? joints.map((j) => actor.keypoints[j]!).filter(Boolean) : null,
               at: e.location ?? null, side, strength };
    });
    const rings: OverlayRing[] = fx.rings.map(({ event: e, strength, labelled }) =>
      ({ x: e.location!.x, y: e.location!.y, strength, labelled }));
    const redP = people.find((x) => x.role === "red");
    const blueP = people.find((x) => x.role === "blue");
    const a = redP ? bodyCenter(redP.keypoints) : null;
    const b = blueP ? bodyCenter(blueP.keypoints) : null;
    const value = motion ? (motion.distance[sampleAt(motion.sample_ms, frameMs(f, video.fps))] ?? null) : null;
    return { people, flashes, rings, distance: a && b ? { a, b, value } : null };
  }, [video.fps, video.frame_count, names, events, motion, excludedIds]);
  const overlayLayers = useMemo(() => ({ ...layers, others }), [layers, others]);

  const record = poses.get(frame);
  const states = record && record !== "loading" ? record.fighters : [];
  const stateOf = (id: string) => states.find((s) => s.fighter_id === id)?.state;
  const anchors = tracking.anchors;

  const rename = (side: Side, name: string) => {
    const next = { ...names, [side]: name };
    api.setNames(job.job_id, next).catch((e: unknown) => setProblem(e instanceof Error ? e.message : String(e)));
  };
  const rerun = () => api.submitSelection(job.job_id, { anchors }).then(
    () => navigate({ mode: "analysis", screen: "processing", jobId: job.job_id }),
    (e: unknown) => setProblem(e instanceof Error ? e.message : String(e)));
  // One request: corners, names and selection change together on the server and every
  // result (identities, events, statistics, momentum) is derived again from the swapped
  // fighter ids, so no panel or drawing can disagree.
  // Rounds: the timeline edges and "add a round" save at once (manual always wins over automatic).
  const [roundBusy, setRoundBusy] = useState(false);
  const [roundProblem, setRoundProblem] = useState<string | null>(null);
  const [reprocessing, setReprocessing] = useState(false);
  const autoRounds = job.outputs.broadcast?.rounds ?? [];
  const saveRounds = (edits: RoundEdits) => {
    setRoundBusy(true);
    setRoundProblem(null);
    api.setRounds(job.job_id, edits).then((updated) => {
      setFresh(updated);
      setJudgingVersion((n) => n + 1);
    }, (e: unknown) => setRoundProblem(e instanceof Error ? e.message : String(e))).finally(() => setRoundBusy(false));
  };
  const roundEditing: RoundEditing = {
    onEdge: (index, edge, seconds) => saveRounds(moveEdge(editsOf(job.match), job.rounds, index, edge,
                                                          edge === "end" ? seconds * video.fps - 1 : seconds * video.fps,
                                                          video.fps, video.frame_count)),
    onRemove: (index) => saveRounds(removeRound(editsOf(job.match), index, autoRounds)),
  };
  const addRoundHere = () => {
    const next = addRound(editsOf(job.match), job.rounds, frame, video.fps, video.frame_count, job.bout.round_length_s,
                          job.bout.scheduled_rounds);
    if (next) saveRounds(next);
    else setRoundProblem(ROUND_EDIT_LABELS.noRoom);
  };
  const reprocess = () => {
    setReprocessing(true);
    api.reprocess(job.job_id).then(() => onRecalculate?.(),
                                   (e: unknown) => setProblem(e instanceof Error ? e.message : String(e)))
      .finally(() => setReprocessing(false));
  };

  const swap = () => {
    api.swapCorners(job.job_id).then(() => onRecalculate?.(),
                                     (e: unknown) => setProblem(e instanceof Error ? e.message : String(e)));
  };
  const quality = (side: Side) => {
    const legacy = tracking.fighters[side === "red" ? 0 : 1];
    if (!legacy || !timeline) return null;
    return (
      <TrackQuality side={side} quality={qualityIndexed && range ? qualityIn(qualityIndexed, side, range) : null}
                    legacy={legacy} frames={video.frame_count} now={stateOf(side === "red" ? "fighter_a" : "fighter_b")}
                    scopeNote={qualityIndexed ? scopeNote : null} />
    );
  };

  return (
    <div className="result">
      <ScoreStrip names={names} cells={shownCells} totals={totalsOf} totalsHidden={!whole} current={current} demo={false}
                  status={!eventsKey ? R.noMotion : judgingProblem ? STRIP_LABELS.failed : judged ? null
                    : STRIP_LABELS.loading}
                  actions={{ onRename: rename, onSwap: swap,
                             onReselect: () => navigate({ mode: "analysis", screen: "select", jobId: job.job_id }) }}
                  onRound={(n) => {
                    const r = job.rounds.find((x) => x.index === n);
                    if (r) clock.seek((r.start_frame + 0.5) / video.fps);
                  }} />
      {judged && <DecisionLine result={judged} names={names} demo={false} onConfirm={() => toTab("summary")}
                               reveal={{ whole, onShow: showResult, onHide: rehideResult }}
                               onCard={() => setCardOpen(true)} />}
      <div className="result__stage">
        {job.outdated.length > 0 && (
          <div className="outdated" role="status">
            <IconAlert />
            <div className="outdated__text">
              <strong>{OUTDATED_LABELS.title}</strong>
              <span>{OUTDATED_LABELS.text}</span>
            </div>
            <Button size="sm" variant="primary" disabled={reprocessing} onClick={reprocess}>
              {reprocessing ? OUTDATED_LABELS.busy : OUTDATED_LABELS.action}
            </Button>
          </div>
        )}
        <div ref={stageRef} className="stage stage--synced" style={{ aspectRatio: `${video.width} / ${video.height}` }}>
          <video ref={clock.attach} className="stage__video stage__video--contain" src={urls.video(job.job_id)}
                 playsInline preload="auto" onClick={() => clock.toggle()}
                 onDoubleClick={() => toggleFullscreen(stageRef.current)} />
          <OverlayCanvas clock={clock} width={video.width} height={video.height} sceneAt={sceneAt}
                         layers={overlayLayers} version={poses.loaded} />
          {record === "loading" && layers.skeleton && <span className="stage__loading">{R.posesLoading}</span>}
          {warnings.length > 0 && (
            <div className="majorwarn" role="status">
              {warnings.map(({ event: e, strength }) => {
                const side = sideOfFighter(e.actor);
                return (
                  <span key={e.event_id} className="majorwarn__item" style={{ opacity: strength }}>
                    <span className="majorwarn__icon" aria-hidden="true">!</span>
                    <span className="majorwarn__type">{R.majorWarning[e.type]}</span>
                    {/* the name as written: it is not upper-cased with the warning */}
                    {side && <span>· {names[side]}</span>}
                  </span>
                );
              })}
            </div>
          )}
          {cardOpen && judged && (
            <DecisionCard result={judged} names={names} demo={false} onClose={() => setCardOpen(false)}
                          onReview={() => toTab("judging")} onReplay={replay} onExport={() => toTab("export")}
                          onConfirm={() => toTab("summary")} />
          )}
          <div className="idbadges">
            {(["fighter_a", "fighter_b"] as const).map((id) => {
              const st = stateOf(id);
              if (!st || st === "tracked") return null;
              return (
                <span key={id} className={`idbadge idbadge--${st} idbadge--${id === "fighter_a" ? "red" : "blue"}`}>
                  {id === "fighter_a" ? names.red : names.blue}: {STATE_TEXT[st]}
                </span>
              );
            })}
          </div>
        </div>
        {!eventsKey && (
          <div className="inline-note">
            {R.noMotionNote}{" "}
            <button type="button" className="btn btn--sm btn--primary" onClick={() => void rerun()}>
              {R.runMotion}
            </button>
          </div>
        )}
        {problem && <p className="inline-warn">{problem}</p>}
      </div>
      <RoundCard live={eventsKey ? live : null} problem={liveProblem} unavailable={eventsKey ? null : R.noMotion}
                 result={judged}
                 reading={reading} names={names} demo={false} index={index} clock={clock} onSettings={openSettings}
                 entries={{ round: entryRound, onDeduction: setDeducting,
                            onInjury: () => setCorrecting({ mode: "injury", frame }) }} />
      <div className="result__controls">
        <PlaybackBar clock={clock} snap={snap} layers={layers} onLayers={setLayers} disabled={false}
                     layerKeys={["skeleton", "strikes", "distance"]}
                     syncNote={clock.mode === "fallback" ? R.syncFallback : null}
                     extra={
                       <>
                         <button type="button" className="toggle" aria-pressed={others} title={R.othersTitle}
                                 onClick={() => setOthers((v) => !v)}>
                           <span className="toggle__dot" aria-hidden="true" />{R.others}
                         </button>
                         <button type="button" className="btn btn--sm btn--ghost" title={R.fullscreenTitle}
                                 onClick={() => toggleFullscreen(stageRef.current)}>{R.fullscreen}</button>
                       </>
                     } />
        <Timeline clock={clock} time={snap.time} events={shownEvents} momentum={series} names={names} disabled={false}
                  excluded={segments.map((x) => [x.start_frame / video.fps, (x.end_frame + 1) / video.fps,
                                                 EXCLUSION_LABELS.reasons[x.reason]])}
                  rounds={job.rounds.map((r) => ({ index: r.index, startS: r.video_start_s, endS: r.video_end_s,
                                                   source: r.source }))}
                  roundEditing={roundBusy ? undefined : roundEditing} />
        <div className="roundbar">
          <button type="button" className="btn btn--sm" disabled={roundBusy} onClick={addRoundHere}>
            {roundBusy ? ROUND_EDIT_LABELS.saving : ROUND_EDIT_LABELS.add}
          </button>
          <span className="roundbar__help">{ROUND_EDIT_LABELS.help}</span>
          {roundProblem && <span className="inline-warn" role="alert">{roundProblem}</span>}
        </div>
        {eventsKey && (
          <ExclusionEditor jobId={job.job_id} frame={frame} fps={video.fps} frameCount={video.frame_count}
                           saved={job.exclusions} auto={job.auto_exclusions} eventFrames={eventFrames} clock={clock}
                           onJob={setFresh} />
        )}
      </div>
      <div ref={tabsRef} className="result__tabs">
        <Tabs id="result-tabs" label={R.tabsLabel} tabs={TABS} value={tab} onChange={setTab} className="rtabs" />
        <TabPanel id="result-tabs" tab={tab} className="result__panel">
          {tab === "summary" ? (
            <SummaryTab result={judged} problem={eventsKey ? judgingProblem : R.noMotion} names={names} index={index}
                        clock={clock} demo={false} focusSettings={focusSettings}
                        onSettingsShown={() => setFocusSettings(0)} reveal={revealView}
                        editing={{ job, onJob: setFresh, onSaved: () => setJudgingVersion((n) => n + 1) }} />
          ) : tab === "judging" ? (
            <JudgingPanel result={judged} problem={eventsKey ? judgingProblem : R.noMotion} names={names} index={index}
                          clock={clock} demo={false} mirror={mirror} thumb={thumb} reveal={revealView}
                          noRounds={job.rounds.length === 0} onSettings={openSettings}
                          userCard={{ card: userCard.card, deductions: job.match?.deductions ?? [], busy: userCard.busy,
                                      problem: userCard.problem, onChange: userCard.change }} />
          ) : tab === "stats" ? (
            eventsKey ? (
              <FeaturesPanel jobId={job.job_id} fps={video.fps} frame={frame} playing={snap.playing} rounds={job.rounds}
                             dataKey={`${eventsKey}|${scoringKey ?? ""}|${matchKey}`} movement={movement} />
            ) : <p className="inline-note">{R.noMotion}</p>
          ) : tab === "events" ? (
            <div className="evmom">
              <EventList events={tEvents} damage={damage} clock={clock} time={snap.time} names={names} demo={false}
                         selectedId={selectedId} onSelect={setSelectedId}
                         emptyText={eventsKey ? R.noEvents : R.noMotion}
                         editing={events ? editing : undefined}
                         foot={(unmatched.length > 0 || fixProblem) && (
                           <div className="events__foot">
                             {fixProblem && <p className="inline-warn" role="alert">{fixProblem}</p>}
                             {unmatched.length > 0 && (
                               <p className="cfix__unmatched" title={CORRECTION_LABELS.unmatchedHelp}>
                                 {CORRECTION_LABELS.unmatched(unmatched.length)}
                                 {unmatched.map((c) => (
                                   <button key={c.correction.correction_id} type="button" className="btn btn--sm btn--ghost"
                                           aria-label={CORRECTION_LABELS.undoAria(CORRECTION_LABELS.kinds[c.correction.kind])}
                                           onClick={() => editing.onUndo(c.correction.correction_id)}>
                                     {CORRECTION_LABELS.kinds[c.correction.kind]} · {CORRECTION_LABELS.undo}
                                   </button>
                                 ))}
                               </p>
                             )}
                           </div>
                         )} />
              <div className="evmom__side">
                <MomentumBar red={red} demo={false} insufficient={insufficient} excluded={excludedNow} />
                {momentum && (
                  <MomentumPanel contribs={momentum.contributions} params={momentum.parameters} tMs={tMs} iv={iv}
                                 names={names} selected={selected}
                                 unattributed={momentum.unattributed_event_ids.length} />
                )}
              </div>
            </div>
          ) : tab === "quality" ? (
            <QualityTab names={names}
                        scope={<ScopeBar scope={scope} onScope={setScope} rounds={job.rounds} frame={frame} range={rangeText} />}
                        red={quality("red")} blue={quality("blue")}>
              <div className="tracktab">
                <TrackingLanes clock={clock} time={snap.time} timeline={timeline} names={names}
                               review={tracking.review_points} />
                <TrackingLog jobId={job.job_id} tracking={tracking}
                             cuts={timeline?.cuts ?? job.outputs.tracking_prep?.cuts ?? []}
                             fps={video.fps} clock={clock} time={snap.time} names={names} />
              </div>
            </QualityTab>
          ) : (
            <ExportPanel job={job} result={judged} version={`${job.updated_at}|${featuresKey}`} whole={whole}
                         onShow={showResult} />
          )}
        </TabPanel>
      </div>
      {deducting !== null && (
        <DeductionDialog job={job} round={deducting} names={names} onClose={() => setDeducting(null)} onJob={savedMatch} />
      )}
      {correcting && (
        <CorrectionDialog target={correcting} jobId={job.job_id} fps={video.fps} names={names} corrections={corrections}
                          onClose={() => setCorrecting(null)} onJob={savedCorrection} />
      )}
    </div>
  );
}
