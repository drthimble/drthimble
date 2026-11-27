"""Dr.Thimble's day icon: the light-mode counterpart of the painted night logo
(icon/drthimble_logo.py), and the app icon (icon/build_icons.py builds the .icns and .ico from it).

The night logo explains who Dr.Thimble is; the day icon is a sign. A white squircle (macOS
proportions: 52 of 64 units, corner 11.6) with a soft lift, one grey (#9aa1a9), one stroke weight
(2.4 units), round ends, almost no fills. The only colour is the one spot where the night logo
glows: thimble and top hat as one straight outline, one cross stroke the brim, one the rim, the
monocle a ring in colour. Mint (default) or violet (405 nm), like the night logo, but more
saturated so that it carries on white.

Sister icons, drawn by the same rules: Spine (knowledge-pipeline/icon/spine_day.py), Thalamus
(knowledge-proxy/icon/thalamus_day.py) and Colliculus (icon/colliculus/colliculus_day.py).

    python3 icon/drthimble_day.py                                   # icon/drthimble-day.svg (mint)
    python3 icon/drthimble_day.py drthimble-day-violet.svg violet   # the violet one

The optional second argument picks the colour: mint (default) or violet. Only the mint icon is
kept in the repo; make the violet one when you need it.
"""
import sys
from pathlib import Path

WHITE = "#ffffff"
MID = "#9aa1a9"     # the one grey: every stroke
SW = 2.4            # the one stroke weight, in 64-unit grid units
ACCENT = {"mint": "#12a883", "violet": "#7b2ff0"}
G = f'fill="none" stroke="{MID}" stroke-linecap="round" stroke-linejoin="round"'
REPO_COPY = Path(__file__).resolve().parent / "drthimble-day.svg"

# Thimble and top hat in one straight outline.
FIGURE = "M19,52 L25,11 H39 L45,52 Z"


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


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO_COPY
    palette = sys.argv[2] if len(sys.argv) > 2 else "mint"
    out.write_text(frame(thimble(ACCENT[palette]), "Dr.Thimble"), encoding="utf-8")
