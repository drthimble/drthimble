"""Day icons: the light-mode counterpart of the painted night icons.

The night icons (Vanilla-WoW style, painted) explain what each part is; the day
icons are signs. A white squircle, one stroke weight in a light-mid grey, almost
no fills. The only colour is the one spot where the night icon glows: Spine's
disc, Thalamus's thalamus, Dr.Thimble's monocle, Colliculus's knot (its four
little hills). Mint (default) or violet (405 nm), like the night icons.

- Spine: four vertebral bodies as a slanted column, one disc in colour.
- Thalamus: an open oval arc (the skull), a stroke down (the spinal cord), the dot.
- Dr.Thimble: thimble and top hat as one straight outline; one cross stroke is
  the brim, one the rim; the monocle as a ring in colour.
- Colliculus: the eyeball gazing up and right, with a highlight; the nerve sags
  down to the knot.

    python3 icon/day/day_icons.py                 # the four mint SVGs, next to this file
    python3 icon/day/day_icons.py OUT_DIR violet  # the four violet ones, when needed

Files: <part>-day.svg (mint) or <part>-day-violet.svg, part being spine, thalamus,
drthimble and colliculus. Only the mint ones are kept in the repo.
"""
import math
import sys
from pathlib import Path

WHITE = "#ffffff"
MID = "#9aa1a9"     # the one grey: every stroke, the iris
SW = 2.4            # the one stroke weight, in 64-unit grid units
ACCENT = {"mint": "#12a883", "violet": "#7b2ff0"}
G = f'fill="none" stroke="{MID}" stroke-linecap="round" stroke-linejoin="round"'


def f(x: float) -> str:
    return f"{x:.2f}"


def frame(inner: str, title: str) -> str:
    """The white squircle (macOS proportions: 52 of 64 units, corner 11.6) with a soft lift."""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="256" height="256" role="img" aria-labelledby="t">
<title id="t">{title}</title>
<defs>
<filter id="lift" x="-20%" y="-20%" width="140%" height="140%">
<feDropShadow dx="0" dy="0.8" stdDeviation="1" flood-color="#000" flood-opacity="0.18"/>
</filter>
</defs>
<rect x="6" y="6" width="52" height="52" rx="11.6" fill="{WHITE}" filter="url(#lift)"/>
{inner}
<rect x="6.25" y="6.25" width="51.5" height="51.5" rx="11.35" fill="none" stroke="#000" stroke-opacity="0.08" stroke-width="0.5"/>
</svg>
"""


def spine(acc: str) -> str:
    """Four vertebral bodies and one disc in colour: a column, nothing more."""
    out = []
    widths = [11.0, 12.5, 14.0, 15.5]
    h, gap = 4.4, 4.2
    y = 32 - (len(widths) * h + (len(widths) - 1) * gap) / 2
    for i, w in enumerate(widths):
        out.append(f'<rect x="{f(32 - w / 2)}" y="{f(y)}" width="{f(w)}" height="{h}" rx="2.2"/>')
        if i == 1:
            dw = (w + widths[i + 1]) / 2 * 0.62
            out.append(f'<rect x="{f(32 - dw / 2)}" y="{f(y + h + 1.0)}" width="{f(dw)}" height="2.2" rx="1.1" fill="{acc}" stroke="none"/>')
        y += h + gap
    return f'<g transform="rotate(32 32 32)" {G} stroke-width="{SW}">' + "".join(out) + "</g>"


def thalamus(acc: str) -> str:
    """An open oval arc (the skull), a stroke down (the spinal cord) and the dot (the thalamus)."""
    cx, cy, rx, ry, a = 32.0, 30.0, 18.0, 14.0, math.radians(28)
    lx, ly = cx - rx * math.cos(a), cy + ry * math.sin(a)
    rx_ = cx + rx * math.cos(a)
    return f"""<g {G} stroke-width="{SW}">
<path d="M{f(lx)},{f(ly)} A{rx},{ry} 0 1 1 {f(rx_)},{f(ly)}"/>
<path d="M32,40.5 V53"/>
</g>
<circle cx="32" cy="30" r="3.8" fill="{acc}"/>"""


# Thimble and top hat in one straight outline.
FIGURE = "M19,52 L25,11 H39 L45,52 Z"


def thimble(acc: str) -> str:
    """The figure, the brim and the rim as strokes, the monocle as a ring in colour."""
    return f"""<g transform="rotate(-6 32 32) translate(0 0.5)">
<g {G} stroke-width="{SW}">
<path d="{FIGURE}"/>
<path d="M18.4,26.5 H45.6"/>
<path d="M19.8,46.5 H44.2"/>
</g>
<circle cx="36" cy="35" r="3.6" fill="none" stroke="{acc}" stroke-width="{SW}"/>
</g>"""


def colliculus(acc: str) -> str:
    """The eyeball gazing up and right (where the night icon's spark is), with a highlight;
    the nerve sags down to the knot."""
    cx, cy, r = 35.5, 25.0, 12.0
    gaze_x, gaze_y = 52.0, 11.0
    nx, ny = 15.5, 52.0
    ang = math.atan2(gaze_y - cy, gaze_x - cx)
    dz = 0.74                                   # how far the iris faces the viewer
    pl = math.sqrt(1 - dz * dz)
    ix, iy = cx + math.cos(ang) * pl * r, cy + math.sin(ang) * pl * r
    ri = r * 0.55
    bx, by = cx - math.cos(ang) * r, cy - math.sin(ang) * r   # where the nerve leaves the eye
    knot = "".join(f'<circle cx="{f(nx + dx)}" cy="{f(ny + dy)}" r="2.05" fill="{acc}"/>'
                   for dx, dy in ((-1.9, -1.7), (1.9, -1.7), (-1.9, 1.9), (1.9, 1.9)))
    return f"""<g transform="translate(32 32) scale(0.9) translate(-32 -32)">
<path d="M{f(bx)},{f(by)} Q27.5,46.5 {f(nx + 2.4)},{f(ny - 2.2)}" {G} stroke-width="{SW / 0.9:.2f}"/>
{knot}
<circle cx="{cx}" cy="{cy}" r="{r}" fill="{WHITE}" {G.replace('fill="none" ', '')} stroke-width="{SW / 0.9:.2f}"/>
<ellipse cx="{f(ix)}" cy="{f(iy)}" rx="{f(ri * dz)}" ry="{f(ri)}" fill="{MID}" transform="rotate({f(math.degrees(ang))} {f(ix)} {f(iy)})"/>
<circle cx="{f(ix - 1.4)}" cy="{f(iy - 1.1)}" r="1.3" fill="{WHITE}"/>
</g>"""


ICONS = {"spine": ("Spine", spine), "thalamus": ("Thalamus", thalamus),
         "drthimble": ("Dr.Thimble", thimble), "colliculus": ("Colliculus", colliculus)}

if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
    palette = sys.argv[2] if len(sys.argv) > 2 else "mint"
    out.mkdir(parents=True, exist_ok=True)
    suffix = "" if palette == "mint" else f"-{palette}"
    for key, (title, fn) in ICONS.items():
        (out / f"{key}-day{suffix}.svg").write_text(frame(fn(ACCENT[palette]), title), encoding="utf-8")
