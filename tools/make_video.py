"""Render the PureQoin promo video (1920x1080, 30 fps, ~79 s, silent).

    python3 -m venv .venv && .venv/bin/pip install fonttools pycairo
    .venv/bin/python tools/make_video.py FONT_DIR OUT.mp4 [--stills DIR]

FONT_DIR holds Geist-Regular/Medium/Bold.ttf and GeistMono-Regular/Medium.ttf
(SIL OFL 1.1). Frames are drawn with cairo and piped to ffmpeg (H.264).
Every figure on screen comes from the project's published results; update
FACTS when the results change.
"""
import math
import os
import subprocess
import sys

import cairo
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont

W, H, FPS = 1920, 1080, 30

# ---------------------------------------------------------------- facts ----
FACTS = {
    "mac_1000": ("998 payments/s", "95 % final within 1.6 s", "4 validators on one machine"),
    "mac_wan": ("997 payments/s", "95 % final within 2.3 s", "80 ms between validators (simulated)"),
    "oci_100": ("100 payments/s", "95 % final within 2.4 s", "four free 1-core cloud servers"),
    "infer": ("1.9 s", "0.42 s"),   # generate vs check, SmolLM2-135M
}


def hexc(h, a=1.0):
    h = h.lstrip("#")
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)


NIGHT, PANEL, PAPER, MUTE, RULE = hexc("141517"), hexc("1c1d20"), hexc("ececee"), hexc("a3a6ad"), hexc("33353a")
ORANGE, ORANGE_T, OFF = hexc("ff4f00"), hexc("ff7a3d"), hexc("45474d")


# ----------------------------------------------------------------- text ----
class CairoPen(BasePen):
    def __init__(self, gs, ctx):
        super().__init__(gs)
        self.ctx = ctx

    def _moveTo(self, p):
        self.ctx.move_to(*p)

    def _lineTo(self, p):
        self.ctx.line_to(*p)

    def _curveToOne(self, a, b, c):
        self.ctx.curve_to(*a, *b, *c)

    def _closePath(self):
        self.ctx.close_path()


class Font:
    def __init__(self, path):
        self.f = TTFont(path)
        self.gs = self.f.getGlyphSet()
        self.cmap = self.f.getBestCmap()
        self.upm = self.f["head"].unitsPerEm
        self.cap = getattr(self.f["OS/2"], "sCapHeight", 700) or 700

    def width(self, s, size):
        return sum(self.gs[self.cmap.get(ord(c), "space")].width for c in s) * size / self.upm

    def draw(self, ctx, s, x, y, size):
        k = size / self.upm
        pen = CairoPen(self.gs, ctx)
        for c in s:
            g = self.gs[self.cmap.get(ord(c), "space")]
            ctx.save()
            ctx.translate(x, y)
            ctx.scale(k, -k)
            g.draw(pen)
            ctx.restore()
            x += g.width * k
        return x


FONTS = {}


def text(ctx, s, x, y, size, w="r", col=PAPER, a=1.0, align="l"):
    f = FONTS[w]
    wd = f.width(s, size)
    if align == "c":
        x -= wd / 2
    elif align == "r":
        x -= wd
    ctx.new_path()
    f.draw(ctx, s, x, y, size)
    ctx.set_source_rgba(col[0], col[1], col[2], col[3] * a)
    ctx.fill()
    return wd


def rich(ctx, parts, x, y, size, a=1.0, align="l"):
    """parts: [(string, weight, colour)] on one line."""
    total = sum(FONTS[w].width(s, size) for s, w, _ in parts)
    if align == "c":
        x -= total / 2
    for s, w, col in parts:
        x += text(ctx, s, x, y, size, w, col, a)
    return total


# --------------------------------------------------------------- helpers ----
def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def ease(v):
    v = clamp(v)
    return 4 * v * v * v if v < 0.5 else 1 - (-2 * v + 2) ** 3 / 2


def ap(t, t0, dur=0.6):
    """appearance 0..1 starting at t0"""
    return ease((t - t0) / dur)


def rrect(ctx, x, y, w, h, r):
    ctx.new_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def src(ctx, col, a=1.0):
    ctx.set_source_rgba(col[0], col[1], col[2], col[3] * a)


def check(ctx, x, y, s, col, a=1.0, lw=None):
    ctx.new_path()
    ctx.move_to(x - 0.45 * s, y)
    ctx.line_to(x - 0.12 * s, y + 0.32 * s)
    ctx.line_to(x + 0.5 * s, y - 0.36 * s)
    ctx.set_line_width(lw or s * 0.18)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    src(ctx, col, a)
    ctx.stroke()


def mark(ctx, cx, cy, size, a=1.0, draw=1.0):
    """The PureQoin mark (32-unit grid), centred; `draw` animates it in."""
    k = size / 32
    ctx.save()
    ctx.translate(cx - 16 * k, cy - 16 * k)
    ctx.scale(k, k)
    s1 = ease(draw / 0.35)
    ctx.save()
    ctx.translate(16, 16)
    ctx.scale(0.6 + 0.4 * s1, 0.6 + 0.4 * s1)
    ctx.translate(-16, -16)
    rrect(ctx, 0, 0, 32, 32, 7)
    src(ctx, PAPER, a * s1)
    ctx.fill()
    ctx.restore()
    s2 = ease((draw - 0.25) / 0.45)
    if s2 > 0:
        ctx.new_path()
        ctx.arc(15, 15, 8, -math.pi / 2, -math.pi / 2 + 2 * math.pi * s2)
        ctx.set_line_width(3)
        src(ctx, NIGHT, a)
        ctx.stroke()
    s3 = ease((draw - 0.65) / 0.35)
    if s3 > 0:
        ctx.new_path()
        ctx.move_to(19, 19)
        ctx.line_to(19 + 6 * s3, 19 + 6 * s3)
        ctx.set_line_width(3.5)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        src(ctx, ORANGE, a)
        ctx.stroke()
    ctx.restore()


def wordmark(ctx, x, cy, size, a=1.0):
    """mark + 'PureQoin' with header proportions; x = left edge."""
    mark(ctx, x + size / 2, cy, size, a)
    fs = size * 18 / 26
    cap = FONTS["b"].cap * fs / FONTS["b"].upm
    return size + size * 10 / 26 + text(ctx, "PureQoin", x + size + size * 10 / 26, cy + cap / 2, fs, "b", PAPER, a)


def wordmark_width(size):
    return size + size * 10 / 26 + FONTS["b"].width("PureQoin", size * 18 / 26)


def chip(ctx, x, y, kind, label, a=1.0, size=26):
    """status chip: kind in {'done','part','next'}"""
    pad, ic = 18, size * 1.05
    tw = FONTS["m"].width(label, size)
    w, h = pad + ic + 14 + tw + pad, size * 2.1
    rrect(ctx, x, y, w, h, h / 2)
    src(ctx, PANEL, a)
    ctx.fill_preserve()
    src(ctx, ORANGE if kind != "next" else RULE, a * (0.9 if kind != "next" else 1))
    ctx.set_line_width(2)
    ctx.stroke()
    cx, cy = x + pad + ic / 2, y + h / 2
    if kind == "done":
        check(ctx, cx, cy, ic * 0.9, ORANGE_T, a)
    elif kind == "part":
        ctx.new_path(); ctx.arc(cx, cy, ic * 0.42, 0, 2 * math.pi); ctx.set_line_width(3); src(ctx, ORANGE_T, a); ctx.stroke()
        ctx.new_path(); ctx.arc(cx, cy, ic * 0.42, math.pi / 2, 3 * math.pi / 2); ctx.close_path(); src(ctx, ORANGE_T, a); ctx.fill()
    else:
        ctx.new_path(); ctx.arc(cx, cy, ic * 0.3, 0, 2 * math.pi); src(ctx, MUTE, a); ctx.fill()
    cap = FONTS["m"].cap * size / FONTS["m"].upm
    text(ctx, label, x + pad + ic + 14, cy + cap / 2, size, "m", PAPER, a)
    return w


def heading(ctx, t, num, title, sub, x=120):
    a1, a2, a3 = ap(t, 0.0), ap(t, 0.25), ap(t, 0.6)
    text(ctx, num, x, 210 - 12 * (1 - a1), 30, "mono", ORANGE_T, a1)
    text(ctx, title, x, 292 - 14 * (1 - a2), 74, "b", PAPER, a2)
    for i, line in enumerate(sub):
        text(ctx, line, x, 356 + 44 * i, 33, "r", MUTE, a3)


def grid(ctx):
    src(ctx, RULE, 0.35)
    ctx.set_line_width(1)
    for gx in range(0, W + 1, 80):
        ctx.move_to(gx + 0.5, 0); ctx.line_to(gx + 0.5, H)
    for gy in range(0, H + 1, 80):
        ctx.move_to(0, gy + 0.5); ctx.line_to(W, gy + 0.5)
    ctx.stroke()


# --------------------------------------------------------------- scenes ----
def s_hook(ctx, t, d):
    a1 = ap(t, 0.3, 0.8)
    text(ctx, "Every crypto coin is protected", W / 2, 300, 72, "b", PAPER, a1, "c")
    text(ctx, "by a digital signature.", W / 2, 390, 72, "b", PAPER, a1, "c")
    a2 = ap(t, 3.0, 0.8)
    rich(ctx, [("A large quantum computer could ", "b", PAPER), ("forge", "b", ORANGE_T), (" it.", "b", PAPER)], W / 2, 520, 60, a2, "c")
    # padlock opens
    cx, cy = W / 2, 760
    open_ = ap(t, 4.4, 0.7)
    al = ap(t, 1.0, 0.8)
    ctx.set_line_width(7)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.new_path()
    lift = 34 * open_
    ctx.move_to(cx - 44, cy - 20 - lift)
    ctx.line_to(cx - 44, cy - 70 - lift)
    ctx.arc(cx, cy - 70 - lift, 44, math.pi, 2 * math.pi)
    ctx.line_to(cx + 44, cy - 20 - lift * (1 - open_) - 0)
    src(ctx, PAPER, al)
    ctx.stroke()
    rrect(ctx, cx - 74, cy - 24, 148, 118, 16)
    src(ctx, PAPER, al)
    ctx.fill()
    if open_ > 0:
        ctx.new_path()
        ctx.move_to(cx - 6, cy - 24); ctx.line_to(cx + 10, cy + 14); ctx.line_to(cx - 8, cy + 44); ctx.line_to(cx + 8, cy + 94)
        ctx.set_line_width(6)
        src(ctx, ORANGE, open_)
        ctx.stroke()
    a3 = ap(t, 6.2, 0.7)
    text(ctx, "Shor's algorithm breaks the elliptic-curve signatures used by Bitcoin and Ethereum.", W / 2, 960, 30, "r", MUTE, a3, "c")


def s_logo(ctx, t, d):
    dr = clamp((t - 0.2) / 1.6)
    size = 150
    total = wordmark_width(size)
    x0 = W / 2 - total / 2
    mark(ctx, x0 + size / 2, 430, size, 1.0, dr)
    a = ap(t, 1.6, 0.6)
    fs = size * 18 / 26
    cap = FONTS["b"].cap * fs / FONTS["b"].upm
    text(ctx, "PureQoin", x0 + size + size * 10 / 26 + 20 * (1 - a), 430 + cap / 2, fs, "b", PAPER, a)
    a2 = ap(t, 2.6, 0.7)
    text(ctx, "Post-quantum money you can check yourself.", W / 2, 640, 50, "m", PAPER, a2, "c")
    a3 = ap(t, 4.2, 0.6)
    labels = [("1", "Evolve with cryptography"), ("2", "Mine with a purpose, green"), ("3", "Final in seconds")]
    widths = [FONTS["m"].width(f"{n}  {s}", 30) + 60 for n, s in labels]
    x = W / 2 - (sum(widths) + 40 * 2) / 2
    for i, ((n, s), wd) in enumerate(zip(labels, widths)):
        ai = ap(t, 4.2 + 0.25 * i, 0.5)
        rrect(ctx, x, 740, wd, 70, 35)
        src(ctx, PANEL, ai); ctx.fill_preserve(); src(ctx, RULE, ai); ctx.set_line_width(2); ctx.stroke()
        rich(ctx, [(n + "  ", "mono", ORANGE_T), (s, "m", PAPER)], x + wd / 2, 786, 30, ai, "c")
        x += wd + 40
    _ = a3


def card(ctx, x, y, w, h, title, lines, a, dim=0.0):
    rrect(ctx, x, y, w, h, 18)
    src(ctx, PANEL, a); ctx.fill_preserve()
    src(ctx, RULE, a); ctx.set_line_width(2); ctx.stroke()
    text(ctx, title, x + 36, y + 70, 48, "b", PAPER, a * (1 - 0.55 * dim))
    for i, ln in enumerate(lines):
        text(ctx, ln, x + 36, y + 122 + 40 * i, 28, "r", MUTE, a * (1 - 0.55 * dim))


def s_goal1(ctx, t, d):
    heading(ctx, t, "GOAL 01", "Cryptography that can evolve",
            ["Two independent signature families from the new NIST standards."])
    ya = 470
    a_acc = ap(t, 1.2)
    # accounts block
    rrect(ctx, 120, ya + 60, 300, 230, 18)
    src(ctx, PANEL, a_acc); ctx.fill_preserve(); src(ctx, RULE, a_acc); ctx.set_line_width(2); ctx.stroke()
    text(ctx, "Accounts", 156, ya + 130, 40, "b", PAPER, a_acc)
    text(ctx, "wallets & validators", 156, ya + 175, 26, "r", MUTE, a_acc)
    for i in range(10):
        ctx.new_path(); ctx.arc(160 + i * 24, ya + 240, 7, 0, 2 * math.pi); src(ctx, PAPER, a_acc * 0.8); ctx.fill()
    a1, a2 = ap(t, 1.6), ap(t, 2.1)
    sunset = ap(t, 6.0, 0.5)
    card(ctx, 760, ya, 520, 200, "ML-DSA", ["FIPS 204 · lattice-based", "everyday payments & votes"], a1, sunset)
    card(ctx, 760, ya + 240, 520, 200, "SLH-DSA", ["FIPS 205 · hash-based, 2 families", "recovery keys & anchors"], a2)
    # flows
    def flow(y_to, col, a, speed=1.0, phase=0.0):
        x0, y0, x1 = 420, ya + 175, 760
        ctx.new_path(); ctx.move_to(x0, y0)
        ctx.curve_to(x0 + 160, y0, x1 - 160, y_to, x1, y_to)
        src(ctx, col, a * 0.5); ctx.set_line_width(3); ctx.stroke()
        for k in range(4):
            u = ((t * 0.35 * speed + k / 4 + phase) % 1.0)
            bx = (1 - u) ** 3 * x0 + 3 * (1 - u) ** 2 * u * (x0 + 160) + 3 * (1 - u) * u * u * (x1 - 160) + u ** 3 * x1
            by = (1 - u) ** 3 * y0 + 3 * (1 - u) ** 2 * u * y0 + 3 * (1 - u) * u * u * y_to + u ** 3 * y_to
            ctx.new_path(); ctx.arc(bx, by, 7, 0, 2 * math.pi); src(ctx, col, a); ctx.fill()
    reroute = ap(t, 8.4, 0.8)
    f1 = ap(t, 3.0) * (1 - sunset)
    if f1 > 0:
        flow(ya + 100, ORANGE, f1)
    f2 = max(ap(t, 3.0) * 0.35, reroute)
    flow(ya + 340, ORANGE if reroute > 0.5 else PAPER, f2, phase=0.5)
    # sunset stamp
    if sunset > 0:
        ctx.save()
        ctx.translate(1020, ya + 100)
        ctx.rotate(-0.12)
        s = 1.3 - 0.3 * sunset
        ctx.scale(s, s)
        rrect(ctx, -150, -42, 300, 84, 10)
        src(ctx, PANEL, sunset); ctx.fill_preserve()
        src(ctx, ORANGE, sunset); ctx.set_line_width(6); ctx.stroke()
        text(ctx, "SUNSET", 0, 18, 50, "b", ORANGE_T, sunset, "c")
        ctx.restore()
    # captions on the right
    ac1 = ap(t, 5.6)
    text(ctx, "If one family is broken,", 1360, ya + 90, 34, "m", PAPER, ac1)
    text(ctx, "validators retire it by vote.", 1360, ya + 136, 34, "m", PAPER, ac1)
    ac2 = ap(t, 8.6)
    text(ctx, "Accounts move on with their", 1360, ya + 260, 34, "m", PAPER, ac2)
    text(ctx, "hash-based keys.", 1360, ya + 306, 34, "m", PAPER, ac2)
    text(ctx, "No hard fork.", 1360, ya + 360, 34, "b", ORANGE_T, ac2)
    ach = ap(t, 10.6)
    chip(ctx, 120, 950, "done", "Demonstrated: sunset drill on the test network · Rust & Go clients and a Python verifier agree", ach, 25)


def s_goal2(ctx, t, d):
    heading(ctx, t, "GOAL 02", "Mining with a purpose, and green",
            ["No hash race: rewards pay for work people need,", "like AI inference and hard search problems."])
    y0 = 500
    a1 = ap(t, 1.4)
    text(ctx, "Hash puzzle", 120, y0, 30, "m", MUTE, a1)
    hexs = "9f3a0c7be1d2486f5a0b3c9e7d1f2a4c6e8b0d2f4a6c8e0b2d4f6a8c0e2b4d6f"
    off = int(t * 18) % 32
    text(ctx, hexs[off:off + 30], 120, y0 + 44, 26, "mono", OFF, a1)
    text(ctx, "result thrown away", 120, y0 + 84, 25, "r", MUTE, a1)
    a2 = ap(t, 2.4)
    text(ctx, "PureQoin job", 120, y0 + 150, 30, "m", PAPER, a2)
    answer = "Quantum-safe keys protect your funds."
    n = int(clamp((t - 3.0) / 3.0) * len(answer))
    text(ctx, "AI:", 120, y0 + 194, 26, "mono", ORANGE_T, a2)
    text(ctx, answer[:n] + ("_" if n < len(answer) else ""), 180, y0 + 194, 26, "mono", PAPER, a2)
    text(ctx, "result is used by whoever paid for it", 120, y0 + 234, 25, "r", MUTE, a2)
    a3 = ap(t, 6.6)
    text(ctx, "Checking costs a fraction of doing (135M-parameter AI model):", 120, y0 + 306, 25, "r", MUTE, a3)
    full = 560
    g1 = ease((t - 6.9) / 1.2)
    g2 = ease((t - 7.4) / 1.2)
    text(ctx, "do", 120, y0 + 358, 27, "m", PAPER, a3)
    rrect(ctx, 215, y0 + 336, max(1, full * g1), 28, 6); src(ctx, PAPER, a3 * 0.85); ctx.fill()
    text(ctx, FACTS["infer"][0], 228 + full * g1, y0 + 358, 27, "mono", PAPER, a3 * g1)
    text(ctx, "check", 120, y0 + 404, 27, "m", PAPER, a3)
    rrect(ctx, 215, y0 + 382, max(1, full * 0.42 / 1.9 * g2), 28, 6); src(ctx, ORANGE, a3); ctx.fill()
    text(ctx, FACTS["infer"][1], 228 + full * 0.42 / 1.9 * g2, y0 + 404, 27, "mono", ORANGE_T, a3 * g2)
    xr = 1040
    a4 = ap(t, 8.6)
    text(ctx, "Energy per payment (log scale)", xr, y0, 30, "m", PAPER, a4)
    rows = [("Bitcoin", "≈ 733 kWh", 0.99, PAPER, "published estimate"),
            ("Ethereum", "≈ 3.35 Wh", 0.54, PAPER, "published estimate"),
            ("PureQoin", "≈ 0.00003 Wh", 0.12, ORANGE, "modelled: 4 validators × 30 W")]
    bar = 400
    for i, (name, val, frac, col, note) in enumerate(rows):
        yy = y0 + 60 + i * 118
        gi = ease((t - 9.0 - 0.4 * i) / 1.0)
        text(ctx, name, xr, yy + 30, 30, "m", PAPER, a4)
        rrect(ctx, xr + 180, yy + 6, max(1, bar * frac * gi), 34, 6); src(ctx, col, a4 * (0.85 if col == PAPER else 1)); ctx.fill()
        text(ctx, val, xr + 196 + bar * frac * gi, yy + 32, 27, "mono", ORANGE_T if col == ORANGE else PAPER, a4 * gi)
        text(ctx, note, xr + 180, yy + 72, 22, "r", MUTE, a4 * gi)
    ach = ap(t, 11.4)
    chip(ctx, 120, 950, "part", "Working on the test network · PureQoin energy is modelled; metered measurement is next", ach, 25)


def s_goal3(ctx, t, d):
    heading(ctx, t, "GOAL 03", "Final in seconds, like a bank transfer",
            ["Validators sign every block. 3 of 4 signatures = final.", "No waiting for confirmations."])
    cx, cy, r = 450, 660, 150
    a0 = ap(t, 1.0)
    nodes = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]
    period = 2.6
    tt = (t - 1.6) % period if t > 1.6 else -1
    cycle = int((t - 1.6) // period) if t > 1.6 else -1
    votes = [0.55, 0.8, 1.05, 1.5]          # per-node vote arrival in the cycle
    for i, (nx, ny) in enumerate(nodes):
        voted = tt >= votes[i] and i < 3 or (i == 3 and tt >= votes[3])
        ctx.new_path(); ctx.move_to(cx, cy); ctx.line_to(nx, ny)
        src(ctx, ORANGE if voted and tt >= 0 else RULE, a0 * (0.9 if voted else 1)); ctx.set_line_width(4 if voted else 2); ctx.stroke()
    for i, (nx, ny) in enumerate(nodes):
        ctx.new_path(); ctx.arc(nx, ny, 46, 0, 2 * math.pi)
        src(ctx, PANEL, a0); ctx.fill_preserve(); src(ctx, PAPER, a0); ctx.set_line_width(3); ctx.stroke()
        text(ctx, f"V{i + 1}", nx, ny + 11, 30, "mono", PAPER, a0, "c")
    final = tt >= votes[2]
    anchored = cycle >= 0 and cycle % 3 == 2 and tt >= 2.0
    rrect(ctx, cx - 70, cy - 52, 140, 104, 14)
    src(ctx, ORANGE if final else PAPER, a0); ctx.fill()
    text(ctx, f"#{1203 + max(cycle, 0)}", cx, cy + 12, 32, "mono", NIGHT, a0, "c")
    if final and tt >= 0:
        fa = clamp((tt - votes[2]) / 0.25)
        text(ctx, "FINAL", cx + r + 90, cy + 14, 40, "b", ORANGE_T, a0 * fa)
        text(ctx, "≈ 1.2 s after", cx + r + 90, cy + 50, 24, "r", MUTE, a0 * fa)
        text(ctx, "submission", cx + r + 90, cy + 78, 24, "r", MUTE, a0 * fa)
    if anchored:
        text(ctx, "+ anchored with hash-based signatures", cx, cy + r + 90, 24, "m", ORANGE_T, a0, "c")
    # stats
    xs = 960
    for i, key in enumerate(("mac_1000", "mac_wan", "oci_100")):
        big, l1, l2 = FACTS[key]
        ai = ap(t, 3.0 + 1.6 * i)
        yy = 540 + i * 140
        text(ctx, big, xs, yy, 52, "b", ORANGE_T if i == 2 else PAPER, ai)
        text(ctx, l1, xs, yy + 44, 28, "m", PAPER, ai)
        text(ctx, l2, xs + FONTS["m"].width(l1, 28) + 16, yy + 44, 26, "r", MUTE, ai)
    ach = ap(t, 8.6)
    chip(ctx, 120, 950, "part", "Proven at small scale · higher loads on small servers are being tuned", ach, 25)


def s_milestones(ctx, t, d):
    a = ap(t, 0.0)
    text(ctx, "WHERE WE ARE", 120, 210, 30, "mono", ORANGE_T, a)
    text(ctx, "From research to a public network", 120, 292, 74, "b", PAPER, ap(t, 0.25))
    items = [("done", "Protocol TVK/2", "post-quantum spec"),
             ("done", "Two clients", "Rust & Go + verifier"),
             ("done", "Real servers", "cloud benchmarks"),
             ("next", "Public testnet", "explorer & faucet"),
             ("todo", "Outside validators", "independent operators"),
             ("todo", "Security audit", "independent review"),
             ("todo", "Mainnet", "only after audit & legal review")]
    x0, x1, y = 200, 1720, 640
    n = len(items)
    step = (x1 - x0) / (n - 1)
    grow = ease((t - 0.8) / 2.2)
    here = x0 + step * 2.5
    ctx.new_path(); ctx.move_to(x0, y); ctx.line_to(x0 + (x1 - x0) * grow, y)
    src(ctx, RULE, 1); ctx.set_line_width(4); ctx.stroke()
    ctx.new_path(); ctx.move_to(x0, y); ctx.line_to(min(here, x0 + (x1 - x0) * grow), y)
    src(ctx, ORANGE, 1); ctx.set_line_width(6); ctx.stroke()
    for i, (kind, title, sub) in enumerate(items):
        x = x0 + step * i
        ai = ap(t, 1.0 + 0.32 * i, 0.5)
        if kind == "done":
            ctx.new_path(); ctx.arc(x, y, 26, 0, 2 * math.pi); src(ctx, ORANGE, ai); ctx.fill()
            check(ctx, x, y, 26, NIGHT, ai, 4.5)
        elif kind == "next":
            pulse = 0.5 + 0.5 * math.sin(t * 4)
            ctx.new_path(); ctx.arc(x, y, 26 + 8 * pulse, 0, 2 * math.pi); src(ctx, ORANGE, ai * 0.35 * (1 - pulse)); ctx.fill()
            ctx.new_path(); ctx.arc(x, y, 24, 0, 2 * math.pi); src(ctx, NIGHT, ai); ctx.fill_preserve()
            src(ctx, ORANGE, ai); ctx.set_line_width(5); ctx.stroke()
        else:
            ctx.new_path(); ctx.arc(x, y, 22, 0, 2 * math.pi); src(ctx, NIGHT, ai); ctx.fill_preserve()
            src(ctx, OFF, ai); ctx.set_line_width(4); ctx.stroke()
        above = i % 2 == 0
        ty = y - 110 if above else y + 92
        col = PAPER if kind != "todo" else MUTE
        text(ctx, title, x, ty, 32, "b", col, ai, "c")
        text(ctx, sub, x, ty + 38, 23, "r", MUTE, ai, "c")
    ah = ap(t, 3.6, 0.5)
    bob = 6 * math.sin(t * 3)
    ctx.new_path(); ctx.move_to(here, y - 196 + bob); ctx.line_to(here, y - 22)
    src(ctx, ORANGE, ah); ctx.set_line_width(3); ctx.set_dash([6, 8]); ctx.stroke(); ctx.set_dash([])
    ctx.new_path(); ctx.arc(here, y, 9, 0, 2 * math.pi); src(ctx, ORANGE, ah); ctx.fill()
    rrect(ctx, here - 120, y - 262 + bob, 240, 64, 32)
    src(ctx, ORANGE, ah); ctx.fill()
    text(ctx, "YOU ARE HERE", here, y - 219 + bob, 26, "b", NIGHT, ah, "c")
    af = ap(t, 4.8)
    text(ctx, "Next: a public test network anyone can join, verify and break.", W / 2, 940, 36, "m", PAPER, af, "c")


def s_cta(ctx, t, d):
    a = ap(t, 0.2, 0.8)
    size = 120
    total = wordmark_width(size)
    wordmark(ctx, W / 2 - total / 2, 380, size, a)
    a2 = ap(t, 1.0)
    text(ctx, "Follow the testnet. Read the code. Verify the results.", W / 2, 560, 46, "m", PAPER, a2, "c")
    a3 = ap(t, 1.8)
    text(ctx, "pureqoin.com", W / 2, 700, 92, "b", ORANGE_T, a3, "c")
    a4 = ap(t, 2.6)
    text(ctx, "Open source (Apache-2.0) · github.com/PureQoin", W / 2, 790, 32, "r", MUTE, a4, "c")


SCENES = [  # (start, end, fn, show header)
    (0.0, 8.2, s_hook, False),
    (8.2, 14.6, s_logo, False),
    (14.6, 28.8, s_goal1, True),
    (28.8, 43.4, s_goal2, True),
    (43.4, 57.6, s_goal3, True),
    (57.6, 70.0, s_milestones, True),
    (70.0, 79.0, s_cta, False),
]
T = SCENES[-1][1]
FADE = 0.45


def frame(ctx, t):
    src(ctx, NIGHT); ctx.paint()
    grid(ctx)
    for s0, s1, fn, hdr in SCENES:
        if s0 - 0.01 <= t < s1 + FADE:
            lt = t - s0
            env = clamp(lt / FADE) * clamp((s1 - t) / FADE) if t >= s0 else 0
            if s1 == T:
                env = clamp(lt / FADE) * clamp((T - t) / 0.8)
            if env <= 0:
                continue
            ctx.push_group()
            fn(ctx, lt, s1 - s0)
            if hdr:
                wordmark(ctx, 120, 100, 44, 0.9)
            ctx.pop_group_to_source()
            ctx.paint_with_alpha(env)
    # persistent footer + progress
    text(ctx, "Research test network · test PQN has no value · no token sale", W - 120, 1040, 22, "r", MUTE, 0.9, "r")
    ctx.new_path(); ctx.rectangle(0, H - 6, W * t / T, 6); src(ctx, ORANGE, 0.9); ctx.fill()


def main():
    fdir, out = sys.argv[1], sys.argv[2]
    stills = sys.argv[sys.argv.index("--stills") + 1] if "--stills" in sys.argv else None
    FONTS.update({"r": Font(f"{fdir}/Geist-Regular.ttf"), "m": Font(f"{fdir}/Geist-Medium.ttf"),
                  "b": Font(f"{fdir}/Geist-Bold.ttf"), "mono": Font(f"{fdir}/GeistMono-Regular.ttf")})
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    if stills:
        os.makedirs(stills, exist_ok=True)
        times = [float(x) for x in sys.argv[sys.argv.index("--stills") + 2].split(",")]
        for tt in times:
            frame(ctx, tt)
            surf.write_to_png(f"{stills}/t{tt:05.1f}.png")
        return
    n = int(T * FPS)
    ff = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "20",
                           "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for i in range(n):
        frame(ctx, i / FPS)
        surf.flush()
        ff.stdin.write(bytes(surf.get_data()))
        if i % (FPS * 10) == 0:
            print(f"{i / FPS:5.1f}s", flush=True)
    ff.stdin.close()
    ff.wait()


if __name__ == "__main__":
    main()
