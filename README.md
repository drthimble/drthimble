# <img src="icon/drthimble-day.svg" alt="" width="72" align="absmiddle"> Dr.Thimble

Dr.Thimble, Dr. Thaddeus C. Thimble's Marvellous Remembering Engine, is the easy way to Spine
and Thalamus: one zip and one script install both, on macOS and Windows (and on Linux, without a
shortcut):

- **[Spine](https://github.com/drthimble/spine)** collects your chats with
  AI tools into one local log and passes them on to Hindsight memory banks and git wikis. Its
  local app runs all of it in the browser.
- **[Thalamus](https://github.com/drthimble/thalamus)** is the MCP server for your
  agents' memory: it gives Claude Desktop and Claude Code access to those wikis and banks.

Spine writes the wikis and banks, Thalamus lets agents read them; both read the same connection
blocks, and Spine can start Thalamus. Thalamus can also run alone, in a container (see its
README).

- **Why.** For anyone who wants Spine and Thalamus without setting up Python, uv and package
  versions: the installer fetches uv and a Python of its own, installs both with exactly the
  package versions each of them locked, and makes the shortcut **Dr.Thimble**. Updating is the
  same script with a newer zip, and `--uninstall` removes everything again.

This repository holds no program of its own: it holds the installers, the icon and the script
that builds the zip users install from.

- **Users:** extract the zip, run `sh install.sh` (macOS, Linux) or double-click
  `install.cmd` (Windows), then start **Dr.Thimble**. See [Installing](#installing).
- **Maintainers:** `python3 build_zip.py --spine PATH --thalamus PATH` builds the zip. See
  [Building the zip](#building-the-zip), [Versions](#versions), [Icons](#icons),
  [The contract with Spine and Thalamus](#the-contract-with-spine-and-thalamus) and
  [Development](#development).

## Installing

Users install Dr.Thimble from `DrThimble-<build>.zip`. It holds one folder,
`DrThimble-<build>/`, with Spine's wheel, the wheel of Thalamus, the versions of the packages
each of them locked (`spine-constraints.txt`, `thalamus-constraints.txt`), `install.sh` with
`drthimble.icns` and `drthimble-night.icns` (macOS), `install.cmd` and `install.ps1` with
`drthimble.ico` and `drthimble-night.ico` (Windows) and a short `README.txt`. Extract the whole zip first.

Install git once (the wikis are git repositories); the scripts check for it but do not install
it:

```bash
xcode-select --install                      # macOS
winget install Git.Git                      # Windows
```

On Linux, install git with the distribution's package manager.

Then, in the extracted folder:

- **macOS:** in the Terminal, `sh install.sh`. A double-click opens the script instead of
  running it.
- **Linux:** in a terminal, `sh install.sh`.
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
  copied to `%LOCALAPPDATA%\drthimble\` (`drthimble.ico` or `drthimble-night.ico`), so the
  extracted folder may be deleted.
- **Linux:** `install.sh` makes no shortcut; start Spine with `spine-app`.

The shortcut's icon is the light day icon unless you ask for the painted night logo:
`sh install.sh --icon night` (macOS) or `install.cmd -Icon night` (Windows); `day` switches
back. An app icon does not change with the system's mode, so it is one or the other. An update
without the option keeps the icon chosen last (macOS reads it from the bundle's `Info.plist`,
Windows from the icon folder), and the script's last lines name the icon and how to switch.

Thalamus gets no shortcut and does not start: it runs when the switch **Start Thalamus with
Spine** is on (Spine's settings page **Data & instance**), or by hand with
`thalamus app --include <spine.toml>` (the path of `spine.toml` is on the card **Instance** of
that page); after that (or once the switch has been on), `thalamus app` is enough. A Thalamus
that does not quit does not stop the script; it says so and goes on. A Spine that does not quit
stops it, before anything has changed. The commands `spine`, `spine-app` and `thalamus` land
in uv's folder for tools; when that folder is not on your `PATH`, the script says how to add it.

- **Update:** extract the new zip and run its script the same way. It quits Spine (a run that
  is going on ends with it) and Thalamus, installs the new wheels over the old ones, makes the
  shortcut again and starts Spine. The instance folders are not touched. If it keeps failing,
  `uv tool uninstall spine` (or `uv tool uninstall thalamus`, when the failing wheel is
  Thalamus's) and run the script again.
- **Uninstall:** `sh install.sh --uninstall` (macOS, Linux) or `install.cmd -Uninstall` in a
  Command Prompt (Windows), in the extracted folder. It quits Spine and Thalamus and removes both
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

What fits together is not told by equal releases but by what `build_zip.py` checks (see
[Building the zip](#building-the-zip)): the wiki format's `base`, the connection keys, the
shared files. A fix in Spine raises only Spine's release; the next zip brings it with the same
Thalamus as before. A published zip is named after its build (the tag `build-<build>` in this
repository), and its entry in `CHANGELOG.md` names the releases it holds.

The build is stamped into both wheels as a local version (`2.0.0rc1+26k26p07`). Spine and
Thalamus show their release under their name; Spine shows the build as well, on the card
**Instance** of its settings page **Data & instance**. The zip names the build in its file name,
in `README.txt`, in the installer's first line and as the version of the macOS shortcut.

## Building the zip

```bash
python3 build_zip.py --spine ../spine --thalamus ../thalamus   # dist/DrThimble-<build>.zip
python3 build_zip.py --spine ../spine --thalamus ../thalamus --out-dir DIR
```

`--spine` and `--thalamus` are both required: a git checkout of Spine and one of Thalamus, each
checked out at the state that is to ship. There is no zip without both. The script needs git
and uv on `PATH`.

A zip comes out only when every check below passes. When a check fails (or git or uv is
missing, or an export or a build fails), the script says what is wrong in one line on stderr and
stops with rc 2; the out folder is then not touched, and nothing is left in the temporary
folder. The checks that need no uv come first, so that uv does not run while one of them fails:

- **The right checkouts:** `--spine` is a folder whose `pyproject.toml` names the project
  `spine` in `[project]`, `--thalamus` one that names `thalamus`.
- **One Python:** the floor of `requires-python` (`>=X.Y`) in both checkouts is exactly the
  Python that `install.sh` and `install.ps1` pin (`3.14`), and the two installers pin the same
  one. When Spine or Thalamus moves to another Python, the pin in both installers moves with it,
  or there is no zip.
- **Built from what is committed:** each wheel is built from `HEAD` of its checkout. The script
  exports it with `git archive` into a temporary folder, adds the build to the release there and
  builds the wheel from that copy; the checkout itself does not change. A checkout with
  uncommitted changes to versioned files (changed or staged) stops it, since they would be
  missing from the zip without a word. Unversioned files (`.idea/`, a stale `build/`) do not stop
  it and never get into the zip. A release without a `version`, or one that already carries a
  local version (`+`), stops it as well.
- **Shared files:** what both apps serve alike is the same, byte for byte, in both exports
  (below Spine's `spine_app/web/`, Thalamus' `src/thalamus/interfaces/web/`): `static/base.css`,
  `static/htmx.min.js`, the two favicons `static/spine-favicon.svg` and
  `static/thalamus-favicon.svg` (each app links the other with its icon) and the pages
  `templates/locked.html` and `templates/bye.html`. When one is missing on a side or they
  differ, copy the newer one over the other and commit it.
- **Pinned installs:** both checkouts commit their `uv.lock` (Thalamus's container installs
  from it as well, with `uv sync --locked`). In each export the script checks with
  `uv lock --check` that the lock is up to date with that `pyproject.toml`, then exports the
  locked versions with `uv export --frozen --no-hashes --no-emit-project --no-default-groups`
  (Spine's with `--extra app`) into `spine-constraints.txt` and `thalamus-constraints.txt` in the
  zip; the installers pass them to `uv tool install -c`, so every install of one zip gets the
  same packages. A checkout without a committed `uv.lock`, or with one that is out of date,
  stops the script.
- **Connection keys:** each export is asked which keys it takes (`uv sync --frozen --no-dev
  --no-install-project` into an environment next to the export, then `uv run --frozen --no-sync
  python` importing the export's own sources): Spine's `WIKI_CONNECTION_KEYS` and
  `HINDSIGHT_CONNECTION_KEYS` (`spine/config.py`) must equal the fields of Thalamus'
  `WikiConnection` and `HindsightConnection` (`thalamus/core/connections.py`), and Spine's
  Hindsight sinks must still take `hindsight` and `bank` (`SINK_PROVIDER_KEYS`), which Thalamus
  reads from Spine's `[sinks.*]`. The message lists the keys only one side has. `uv sync` needs
  the network or a warm uv cache.
- **Wiki format:** Spine renders the `wiki-schema.toml` it writes into a wiki, once for each of
  its forges and once for a wiki without one (`render_wiki_schema`, `spine/wiki/pagefile.py`),
  and Thalamus loads each of them with its own loader (`load_schema`,
  `thalamus/sources/wiki/schema/model.py`), in the environments of the connection keys. Its
  `base` is the version of the wiki format: a Spine that writes another `base` than Thalamus
  reads stops the script, with Thalamus' reason and the forges it applies to.
- **Wheels:** checked on each wheel as soon as it is built (`uv build`, in its export): Spine's
  must declare the console script `spine`, the gui script `spine-app` and the extra `app`,
  Thalamus' the console script `thalamus` (read from the `entry_points.txt` and `METADATA` in the
  wheel). The message names what is missing.

Then the script puts both wheels and the constraints into the zip with the files of
`installer/`, fills in the build and the releases (`{build}`, `{spine_version}` and
`{thalamus_version}` in the scripts and `README.txt`; the releases without the build) and the
commits it was built from (`{spine_commit}`, `{thalamus_commit}` and `{drthimble_commit}` in
`README.txt`; Dr.Thimble's own with "with uncommitted changes" when its checkout has some, or
"unknown" outside a git checkout), sets the line endings of the scripts itself, and prints the
zip's path.

To update the dependencies of a part, run `uv lock --upgrade` (or
`uv lock --upgrade-package NAME`) in that part's repository, run its suite, commit `uv.lock`,
then build a new zip.

## Icons

The icon of the shortcut is the day icon `icon/drthimble-day.svg` (mint), or on request
(`--icon night`, `-Icon night`, see [Installing](#installing)) the painted night logo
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
  build instead of a user's install:
  - the wheels declare the console scripts `spine` and `thalamus`, the gui script `spine-app`
    and Spine's extra `app`;
  - Spine's `WIKI_CONNECTION_KEYS` and `HINDSIGHT_CONNECTION_KEYS` (`spine.config`) equal the
    fields of Thalamus' `WikiConnection` and `HindsightConnection`
    (`thalamus.core.connections`), and `SINK_PROVIDER_KEYS["hindsight"]` still holds
    `hindsight` and `bank`;
  - Thalamus loads every `wiki-schema.toml` Spine renders
    (`spine.wiki.pagefile.render_wiki_schema` for each of `spine.wiki.forges.FORGES` and for
    none; `thalamus.sources.wiki.schema.model.load_schema`): both read the same `base`;
  - `static/base.css`, `static/htmx.min.js`, `static/spine-favicon.svg`,
    `static/thalamus-favicon.svg`, `templates/locked.html` and `templates/bye.html` are
    byte-identical below `spine_app/web/` and `src/thalamus/interfaces/web/`.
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
  **Start Thalamus with Spine**, `[app] thalamus`, and Thalamus' row in the card
  **Companion apps** on its overview); Spine's side of this is in its `docs/app.md`.
- **Thalamus starts Spine** with `spine-app --config <spine.toml> --no-browser` (Spine's row in
  the card **Companion apps** on Thalamus' overview, shown while `thalamus.toml` includes a
  `spine.toml`); a start while Spine runs already starts no second app, opens nothing and ends
  with rc 0. Thalamus never stops Spine. Thalamus' side of this is in its `docs/app.md`.
- **Companion apps** (Spine, Thalamus, and later Colliculus) follow one rule on each other's
  overview, one row per app:
  - *installed*: its program lies in the folder of the app's own program (the uv tool bin
    folder), else on PATH;
  - *belongs here*: Spine through the `spine.toml` that Thalamus includes, Thalamus through
    Spine's switch **Start Thalamus with Spine**; an app without a link in the config through
    its default instance (called without `--config`);
  - *running*: `<app> --url` ends with rc 0 and prints the start URL, rc 1 means not running;
  - *start*: `<app> … --no-browser`, detached, blocking while the app runs, rc 0 also when it
    runs already;
  - *stop*: `<app> --quit`, for the installers; an app offers it for another only where that
    other is not the base (Spine offers it for Thalamus, Thalamus not for Spine).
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

Dr.Thimble has no dependencies of its own, so its `uv.lock` is not committed (`.gitignore`);
the `uv.lock` files that pin the installs are Spine's and Thalamus's.

This repository's first state came from Spine's repository at `8963548`.

## About this project

Thalamus, Spine and Dr.Thimble are a private project by Dr. Thimo-Christian Göllnitz
(tcgoellnitz). Most of the code was written by AI coding agents (Claude Code), steered, reviewed
and tested by me; the design documents behind that work are in `docs/superpowers/`, in German.
Support is best effort: issues are welcome, but there are no guarantees on response times, and I
do not take outside contributions for now. Licensed under the [Apache License 2.0](LICENSE).
