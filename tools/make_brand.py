"""Build the PureQoin brand files into public/brand/.

    python3 -m venv .venv && .venv/bin/pip install fonttools
    .venv/bin/python tools/make_brand.py /path/to/Geist-Bold.ttf

Geist (SIL Open Font License 1.1) is only used to turn the word "PureQoin" into
outlines, so the logo files render the same without the font installed.
PNG exports are made afterwards with rsvg-convert (see public/brand/BRAND.md).
"""
import os
import sys

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

OUT = os.path.join(os.path.dirname(__file__), "..", "public", "brand")
ORANGE = "#ff4f00"
INK = "#0d0d0e"       # --ink (light mode)
PAPER = "#ececee"     # --ink (dark mode)
NIGHT = "#141517"     # --bg (dark mode)
WHITE = "#ffffff"

# The mark on a 32-unit grid: rounded square, ring, orange slash (a Q that is
# also a magnifier: "verify it yourself"). Same geometry as the site header.
MARK = (
    '<rect width="32" height="32" rx="7" fill="{square}"/>'
    '<circle cx="15" cy="15" r="8" fill="none" stroke="{ring}" stroke-width="3"/>'
    '<path d="M19 19l6 6" stroke="' + ORANGE + '" stroke-width="3.5" stroke-linecap="round"/>'
)


def svg(w, h, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:g} {h:g}" role="img" aria-label="{title}">'
            f"<title>{title}</title>{body}</svg>\n")


def word_path(font_path, text, size):
    """Outline `text` at `size` units; returns (svg path d, advance width, cap height)."""
    f = TTFont(font_path)
    gs = f.getGlyphSet()
    cmap = f.getBestCmap()
    upm = f["head"].unitsPerEm
    s = size / upm
    pen = SVGPathPen(gs)
    x = 0.0
    for ch in text:
        g = cmap[ord(ch)]
        # font units are y-up; SVG is y-down: flip y, baseline at 0
        gs[g].draw(TransformPen(pen, (s, 0, 0, -s, x, 0)))
        x += gs[g].width * s
    cap = getattr(f["OS/2"], "sCapHeight", 0) or 700
    return pen.getCommands(), x, cap * s


def main(font_path):
    os.makedirs(OUT, exist_ok=True)
    files = {}
    # Marks
    files["mark.svg"] = svg(32, 32, MARK.format(square=INK, ring=WHITE), "PureQoin")
    files["mark-on-dark.svg"] = svg(32, 32, MARK.format(square=PAPER, ring=NIGHT), "PureQoin")
    files["favicon.svg"] = files["mark.svg"]
    # Wordmark: header proportions (26 px mark, 10 px gap, 18 px bold text)
    k = 32 / 26
    size, gap = 18 * k, 10 * k
    d, adv, cap = word_path(font_path, "PureQoin", size)
    base = 16 + cap / 2                      # centre the cap height on the mark
    w = 32 + gap + adv
    for name, text_fill, square, ring in (("logo.svg", INK, INK, WHITE), ("logo-on-dark.svg", PAPER, PAPER, NIGHT)):
        body = (MARK.format(square=square, ring=ring)
                + f'<path transform="translate({32 + gap:.3f} {base:.3f})" fill="{text_fill}" d="{d}"/>')
        files[name] = svg(round(w, 2), 32, body, "PureQoin")
    for name, content in files.items():
        with open(os.path.join(OUT, name), "w") as fh:
            fh.write(content)
        print("wrote", name)


if __name__ == "__main__":
    main(sys.argv[1])
