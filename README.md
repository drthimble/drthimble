# Dr. Thaddeus C. Thimble's Marvellous Remembering Engine

Dr.Thimble is one package of two programs: Spine, the local app on your own machine, and
Thalamus, which gives Claude Desktop and Claude Code access to the wikis and banks. The news
radar is to join them later. This repository holds no program of its own: it holds the
installers, the icon and the script that builds the zip colleagues install from. Its first state
was taken over from knowledge-pipeline (Spine's repository) at `da6a659`.

## Installing

Colleagues install Dr.Thimble from `DrThimble-<build>.zip`. It holds one folder,
`DrThimble-<build>/`, with Spine's wheel, the wheel of Thalamus, the versions of the packages
each of them locked (`spine-constraints.txt`, `thalamus-constraints.txt`), `install.sh` with
`drthimble.icns` (macOS), `install.cmd` and `install.ps1` with `drthimble.ico` (Windows) and a
short `README.txt`. Extract the whole zip first.

Install git once (the wikis are git repositories); the scripts check for it but do not install
it:

```bash
xcode-select --install                      # macOS
winget install Git.Git                      # Windows
```

Then, in the extracted folder:

- **macOS:** in the Terminal, `sh install.sh`. A double-click opens the script instead of
  running it.
- **Windows:** double-click `install.cmd`. If SmartScreen says it protected your PC, click
  *More info*, then *Run anyway*; if a company policy refuses scripts, ask your IT.

The script first names itself (the full name and the zip's build). It checks for git,
fetches [uv](https://docs.astral.sh/uv/) when it is missing, quits a running Spine
(`spine-app --quit`) and a running Thalamus (`thalamus app --quit`), installs each wheel into an
environment of its own with a Python 3.14 that uv fetches and manages itself (it never uses a
Python the machine has installed) and exactly the package versions in its constraints file
(every install of one zip gets the same packages), makes the shortcut **Dr.Thimble** and starts
Spine. From then on, start Dr.Thimble with that shortcut; it opens Spine.

- **macOS:** the shortcut is `~/Applications/DrThimble.app` (shown as Dr.Thimble; also in
  Launchpad and Spotlight).
- **Windows:** the shortcut is the Start menu entry `DrThimble` (`DrThimble.lnk`). Its icon is
  copied to `%LOCALAPPDATA%\drthimble\drthimble.ico`, so the extracted folder may be deleted.
- **Linux:** `install.sh` makes no shortcut; start Spine with `spine-app`.

Thalamus gets no shortcut and does not start: it runs when it is switched on in Spine's
settings, or by hand with `thalamus app --include <spine.toml>` (the path of `spine.toml` is on
the card **Instance** of Spine's settings page **Data & instance**); after that (or once the
switch has been on), `thalamus app` is enough. A Thalamus that does not quit does not stop the
script; it says so and goes on. A Spine that does not quit stops it, before anything has
changed. The commands `spine`, `spine-app` and `thalamus` land in uv's folder for tools; when
that folder is not on your `PATH`, the script says how to add it.

- **Update:** extract the new zip and run its script the same way. It quits Spine (a run that
  is going on ends with it) and Thalamus, installs the new wheels over the old ones, makes the
  shortcut again and starts Spine. The instance folders are not touched. If it keeps failing,
  `uv tool uninstall spine` (or `uv tool uninstall thalamus`, when the failing wheel is
  Thalamus's) and run the script again.
- **Uninstall:** `sh install.sh --uninstall` (macOS) or `install.cmd -Uninstall` in a Command
  Prompt (Windows), in the extracted folder. It quits Spine and Thalamus and removes both
  environments and the shortcut (on Windows also the folder `%LOCALAPPDATA%\drthimble` with the
  shortcut's icon). uv, its Python and the instance folders with your data (Spine's and
  Thalamus's, next to each other: `spine` and `thalamus`) stay; delete them yourself when you no
  longer need them.
- **Network:** the scripts need astral.sh (for uv), GitHub (uv's Python, on the first install)
  and PyPI (the packages); uv uses the proxy in `HTTPS_PROXY`. An offline zip does not exist yet.

On Windows `spine-app` is a GUI program: it opens no console window and prints nothing in a
terminal; what a start reports is in Spine's log. Installing, updating and removing Dr.Thimble on
Windows is built but not tried yet, like Thalamus itself on Windows.

## Versions

Dr.Thimble itself has no version. Spine and Thalamus each count their own **release**, and every
zip gets a **build number**.

- **Release** of a part: major.feature.bugfix (`2.1.3`), in `version` of the part's own
  `pyproject.toml`. Pre-releases are written the way Python (PEP 440) writes them, as `rc`, `b`
  or `a` (`2.0.0rc1`, `2.1.0b2`), never as `-pre`, which Python silently rewrites. Raise it in
  that part's repository as soon as a feature or bugfix there is done: the bugfix number for a
  fix, the feature number (bugfix back to 0) for a feature. Each part counts on its own; a zip
  may well bring a new Spine and the same Thalamus as before. While a part is a pre-release, a
  fix raises its rc number (`2.0.0rc1` -> `2.0.0rc2`); the final release drops the suffix
  (`2.0.0`), and from then on major.feature.bugfix counts as above.
- **Build** of a zip: when `build_zip.py` ran, in local time. Two digits for the year, the month
  as a letter (`a` for January to `l` for December), two digits for the day, the hour as a
  letter (`a` for 0 to `x` for 23) and two digits for the minute: 26.11.2026 at 15:07 gives
  `26k26p07`. It always has eight characters and sorts as text in the order of time. Nothing to
  raise by hand: every run makes a new one.

The build is stamped into both wheels as a local version (`2.0.0rc1+26k26p07`), so that Spine
and Thalamus can show which release from which build is installed. The zip names it in its file
name, in `README.txt`, in the installer's first line and as the version of the macOS shortcut.

## Building the zip

```bash
python3 build_zip.py --spine ../knowledge-pipeline --thalamus ../knowledge-proxy   # dist/DrThimble-<build>.zip
python3 build_zip.py --spine ../knowledge-pipeline --thalamus ../knowledge-proxy --out-dir DIR
```

`--spine` and `--thalamus` are both required: a git checkout of Spine (a folder whose
`pyproject.toml` names the project `spine`) and one of Thalamus (project `thalamus`), each
checked out at the state that is to ship. There is no zip without both.

Each wheel is built from what is **committed** in its checkout: the script exports `HEAD` with
`git archive` into a temporary folder, adds the build to the release there and builds the wheel
from that copy; the checkout itself does not change. Commit first: when a checkout has
uncommitted changes to versioned files (changed or staged), the script stops, since they would
be missing from the zip without a word. Unversioned files (`.idea/`, a stale `build/`) do not
stop it and never get into the zip. A release that already carries a local version (`+`) stops
it as well.

Both checkouts must **commit their `uv.lock`**: installs are pinned to it, as Thalamus's
container is with `uv sync --locked`. In each export the script checks with `uv lock --check`
that the lock is up to date with that `pyproject.toml`, then exports the locked versions with
`uv export --frozen --no-hashes --no-emit-project --no-default-groups` (Spine's with
`--extra app`) into `spine-constraints.txt` and `thalamus-constraints.txt` in the zip; the
installers pass them to `uv tool install -c`. A checkout without a committed `uv.lock`, or with
one that is out of date, stops the script. To update the dependencies of a part, run
`uv lock --upgrade` (or `uv lock --upgrade-package NAME`) in that part's repository, run its
suite, commit `uv.lock`, then build a new zip.

Before it builds anything, the script checks the Python pin: the floor of `requires-python`
(`>=X.Y`) in both checkouts must be exactly the Python that `install.sh` and `install.ps1` pin
(`3.14`), and the two installers must pin the same one. When Spine or Thalamus moves to another
Python, the pin in both installers moves with it, or there is no zip.

Three more checks hold Spine and Thalamus together (the contract below); the first two run
before anything is built, the third on each wheel as soon as it is built:

- **Shared static files:** `static/base.css` and `static/htmx.min.js` must be the same, byte for
  byte, in both exports (Spine's `spine_app/web/static/`, Thalamus'
  `src/thalamus/interfaces/web/static/`). When one is missing on a side or they differ, copy the
  newer one over the other and commit it.
- **Connection keys:** each export is asked which keys it takes (`uv sync --frozen --no-dev
  --no-install-project` into an environment next to the export, then `uv run --no-sync python`
  importing the export's own sources): Spine's `WIKI_CONNECTION_KEYS` and
  `HINDSIGHT_CONNECTION_KEYS` (`spine/config.py`) must equal the fields of Thalamus'
  `WikiConnection` and `HindsightConnection` (`thalamus/core/connections.py`), and Spine's
  Hindsight sinks must still take `hindsight` and `bank` (`SINK_PROVIDER_KEYS`), which Thalamus
  reads from Spine's `[sinks.*]`. The message lists the keys only one side has.
- **Wheels:** Spine's wheel must declare the console script `spine`, the gui script `spine-app`
  and the extra `app`, Thalamus' the console script `thalamus` (read from the `entry_points.txt`
  and `METADATA` in the wheel). The message names what is missing.

The script needs git and uv on `PATH`. It builds both wheels (`uv build`, in each export), puts
them and the constraints into the zip with the files of `installer/`, fills in the build and the
releases (`{build}`, `{spine_version}` and `{thalamus_version}` in the scripts and `README.txt`;
the releases without the build), sets the line endings of the scripts itself, and prints the zip's
path. When a path is no checkout of its project, the pin does not match, a checkout has uncommitted
changes or is no git checkout, its `uv.lock` is not committed or out of date, one of the three
checks above fails, git or uv is missing or an export or a build fails, it says so in one line and
stops with rc 2; the out folder is then not touched, and nothing is left in the temporary folder.

## Icons

The icon of the shortcut is the thimble gentleman of `icon/drthimble-logo.svg`.
`installer/drthimble.icns` (macOS) and `installer/drthimble.ico` (Windows) are built from it and
committed:

```bash
python3 icon/build_icons.py
```

It needs macOS (`iconutil`) and Google Chrome, which renders the SVG headless (`CHROME` names
another Chrome binary). Run it again after changing the logo and commit both files.

The logo itself is generated:

```bash
python3 icon/drthimble_logo.py icon/drthimble-logo.svg                # mint glow
python3 icon/drthimble_logo.py icon/drthimble-logo-violet.svg violet  # violet glow
```

## The contract with Spine and Thalamus

The installers and `build_zip.py` rely on these names and answers of Spine and Thalamus. A
change to any of them on their side needs a change here:

- **Project names** in `pyproject.toml`: `name = "spine"` and `name = "thalamus"` in
  `[project]`.
- **Wheels:** `<project>-<release>+<build>-py3-none-any.whl` (pure Python), one of each per
  zip; the release is `version` in `[project]`, without a `+` of its own.
- **Python pin:** `requires-python = ">=3.14"` in both; its floor is the version the installers
  pin (`--python '3.14'`, with `UV_PYTHON_PREFERENCE=only-managed`).
- **uv tools** `spine` and `thalamus` (`uv tool install --force`, `uv tool uninstall`), with the
  commands `spine`, `spine-app` and `thalamus`.
- **One bin folder:** both tools land in the same uv tool bin folder (`uv tool dir --bin`).
  Spine's app finds `thalamus`, and Thalamus finds `spine-app`, next to its own program first,
  because a start from the bundle or the Start menu has no PATH with that folder in it.
- **`spine-app` is a gui-script** (`[project.gui-scripts]`): on Windows `spine-app.exe` opens
  no console window, and `install.ps1` waits for it and reads its exit code with
  `Start-Process -Wait`, which only a GUI program needs.
- **Extra** `spine[app]`: Spine's wheel is installed with it, and its constraints are exported
  with it.
- **Checked by `build_zip.py`** (see *Building the zip*), so that a change on one side stops the
  build instead of a colleague's install:
  - the wheels declare the console scripts `spine` and `thalamus`, the gui script `spine-app`
    and Spine's extra `app`;
  - Spine's `WIKI_CONNECTION_KEYS` and `HINDSIGHT_CONNECTION_KEYS` (`spine.config`) equal the
    fields of Thalamus' `WikiConnection` and `HindsightConnection`
    (`thalamus.core.connections`), and `SINK_PROVIDER_KEYS["hindsight"]` still holds
    `hindsight` and `bank`;
  - `static/base.css` and `static/htmx.min.js` are byte-identical in `spine_app/web/static/`
    and `src/thalamus/interfaces/web/static/`.
- **`uv.lock` committed** in both repositories and up to date with `pyproject.toml`
  (`uv lock --check`); the installs get exactly its versions. Thalamus's dependency groups (`dev`)
  stay out of the constraints.
- **`spine-app --quit`:** rc 0 when Spine has stopped or was not running; rc 2 when it did not
  stop or its instance could not be read (the installer stops); any other rc means `spine-app`
  itself did not run (the installer stops and names `uv tool uninstall spine`).
- **`thalamus app --quit`:** a failure does not hold the installer up; it says so and goes on.
- **Starting Thalamus by hand:** `thalamus app --include <spine.toml>` once, then
  `thalamus app`.
- **Spine starts Thalamus** with `thalamus app --include <spine.toml> --no-browser` (the switch
  `[app] thalamus` and the card **Agent access** on its overview); Spine's side of this is in
  its `docs/app.md`.
- **Instance folders**, which the installers name and never touch: on macOS
  `~/Library/Application Support/spine` and `.../thalamus`, on Linux `$XDG_DATA_HOME/spine` and
  `.../thalamus` (or below `~/.local/share`), on Windows `%LOCALAPPDATA%\spine` and
  `%LOCALAPPDATA%\thalamus`.

## Development

```bash
uv run --with pytest pytest -q
```

`build_zip.py` and `icon/build_icons.py` must run under macOS's `/usr/bin/python3`, which is
3.9: `from __future__ import annotations`, no `tomllib`, no `match`. `install.ps1` and
`install.cmd` stay ASCII (Windows PowerShell 5.1 reads a script without BOM in the ANSI code
page). The tests that run `install.ps1` need `pwsh` on `PATH` and are skipped without it; the
Windows installer is built but not yet tried on Windows.
