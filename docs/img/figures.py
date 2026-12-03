"""Writes the README figure in docs/img from one definition.

    python docs/img/figures.py            rewrite the SVG files
    python docs/img/figures.py --check    exit 1 if a file on disk differs

The figure exists in a light and a dark variant. Both come from the same
drawing function, so their geometry cannot drift: only the palette changes.
Standard library only. Coordinates are CSS pixels at README width (880),
and every color is a key of PALETTE. The visual system is the one the
wwcargo-billing-platform case study uses, copied rather than reinvented.

Every box names something src/noctix_engine does today; the one stage that
is not built is drawn as not built. Identifiers inside running prose (the
frame title, the Act note, the halt card) stay in the sans face; the mono
face is for function names standing on their own.
"""

from __future__ import annotations

import sys
from collections.abc import Callable, Sequence
from html import escape
from pathlib import Path
from typing import Literal

HERE = Path(__file__).resolve().parent

Theme = Literal["light", "dark"]

SANS = (
    "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', "
    "Helvetica, Arial, sans-serif"
)
MONO = (
    "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, "
    "'Liberation Mono', monospace"
)

# GitHub Primer colors, so the figure looks native on either page theme.
# Wires use three of them: accent for data, held for the halt path, muted
# for the record.
PALETTE: dict[str, dict[str, str]] = {
    "dark": {
        "page": "#0d1117",
        "text": "#e6edf3",
        "muted": "#8b949e",
        "border": "#30363d",
        "panel": "#161b22",
        "accent": "#58a6ff",
        "ok": "#3fb950",
        "held": "#d29922",
        "problem": "#f85149",
    },
    "light": {
        "page": "#ffffff",
        "text": "#1f2328",
        "muted": "#656d76",
        "border": "#d0d7de",
        "panel": "#f6f8fa",
        "accent": "#0969da",
        "ok": "#1a7f37",
        "held": "#9a6700",
        "problem": "#d1242f",
    },
}
PAD = 14  # text never sits closer than this to its box edge


class Fig:
    """One SVG drawing on a transparent background."""

    def __init__(self, width: int, height: int, theme: Theme) -> None:
        self.width, self.height, self.pal = width, height, PALETTE[theme]
        self.parts: list[str] = []

    def box(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        stroke: str = "border",
        fill: str | None = "panel",
        weight: float = 1,
        dashed: bool = False,
    ) -> None:
        """Rounded rectangle, inset by half its stroke so the edge is crisp."""
        paint = self.pal[fill] if fill else "none"
        thick = "" if weight == 1 else f' stroke-width="{weight:g}"'
        dash = ' stroke-dasharray="5 4"' if dashed else ""
        self.parts.append(
            f'<rect x="{x + weight / 2:g}" y="{y + weight / 2:g}" '
            f'width="{w - weight:g}" height="{h - weight:g}" rx="6" '
            f'fill="{paint}" stroke="{self.pal[stroke]}"{thick}{dash}/>'
        )

    def text(
        self,
        x: float,
        y: float,
        s: str,
        size: int = 13,
        color: str = "text",
        bold: bool = False,
        mono: bool = False,
        anchor: str = "start",
    ) -> None:
        """One line of text; y is the baseline."""
        attrs = f'x="{x:g}" y="{y:g}" fill="{self.pal[color]}"'
        if mono:  # function names standing on their own
            weight = "600 " if bold else ""
            attrs += f' style="font:{weight}{size}px {MONO}" xml:space="preserve"'
        else:
            attrs += f' font-size="{size}"'
            if bold:
                attrs += ' font-weight="600"'
        if anchor != "start":
            attrs += f' text-anchor="{anchor}"'
        self.parts.append(f"<text {attrs}>{escape(s, quote=False)}</text>")

    def lines(
        self,
        x: float,
        y: float,
        rows: Sequence[str],
        step: int = 18,
        size: int = 13,
        color: str = "text",
        mono: bool = False,
    ) -> None:
        for i, row in enumerate(rows):
            self.text(x, y + i * step, row, size=size, color=color, mono=mono)

    def card(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        title: str,
        rows: Sequence[str],
        stroke: str = "border",
        color: str = "muted",
    ) -> None:
        """A box with a 15px semibold title and 13px lines under it."""
        self.box(x, y, w, h, stroke=stroke)
        self.text(x + PAD, y + 27, title, size=15, bold=True)
        self.lines(x + PAD, y + 47, rows, color=color)

    def wire(
        self,
        *points: tuple[float, float],
        color: str = "accent",
        head: bool = True,
    ) -> None:
        """Orthogonal connector through the points, arrowhead at the end.

        A connector that turns a corner is passed as one call, so the
        corner is drawn as one mitred line.
        """
        paint = self.pal[color]
        (x0, y0), (x1, y1) = points[-2:]
        dx, dy = (x1 > x0) - (x1 < x0), (y1 > y0) - (y1 < y0)
        pts = list(points)
        if head:  # stop the line at the head's base
            pts[-1] = (x1 - 6 * dx, y1 - 6 * dy)
        path = " ".join(f"{x:g},{y:g}" for x, y in pts)
        self.parts.append(
            f'<polyline points="{path}" fill="none" '
            f'stroke="{paint}" stroke-width="1.5"/>'
        )
        if head:
            bx, by = x1 - 7 * dx, y1 - 7 * dy
            tri = (
                f"{x1:g},{y1:g} {bx - 3.5 * dy:g},{by + 3.5 * dx:g} "
                f"{bx + 3.5 * dy:g},{by - 3.5 * dx:g}"
            )
            self.parts.append(f'<polygon points="{tri}" fill="{paint}"/>')

    def svg(self, title: str) -> str:
        head = (
            f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'viewBox="0 0 {self.width} {self.height}" '
            f'width="{self.width}" height="{self.height}" role="img" '
            f'style="font:13px {SANS}">'
        )
        body = "\n".join(self.parts)
        return f"{head}\n<title>{escape(title)}</title>\n{body}\n</svg>\n"


# --------------------------------------------------------------------------- #
# Three columns with equal 36px gaps: inputs 0-188, the frame 224-632, the
# record and the report 668-880. Stages inside the frame are 74 tall and
# 88 apart, so the last text row of each keeps PAD above the box edge.
INPUT_W = 188
FRAME_X, FRAME_W = 224, 408
STAGE_X, STAGE_W = 250, 356
RIGHT_X, RIGHT_W = 668, 212
STAGE_TOP, STAGE_STEP, STAGE_H = 62, 88, 74
FRAME_H = STAGE_TOP + 3 * STAGE_STEP + STAGE_H + 44
WHAT_X = 336  # one column for every stage description


def stage_mid(i: int) -> int:
    return STAGE_TOP + i * STAGE_STEP + STAGE_H // 2


def first_slice(f: Fig) -> None:
    """The two inputs, the four stages as slice.py sequences them, the record
    written alongside, the report, and the halt path."""
    # Left: the two documents run_first_slice reads. Exactly one bank source.
    bank_y = stage_mid(0) - 49
    books_y = bank_y + 106
    f.card(
        0,
        bank_y,
        INPUT_W,
        98,
        "Bank statement",
        ["CSV or PDF, exactly one:", "its period, balances", "and every line"],
    )
    f.card(
        0,
        books_y,
        INPUT_W,
        98,
        "Trust books",
        ["the firm's interchange", "CSV: journal balance", "and per-client ledgers"],
    )
    f.wire((INPUT_W, stage_mid(0)), (FRAME_X, stage_mid(0)))
    f.wire(
        (INPUT_W, books_y + 49), (206, books_y + 49), (206, stage_mid(0)), head=False
    )

    # Center: one call, four stages top to bottom, as slice.py orders them.
    f.box(FRAME_X, 0, FRAME_W, FRAME_H, stroke="muted", fill=None, weight=1.5)
    f.text(STAGE_X, 27, "run_first_slice: one call, read-only", size=15, bold=True)
    f.text(STAGE_X, 47, "each stage appends to the run record", color="muted")
    stages: list[tuple[str, str, list[tuple[str, bool]], bool]] = [
        (
            "Ingest",
            "hostile documents in, proven values out",
            [("parse_bank_csv / parse_bank_pdf", True), ("parse_trust_books", True)],
            True,
        ),
        (
            "Verify",
            "three balances agree to the cent",
            [("reconcile", True), ("find_stale_client_funds", True)],
            True,
        ),
        (
            "Act",
            "not built: act/ is an empty package",
            [
                ('the run records intent "none"', False),
                ("and takes no external action", False),
            ],
            False,
        ),
        (
            "Report",
            "Markdown a client can read",
            [
                ("render_three_way_report", True),
                ("its SHA-256 digest is stored, not the text", False),
            ],
            True,
        ),
    ]
    for i, (name, what, rows, built) in enumerate(stages):
        y = STAGE_TOP + i * STAGE_STEP
        if i:
            f.wire((282, y - 14), (282, y))
        if built:
            f.box(STAGE_X, y, STAGE_W, STAGE_H)
            f.text(264, y + 24, name, size=15, bold=True)
        else:
            f.box(STAGE_X, y, STAGE_W, STAGE_H, fill=None, dashed=True)
            f.text(264, y + 24, name, size=15, bold=True, color="muted")
        f.text(WHAT_X, y + 24, what, color="muted")
        for j, (row, mono) in enumerate(rows):
            f.text(264, y + 43 + j * 17, row, color="muted", mono=mono)
    f.text(
        STAGE_X, FRAME_H - 20, "a discrepancy still completes the run", color="muted"
    )

    # Right, top: the record every stage writes to, read back after the run.
    f.card(
        RIGHT_X,
        0,
        RIGHT_W,
        170,
        "Run record",
        [
            "SQLite, append-only,",
            "each event hash-chained",
            "to the one before it;",
            "a halt is recorded too;",
            "reopened cold after a",
            "completed run, re-verified",
        ],
    )
    f.wire((FRAME_X + FRAME_W, 85), (RIGHT_X, 85), color="muted")

    # Right, bottom: the one output a person reads.
    f.card(
        RIGHT_X,
        stage_mid(3) - 50,
        RIGHT_W,
        100,
        "The report",
        [
            "balanced, or every finding",
            "with its evidence, plus the",
            "stale-funds review",
        ],
    )
    f.wire((STAGE_X + STAGE_W, stage_mid(3)), (RIGHT_X, stage_mid(3)))

    # Below: a stage that cannot proceed ends the run, loudly and on record.
    halt_y = FRAME_H + 24
    f.wire(
        (FRAME_X + FRAME_W // 2, FRAME_H),
        (FRAME_X + FRAME_W // 2, halt_y),
        color="held",
    )
    f.card(
        FRAME_X,
        halt_y,
        FRAME_W,
        82,
        "A stage that cannot proceed",
        [
            "halts the run with a client-readable reason, written to",
            "the record; the caller gets SliceError with the same words",
        ],
        stroke="held",
        color="text",
    )


FIGURES: dict[str, tuple[Callable[[Fig], None], int, int, str]] = {
    "first-slice": (
        first_slice,
        880,
        FRAME_H + 24 + 82,
        "A bank statement and the firm's trust books enter run_first_slice, which "
        "ingests, verifies, records a refusal to act, and reports; every stage "
        "appends to a hash-chained run record, and a stage that cannot proceed "
        "halts the run.",
    ),
}


def build() -> dict[str, str]:
    """Return {file name: SVG text} for every figure and theme."""
    out: dict[str, str] = {}
    for name, (draw, width, height, title) in FIGURES.items():
        for theme in ("light", "dark"):
            fig = Fig(width, height, theme)
            draw(fig)
            out[f"{name}-{theme}.svg"] = fig.svg(title)
    return out


def main() -> int:
    check = "--check" in sys.argv[1:]
    files = build()
    stale: list[str] = []
    for name, svg in files.items():
        path = HERE / name
        data = svg.encode("utf-8")
        if not check:
            path.write_bytes(data)
        elif not path.exists() or path.read_bytes() != data:
            stale.append(name)
    if stale:
        print("differs from figures.py:", ", ".join(stale))
        return 1
    print("checked" if check else "wrote", len(files), "files in", HERE.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
