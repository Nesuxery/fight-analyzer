"""How sure the cards are (v2 Bölüm 4.4): the round drawn many times from the same items.

Each draw keeps an item with its detector confidence, lands a strike with its chance of
landing, keeps it with its fighter with the attribution confidence (otherwise it is the
opponent's) and draws a damage sign's severity within +- `severity_spread`. On top of that the
strikes the camera did not catch: every fighter's strike volume gets a relative uncertainty
from his catch rate, sqrt((1 - c) / (n + 1)) with c = base_catch x his visibility catch estimate
and n his expected landed strikes, so the less visible fighter's volume is less certain. The
volume factor is centred (median 1): nothing unmeasured is added to anyone, the confidence
only widens.

Every draw goes through the same decision and 10-8 rules as the point estimate (rules.py). The
cards always show the point estimate; the draws only give its probability. The same input and
seed always give the same draws (one generator per round: [seed, round number]).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from .round_input import ItemKind, RoundInput
from .rules import JudgeWeights, Table, catch_estimate, expected_credit, parts, quick_call
from .weights import Weights

EVEN = -1  # 10-10
SPLIT = -2  # the panel has no majority (only possible where 10-10 is)


@dataclass(frozen=True)
class RoundDraws:
    red: np.ndarray  # [judges, samples] red's points before deductions
    blue: np.ndarray
    winner: np.ndarray  # [judges, samples] 0 red, 1 blue, EVEN

    @property
    def panel(self) -> np.ndarray:
        """[samples]: the winner two or three judges agree on (EVEN for 10-10), SPLIT otherwise."""
        votes = [(self.winner == v).sum(0) for v in (0, 1, EVEN)]
        out = np.full(self.winner.shape[1], SPLIT, np.int8)
        for v, n in zip((0, 1, EVEN), votes):
            out[n * 2 > self.winner.shape[0]] = v
        return out

    @property
    def ten_eight(self) -> np.ndarray:
        """[samples]: a majority of the cards has 10-8 or wider."""
        wide = np.abs(self.red - self.blue) >= 2
        return wide.sum(0) * 2 > self.winner.shape[0]


def unseen_sigma(ri: RoundInput, t: Table, w: Weights) -> tuple[float, float]:
    """Relative uncertainty of each fighter's strike volume from his catch rate (see the module text)."""
    u = w.unseen
    share, _ = expected_credit(t)
    strike = t.kind == ItemKind.strike
    out = []
    for i, m in enumerate(ri.fighters):
        n = float(share[i][strike].sum())
        vis = catch_estimate(m, w)
        c = min(1.0, u.base_catch * (vis if vis is not None else u.unmeasured_visibility))
        out.append(min(u.max_sigma, float(np.sqrt((1.0 - c) / (n + 1.0)))))
    return out[0], out[1]


def draw_round(ri: RoundInput, judges: Sequence[JudgeWeights], w: Weights, seed: int,
               table: Table | None = None) -> RoundDraws:
    mc = w.monte_carlo
    size = mc.samples
    t = table if table is not None else Table.of(ri.items)
    n = t.kind.size
    rng = np.random.default_rng([seed, ri.number])
    happened = (rng.random((size, n)) < t.p_include) & (rng.random((size, n)) < t.p_land)
    keep = rng.random((size, n)) < t.p_owner
    spread = rng.random((size, n)) * 2.0 - 1.0
    damage = (t.kind == ItemKind.immediate) | (t.kind == ItemKind.cumulative)
    severity = np.where(damage, np.clip(t.severity * (1.0 + mc.severity_spread * spread), 0.0, 1.0), t.severity)
    owner = np.where(keep, t.fighter, 1 - t.fighter)
    present = np.stack([happened & (owner == 0), happened & (owner == 1)], axis=1)
    credit = present * (t.base_value * severity)[:, None, :]
    sigma = np.array(unseen_sigma(ri, t, w))
    volume = np.exp(rng.standard_normal((size, 2)) * sigma)
    p = parts(ri, t, credit, present, volume, w)

    red = np.empty((len(judges), size), np.int8)
    blue = np.empty_like(red)
    winner = np.empty_like(red)
    for j, jw in enumerate(judges):
        for s in range(size):
            win, loser, _ = quick_call(ri, p.effects(s, jw), jw, w, (float(volume[s, 0]), float(volume[s, 1])))
            if win is None:
                red[j, s] = blue[j, s] = 10
                winner[j, s] = EVEN
            else:
                red[j, s], blue[j, s] = (10, loser) if win == 0 else (loser, 10)
                winner[j, s] = win
    return RoundDraws(red=red, blue=blue, winner=winner)
