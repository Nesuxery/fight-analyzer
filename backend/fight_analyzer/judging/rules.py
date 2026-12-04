"""One virtual judge scores one round under the ABC 2025 criteria (v2 Bölüm 4.2).

1. Eligibility: too little of the round measured gives the most likely score anyway, with the
   `insufficient_data` flag; much unseen grappling flags `grappling_unmeasured` (the score rests
   on what was seen, and the hidden-opponent estimate is nobody's).
2. Effectiveness of each fighter: E = w1 * D_imm + w2 * D_cum + w3 * Dom.
   D_imm  immediate damage signs (knockdown, heavy head strike, wobble, forced retreat,
          submission danger): severity x confidence x attribution.
   D_cum  landed strikes with diminishing returns (scale x sqrt of the weighted expected landed
          strikes; a strike of unknown outcome lands with its prior), output drop, visible injury.
   Dom    dominance x duration: active control, one-sided time, successful grappling actions
          (takedown, reversal, submission attempt), an overwhelming pace; holding a position
          without strikes or threats weighs very little. Scaled by the effective time share.
   Striking and grappling add up on the same scale; there are no separate weights for them.
3. Winner: margin = (E_red - E_blue) / (E_red + E_blue); from `marginal` on, E decides.
4. Otherwise the last resort: aggressiveness or area control, whichever difference is larger
   (no order between them).
5. Otherwise a completed round is never 10-10: the first difference however small (E, the
   larger last-resort difference, significant strikes landed, significant attempts) decides
   and the round is "very close". A round that did not run its course may be 10-10.
6. 10-8 needs damage: (a) significant damage of the winner (a confident knockdown, or D_imm or
   D_cum over its threshold) and a round margin of at least `damage_margin`, or (b) serious
   dominance over much of the round, some damage and almost no offense of the loser (not when
   the grappling was unmeasured: the loser's offense may be unseen). 10-7: significant damage,
   overwhelming dominance over at least 70 % of the round, the loser's E at most a tenth.
7. Point deductions are taken from the penalised fighter's score of that round.
8. Two to four reasons: codes with their numbers and evidence (the text is a template).

Defense is never scored: a forced retreat or one-sided time is the attacker's effect.
Momentum is not read. Every weight and threshold comes from the weights file.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field, replace

import numpy as np

from fight_analyzer.contracts import (
    DamageType,
    DecidedBy,
    DominanceLevel,
    EdgeStrength,
    ReasonCode,
    Sensitivity,
    StrikeOutcome,
)

from .round_input import ACTIONS, FighterMeasures, Item, ItemKind, RoundInput
from .weights import Weights

__all__ = ["Sensitivity"]  # re-exported: what could turn a round (contracts.Sensitivity)

SIDES = ("red", "blue")
EXACT = 1e-9  # "however small" in the tie-break: any difference above float noise


@dataclass(frozen=True)
class JudgeWeights:
    judge_id: str
    w1: float
    w2: float
    w3: float


def judge_weights(w: Weights, judge_id: str) -> JudgeWeights:
    return JudgeWeights(judge_id, *w.judge(judge_id))


@dataclass(frozen=True)
class Reason:
    code: ReasonCode
    params: dict[str, float | int | str | None] = field(default_factory=dict)
    evidence: tuple[str, ...] = ()  # event ids (a damage sign without an event: its signal id)


@dataclass(frozen=True)
class Effect:
    """One fighter's effectiveness in the round, for one judge."""

    d_imm: float
    d_cum: float
    dom: float
    e: float
    landed: float  # weighted expected landed strikes
    unknown_landed: float  # the part of `landed` from strikes of unknown outcome
    actions: float  # successful grappling actions (weighted)
    dom_base: float  # dominance before the time-share scaling
    knockdown: bool  # a knockdown that is significant damage by itself
    pace: float | None  # offensive pace as read (volume-scaled in the visibility check)


@dataclass(frozen=True)
class Call:
    """A judge's score of a round."""

    judge_id: str
    red: int
    blue: int
    winner: int | None  # 0 red, 1 blue, None 10-10 (or equal after deductions)
    decided_by: DecidedBy
    margin: float  # (E_red - E_blue) / (E_red + E_blue)
    effects: tuple[Effect, Effect]
    significant_damage: tuple[bool, bool]
    dominance_level: tuple[DominanceLevel, DominanceLevel]
    reasons: tuple[Reason, ...]
    close: bool  # decided by the tie-break of a completed round ("very close")
    deductions: tuple[int, int] = (0, 0)


# ---- effectiveness ---------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Table:
    """The round's items as columns."""

    kind: np.ndarray
    fighter: np.ndarray
    value: np.ndarray  # value x severity
    base_value: np.ndarray  # value (strike weight or damage type weight)
    severity: np.ndarray  # damage signs' severity (1 for the rest)
    p_include: np.ndarray
    p_owner: np.ndarray
    p_land: np.ndarray
    unknown: np.ndarray
    qualifies: np.ndarray

    @classmethod
    def of(cls, items: Sequence[Item]) -> Table:
        def col(name: str, dtype) -> np.ndarray:
            return np.array([getattr(it, name) for it in items], dtype=dtype)
        base, sev = col("value", np.float64), col("severity", np.float64)
        return cls(kind=np.array([int(it.kind) for it in items], np.int8), fighter=col("fighter", np.int8),
                   value=base * sev, base_value=base, severity=sev,
                   p_include=col("p_include", np.float64), p_owner=col("p_owner", np.float64),
                   p_land=col("p_land", np.float64), unknown=col("unknown", bool), qualifies=col("qualifies", bool))


def expected_credit(t: Table) -> tuple[np.ndarray, np.ndarray]:
    """(share, present), each [2, n]: the expected share of every item credited to each fighter
    (happened x landed x his, the rest of the attribution to the opponent) and whether it is
    his as counted. The Monte Carlo (Bölüm 4.4) draws the same quantities instead."""
    base = t.p_include * t.p_land
    own = np.stack([t.fighter == 0, t.fighter == 1])
    share = np.where(own, base * t.p_owner, base * (1.0 - t.p_owner))
    return share, own


def _action_weights(w: Weights) -> np.ndarray:
    d = w.dominance
    out = np.zeros(len(ItemKind), np.float64)
    out[ItemKind.takedown] = d.takedown
    out[ItemKind.brief_takedown] = d.brief_takedown
    out[ItemKind.reversal] = d.reversal
    out[ItemKind.submission_attempt] = d.submission_attempt
    return out


def scaled_aggressiveness(ri: RoundInput, i: int, volume: float) -> float | None:
    """Aggressiveness with the attempt-based parts scaled (the visibility check); as measured at 1."""
    m = ri.fighters[i]
    if m.aggressiveness is None or volume == 1.0:
        return m.aggressiveness
    w = np.asarray(ri.aggr_weights, np.float64)
    parts = np.clip(np.asarray(m.aggr_parts, np.float64) * volume, 0.0, 1.0)
    return float(parts @ w / max(w.sum(), 1e-9))


@dataclass(frozen=True)
class Parts:
    """The judge-independent parts of the effectiveness, each [samples, 2] (red, blue). The point
    estimate is one sample of expectations; the Monte Carlo has one row per draw."""

    d_imm: np.ndarray
    d_cum: np.ndarray
    dom: np.ndarray
    landed: np.ndarray
    unknown_landed: np.ndarray
    actions: np.ndarray
    dom_base: np.ndarray
    knockdown: np.ndarray
    pace: np.ndarray  # NaN: not measurable

    def effect(self, s: int, i: int, jw: JudgeWeights) -> Effect:
        d_imm, d_cum, dom = float(self.d_imm[s, i]), float(self.d_cum[s, i]), float(self.dom[s, i])
        pace = float(self.pace[s, i])
        return Effect(d_imm=d_imm, d_cum=d_cum, dom=dom, e=jw.w1 * d_imm + jw.w2 * d_cum + jw.w3 * dom,
                      landed=float(self.landed[s, i]), unknown_landed=float(self.unknown_landed[s, i]),
                      actions=float(self.actions[s, i]), dom_base=float(self.dom_base[s, i]),
                      knockdown=bool(self.knockdown[s, i]), pace=None if np.isnan(pace) else pace)

    def effects(self, s: int, jw: JudgeWeights) -> tuple[Effect, Effect]:
        return self.effect(s, 0, jw), self.effect(s, 1, jw)

    def e(self, jw: JudgeWeights) -> np.ndarray:
        return jw.w1 * self.d_imm + jw.w2 * self.d_cum + jw.w3 * self.dom


def parts(ri: RoundInput, t: Table, credit: np.ndarray, present: np.ndarray, volume: np.ndarray,
          w: Weights) -> Parts:
    """credit [S, 2, n]: each item's weight credited to each fighter (share x value x severity);
    present [S, 2, n]: the item is his in the draw (a knockdown that is significant damage counts
    only then); volume [S, 2]: factor on the volume terms (landed strikes, pace, the attempt parts
    of aggressiveness), 1 as measured."""
    d, s = w.dominance, w.strikes
    kind = t.kind.astype(np.int64)
    strike = kind == ItemKind.strike
    immediate, cumulative = kind == ItemKind.immediate, kind == ItemKind.cumulative
    action_w = _action_weights(w)[kind] if kind.size else np.zeros(0)
    landed = volume * credit[..., strike].sum(-1)
    unknown = volume * credit[..., strike & t.unknown].sum(-1)
    d_imm = credit[..., immediate].sum(-1)
    d_cum = s.cumulative_scale * np.sqrt(landed) + credit[..., cumulative].sum(-1)
    # actions carry value 1, so their credit is their share
    actions = (credit * action_w).sum(-1)
    measured = np.array([np.nan if m.pace is None else m.pace for m in ri.fighters], np.float64)
    pace = measured * volume
    other = pace[:, ::-1]
    with np.errstate(invalid="ignore"):
        bonus = np.where(~np.isnan(pace) & ~np.isnan(other) & (pace >= d.pace_min) & (pace >= d.pace_ratio * other),
                         d.pace_bonus, 0.0)
    held = np.array([(d.active_control_per_min * m.active_control_s + d.passive_control_per_min * m.passive_control_s
                      + d.one_sided_per_min * m.one_sided_s) / 60.0 for m in ri.fighters], np.float64)
    dom_base = held + actions + bonus
    share = np.array([d.time_share_floor + (1.0 - d.time_share_floor) * m.time_share for m in ri.fighters])
    knockdown = (present & t.qualifies).any(-1) if t.qualifies.size else np.zeros(present.shape[:2], bool)
    return Parts(d_imm=d_imm, d_cum=d_cum, dom=dom_base * share, landed=landed, unknown_landed=unknown,
                 actions=actions, dom_base=dom_base, knockdown=knockdown, pace=pace)


def point_parts(ri: RoundInput, t: Table, w: Weights, volume: tuple[float, float] = (1.0, 1.0)) -> Parts:
    """The point estimate: every item's expected credit (one 'sample')."""
    share, present = expected_credit(t)
    return parts(ri, t, (share * t.value)[None], present[None], np.array([volume], np.float64), w)


def significant_damage(x: Effect, w: Weights) -> bool:
    t = w.ten_eight
    return x.knockdown or x.d_imm >= t.immediate or x.d_cum >= t.cumulative


def dominance_level(x: Effect, w: Weights) -> DominanceLevel:
    if x.dom >= w.ten_seven.dominance:
        return DominanceLevel.overwhelming
    if x.dom >= w.ten_eight.dominance:
        return DominanceLevel.serious
    if x.dom >= w.dominance_levels.some:
        return DominanceLevel.some
    return DominanceLevel.none


# ---- the judge's decision ----------------------------------------------------------------------------------------

def _diff(a: float | None, b: float | None) -> float | None:
    return None if a is None or b is None else a - b


def _r(x: float | None, n: int = 2) -> float | None:
    return None if x is None else round(float(x), n)


def decide(ri: RoundInput, eff: tuple[Effect, Effect], jw: JudgeWeights, w: Weights,
           volume: tuple[float, float] = (1.0, 1.0)) -> tuple[int | None, DecidedBy, float, dict, bool]:
    """(winner, decided_by, margin, params of the deciding reason, close)."""
    dec = w.decision
    e0, e1 = eff[0].e, eff[1].e
    diff = e0 - e1
    margin = diff / max(e0 + e1, dec.epsilon)
    if abs(margin) >= dec.marginal and abs(diff) >= dec.min_effective_diff:
        return (0 if diff > 0 else 1), DecidedBy.effective_techniques, margin, \
            {"red": _r(e0, 3), "blue": _r(e1, 3), "margin": _r(margin, 3)}, False
    agg = (scaled_aggressiveness(ri, 0, volume[0]), scaled_aggressiveness(ri, 1, volume[1]))
    area = (ri.fighters[0].area_control, ri.fighters[1].area_control)
    d_agg, d_area = _diff(*agg), _diff(*area)
    last = [(abs(x), by, x, vals) for x, by, vals in ((d_agg, DecidedBy.aggressiveness, agg),
                                                       (d_area, DecidedBy.area_control, area)) if x is not None]
    deciding = [c for c in last if c[0] >= dec.last_resort_min]
    if deciding:
        _, by, x, vals = max(deciding, key=lambda c: c[0])
        return (0 if x > 0 else 1), by, margin, {"red": _r(vals[0], 3), "blue": _r(vals[1], 3)}, False
    if ri.partial:
        return None, DecidedBy.even, margin, {"red": _r(e0, 3), "blue": _r(e1, 3)}, False
    largest_last = max(last, key=lambda c: c[0]) if last else None
    m0, m1 = ri.fighters
    chain = [("effective", diff, (e0, e1)),
             ("last_resort", largest_last[2] if largest_last else None, largest_last[3] if largest_last else None),
             ("landed", float(m0.significant_landed - m1.significant_landed), (m0.significant_landed, m1.significant_landed)),
             ("attempts", float(m0.significant_attempts - m1.significant_attempts),
              (m0.significant_attempts, m1.significant_attempts))]
    for by, x, vals in chain:
        if x is not None and abs(x) > EXACT:
            return (0 if x > 0 else 1), DecidedBy.tie_break, margin, \
                {"by": by, "red": _r(vals[0], 3), "blue": _r(vals[1], 3)}, True
    return None, DecidedBy.even, margin, {}, True


def _counts_by_type(items: Sequence[Item], i: int) -> dict[str, int]:
    out: dict[str, int] = {}
    for it in items:
        if it.fighter == i and it.damage_type is not None:
            out[it.damage_type.value] = out.get(it.damage_type.value, 0) + 1
    return out


def _evidence(items: Sequence[Item], kinds: Sequence[ItemKind], limit: int, *, landed_only: bool = False) -> tuple[str, ...]:
    chosen = [it for it in items if it.kind in kinds and (not landed_only or it.outcome == StrikeOutcome.landed)]
    chosen = sorted(chosen, key=lambda it: (-it.expected, it.time_s))[:limit]
    seen: list[str] = []
    for it in sorted(chosen, key=lambda it: it.time_s):
        if it.evidence_id not in seen:
            seen.append(it.evidence_id)
    return tuple(seen)


def _damage_reason(ri: RoundInput, eff: tuple[Effect, Effect]) -> Reason | None:
    signs = [it for it in ri.items if it.kind in (ItemKind.immediate, ItemKind.cumulative)]
    if not signs:
        return None
    params: dict[str, float | int | str | None] = {}
    for i, side in enumerate(SIDES):
        params[f"{side}_immediate"] = _r(eff[i].d_imm, 3)
        params[f"{side}_cumulative"] = _r(eff[i].d_cum, 3)
        for kind, n in _counts_by_type(signs, i).items():
            params[f"{side}_{kind}"] = n
    return Reason(ReasonCode.damage, params, _evidence(signs, (ItemKind.immediate, ItemKind.cumulative), 6))


def _strikes_reason(ri: RoundInput, eff: tuple[Effect, Effect]) -> Reason:
    params: dict[str, float | int | str | None] = {}
    for i, side in enumerate(SIDES):
        params[f"{side}_landed"] = _r(eff[i].landed, 1)
        params[f"{side}_significant_landed"] = ri.fighters[i].significant_landed
        params[f"{side}_significant_attempts"] = ri.fighters[i].significant_attempts
        params[f"{side}_unknown_share"] = _r(eff[i].unknown_landed / eff[i].landed, 2) if eff[i].landed > 0 else None
    return Reason(ReasonCode.strikes, params, _evidence(ri.items, (ItemKind.strike,), 4, landed_only=True))


def _dominance_reason(ri: RoundInput, eff: tuple[Effect, Effect], jw: JudgeWeights) -> Reason | None:
    grappling = any(it.kind in ACTIONS for it in ri.items)
    control = any(m.control_s > 0 or m.active_control_s > 0 for m in ri.fighters)
    weight = max(jw.w3 * x.dom for x in eff)
    if not (grappling or control) and weight < 0.25 * max(max(x.e for x in eff), 1e-9):
        return None
    params: dict[str, float | int | str | None] = {}
    for i, side in enumerate(SIDES):
        m = ri.fighters[i]
        params.update({f"{side}_active_control_s": _r(m.active_control_s, 1), f"{side}_control_s": _r(m.control_s, 1),
                       f"{side}_one_sided_s": _r(m.one_sided_s, 1), f"{side}_takedowns": m.takedowns,
                       f"{side}_reversals": m.reversals, f"{side}_submission_attempts": m.submission_attempts,
                       f"{side}_time_share": _r(m.time_share, 2), f"{side}_dominance": _r(eff[i].dom, 2)})
    return Reason(ReasonCode.dominance, params, _evidence(ri.items, ACTIONS, 4))


def size_of(ri: RoundInput, eff: tuple[Effect, Effect], winner: int, margin: float,
            w: Weights) -> tuple[int, ReasonCode | None]:
    """Loser's points (9, 8 or 7) when effective techniques decided, and the code of the size reason."""
    t8, t7 = w.ten_eight, w.ten_seven
    win, lose = eff[winner], eff[1 - winner]
    m_win = ri.fighters[winner]
    sig = significant_damage(win, w)
    some = win.d_imm + win.d_cum >= t8.some_damage
    if sig and win.dom >= t7.dominance and m_win.time_share >= t7.time_share and lose.e <= t7.loser_share_max * win.e:
        return 7, ReasonCode.ten_seven
    if sig and abs(margin) >= t8.damage_margin:
        return 8, ReasonCode.ten_eight_damage
    loser_low = lose.pace is not None and lose.pace <= t8.loser_pace_max and lose.e <= t8.loser_share_max * win.e
    if (not ri.grappling_unmeasured and win.dom >= t8.dominance and m_win.time_share >= t8.dominance_time_share
            and some and loser_low):
        return 8, ReasonCode.ten_eight_dominance
    if sig:
        return 9, ReasonCode.ten_eight_margin_short
    if win.dom >= t8.dominance and not some:
        return 9, ReasonCode.no_ten_eight_without_damage
    return 9, None


def _points(ri: RoundInput, eff: tuple[Effect, Effect], winner: int, margin: float,
            w: Weights) -> tuple[int, Reason | None]:
    """Loser's points (9, 8 or 7) and the reason about the size of the win."""
    pts, code = size_of(ri, eff, winner, margin, w)
    if code is None:
        return pts, None
    win, lose = eff[winner], eff[1 - winner]
    m_win = ri.fighters[winner]
    side = SIDES[winner]
    params: dict[ReasonCode, dict[str, float | int | str | None]] = {
        ReasonCode.ten_seven: {"side": side, "dominance": _r(win.dom), "time_share": _r(m_win.time_share),
                               "knockdown": int(win.knockdown), "immediate": _r(win.d_imm, 3)},
        ReasonCode.ten_eight_damage: {"side": side, "margin": _r(abs(margin), 3), "knockdown": int(win.knockdown),
                                      "immediate": _r(win.d_imm, 3), "cumulative": _r(win.d_cum, 3)},
        ReasonCode.ten_eight_dominance: {"side": side, "dominance": _r(win.dom), "time_share": _r(m_win.time_share),
                                         "damage": _r(win.d_imm + win.d_cum, 3), "loser_pace": _r(lose.pace)},
        ReasonCode.ten_eight_margin_short: {"side": side, "margin": _r(abs(margin), 3),
                                            "needed": w.ten_eight.damage_margin},
        ReasonCode.no_ten_eight_without_damage: {"side": side, "dominance": _r(win.dom)},
    }
    return pts, Reason(code, params[code])


def quick_call(ri: RoundInput, eff: tuple[Effect, Effect], jw: JudgeWeights, w: Weights,
               volume: tuple[float, float]) -> tuple[int | None, int, bool]:
    """(winner, loser's points, close) without reasons: the Monte Carlo's draw of a judge's round.
    The same decision and 10-8 rules as `score`."""
    winner, by, margin, _, close = decide(ri, eff, jw, w, volume)
    if winner is None:
        return None, 10, close
    if by != DecidedBy.effective_techniques:
        return winner, 9, close
    return winner, size_of(ri, eff, winner, margin, w)[0], close


DECIDING = {DecidedBy.effective_techniques: ReasonCode.effective_techniques,
            DecidedBy.aggressiveness: ReasonCode.aggressiveness, DecidedBy.area_control: ReasonCode.area_control,
            DecidedBy.tie_break: ReasonCode.tie_break}


def score(ri: RoundInput, jw: JudgeWeights, w: Weights, volume: tuple[float, float] = (1.0, 1.0),
          table: Table | None = None) -> Call:
    """The judge's point estimate of the round (before point deductions)."""
    t = table if table is not None else Table.of(ri.items)
    eff = point_parts(ri, t, w, volume).effects(0, jw)
    winner, by, margin, params, close = decide(ri, eff, jw, w, volume)
    first = (Reason(DECIDING[by], params) if by in DECIDING
             else Reason(ReasonCode.even_partial if ri.partial else ReasonCode.tie_unbroken, params))
    loser = 10
    size = None
    if winner is not None:
        loser, size = (_points(ri, eff, winner, margin, w) if by == DecidedBy.effective_techniques else (9, None))
    # the most telling reasons first, two to four in all
    candidates = [size]
    damage = _damage_reason(ri, eff)
    strikes = _strikes_reason(ri, eff)
    candidates += [damage or strikes]
    if ri.grappling_unmeasured:
        candidates.append(Reason(ReasonCode.grappling_unmeasured, {"unknown_share": _r(ri.unknown_share),
                                                                   "hidden_share": _r(ri.hidden_share)}))
    if ri.insufficient_data:
        candidates.append(Reason(ReasonCode.insufficient_data, {"measured_share": _r(ri.measured_share)}))
    candidates.append(_dominance_reason(ri, eff, jw))
    if damage is not None:
        candidates.append(strikes)
    reasons = (first, *[r for r in candidates if r is not None][:3])
    pts = [10, 10]
    if winner is not None:
        pts[1 - winner] = loser
    return Call(judge_id=jw.judge_id, red=pts[0], blue=pts[1], winner=winner, decided_by=by, margin=margin,
                effects=eff, significant_damage=(significant_damage(eff[0], w), significant_damage(eff[1], w)),
                dominance_level=(dominance_level(eff[0], w), dominance_level(eff[1], w)), reasons=reasons, close=close)


def with_deductions(call: Call, taken: tuple[int, int]) -> Call:
    """Points taken by the referee in this round come off the penalised fighter's score: a point
    taken from the winner of a 10-9 makes it 9-9, one taken from the loser makes it 10-8."""
    if not any(taken):
        return call
    red, blue = max(0, call.red - taken[0]), max(0, call.blue - taken[1])
    winner = None if red == blue else 0 if red > blue else 1
    reason = Reason(ReasonCode.deduction, {"red": taken[0], "blue": taken[1]})
    reasons = (call.reasons[0], reason, *call.reasons[1:3])
    return replace(call, red=red, blue=blue, winner=winner, reasons=reasons, deductions=taken)


# ---- the round as a whole (the same for every judge) ----------------------------------------------------------

@dataclass(frozen=True)
class Edge:
    side: int | None
    strength: EdgeStrength
    red: float
    blue: float


def _edge(a: float, b: float, w: Weights) -> Edge:
    g = w.edges
    if max(a, b) < g.min_score:
        return Edge(None, EdgeStrength.none, round(a, 3), round(b, 3))
    r = abs(a - b) / max(a + b, w.decision.epsilon)
    if r < g.slight:
        return Edge(None, EdgeStrength.none, round(a, 3), round(b, 3))
    strength = EdgeStrength.slight if r < g.clear else EdgeStrength.clear if r < g.large else EdgeStrength.large
    return Edge(0 if a > b else 1, strength, round(a, 3), round(b, 3))


def edges(ri: RoundInput, call: Call, w: Weights) -> tuple[Edge, Edge]:
    """(damage edge, grappling edge) of the round from a judge's call (judge A for the round's
    summary): who was ahead and how clearly. The grappling edge is 'unmeasured' when much of
    the grappling could not be seen."""
    jw = judge_weights(w, call.judge_id)
    eff = call.effects
    damage = _edge(jw.w1 * eff[0].d_imm + jw.w2 * eff[0].d_cum, jw.w1 * eff[1].d_imm + jw.w2 * eff[1].d_cum, w)
    if ri.grappling_unmeasured:
        return damage, Edge(None, EdgeStrength.unmeasured, 0.0, 0.0)
    d = w.dominance
    t = Table.of(ri.items)
    share, _ = expected_credit(t)
    sub = t.kind == ItemKind.immediate
    danger = np.array([it.damage_type == DamageType.submission_danger for it in ri.items], bool) & sub \
        if ri.items else np.zeros(0, bool)
    scores = []
    for i in (0, 1):
        m = ri.fighters[i]
        scores.append((d.active_control_per_min * m.active_control_s + d.passive_control_per_min * m.passive_control_s)
                      / 60.0 + eff[i].actions + float((share[i] * t.value)[danger].sum()))
    return damage, _edge(scores[0], scores[1], w)


def top_attacks(ri: RoundInput, call: Call, w: Weights, limit: int = 5) -> list[tuple[str, int, float]]:
    """The most effective attacks of the round: (event id, fighter, contribution to E), largest first.
    A strike and the damage sign it caused are one attack."""
    jw = judge_weights(w, call.judge_id)
    s, d = w.strikes, w.dominance
    t = Table.of(ri.items)
    share, _ = expected_credit(t)
    action_w = _action_weights(w)
    found: dict[tuple[str, int], float] = {}
    for k, it in enumerate(ri.items):
        i = it.fighter
        c = float(share[i, k]) * it.value * it.severity
        eff = call.effects[i]
        if it.kind == ItemKind.immediate:
            v = jw.w1 * c
        elif it.kind == ItemKind.cumulative:
            v = jw.w2 * c
        elif it.kind == ItemKind.strike:
            v = jw.w2 * s.cumulative_scale * c / (2.0 * np.sqrt(max(eff.landed, 1.0)))
        else:
            ts = ri.fighters[i].time_share
            v = jw.w3 * float(share[i, k]) * action_w[it.kind] * (d.time_share_floor + (1 - d.time_share_floor) * ts)
        if v > 0:
            key = (it.evidence_id, i)
            found[key] = found.get(key, 0.0) + v
    ranked = sorted(found.items(), key=lambda kv: (-kv[1], kv[0][0]))[:limit]
    return [(eid, i, round(float(v), 4)) for (eid, i), v in ranked]


# ---- what could turn the round (confidence only) --------------------------------------------------------------

def catch_estimate(m: FighterMeasures, w: Weights) -> float | None:
    """How much of his strikes the camera can be expected to catch, from how he was seen:
    (1 - factor x share with his back to the camera) x share of frames with his wrists measured."""
    if m.facing_away is None or m.wrists is None:
        return None
    return max(0.05, (1.0 - w.visibility.facing_away_factor * m.facing_away) * m.wrists)


def visibility_gap(ri: RoundInput, w: Weights) -> tuple[int, float] | None:
    """(less visible fighter, factor his volume would need) when the catch estimates differ enough."""
    c = [catch_estimate(m, w) for m in ri.fighters]
    if c[0] is None or c[1] is None:
        return None
    low = 0 if c[0] < c[1] else 1
    factor = min(w.visibility.max_factor, c[1 - low] / c[low])
    return (low, round(factor, 3)) if factor >= w.visibility.min_gap else None


def sensitivity(ri: RoundInput, jw: JudgeWeights, w: Weights, call: Call) -> frozenset[Sensitivity]:
    """What would turn this judge's round (the call before deductions) to the other fighter or
    to 10-10. Nothing here changes a score or invents a measurement: the visibility check only
    asks whether the round would turn if the less visible fighter's volume terms were as large as
    the estimated catch gap; strikes and events stay as detected."""
    out: set[Sensitivity] = set()
    gap = visibility_gap(ri, w)
    if gap is not None:
        low, factor = gap
        volume = (factor, 1.0) if low == 0 else (1.0, factor)
        if score(ri, jw, w, volume).winner != call.winner:
            out.add(Sensitivity.visibility)
    if any(it.unknown for it in ri.items):
        known = ri.with_items(tuple(it for it in ri.items if not it.unknown))
        if score(known, jw, w).winner != call.winner:
            out.add(Sensitivity.unknown_outcomes)
    if ri.unattributed:
        for i in (0, 1):
            given = tuple(replace(u, fighter=i, p_owner=1.0) for u in ri.unattributed)
            if score(ri.with_items(ri.items + given), jw, w).winner != call.winner:
                out.add(Sensitivity.unattributed)
                break
    return frozenset(out)
