"""Colliculus logo (draft), Vanilla-WoW style: a floating eyeball with its optic nerve.

The superior colliculus notices what is new and turns the eye towards it. The eye
floats, gazing at a spark (the new thing); the optic nerve trails behind it like a
comet's tail and ends in a glowing knot, the colliculus itself. Sister icon of
Spine, Thalamus and Dr.Thimble: same 64-unit grid, bevelled edge, grain, vignette
and mint or 405 nm violet glow.

    python3 icon/colliculus/colliculus_logo.py icon/colliculus/colliculus-a-mint.svg a mint

Variant a: smaller eye, single glowing knot. Variant b: larger eye, S-curved
nerve, the knot as the four little hills (corpora quadrigemina).
"""
import math
import random
import sys

PALETTES = {
    "violet": dict(bg0="#4b2f73", bg1="#1f1436", sm1="#6b2a7a", sm2="#3a2a8a", sm3="#9a4cff",
                   c0="#fbf4ff", c1="#d2a6ff", c2="#8200c8", ir0="#e4ccff", ir1="#7a3ad0", ir2="#24104a"),
    "mint": dict(bg0="#2c6a62", bg1="#0f2a2c", sm1="#1f5a55", sm2="#2a4a6a", sm3="#3fd8a8",
                 c0="#f2fff8", c1="#a8f5d6", c2="#2f9e83", ir0="#c8ffe4", ir1="#2f9e83", ir2="#0a2a24"),
}

VARIANTS = {
    "a": dict(eye=(36.0, 27.0), r=11.0, spark=(51.0, 11.0), spark_s=1.0,
              nerve=((33, 30), (16, 30), (32, 53), (12, 53)), w=(9.0, 2.4), node="knot"),
    "b": dict(eye=(35.0, 25.0), r=13.0, spark=(53.0, 9.5), spark_s=0.8,
              nerve=((32, 29), (10, 32), (46, 51), (17, 54)), w=(10.0, 2.6), node="hills"),
}


def f(x: float) -> str:
    return f"{x:.2f}"


def bez(p, t):
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = p
    u = 1 - t
    return (u**3 * x0 + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t**3 * x3,
            u**3 * y0 + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t**3 * y3)


def tube(p, w0, w1, n=48):
    """A tapered tube along a cubic Bezier, as a closed path, plus its centre points."""
    pts = [bez(p, i / n) for i in range(n + 1)]
    left, right = [], []
    for i, (x, y) in enumerate(pts):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, n)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(tx, ty) or 1
        nx, ny = -ty / ln, tx / ln
        w = (w1 + (w0 - w1) * (1 - i / n) ** 2.2) / 2
        left.append((x + nx * w, y + ny * w))
        right.append((x - nx * w, y - ny * w))
    ring = left + right[::-1]
    d = "M" + " L".join(f"{f(x)},{f(y)}" for x, y in ring) + " Z"
    return d, pts, left, right


def line(pts):
    return "M" + " L".join(f"{f(x)},{f(y)}" for x, y in pts)


def veins(rnd, cx, cy, r, gx, gy, n):
    """Thin red brush strokes from the back of the eye towards the iris."""
    out = []
    for _ in range(n):
        a = math.atan2(-gy, -gx) + rnd.uniform(-1.6, 1.6)
        x, y = cx + math.cos(a) * r * 0.95, cy + math.sin(a) * r * 0.95
        d = f"M{f(x)},{f(y)}"
        ang = math.atan2(cy - y, cx - x) + rnd.uniform(-0.5, 0.5)
        for _ in range(3):
            step = rnd.uniform(1.4, 2.4)
            ang += rnd.uniform(-0.7, 0.7)
            qx, qy = x + math.cos(ang) * step * 0.5, y + math.sin(ang) * step * 0.5
            ang += rnd.uniform(-0.6, 0.6)
            x, y = qx + math.cos(ang) * step * 0.5, qy + math.sin(ang) * step * 0.5
            d += f" Q{f(qx)},{f(qy)} {f(x)},{f(y)}"
        out.append(f'<path d="{d}" stroke-width="{rnd.uniform(0.45, 0.8):.2f}" opacity="{rnd.uniform(0.6, 0.95):.2f}"/>')
    return "".join(out)


def star(x, y, s):
    k = 1.8 * s
    m = 0.6 * s
    return (f"M{f(x)},{f(y - k)} L{f(x + m)},{f(y - m)} L{f(x + k)},{f(y)} L{f(x + m)},{f(y + m)} "
            f"L{f(x)},{f(y + k)} L{f(x - m)},{f(y + m)} L{f(x - k)},{f(y)} L{f(x - m)},{f(y - m)} Z")


def build(variant: str = "a", palette: str = "mint") -> str:
    v, p = VARIANTS[variant], PALETTES[palette]
    rnd = random.Random(17)
    cx, cy = v["eye"]
    r = v["r"]
    sx, sy = v["spark"]
    ang = math.atan2(sy - cy, sx - cx)
    dz = 0.74
    pl = math.sqrt(1 - dz * dz)
    gx, gy = math.cos(ang) * pl, math.sin(ang) * pl
    ix, iy = cx + gx * r, cy + gy * r          # iris centre on the sphere
    ri = r * 0.6
    rot = math.degrees(ang)

    nerve, pts, left, right = tube(v["nerve"], *v["w"])
    fib = []
    for k, o in ((0.3, "#2a0a0c"), (-0.35, "#2a0a0c"), (0.0, "#3a1012")):
        q = [((lx + rx) / 2 + (lx - rx) / 2 * k * 2, (ly + ry) / 2 + (ly - ry) / 2 * k * 2)
             for (lx, ly), (rx, ry) in zip(left, right)]
        fib.append(f'<path d="{line(q[4:-3])}" stroke="{o}" stroke-width="0.6" opacity="0.8"/>')
    hl = [((lx * 0.7 + rx * 0.3), (ly * 0.7 + ry * 0.3)) for (lx, ly), (rx, ry) in zip(left, right)]
    fib.append(f'<path d="{line(hl[6:-6])}" stroke="#ffd8c8" stroke-width="0.8" opacity="0.65"/>')

    nx, ny = pts[-1]
    if v["node"] == "knot":
        node = (f'<circle cx="{f(nx)}" cy="{f(ny)}" r="3.6" fill="url(#flesh)" stroke="#1a0608" stroke-width="1.2"/>'
                f'<path d="M{f(nx - 2)},{f(ny - 0.6)} Q{f(nx)},{f(ny - 2.4)} {f(nx + 2)},{f(ny - 0.8)}" fill="none" stroke="#ffd8c8" stroke-width="0.6" opacity="0.6"/>')
    else:
        node = "".join(
            f'<circle cx="{f(nx + dx)}" cy="{f(ny + dy)}" r="2.15" fill="url(#flesh)" stroke="#1a0608" stroke-width="0.9"/>'
            for dx, dy in ((-1.9, -1.7), (1.9, -1.7), (-1.9, 1.9), (1.9, 1.9)))

    vein = veins(rnd, cx, cy, r, gx, gy, 14)
    stri = "".join(
        f'<path d="M{f(ix + math.cos(t) * ri * 0.5 * dz)},{f(iy + math.sin(t) * ri * 0.5)} '
        f'L{f(ix + math.cos(t) * ri * 0.9 * dz)},{f(iy + math.sin(t) * ri * 0.9)}"/>'
        for t in [k * math.pi / 7 for k in range(14)])
    return TEMPLATE.format(
        nerve=nerve, fibres="".join(fib), node=node, nx=f(nx), ny=f(ny),
        cx=f(cx), cy=f(cy), r=f(r), ix=f(ix), iy=f(iy), irx=f(ri * dz), iry=f(ri),
        prx=f(ri * 0.45 * dz), pry=f(ri * 0.45), rot=f(rot),
        hx=f(cx - r * 0.38), hy=f(cy - r * 0.42), crx=f(ix - gx * 0.6 - math.sin(ang) * ri * 0.35),
        cry=f(iy - gy * 0.6 + math.cos(ang) * ri * -0.35),
        veins=vein, stri=stri, spark=star(sx, sy, v["spark_s"] * 2.2), spark2=star(sx - 5, sy + 7, 0.55),
        sx=f(sx), sy=f(sy), **p)


TEMPLATE = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="256" height="256" role="img" aria-labelledby="t">
<title id="t">Colliculus</title>
<defs>
<radialGradient id="bg" cx="0.5" cy="0.45" r="0.75">
<stop offset="0" stop-color="{bg0}"/><stop offset="0.45" stop-color="{bg1}"/><stop offset="1" stop-color="#050308"/>
</radialGradient>
<radialGradient id="sclera" cx="0.34" cy="0.3" r="0.8">
<stop offset="0" stop-color="#fffaf0"/><stop offset="0.35" stop-color="#eadcc2"/>
<stop offset="0.75" stop-color="#8e7860"/><stop offset="1" stop-color="#2a1c12"/>
</radialGradient>
<linearGradient id="flesh" x1="0.1" y1="0" x2="0.9" y2="1">
<stop offset="0" stop-color="#f0b8a4"/><stop offset="0.3" stop-color="#b8645a"/>
<stop offset="0.7" stop-color="#5a1e24"/><stop offset="1" stop-color="#1a0608"/>
</linearGradient>
<radialGradient id="iris" cx="0.5" cy="0.5" r="0.5">
<stop offset="0" stop-color="{ir0}"/><stop offset="0.5" stop-color="{ir1}"/><stop offset="1" stop-color="{ir2}"/>
</radialGradient>
<radialGradient id="core" cx="0.5" cy="0.5" r="0.5">
<stop offset="0" stop-color="{c0}"/><stop offset="0.25" stop-color="{c1}"/>
<stop offset="0.6" stop-color="{c2}" stop-opacity="0.75"/><stop offset="1" stop-color="{c2}" stop-opacity="0"/>
</radialGradient>
<radialGradient id="shade" cx="0.3" cy="0.2" r="0.95">
<stop offset="0" stop-color="#fff" stop-opacity="0.2"/><stop offset="0.5" stop-color="#000" stop-opacity="0"/>
<stop offset="1" stop-color="#000" stop-opacity="0.6"/>
</radialGradient>
<radialGradient id="vig" cx="0.5" cy="0.5" r="0.72">
<stop offset="0.5" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.85"/>
</radialGradient>
<filter id="lumpy" x="-10%" y="-10%" width="120%" height="120%">
<feTurbulence type="fractalNoise" baseFrequency="0.22" numOctaves="3" seed="3" result="n"/>
<feDisplacementMap in="SourceGraphic" in2="n" scale="1.6" xChannelSelector="R" yChannelSelector="G"/>
</filter>
<filter id="brush" x="-10%" y="-10%" width="120%" height="120%">
<feTurbulence type="fractalNoise" baseFrequency="0.6" numOctaves="2" seed="8" result="n"/>
<feDisplacementMap in="SourceGraphic" in2="n" scale="1.2" xChannelSelector="R" yChannelSelector="G" result="d"/>
<feGaussianBlur in="d" stdDeviation="0.25"/>
</filter>
<filter id="energy" x="-30%" y="-30%" width="160%" height="160%">
<feTurbulence type="fractalNoise" baseFrequency="0.5" numOctaves="2" seed="5" result="n"/>
<feDisplacementMap in="SourceGraphic" in2="n" scale="2" xChannelSelector="R" yChannelSelector="G" result="d"/>
<feGaussianBlur in="d" stdDeviation="0.9" result="b"/>
<feMerge><feMergeNode in="b"/><feMergeNode in="b"/><feMergeNode in="d"/></feMerge>
</filter>
<filter id="haze" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="3"/></filter>
<filter id="drop" x="-20%" y="-20%" width="140%" height="140%">
<feDropShadow dx="1" dy="1.5" stdDeviation="1.2" flood-color="#000" flood-opacity="0.85"/>
</filter>
<filter id="soft"><feGaussianBlur stdDeviation="0.3"/></filter>
<filter id="grain" x="0" y="0" width="100%" height="100%">
<feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="11"/>
<feColorMatrix type="saturate" values="0"/>
</filter>
<clipPath id="ic"><rect x="2" y="2" width="60" height="60"/></clipPath>
<clipPath id="ce"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>
</defs>
<rect width="64" height="64" fill="#000"/>
<g clip-path="url(#ic)">
<g filter="url(#soft)">
<rect x="2" y="2" width="60" height="60" fill="url(#bg)"/>
<g filter="url(#haze)" opacity="0.6">
  <ellipse cx="14" cy="54" rx="12" ry="6" fill="{sm1}"/>
  <ellipse cx="52" cy="10" rx="10" ry="5" fill="{sm2}"/>
  <ellipse cx="{cx}" cy="{cy}" rx="18" ry="16" fill="{sm3}" opacity="0.45"/>
</g>

<g filter="url(#drop)"><g filter="url(#lumpy)">
  <path d="{nerve}" fill="url(#flesh)" stroke="#1a0608" stroke-width="1.3" stroke-linejoin="round"/>
</g></g>
<g filter="url(#brush)" fill="none" stroke-linecap="round">{fibres}</g>
<g filter="url(#drop)"><g filter="url(#lumpy)">{node}</g></g>
<circle cx="{nx}" cy="{ny}" r="8" fill="url(#core)" style="mix-blend-mode:screen" opacity="0.95"/>

<g filter="url(#drop)"><g filter="url(#lumpy)">
  <circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#sclera)" stroke="#1c1206" stroke-width="1.5"/>
</g></g>
<g filter="url(#lumpy)"><g clip-path="url(#ce)">
  <g filter="url(#brush)" fill="none" stroke="#b01a26" stroke-linecap="round">{veins}</g>
  <rect x="2" y="2" width="60" height="60" fill="url(#shade)"/>
</g></g>
<g transform="rotate({rot} {ix} {iy})">
  <g filter="url(#lumpy)">
    <ellipse cx="{ix}" cy="{iy}" rx="{irx}" ry="{iry}" fill="url(#iris)" stroke="#06100e" stroke-width="1.3"/>
  </g>
  <g filter="url(#brush)" stroke="{ir0}" stroke-width="0.35" opacity="0.55">{stri}</g>
  <ellipse cx="{ix}" cy="{iy}" rx="{prx}" ry="{pry}" fill="#050807"/>
</g>
<circle cx="{ix}" cy="{iy}" r="3.2" fill="url(#core)" style="mix-blend-mode:screen" opacity="0.55"/>
<ellipse cx="{crx}" cy="{cry}" rx="1.3" ry="0.9" fill="#fff" opacity="0.95"/>
<g filter="url(#brush)" fill="none" stroke-linecap="round">
  <path d="M{hx},{hy} m-3,2.4 q1.6,-3.4 5,-3.6" stroke="#fff" stroke-width="1" opacity="0.6"/>
</g>
</g>

<circle cx="{sx}" cy="{sy}" r="9" fill="url(#core)" style="mix-blend-mode:screen"/>
<circle cx="{sx}" cy="{sy}" r="4" fill="url(#core)" style="mix-blend-mode:screen"/>
<g filter="url(#energy)" fill="{c0}">
  <path d="{spark}"/>
  <path d="{spark2}" opacity="0.7"/>
</g>
</g>

<rect x="2" y="2" width="60" height="60" fill="url(#vig)"/>
<rect x="2" y="2" width="60" height="60" filter="url(#grain)" opacity="0.3" style="mix-blend-mode:overlay"/>
<path d="M2,2 H62 L60,4 H4 V60 L2,62Z" fill="#fff" opacity="0.22"/>
<path d="M62,62 H2 L4,60 H60 V4 L62,2Z" fill="#000" opacity="0.55"/>
<rect x="1.5" y="1.5" width="61" height="61" fill="none" stroke="#3a3a3a" stroke-width="1"/>
</svg>
"""

if __name__ == "__main__":
    out = sys.argv[1]
    with open(out, "w") as fh:
        fh.write(build(sys.argv[2] if len(sys.argv) > 2 else "a", sys.argv[3] if len(sys.argv) > 3 else "mint"))
