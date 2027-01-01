"""A marker pen for SVG: hand-lettered glyphs, wobbly ink and watercolour washes (stdlib only).

The lettering is drawn stroke by stroke from GLYPHS, so the picture needs no font.
"""

from __future__ import annotations

import math
import random
from html import escape
from itertools import pairwise

INK, MINT, VIOLET, RED = "#23262b", "#0e9877", "#7246b8", "#dd4436"
ORANGE, BLUE, GREY, PAPER = "#e88a1a", "#2f7fc4", "#9aa1a9", "#fdfcf8"

# Strokes on a grid: y 0 = cap line, 10 = baseline. L = straight, C = curved, D = dot.
GLYPHS = {
    "A": (6.8, "L 0,10 3.3,0 6.8,10|L 1.2,6.6 5.8,6.4"),
    "B": (5.8, "L .4,0 .4,10|C .2,.2 4.2,.3 5,2.4 3.8,4.4 .6,4.8|C .6,4.8 4.8,5 5.9,7.3 4.5,9.5 .3,10"),
    "C": (6.0, "C 6,1.6 4.2,.1 1.6,1.3 .2,5 1.5,8.8 4,10 6.2,8.5"),
    "D": (6.3, "L .4,0 .4,10|C 0,.1 3.6,.5 6.2,3.4 6,6.8 3.8,9.4 0,10"),
    "E": (5.2, "L 5.2,0 .4,.1 .4,10 5.4,9.9|L .5,4.8 4.6,4.7"),
    "F": (4.9, "L 5.2,0 .4,.1 .4,10|L .5,4.9 4.4,4.8"),
    "G": (6.6, "C 6,1.5 4.2,.1 1.6,1.3 .2,5 1.5,8.8 4,10 6,8.8|L 3.9,5.7 6.4,5.6 6.2,9.6"),
    "H": (6.0, "L .3,0 .4,10|L 6,0 6,10|L .4,5 6,4.8"),
    "I": (1.0, "L .5,0 .5,10"),
    "J": (4.3, "C 4.2,0 4.3,6 3.8,9 2,10 .2,8.3"),
    "K": (5.8, "L .4,0 .4,10|L 5.6,0 .6,5.6|L 2,4.3 6,10"),
    "L": (4.8, "L .4,0 .4,10 5,9.9"),
    "M": (8.0, "L 0,10 1,0 4,6.5 7,0 8,10"),
    "N": (6.1, "L .3,10 .4,0 6,10 6.1,0"),
    "O": (7.0, "C 3.9,0 1.3,1.3 .2,5 1.4,8.8 3.8,10 6.2,8.4 6.9,4.8 5.6,1.2 3.2,.1"),
    "P": (5.5, "L .4,0 .4,10|C .1,.2 4.4,.3 5.7,2.8 4.2,5.2 .5,5.8"),
    "Q": (7.2, "C 3.9,0 1.3,1.3 .2,5 1.4,8.8 3.8,10 6.2,8.4 6.9,4.8 5.6,1.2 3.2,.1|L 4.5,7.3 7.2,10.6"),
    "R": (5.9, "L .4,0 .4,10|C .1,.2 4.4,.3 5.6,2.7 4.2,5 .5,5.6|L 2.6,5.6 6.1,10"),
    "S": (5.1, "C 5,1.3 3.2,0 1,.9 .8,3 2.9,4.7 5.1,6.6 4.7,9.1 2.5,10 .1,8.7"),
    "T": (6.0, "L 0,.2 6.2,0|L 3.1,.1 3.1,10"),
    "U": (6.0, "C .3,0 .3,6 1.2,9.2 3.2,10 5.2,9 5.9,6 5.9,0"),
    "V": (6.5, "L 0,0 3.3,10 6.5,0"),
    "W": (9.0, "L 0,0 2,10 4.5,3.4 6.9,10 9,0"),
    "X": (6.0, "L 0,0 6,10|L 6,0 0,10"),
    "Y": (6.0, "L 0,0 3.1,5|L 6.2,0 3.1,5 3,10"),
    "Z": (5.8, "L .2,.1 5.7,0 .1,10 6,9.9"),
    "a": (5.0, "C 4.5,4.6 2.8,3.6 .8,4.9 .2,7.6 1.5,9.9 3.4,9.1 4.5,6.6|L 4.7,3.8 4.6,8.8 5.3,10"),
    "b": (4.9, "L .4,0 .4,9.9|C .5,6 2.4,3.8 4.5,4.8 4.9,7.4 3.4,9.8 .5,9.4"),
    "c": (4.2, "C 4.3,4.7 2.6,3.6 .8,4.9 .3,7.6 1.8,9.9 4.4,9"),
    "d": (4.9, "C 4.5,4.8 2.8,3.6 .8,4.9 .2,7.6 1.5,9.9 3.4,9.2 4.6,7|L 4.7,0 4.7,10"),
    "e": (4.5, "C .5,7 3.2,6.9 4.5,5.6 3.3,3.7 1.3,4.3 .3,7 1.6,9.8 4.5,9.1"),
    "f": (3.3, "C 4,.6 2.5,0 1.6,1.6 1.5,5 1.5,10|L 0,4.2 3.5,4"),
    "g": (4.8, "C 4.5,4.6 2.8,3.6 .8,4.9 .2,7.2 1.5,9.3 3.4,8.5 4.5,6.2|C 4.7,3.8 4.7,9 4.3,12.4 2.4,13.3 .4,12.5"),
    "h": (4.7, "L .4,0 .4,10|C .5,6.4 2.2,3.9 4,4.3 4.5,6.5 4.5,10"),
    "i": (0.9, "L .4,3.9 .4,10|D .5,1.2"),
    "j": (1.9, "C 1.6,3.9 1.7,10 1.2,12.9 -.6,13|D 1.7,1.2"),
    "k": (4.3, "L .4,0 .4,10|L 4.2,3.8 .6,7.3|L 1.8,6.3 4.5,10"),
    "l": (0.9, "L .4,0 .4,10"),
    "m": (7.1, "L .4,3.9 .4,10|C .5,6 1.8,3.8 3.2,4.3 3.7,6 3.7,10|C 3.8,6 5,3.8 6.4,4.3 6.9,6 6.9,10"),
    "n": (4.7, "L .4,3.9 .4,10|C .5,6.2 2.2,3.8 4,4.3 4.5,6.4 4.5,10"),
    "o": (5.0, "C 2.8,3.6 .8,4.7 .2,7.2 1.6,9.8 3.9,9.3 4.9,6.7 4,4.3 2.3,3.7"),
    "p": (4.9, "L .4,3.9 .4,13.4|C .5,5.8 2.4,3.7 4.5,4.8 4.9,7.4 3.3,9.7 .5,9"),
    "q": (4.8, "C 4.5,4.8 2.8,3.6 .8,4.9 .2,7.6 1.5,9.9 3.4,9.2 4.6,7|L 4.7,3.9 4.7,13.4"),
    "r": (3.3, "L .4,3.9 .4,10|C .5,6.6 1.6,4.3 3.4,4"),
    "s": (3.9, "C 3.8,4.6 2.2,3.6 .7,4.6 1.2,6.1 3.2,7 4,8.4 2.7,9.9 .2,9.2"),
    "t": (3.5, "C 1.6,1.2 1.5,6 1.7,9.2 2.7,10 3.7,9.5|L 0,4.1 3.5,3.9"),
    "u": (4.7, "C .4,3.9 .4,7.5 1.2,9.7 3,9.6 4.5,7.4|L 4.5,3.9 4.6,10"),
    "v": (4.5, "L 0,3.9 2.3,10 4.6,3.9"),
    "w": (6.6, "L 0,3.9 1.6,10 3.4,5.4 5.1,10 6.7,3.9"),
    "x": (4.3, "L 0,3.9 4.3,10|L 4.3,3.9 0,10"),
    "y": (4.6, "L 0,3.9 2.4,9.4|L 4.7,3.9 1,13.3"),
    "z": (4.1, "L .2,4 4,3.9 .1,10 4.2,9.9"),
    "1": (2.8, "L 0,2.2 2.2,0 2.2,10"),
    "2": (5.0, "C .3,2.3 2,0 4.5,.9 4.4,3.6 2.4,6.8 .1,9.9|L .1,9.9 5.1,9.8"),
    "3": (4.8, "C .4,1 2.6,-.1 4.4,1.4 3.8,3.9 1.8,4.7|C 1.8,4.7 4.6,5.2 4.9,7.8 3,10 .1,9"),
    "4": (5.3, "L 3.4,0 0,6.7 5.4,6.6|L 4,3.9 3.9,10"),
    "5": (4.8, "L 4.6,0 .9,.1 .6,4.4|C .6,4.4 3,3.7 4.9,5.8 4.3,9 2.2,10 .1,9"),
    "6": (5.0, "C 4.2,.2 1.8,2 .3,6 1,9.3 3.2,9.9 4.9,7.8 4.2,5.3 2.2,4.9 .6,6.6"),
    ".": (0.8, "D .4,9.8"), ",": (1.0, "L .8,9.2 .1,11.8"), "·": (1.2, "D .6,6"),
    ":": (0.8, "D .4,5|D .4,9.6"), "!": (1.0, "L .5,0 .5,6.9|D .5,9.8"),
    "?": (4.5, "C .2,2 1.6,0 4,.6 4.5,2.8 2.4,4.9 2.2,7|D 2.2,9.8"),
    "'": (0.8, "L .6,0 .3,2.6"), "-": (3.4, "L .2,6.4 3.2,6.3"), "—": (7.0, "L 0,6.4 7,6.2"),
    "_": (4.6, "L 0,10 4.6,10"), ">": (4.8, "L .2,2.6 4.8,5.8 .2,9"),
    "+": (4.8, "L 2.4,3.6 2.4,9|L 0,6.3 4.8,6.2"), "=": (4.8, "L .1,4.9 4.7,4.8|L .1,7.7 4.7,7.6"),
    "&": (6.0, "C 6,10 2.6,5.6 1.1,2 2.6,0 4,1.5 2.6,4 .3,6.8 1,9.4 3.2,9.9 5,8.3 5.9,5.9"),
    "#": (5.8, "L 2.1,1.4 1.3,9.2|L 4.5,1.4 3.7,9.2|L .2,4 5.8,3.9|L 0,6.9 5.5,6.8"),
}


def curve(pts, closed=False, n=9):
    """Points on a Catmull-Rom spline through pts."""
    p = list(pts)
    if len(p) < 3:
        return p
    ext = [p[-1], *p, p[0], p[1]] if closed else [p[0], *p, p[-1]]
    out = []
    for i in range(1, len(ext) - 2):
        a, b, c, d = ext[i - 1 : i + 3]
        for k in range(n):
            t = k / n
            out.append(tuple(
                0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t
                       + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1)))
    out.append(ext[-2])
    return out


def path(pts, closed=False):
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + ("Z" if closed else "")


class Board:
    def __init__(self, w, h, seed=7):
        self.w, self.h, self.out, self.r = w, h, [], random.Random(seed)

    def raw(self, s):
        self.out.append(s)

    def _wob(self, pts, amp):
        """Slow tremble of a hand along the line."""
        a, b = self.r.uniform(0, 6.3), self.r.uniform(0, 6.3)
        dist, last, out = 0.0, pts[0], []
        for x, y in pts:
            dist += math.hypot(x - last[0], y - last[1])
            last = (x, y)
            out.append((x + amp * math.sin(dist / 31 + a), y + amp * math.sin(dist / 37 + b)))
        return out

    def line(self, pts, w=3.2, c=INK, fill="none", closed=False, smooth=True, amp=0.9, nib=0.35,
             dash="", op=1):
        """Ink through pts; the nib (a slanted chisel tip) makes the line thick and thin."""
        if smooth:
            p = curve(pts, closed)
        else:
            p, q = [], [*pts, pts[0]] if closed else list(pts)
            for a, b in pairwise(q):
                n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 14))
                p += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
            p.append(q[-1])
        p = self._wob(p, amp)
        if fill != "none":
            self.raw(f'<path d="{path(p, closed)}" fill="{fill}"/>')
        if c == "none":
            return p
        off = w * nib
        d = "".join(path([(x + off * k, y - off * k * .8) for x, y in p], closed)
                    for k in ((0,) if dash or not nib else (-.5, .5)))
        extra = (f' stroke-dasharray="{dash}"' if dash else "") + (f' opacity="{op}"' if op != 1 else "")
        self.raw(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}"{extra}/>')
        return p

    def circle(self, x, y, rx, ry=None, **k):
        ry = ry or rx
        s = self.r.uniform(-2.2, -1.2)
        pts = [(x + rx * math.cos(s + i * math.pi / 5) * self.r.uniform(.985, 1.015),
                y + ry * math.sin(s + i * math.pi / 5) * self.r.uniform(.985, 1.015)) for i in range(10)]
        k.setdefault("amp", .4)
        return self.line(pts, closed=True, **k)

    def box(self, x, y, bw, bh, **k):
        j = lambda: self.r.uniform(-2.5, 2.5)
        return self.line([(x + j(), y + j()), (x + bw + j(), y + j()), (x + bw + j(), y + bh + j()),
                          (x + j(), y + bh + j())], closed=True, smooth=False, **k)

    def width(self, s, size, sp=1.9):
        return sum((GLYPHS[ch][0] + sp) if ch != " " else 4.2 for ch in s) * size / 10 - sp * size / 10

    def text(self, s, x, y, size=16, c=INK, w=None, anchor="l", nib=0.3, sp=1.9, rot=0, shadow=None,
             halo=0):
        """Letter s with its baseline at y; size is the height of a capital."""
        u, w = size / 10, w or size * .135
        total = self.width(s, size, sp)
        x0 = x - (total / 2 if anchor == "m" else total if anchor == "r" else 0)
        ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        cx, strokes = x0, []
        for ch in s:
            if ch == " ":
                cx += 4.2 * u
                continue
            gw, g = GLYPHS[ch]
            t, k, dy = (math.radians(self.r.gauss(0, 1.5)), self.r.uniform(.97, 1.04), self.r.gauss(0, .17))
            for st in g.split("|"):
                kind, *nums = st.split()
                pts = [tuple(map(float, n.split(","))) for n in nums]
                if kind == "D":
                    pts = [pts[0], (pts[0][0] + .25, pts[0][1] + .15)]
                elif kind == "C":
                    pts = curve(pts, n=5)
                res = []
                for px, py in pts:
                    px, py = (px - gw / 2) * k, (py - 10) * k + dy
                    gx = cx + (gw / 2 + px * math.cos(t) - py * math.sin(t)) * u
                    gy = y + (px * math.sin(t) + py * math.cos(t)) * u
                    res.append((x + (gx - x) * ca - (gy - y) * sa, y + (gx - x) * sa + (gy - y) * ca))
                strokes.append(res)
            cx += (gw + sp) * u
        ks = (-.5, -.3, -.1, .1, .3, .5) if nib > .5 else (-.5, .5)
        def d(ox=0, oy=0):
            return "".join(path([(a + ox + w * nib * k, b + oy - w * nib * k * .8) for a, b in st])
                           for st in strokes for k in ks)
        if halo:
            self.raw(f'<path d="{d()}" fill="none" stroke="{PAPER}" stroke-width="{w + halo}"/>')
        if shadow:
            self.raw(f'<path d="{d(size * .07, size * .07)}" fill="none" stroke="{shadow}" stroke-width="{w:.2f}"/>')
        self.raw(f'<path d="{d()}" fill="none" stroke="{c}" stroke-width="{w:.2f}"/>')
        return x0 + total

    def wash(self, x, y, rx, ry, color, layers=9, op=.055, rough=.10):
        """Watercolour: many thin, differently torn layers, and a darker dried rim."""
        base = [1 + self.r.gauss(0, rough * .55) for _ in range(16)]
        for i in range(layers):
            pts = [(x + rx * b * self.r.gauss(1, rough * .5) * math.cos(j * math.pi / 8),
                    y + ry * b * self.r.gauss(1, rough * .5) * math.sin(j * math.pi / 8))
                   for j, b in enumerate(base)]
            rim = f' stroke="{color}" stroke-opacity=".10" stroke-width="2.5"' if i % 3 == 0 else ""
            self.raw(f'<path d="{path(curve(pts, True), True)}" fill="{color}" fill-opacity="{op}"{rim}/>')

    def arrow(self, pts, w=11, c=MINT, head=30, **k):
        """A broad marker arrow along a curve, with a grey shadow."""
        p = curve(pts)
        (x1, y1), (x0, y0) = p[-1], p[-5]
        a = math.atan2(y1 - y0, x1 - x0)
        wing = [(x1 - head * math.cos(a + s), y1 - head * math.sin(a + s)) for s in (.62, -.62)]
        if w > 7:
            for q in (p, [wing[0], (x1, y1), wing[1]]):
                self.raw(f'<path d="{path([(u + 4, v + 5) for u, v in q])}" fill="none" stroke="#23262b28" stroke-width="{w}"/>')
        self.line(pts, w=w, c=c, nib=.25, **k)
        self.line([wing[0], (x1, y1), wing[1]], w=w, c=c, smooth=False, amp=.3, nib=.25)

    def badge(self, n, x, y, r=23):
        self.circle(x + 3, y + 4, r, c="none", fill="#23262b30")
        self.circle(x, y, r, w=3, c=INK, fill=MINT)
        self.text(str(n), x, y + r * .5, r, c="#ffffff", w=4.2, anchor="m")

    def svg(self, title, desc):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" role="img" '
                f'aria-labelledby="t d"><title id="t">{escape(title)}</title><desc id="d">{escape(desc)}</desc>'
                f'<rect width="{self.w}" height="{self.h}" fill="{PAPER}"/>'
                f'<g stroke-linecap="round" stroke-linejoin="round">{"".join(self.out)}</g></svg>\n')
