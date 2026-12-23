# The contract with Spine and Thalamus

The installers and `build_zip.py` rely on these names and answers of Spine and Thalamus. A
change to any of them on their side needs a change here:

- **Project names** in `pyproject.toml`: `name = "drthimble-spine"` and
  `name = "drthimble-thalamus"` in `[project]` (PyPI has other projects called `spine` and
  `thalamus`); the import names stay `spine`, `spine_app` and `thalamus`.
- **Wheels:** `drthimble_spine-<release>+<build>-py3-none-any.whl` and
  `drthimble_thalamus-…` (pure Python), one of each per zip; the release is `version` in `[project]`, without a `+` of its own.
- **Python pin:** `requires-python = ">=3.14"` in both; its floor is the version the installers
  pin (`--python '3.14'`, with `UV_PYTHON_PREFERENCE=only-managed`).
- **uv tools** `drthimble-spine` and `drthimble-thalamus` (`uv tool install --force`,
  `uv tool uninstall`), with the commands `spine`, `spine-app` and `thalamus`.
- **One bin folder:** both tools land in the same uv tool bin folder (`uv tool dir --bin`).
  Spine's app finds `thalamus`, and Thalamus finds `spine-app`, next to its own program first,
  because a start from the bundle or the Start menu has no PATH with that folder in it.
- **`spine-app` is a gui-script** (`[project.gui-scripts]`): on Windows `spine-app.exe` opens
  no console window, and `install.ps1` waits for it and reads its exit code with
  `Start-Process -Wait`, which only a GUI program needs.
- **Extra** `app` of Spine (`drthimble-spine[app]`): Spine's wheel is installed with it, and its constraints are exported
  with it.
- **Checked by `build_zip.py`** (see [Building the zip](building.md)), so that a change on one side stops the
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
- **The wiki page model** (not checked by `build_zip.py` beyond the `base` above; each side has
  the rules in its own code, so a change needs both):
  - the `author` line of a page: a person's name, `spine:<name>`, `spine` or `agent:<client>`
    (`spine.wiki.authors`, `thalamus.sources.wiki.authors`);
  - `_meta/wiki.toml` with `maintainer`, `accepts`, `pages` and `agents`, written by Spine
    (`spine.wiki.settings`) and read by Thalamus (`thalamus.sources.wiki.settings`). Both
    refuse a key they do not know, so a new key needs both releases;
  - Spine's fixed files, which have no `author` of their own: `README.md`, `INDEX.md` and
    `SCHEMA.md` at the top and `chats/<year>/README.md`;
  - the folders `_meta/`, `_templates/` and `_facts/`, which are no pages.
- **`uv.lock` committed** in both repositories and up to date with `pyproject.toml`
  (`uv lock --check`); the installs get exactly its versions. Thalamus's dependency groups (`dev`)
  stay out of the constraints.
- **`spine-app --quit`:** rc 0 when Spine has stopped or was not running; rc 2 when it did not
  stop or its instance could not be read (the installer stops); any other rc means `spine-app`
  itself did not run (the installer stops and names `uv tool uninstall drthimble-spine`).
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
