"""Colliculus's day icon: the light-mode counterpart of the painted night logo
(icon/colliculus/colliculus_logo.py).

The night logo explains what Colliculus is; the day icon is a sign. A white squircle (macOS
proportions: 52 of 64 units, corner 11.6) with a soft lift, one grey (#9aa1a9), one stroke weight
(2.4 units), round ends, almost no fills. The only colour is the one spot where the night logo
glows: the eyeball gazes up and right (where the night logo's spark is), its iris has a highlight,
and the nerve sags down to the knot, the four little hills in colour. Mint (default) or violet
(405 nm), like the night logo, but more saturated so that it carries on white.

Sister icons, drawn by the same rules: Spine (knowledge-pipeline/icon/spine_day.py), Thalamus
(knowledge-proxy/icon/thalamus_day.py) and Dr.Thimble (icon/drthimble_day.py). Both Colliculus
icons move to the radar's repository when it gets its app.

    python3 icon/colliculus/colliculus_day.py                            # colliculus-day.svg (mint)
    python3 icon/colliculus/colliculus_day.py colliculus-day-violet.svg violet

The optional second argument picks the colour: mint (default) or violet. Only the mint icon is
kept in the repo, next to this file; make the violet one when you need it.
"""
import math
import sys
from pathlib import Path

WHITE = "#ffffff"
MID = "#9aa1a9"     # the one grey: every stroke, the iris
SW = 2.4            # the one stroke weight, in 64-unit grid units
ACCENT = {"mint": "#12a883", "violet": "#7b2ff0"}
G = f'fill="none" stroke="{MID}" stroke-linecap="round" stroke-linejoin="round"'
REPO_COPY = Path(__file__).resolve().parent / "colliculus-day.svg"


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


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO_COPY
    palette = sys.argv[2] if len(sys.argv) > 2 else "mint"
    out.write_text(frame(colliculus(ACCENT[palette]), "Colliculus"), encoding="utf-8")
