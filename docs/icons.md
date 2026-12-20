# Icons

The icon of the shortcut is the day icon `icon/drthimble-day.svg` (mint), or on request
(`--icon night`, `-Icon night`, see [Install](../README.md#install)) the painted night logo
`icon/drthimble-logo.svg`: an app icon does not change with the system's mode.
`installer/drthimble.icns` (macOS) and `installer/drthimble.ico` (Windows) are built from the day
icon, `installer/drthimble-night.icns` and `installer/drthimble-night.ico` from the night logo
(the night `.icns` without 1024 px: the logo's grain does not compress); all four are committed:

```bash
python3 icon/build_icons.py
```

It needs macOS (`iconutil`) and Google Chrome, which renders the SVG headless (`CHROME` names
another Chrome binary). Run it again after changing an icon and commit the four files.

Each part makes its own icons, next to each other: the day icon (light mode, a sign) and the
painted night logo (dark mode). Spine's and Thalamus's are in their own repositories
(`icon/spine_day.py`, `icon/thalamus_day.py`). Dr.Thimble's are in `icon/`:

```bash
python3 icon/drthimble_day.py                                    # icon/drthimble-day.svg (mint)
python3 icon/drthimble_logo.py icon/drthimble-logo.svg           # the painted logo (mint)
python3 icon/drthimble_day.py drthimble-day-violet.svg violet    # violet, when needed
python3 icon/drthimble_logo.py drthimble-logo-violet.svg violet
```

Colliculus, a part still to come, has its two in `icon/colliculus/` until it gets a repository
of its own (`colliculus_day.py`, `colliculus_logo.py`, used the same way). Only the mint icons are
kept as files; the violet ones are made when needed.
