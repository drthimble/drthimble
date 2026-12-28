# The contract with Spine, Thalamus and Colliculus

The installers and `build_zip.py` rely on these names and answers of Spine, Thalamus and
Colliculus. A change to any of them on their side needs a change here:

- **Project names** in `pyproject.toml`: `name = "drthimble-spine"`,
  `name = "drthimble-thalamus"` and `name = "drthimble-colliculus"` in `[project]` (PyPI has other
  projects called `spine` and `thalamus`); the import names stay `spine`, `spine_app`, `thalamus`,
  `colliculus` and `colliculus_app`.
- **Wheels:** `drthimble_spine-<release>+<build>-py3-none-any.whl`, `drthimble_thalamus-…` and
  `drthimble_colliculus-…` (pure Python), one of each per zip; the release is `version` in
  `[project]`, without a `+` of its own.
- **Python pin:** `requires-python = ">=3.14"` in all three; its floor is the version the installers
  pin (`--python '3.14'`, with `UV_PYTHON_PREFERENCE=only-managed`).
- **uv tools** `drthimble-spine`, `drthimble-thalamus` and `drthimble-colliculus`
  (`uv tool install --force`, `uv tool uninstall`), with the commands `spine`, `spine-app`,
  `thalamus` and `colli`. `drthimble-thalamus` and `drthimble-colliculus` land beside them, the same
  programs under the names of their packages (for `uvx`); the installers do not use them.
- **One bin folder:** all tools land in the same uv tool bin folder (`uv tool dir --bin`). Spine's
  app finds `thalamus` and `colli`, and those find `spine-app`, next to its own program first,
  because a start from the bundle or the Start menu has no PATH with that folder in it.
- **`spine-app` is a gui-script** (`[project.gui-scripts]`): on Windows `spine-app.exe` opens
  no console window, and `install.ps1` waits for it and reads its exit code with
  `Start-Process -Wait`: `&` would not wait for a GUI program. It quits `thalamus` and `colli` the
  same way, to hide their console window.
- **Extra** `app` of Spine (`drthimble-spine[app]`): Spine's wheel is installed with it, and its
  constraints are exported with it.
- **Checked by `build_zip.py`** (see [Building the zip](building.md)), so that a change on one side
  stops the build instead of a user's install:
  - the wheels declare the console scripts `spine`, `thalamus` and `colli`, the gui script
    `spine-app` and Spine's extra `app`;
  - Spine's `WIKI_CONNECTION_KEYS` and `HINDSIGHT_CONNECTION_KEYS` (`spine.config`) equal the
    fields of Thalamus' `WikiConnection` and `HindsightConnection`
    (`thalamus.core.connections`), and `SINK_PROVIDER_KEYS["hindsight"]` still holds
    `hindsight` and `bank`;
  - Thalamus loads every `wiki-schema.toml` Spine renders
    (`spine.wiki.pagefile.render_wiki_schema` for each of `spine.wiki.forges.FORGES` and for
    none; `thalamus.sources.wiki.schema.model.load_schema`): both read the same `base`;
  - `static/base.css`, `static/htmx.min.js`, `static/spine-day.svg`, `static/spine-logo.svg`,
    `templates/locked.html` and `templates/bye.html` are byte-identical below `spine_app/web/`,
    `src/thalamus/interfaces/web/` and `colliculus_app/web/`, and so are `static/thalamus-day.svg`
    and `static/thalamus-logo.svg` in Spine and Thalamus and `static/colliculus-day.svg` and
    `static/colliculus-logo.svg` in Spine and Colliculus.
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
- **What Colliculus reads of Spine** (read only, not checked by `build_zip.py`; Colliculus passes
  over whatever it does not know):
  - in `spine.toml`, the home wiki (`[sinks.*]` with `provider = "wiki"`, `home`, `repo`) and
    `[enrich]` (`base_url`, `model`, `language`, the key and the sampling);
  - the chat files `chats/<year>/*.md` of the home wiki: in the front matter `author`, `chat_id`,
    `source`, `title`, `chat_date`, `topics` and `content_fingerprint`, and the sections **User
    questions**, **Open questions**, **Decisions** and **Rejected** by their headings in Spine's
    shipped language packs (`spine/wiki/lang/*/chat.md`, `HEADINGS` in `colliculus.chats`). A
    renamed heading gives no error: Colliculus then finds no questions.
- **`uv.lock` committed** in all three repositories and up to date with `pyproject.toml`
  (`uv lock --check`); the installs get exactly its versions. The dependency groups (`dev`)
  stay out of the constraints.
- **`spine-app --quit`:** rc 0 when Spine has stopped or was not running; rc 2 when it did not
  stop or its instance could not be read (the installer stops); any other rc means `spine-app`
  itself did not run (the installer stops and names `uv tool uninstall drthimble-spine`).
- **`thalamus app --quit` and `colli app --quit`:** a failure does not hold the installer up; it says so and goes on.
- **Starting them by hand:** `thalamus app --include <spine.toml>` once, then `thalamus app`; the
  same with `colli app`. Thalamus adds the file to those it includes; Colliculus reads one Spine, so
  the last `--include` takes the place of the one before.
- **Spine starts Thalamus and Colliculus** with `thalamus app --include <spine.toml> --no-browser`
  and `colli app --include <spine.toml> --no-browser` (the switches **Start Thalamus with Spine**
  and **Start Colliculus with Spine**, `[app] thalamus` and `colliculus`, and their rows in the
  card **Companion apps** on its overview); Spine's side of this is in its `docs/app.md`.
- **Thalamus and Colliculus start Spine** with `spine-app --config <spine.toml> --no-browser`
  (Spine's row in the card **Companion apps** on their overview, shown while `thalamus.toml` or
  `colliculus.toml` includes a `spine.toml`); a start while Spine runs already starts no second app,
  opens nothing and ends with rc 0. Neither ever stops Spine. Thalamus' side of this is in its
  `docs/app.md`.
- **Companion apps** (Spine, Thalamus and Colliculus) follow one rule on each other's
  overview, one row per app:
  - *installed*: its program lies in the folder of the app's own program (the uv tool bin
    folder), else on PATH;
  - *belongs here*: Spine through the `spine.toml` that Thalamus or Colliculus includes, those two
    through their switches in Spine; Thalamus and Colliculus show no row of each other; an app
    without a link in the config through its default instance (called without `--config`);
  - *running*: `<app> --url` ends with rc 0 and prints the start URL, rc 1 means not running;
  - *start*: `<app> … --no-browser`, detached, blocking while the app runs, rc 0 also when it
    runs already;
  - *stop*: `<app> --quit`, for the installers; an app offers it for another only where that
    other is not the base (Spine offers it for Thalamus and Colliculus, they not for Spine).
- **Instance folders**, which the installers name and never touch: on macOS
  `spine`, `thalamus` and `colliculus` below `~/Library/Application Support`, on Linux below
  `$XDG_DATA_HOME` (or `~/.local/share`), on Windows below `%LOCALAPPDATA%`.
