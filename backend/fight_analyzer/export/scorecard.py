"""The score card as PNG and PDF ("Skor kartı", v2 Bölüm 5.8): A4 portrait, light and printable.
The fighters, every scheduled round with the three virtual judges' scores and the panel's result,
the judges' totals, the result and the "AI tahmini" note; the user's own card and the official
result when the user entered them. Always the light theme (CLAUDE.md): the colours are the light
theme's tokens (frontend/src/styles/tokens.css, checked by tests/test_scorecard_export.py).

Raster through Pillow (no new dependency, user decision 4-A): 300 dpi for the files, lower for
the preview. Sizes are in points (1/72 inch), so every resolution looks the same. Text uses the
Windows fonts like the MP4 export (export/render.py).
"""

from __future__ import annotations

import io
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from PIL import Image, ImageDraw

from fight_analyzer.contracts import (
    Corner,
    JudgingResult,
    OfficialResult,
    PointDeduction,
    UserScorecard,
)

from . import cards as cards_mod
from . import labels as L
from .render import _font
from .scoreboard import Cell, cells, judge_ids, totals

A4_PT = (595.28, 841.89)
PRINT_DPI = 300
PREVIEW_DPI = 96
MARGIN = 42.0

# the light theme's tokens (frontend/src/styles/tokens.css :root); never the dark ones
PALETTE: dict[str, str] = {
    "surface": "#ffffff",
    "surface-muted": "#f1f1ee",
    "border": "#deded9",
    "border-strong": "#858580",
    "text-1": "#0e0e10",
    "text-2": "#52524c",
    "text-3": "#6e6e68",
    "text-on-fill": "#ffffff",
    "ink": "#0e0e10",
    "red": "#d0142c",
    "red-soft": "#fdeef0",
    "blue": "#2457c5",
    "blue-soft": "#edf2fc",
}
CORNER_COLOR = {Corner.red: "red", Corner.blue: "blue"}
SOFT = {Corner.red: "red-soft", Corner.blue: "blue-soft"}


@dataclass(frozen=True)
class ScorecardInput:
    result: JudgingResult
    names: dict[Corner, str]
    deductions: Sequence[PointDeduction]
    user_card: UserScorecard | None
    official: OfficialResult | None
    made_at: datetime


class _Page:
    """Drawing in points on an A4 page at a resolution."""

    def __init__(self, dpi: int) -> None:
        self.k = dpi / 72
        self.img = Image.new("RGB", (round(A4_PT[0] * self.k), round(A4_PT[1] * self.k)), PALETTE["surface"])
        self.draw = ImageDraw.Draw(self.img)

    def font(self, size: float, bold: bool = False):
        return _font(max(1, round(size * self.k)), bold)

    def width(self, text: str, size: float, bold: bool = False) -> float:
        return self.font(size, bold).getlength(text) / self.k

    def fit(self, text: str, size: float, bold: bool, max_w: float) -> str:
        """The text, cut with an ellipsis to `max_w` points."""
        if self.width(text, size, bold) <= max_w:
            return text
        while text and self.width(text + "…", size, bold) > max_w:
            text = text[:-1]
        return text.rstrip() + "…"

    def text(self, x: float, y: float, text: str, size: float, color: str = "text-1", bold: bool = False,
             anchor: str = "ls") -> None:
        """`y` is the baseline for anchors ending in 's'."""
        self.draw.text((x * self.k, y * self.k), text, font=self.font(size, bold), fill=PALETTE[color], anchor=anchor)

    def rect(self, x0: float, y0: float, x1: float, y1: float, fill: str | None = None, outline: str | None = None,
             radius: float = 0, width: float = 0.75) -> None:
        box = (x0 * self.k, y0 * self.k, x1 * self.k, y1 * self.k)
        self.draw.rounded_rectangle(box, radius=radius * self.k, fill=PALETTE[fill] if fill else None,
                                    outline=PALETTE[outline] if outline else None,
                                    width=max(1, round(width * self.k)) if outline else 0)

    def line(self, x0: float, y0: float, x1: float, y1: float, color: str = "border", width: float = 0.75) -> None:
        self.draw.line((x0 * self.k, y0 * self.k, x1 * self.k, y1 * self.k), fill=PALETTE[color],
                       width=max(1, round(width * self.k)))

    def dot(self, x: float, y: float, r: float, color: str) -> None:
        self.draw.ellipse(((x - r) * self.k, (y - r) * self.k, (x + r) * self.k, (y + r) * self.k), fill=PALETTE[color])

    def wrap(self, text: str, size: float, max_w: float, bold: bool = False) -> list[str]:
        lines: list[str] = []
        line = ""
        for word in text.split():
            nxt = f"{line} {word}".strip()
            if line and self.width(nxt, size, bold) > max_w:
                lines.append(line)
                line = word
            else:
                line = nxt
        return lines + ([line] if line else [])


def _cell_text(c: Cell, names: dict[Corner, str]) -> tuple[str, str | None, Corner | None]:
    """(main text, small note, the corner whose dot it gets)."""
    if c.kind == "score":
        who = names[c.winner] if c.winner else L.CELL["even"]
        return f"{c.red}-{c.blue}  {who}", None, c.winner
    if c.kind == "unmeasured":
        hint = f"en olası {c.red}-{c.blue}" if c.red is not None and c.blue is not None else None
        return L.CELL["unmeasured"], hint, None
    if c.kind == "split":
        return L.CELL["split"], None, None
    if c.kind == "not_scored":
        return L.CELL["not_scored"], L.NOT_SCORED_WHY.get(c.why or "", None), None
    if c.kind == "stopped":
        return L.stop_text(c.method, c.time_s), L.CARD["stopped"], c.winner  # type: ignore[arg-type]
    if c.kind == "not_fought":
        return L.CELL["not_fought"], None, None
    return "—", None, None


def render(doc: ScorecardInput, dpi: int = PRINT_DPI) -> Image.Image:
    res = doc.result
    names = doc.names
    p = _Page(dpi)
    W = A4_PT[0]
    x0, x1 = MARGIN, W - MARGIN
    demo = res.data_origin.value == "demo"

    # brand, title and the estimate tag
    p.text(x0, MARGIN + 10, L.CARD["brand"], 10, "text-2", bold=True)
    tag = L.DEMO if demo else L.DISCLAIMER
    tw = p.width(tag, 9, True) + 16
    p.rect(x1 - tw, MARGIN - 2, x1, MARGIN + 15, fill="ink", radius=8.5)
    p.text(x1 - tw / 2, MARGIN + 6.5, tag, 9, "text-on-fill", bold=True, anchor="mm")
    p.text(x0, MARGIN + 44, L.CARD["title"], 26, bold=True)

    # the fighters
    y = MARGIN + 66
    half = (x1 - x0 - 16) / 2
    for k, corner in enumerate((Corner.red, Corner.blue)):
        bx = x0 + k * (half + 16)
        p.rect(bx, y, bx + half, y + 58, fill=SOFT[corner], radius=6)
        p.rect(bx, y, bx + 5, y + 58, fill=CORNER_COLOR[corner], radius=2)
        p.text(bx + 16, y + 20, L.CORNER[corner], 9, "text-2")
        p.text(bx + 16, y + 44, p.fit(names[corner], 19, True, half - 26), 19, bold=True)

    # the result
    y += 74
    o = res.outcome
    p.rect(x0, y, x1, y + 70, fill="surface-muted", radius=6)
    if o.winner is not None and not o.withheld and (o.type.value != "finish" or o.user_confirmed):
        p.rect(x0, y, x0 + 5, y + 70, fill=CORNER_COLOR[o.winner], radius=2)
    p.text(x0 + 16, y + 18, L.CARD["result"], 9, "text-2")
    p.text(x0 + 16, y + 40, p.fit(L.outcome_line(o, names), 15, True, x1 - x0 - 32), 15, bold=True)
    note = L.DEMO if demo else L.DISCLAIMER
    if o.confidence is not None and not demo:
        note += " · " + L.CARD["confidence"] + ": " + L.CARD["level"](L.LEVEL[o.confidence.level.value],
                                                                    round(o.confidence.p_result * 100))
    p.text(x0 + 16, y + 59, note, 9, "text-2")

    # the rounds table
    y += 92
    ids = judge_ids(res)
    show_user = doc.user_card is not None and len(doc.user_card.rounds) > 0
    widths = [44.0] + [58.0] * len(ids) + [0.0, 74.0] + ([66.0] if show_user else [])
    flex = (x1 - x0) - sum(widths)
    widths[1 + len(ids)] = flex
    cols = [x0]
    for w in widths:
        cols.append(cols[-1] + w)
    heads = [L.CARD["round"], *(L.CARD["judge"](j) for j in ids), L.CARD["panel"], L.CARD["confidence"]] + (
        [L.CARD["user"]] if show_user else [])
    for k, h in enumerate(heads):
        p.text(cols[k] + 6, y + 12, p.fit(h, 8.5, False, widths[k] - 8), 8.5, "text-2", bold=True)
    y += 20
    p.line(x0, y, x1, y, "border-strong")
    all_cells = cells(res)
    # the user's total counts the rounds the AI totals count (frontend model/userCard.ts → countedRounds)
    counted = cards_mod.counted_rounds(res)
    row_h = 34.0
    for c in all_cells:
        jr = next((r for r in res.rounds if r.index == c.index), None)
        off = c.kind in ("not_fought", "not_scored")
        if c.kind == "stopped":
            p.rect(x0, y, x1, y + row_h, fill="surface-muted")
        p.text(cols[0] + 6, y + 21, L.round_label(c.index), 11, "text-3" if off else "text-1", bold=True)
        for k, jid in enumerate(ids):
            js = next((j for j in c.judges if j.judge_id == jid), None)
            txt = L.score(js.red, js.blue) if js else "—"
            p.text(cols[1 + k] + 6, y + 21, txt, 11, "text-3" if c.kind == "unmeasured" else "text-1")
        main, small, corner = _cell_text(c, names)
        px = cols[1 + len(ids)] + 6
        if corner is not None:
            p.dot(px + 3.5, y + 17, 3.5, CORNER_COLOR[corner])
            px += 12
        avail = cols[2 + len(ids)] - px - 6
        if small:
            p.text(px, y + 15, p.fit(main, 10.5, True, avail), 10.5, "text-3" if off else "text-1", bold=True)
            p.text(px, y + 28, p.fit(small, 8, False, avail), 8, "text-2")
        else:
            p.text(px, y + 21, p.fit(main, 10.5, True, avail), 10.5, "text-3" if off else "text-1", bold=True)
        conf = jr.confidence if jr is not None and c.kind in ("score", "unmeasured", "split") else None
        if conf is not None:
            p.text(cols[2 + len(ids)] + 6, y + 15, L.LEVEL[conf.level.value], 9.5, "text-1")
            p.text(cols[2 + len(ids)] + 6, y + 28, f"%{round(conf.p_result * 100)}"
                   + (f" · {L.CARD['grade_short'](L.GRADE[jr.data_quality.grade.value])}"
                      if jr.data_quality and jr.data_quality.grade
                      else ""), 8, "text-2")
        else:
            p.text(cols[2 + len(ids)] + 6, y + 21, "—", 9.5, "text-3")
        if show_user:
            u = cards_mod.user_round(doc.user_card, c.index, doc.deductions)
            ux = cols[3 + len(ids)] + 6
            p.text(ux, y + 21, u.text() if u and c.kind not in ("stopped", "not_fought") else "—", 11,
                   "text-1" if u else "text-3")
        y += row_h
        p.line(x0, y, x1, y)
    # totals
    t, through = totals(res)
    if t:
        label = L.CARD["total_through"](through) if through else L.CARD["total"]
        p.text(cols[0] + 6, y + 21, p.fit(label, 9.5, True, widths[0] + 6 + widths[1] * len(ids)), 9.5, bold=True)
        by = {x.judge_id: x for x in t}
        for k, jid in enumerate(ids):
            if jid in by and through is None:
                p.text(cols[1 + k] + 6, y + 21, f"{by[jid].red}-{by[jid].blue}", 11, bold=True)
        if through is not None:  # the label is long: the totals go into the result column
            p.text(cols[1 + len(ids)] + 6, y + 21, "   ".join(f"{x.judge_id} {x.red}-{x.blue}" for x in t), 11,
                   bold=True)
        if show_user:
            ut = cards_mod.user_total(doc.user_card, doc.deductions, counted)
            if ut is not None:
                p.text(cols[3 + len(ids)] + 6, y + 21, ut.text(), 11, bold=True)
        y += row_h
        p.line(x0, y, x1, y, "border-strong")
    if show_user:
        y += 16
        p.text(x0, y, f"{L.CARD['user']}: {L.CARD['user_note']}", 8.5, "text-2")
    if doc.deductions:
        y += 16
        listed = ", ".join(L.CARD["deduction"](d.round, names[cards_mod.CORNER_OF[d.fighter_id]], d.points)
                           for d in sorted(doc.deductions, key=lambda d: d.round))
        p.text(x0, y, p.fit(f"{L.CARD['deductions']}: {listed}", 8.5, False, x1 - x0), 8.5, "text-2")

    # the official result
    off = doc.official
    if off is not None:
        y += 28
        p.text(x0, y, L.CARD["official"], 13, bold=True)
        p.text(x0 + p.width(L.CARD["official"], 13, True) + 10, y, L.CARD["official_note"], 8.5, "text-2")
        y += 20
        p.text(x0, y, p.fit(cards_mod.official_line(off, names), 11.5, True, x1 - x0), 11.5, bold=True)
        judges = [j for j in off.judges if j.rounds]
        for k, j in enumerate(judges, start=1):
            y += 17
            scores = sorted(j.rounds, key=lambda s: s.round)
            text = "  ".join(f"R{s.round} {cards_mod.points(s).text()}" for s in scores)
            total = cards_mod.official_total(scores)
            label = L.CARD["official_judge"](k, j.name)
            p.text(x0, y, p.fit(label, 9.5, True, 170), 9.5, "text-1", bold=True)
            p.text(x0 + 176, y, p.fit(text + (f"   = {total.text()}" if total else ""), 9.5, False, x1 - x0 - 176),
                   9.5, "text-1")

    # the footer
    fy = A4_PT[1] - MARGIN
    p.line(x0, fy - 52, x1, fy - 52)
    for k, line in enumerate(p.wrap(L.DISCLAIMER_LONG, 8.5, x1 - x0)[:2]):
        p.text(x0, fy - 36 + k * 12, line, 8.5, "text-2")
    if not demo:
        p.text(x0, fy, L.CARD["rules"](res.weights_version, res.engine_version, res.samples), 8, "text-3")
    p.text(x1, fy, L.CARD["made"](doc.made_at.astimezone().strftime("%d.%m.%Y %H:%M")), 8, "text-3", anchor="rs")
    return p.img


def png_bytes(doc: ScorecardInput, dpi: int = PRINT_DPI) -> bytes:
    buf = io.BytesIO()
    render(doc, dpi).save(buf, format="PNG", dpi=(dpi, dpi), optimize=True)
    return buf.getvalue()


def pdf_bytes(doc: ScorecardInput, dpi: int = PRINT_DPI) -> bytes:
    buf = io.BytesIO()
    render(doc, dpi).save(buf, format="PDF", resolution=dpi, title=L.CARD["title"], author=L.CARD["brand"],
                          subject=L.DISCLAIMER, creator=L.CARD["brand"])
    return buf.getvalue()


def corner_names(red: str, blue: str) -> dict[Corner, str]:
    return {Corner.red: red, Corner.blue: blue}

