"""What both graphic recordings share: lettering styles, robots, keys and Dr. Thimble himself."""

from __future__ import annotations

import math

from pen import GREY, INK, MINT, ORANGE, RED, Board


class Scene(Board):
    def heading(self, s, x, y, c, size=34, anchor="l"):
        return self.text(s, x, y, size, c=c, w=size * .15, nib=.7, sp=2.8, shadow="#23262b30", anchor=anchor)

    def note(self, s, x, y, c=INK, size=16, **k):
        return self.text(s, x, y, size, c=c, **k)

    def bubble(self, x, y, w, h, tail, c=INK, fill="#ffffff"):
        """Speech bubble; tail = (x, y) of its tip, below or above."""
        tx, ty = tail
        r, e = 14, y + h if ty > y else y
        self.box(x + 4, y + 5, w, h, c="none", fill="#23262b22")
        if ty > y:
            p = [(x + r, y), (x + w - r, y), (x + w, y + r), (x + w, y + h - r), (x + w - r, y + h),
                 (x + w * .45, e), (tx, ty), (x + w * .25, e), (x + r, y + h), (x, y + h - r), (x, y + r)]
        else:
            p = [(x + r, y), (x + w * .25, e), (tx, ty), (x + w * .45, e), (x + w - r, y), (x + w, y + r),
                 (x + w, y + h - r), (x + w - r, y + h), (x + r, y + h), (x, y + h - r), (x, y + r)]
        self.line(p, closed=True, smooth=False, fill=fill, c=c, w=3, amp=.6)

    def robot(self, x, y, s=1.0, c=INK, accent=MINT):
        P = lambda u, v: (x + u * s, y + v * s)
        self.line([P(0, -46), P(0, -62)], w=3, c=c)
        self.circle(*P(0, -66), 5 * s, w=2.5, c=c, fill=accent)
        self.box(*P(-32, -46), 64 * s, 46 * s, w=3.4, c=c, fill="#ffffff")
        for u in (-13, 13):
            self.circle(*P(u, -27), 5 * s, w=2.5, c=c, fill=c)
        self.line([P(-12, -13), P(0, -8), P(12, -13)], w=3, c=c)
        self.box(*P(-24, 6), 48 * s, 36 * s, w=3.4, c=c, fill="#ffffff")
        self.line([P(-24, 14), P(-42, 26), P(-38, 38)], w=3.4, c=c)
        self.line([P(24, 14), P(42, 26), P(38, 38)], w=3.4, c=c)
        self.circle(*P(0, 24), 6 * s, w=2, c=c, fill=accent)

    def key(self, x, y, s=1.0, c=ORANGE):
        self.circle(x, y, 9 * s, w=3.6, c=c, fill="#fff")
        self.line([(x + 9 * s, y), (x + 36 * s, y)], w=3.6, c=c, amp=.3)
        self.line([(x + 27 * s, y), (x + 27 * s, y + 9 * s)], w=3.6, c=c)
        self.line([(x + 35 * s, y), (x + 35 * s, y + 9 * s)], w=3.6, c=c)

    def spark(self, x, y, r=9, c=ORANGE):
        for a in range(4):
            t = a * math.pi / 4 + .2
            q = r if a % 2 == 0 else r * .6
            self.line([(x - q * math.cos(t), y - q * math.sin(t)), (x + q * math.cos(t), y + q * math.sin(t))],
                          w=2.4, c=c, amp=0)

    def gentleman(self, x):
        """Dr. Thimble, 560 high, standing at y = 790 with his middle at x."""
        coat, skin = "#4a515b", "#fff6ec"

        def limb(pts, w=40, c=coat):
            self.line(pts, w=w + 7, c=INK, nib=0, amp=.4)
            self.line(pts, w=w, c=c, nib=0, amp=0)

        self.circle(x, 790, 130, 13, c="none", fill="#dfe3e1")
        # legs and shoes
        limb([(x - 34, 700), (x - 36, 768)], 38, "#8b939c")
        limb([(x + 34, 700), (x + 36, 768)], 38, "#8b939c")
        for s in (-1, 1):
            self.line([(x + s * 14, 790), (x + s * 16, 770), (x + s * 50, 764), (x + s * 82, 778), (x + s * 82, 791)],
                   closed=True, fill=INK, w=3)
        # arms behind the body: hand on the hip, cup held up
        limb([(x - 88, 520), (x - 142, 574), (x - 138, 622), (x - 92, 650)])
        limb([(x + 88, 520), (x + 136, 568), (x + 150, 560), (x + 156, 506)])
        # body: round coat, open over an x-ray of his back
        self.line([(x - 62, 476), (x - 112, 536), (x - 126, 620), (x - 102, 694), (x - 40, 726), (x + 40, 726), (x + 102, 694),
                (x + 126, 620), (x + 112, 536), (x + 62, 476)], closed=True, fill=coat, w=4.4)
        self.line([(x - 44, 474), (x - 66, 548), (x - 70, 630), (x - 44, 712), (x, 722), (x + 44, 712), (x + 70, 630),
                (x + 66, 548), (x + 44, 474)], closed=True, fill="#eafaf5", w=3.4)
        # ribs, then vertebrae with their wings
        for i, (v, n) in enumerate(((532, 42), (558, 50), (584, 52), (610, 48))):
            for s in (-1, 1):
                self.line([(x + s * 14, v), (x + s * n * .8, v + 4), (x + s * n, v + 17)], w=4, c="#a5dfcd", amp=.3)
        for i in range(8):
            v, h = 502 + i * 25.5, 8.5 + i * .55
            u = x + 7 * math.sin(i * .8)
            for c, w in (("#086b53", 9.5), (MINT, 5)):  # wings first, then the block over them
                for d in (-1, 1):
                    self.line([(u + d * h, v + 7), (u + d * (h + 9), v + 4), (u + d * (h + 17), v + 8)], w=w, c=c,
                           nib=0, amp=0)
            self.line([(u - h, v), (u, v - 2), (u + h, v), (u + h - 2, v + 8), (u + h, v + 16), (u, v + 18), (u - h, v + 16),
                    (u - h + 2, v + 8)], closed=True, fill=MINT, c="#086b53", w=2.4, amp=.2)
            self.line([(u - h * .5, v + 5), (u + h * .4, v + 5)], w=2.4, c="#7fd8c0", amp=0)
        # hands
        self.circle(x - 92, 650, 20, w=3.6, fill=skin)
        for o in (-7, 1, 9):
            self.line([(x - 90, 648 + o), (x - 76, 650 + o)], w=2.4, amp=0)
        # head
        self.circle(x, 408, 78, 74, w=4.4, fill=skin)
        self.circle(x - 48, 430, 13, 9, c="none", fill="#f9cfc0")
        self.circle(x + 52, 434, 13, 9, c="none", fill="#f9cfc0")
        self.line([(x - 76, 404), (x - 92, 400), (x - 92, 424), (x - 74, 426)], w=3.6, fill=skin)
        self.line([(x + 76, 404), (x + 92, 400), (x + 92, 424), (x + 74, 426)], w=3.6, fill=skin)
        self.circle(x - 27, 402, 4.5, 6.5, w=2, fill=INK)
        self.circle(x + 29, 402, 4.5, 6.5, w=2, fill=INK)
        self.line([(x - 42, 384), (x - 28, 376), (x - 14, 382)], w=4)
        self.circle(x + 29, 402, 22, w=6, c=MINT)
        self.line([(x + 50, 410), (x + 62, 446), (x + 52, 486), (x + 58, 520)], w=2.6, c=MINT)
        self.line([(x - 4, 410), (x + 8, 418), (x - 2, 424)], w=3)
        for s in (-1, 1):  # moustache
            self.line([(x, 432), (x + s * 18, 427), (x + s * 38, 438), (x + s * 56, 424), (x + s * 50, 444), (x + s * 26, 450),
                    (x, 440)], closed=True, fill=INK, w=2)
        self.line([(x - 20, 456), (x, 467), (x + 20, 456)], w=3.6, c=RED)
        # bow tie
        for s in (-1, 1):
            self.line([(x, 486), (x + s * 30, 472), (x + s * 31, 501)], closed=True, smooth=False, fill=INK, w=3)
        self.circle(x, 486, 7, w=2.6, fill=MINT)
        # hat, a little tilted, with the sign of Thalamus
        self.line([(x - 56, 346), (x - 64, 232), (x - 4, 222), (x + 58, 226), (x + 58, 340)], closed=True, smooth=False,
               fill=INK, w=5)
        self.line([(x - 47, 250), (x - 42, 306)], w=5, c="#717985")
        self.line([(x - 58, 318), (x, 312), (x + 58, 314), (x + 58, 341), (x, 346), (x - 56, 347)], closed=True, smooth=False,
               fill=MINT, w=3)
        self.line([(x - 104, 352), (x - 60, 340), (x, 339), (x + 62, 334), (x + 104, 340), (x + 64, 357), (x, 362), (x - 64, 363)],
               closed=True, fill=INK, w=4)
        self.line([(x - 18, 284), (x - 14, 264), (x, 256), (x + 14, 264), (x + 18, 284)], w=4, c="#ffffff")
        self.line([(x, 286), (x, 300)], w=4, c="#ffffff")
        self.circle(x, 275, 4, w=2, c=MINT, fill=MINT)
        # cup of coffee
        self.line([(x + 132, 462), (x + 136, 500), (x + 176, 500), (x + 180, 460)], closed=True, smooth=False, fill="#ffffff", w=3.6)
        self.line([(x + 180, 470), (x + 196, 472), (x + 192, 490), (x + 178, 490)], w=3.6)
        for o in (146, 164):
            self.line([(x + o, 450), (x + o + 6, 440), (x + o - 2, 430), (x + o + 5, 418)], w=2.8, c=GREY)
        self.circle(x + 156, 510, 19, 16, w=3.6, fill=skin)
        for o in (-8, 0, 8):
            self.line([(x + 156 + o, 502), (x + 156 + o, 512)], w=2.2, amp=0)
