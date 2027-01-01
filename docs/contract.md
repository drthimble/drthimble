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
  `thal` and `colli`. `drthimble-thalamus` and `drthimble-colliculus` land beside them, the same
  programs under the names of their packages (for `uvx`); the installers do not use them.
- **`thalamus` is the older name of `thal`** (up to Thalamus 2.1.1) and stays beside it: Spine, Colliculus
  and the installers call it, since an installation from before has no `thal`. The docs name `thal`.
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
  - the wheels declare the console scripts `spine`, `thal`, `thalamus` and `colli`, the gui script
    `spine-app` and Spine's extra `app`;
  - Spine's `WIKI_CONNECTION_KEYS` and `HINDSIGHT_CONNECTION_KEYS` (`spine.config`) equal the
    fields of Thalamus' `WikiConnection` and `HindsightConnection`
    (`thalamus.core.connections`), and `SINK_PROVIDER_KEYS["hindsight"]` still holds
    `hindsight` and `bank`;
  - Thalamus loads every `wiki-schema.toml` Spine renders
    (`spine.wiki.pagefile.render_wiki_schema` for each of `spine.wiki.forges.FORGES` and for
    none; `thalamus.sources.wiki.schema.model.load_schema`): both read the same `base`;
  - Colliculus knows the headings of Spine's chat files, and both speak the same version of
    `colli corrections` (both below);
  - the shared files are byte-identical: what the apps serve alike, the code they share and the
    cases of `same-contradiction.json` (the list is in [Building the zip](building.md)).
- **The wiki page model** (not checked by `build_zip.py` beyond the `base` above; each side has
  the rules in its own code, so a change needs both):
  - the `author` line of a page: a person's name, `spine:<name>`, `spine` or `agent:<client>`
    (`spine.wiki.authors`, `thalamus.sources.wiki.authors`);
  - `_meta/wiki.toml` with `maintainer`, `accepts`, `pages` and `agents`, written by Spine
    (`spine.wiki.settings`) and read by Thalamus (`thalamus.sources.wiki.settings`). Both
    refuse a key they do not know, so a new key needs both releases;
  - Spine's fixed files, which have no `author` of their own: `README.md`, `INDEX.md` and
    `SCHEMA.md` at the top and `chats/<year>/README.md`;
  - the folders `_meta/`, `_templates/`, `_facts/` and `_corrections/`, which are no pages.
- **What Colliculus reads of Spine** (read only; `build_zip.py` checks the headings alone;
  Colliculus passes over whatever it does not know):
  - in `spine.toml`, the wikis (`[sinks.*]` with `provider = "wiki"` and `repo`; the home wiki is the
    one with `home = true`, or the only one) and `[enrich]`: `base_url`, `model`, `language`,
    `timeout`, `max_output_tokens`, `extra_body`, the key (`api_key_file` or `api_key_env`) and the
    sampling (`temperature`, `top_p`, `top_k`, `min_p`, `presence_penalty`, `repetition_penalty`).
    A relative path counts from the folder of `spine.toml`;
  - the chat files `chats/<year>/*.md` of the home wiki: in the front matter `author`, `chat_id`,
    `source`, `title`, `chat_date`, `topics` and `content_fingerprint`, and the sections **User
    questions**, **Open questions**, **Decisions** and **Rejected** by their headings in Spine's
    shipped language packs (`spine/wiki/lang/*/chat.md`, `HEADINGS` in `colliculus.chats`);
  - the page data `_meta/pages/**/*.json` of every wiki ticked in Colliculus' settings: `topic` and
    `content.conflicts[]` with `subject` and `claims[]`, each with `text` and `sources[]`. A source
    is `<year>/<name>` (a chat file), `@<path>.md` (a page) or `corrections/<name>` (a correction); of
    the file it names Colliculus reads `title`, `chat_id` and the day (`chat_date`, else `updated`,
    else the day a correction's name starts with).
- **What Spine reads of Colliculus:** with `[app] colliculus` on, each run calls `colli corrections`
  (`spine.colliculus`; found as the companion apps are, called without `--config`, at most 10 s). It
  only reads, also beside the running app. rc 0 with one JSON object on stdout, also when there is
  no instance or nothing to tell; any other rc is a failure, whose end of stderr Spine shows. A
  failure ends no run: it is a warning of the run.
  - `{"version": 1, "corrections": [...]}`. Spine takes nothing from a newer version. An entry has
    `id` (`q-` and a-z, 0-9), `wiki` (the name of the sink), `repo` (the resolved folder of the wiki
    it was read from, `""` while Colliculus has not looked yet), `topic`, `subject`, `sources` (a
    list as in the page data), `date` (ISO 8601) and `text` (what holds, `null`: take the entry off the
    page). Spine refuses an answer in which a key is missing or of another type, and ignores keys it
    does not know;
  - Spine takes only entries whose `repo` is the folder of its own wiki; the others are named in the
    warning. Colliculus tells an entry until it has left the page, so Spine sees it again and takes
    it once;
  - what Spine writes from it: `_corrections/<day>-colliculus-<id without q->.md`, with `-2`,
    `-3` … while the name is taken, `author: spine:<name>` and `chat_id: colliculus:<id>`. By that name
    Colliculus finds its own question again among the sources of an entry, and by `chat_id` Spine
    its own files.
- **When an entry of a page is still the contradiction the user decided on:** Spine (a correction
  that takes it off, `spine.wiki.corrections`) and Colliculus (a question answered or put away,
  `colliculus.contradictions`) each have the rule in their own code. Both run it against the same
  `tests/fixtures/same-contradiction.json`: a change to the rule starts there.
- **`uv.lock` committed** in all three repositories and up to date with `pyproject.toml`
  (`uv lock --check`); the installs get exactly its versions. The dependency groups (`dev`)
  stay out of the constraints.
- **`spine-app --quit`:** rc 0 when Spine has stopped or was not running; rc 2 when it did not
  stop, its instance could not be read, or it runs without its key `secrets/app.secret` and so cannot
  be asked to quit (the installer stops); any other rc means `spine-app`
  itself did not run (the installer stops and names `uv tool uninstall drthimble-spine`).
- **`thal app --quit` and `colli app --quit`:** the same exit codes; a failure does not hold the
  installer up, it says so and goes on.
- **`--backup-list`** (`spine-app --backup-list`, `thal app --backup-list`, `colli app
  --backup-list`): what Spine's update saves of each app and puts back. rc 0 with one JSON object
  on stdout, in ASCII, also without an instance (empty lists); it creates nothing. rc 2 with the
  reason on stderr when the app cannot tell.
  `{"version": 1, "build": "26k26p07", "databases": [...], "files": [...], "folders": [...]}`:
  absolute paths, links resolved, only those that exist; `build` is the Dr.Thimble build of the
  installed version, `null` without one. Spine takes no other `version`. A path that is missing
  from the lists is not saved.
- **Starting them by hand:** `thal app --include <spine.toml>` once, then `thal app`; the
  same with `colli app`. Thalamus adds the file to those it includes; Colliculus reads one Spine, so
  the last `--include` takes the place of the one before.
- **Spine starts Thalamus and Colliculus** with `thal app --include <spine.toml> --no-browser`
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
    through their switches in Spine, `[app] thalamus` and `colliculus`, which Thalamus and
    Colliculus read there to show each other (a file they cannot read counts as off); an app
    without a link in the config through its default instance (called without `--config`);
  - *running*: `<app> --url` ends with rc 0 and prints the start URL, rc 1 means not running, rc 2
    that it cannot be told or reached (also one that runs without its key); both count as not
    running on the overview;
  - *start*: only Spine starts Thalamus and Colliculus, and they start only Spine:
    `<app> … --no-browser`, detached, blocking while the app runs, rc 0 also when it
    runs already;
  - *stop*: `<app> --quit`, for the installers; an app offers it for another only where that
    other is not the base (Spine offers it for Thalamus and Colliculus, they not for Spine).
- **What Spine reads of a release on GitHub** (`spine_app/release_check.py`, the check for new
  versions): of the latest release its tag `build-<build>`, the asset `DrThimble-<build>.zip` with
  its size and SHA-256, and the first paragraph of its text, which it shows as plain text. A change
  to `release.yml` that touches one of these needs a change there. It compares the builds as text,
  and only a build without `.dev` counts as installed from a release (`DEV_MARK` in `build_zip.py`).
- **What Spine's update needs of the zip** (`spine_app/update_prepare.py`): the SHA-256 that GitHub
  names for the asset (without one there is no update); one folder `DrThimble-<build>/` that holds the installer of the system, one wheel and
  one `<part>-constraints.txt` per app and, on macOS and Windows, both icons of the shortcut.
- **The kept installer:** after a successful install, `install.sh` and `install.ps1` copy
  themselves, the wheels, the constraints, the icons and `README.txt` to `updates/installer/` in
  Spine's instance, with `build.txt` (the build, one line). Spine offers an update only while that
  build is its own, and runs that installer to bring the former version back. A copy that fails
  does not fail the install. `--uninstall` removes this folder and nothing else of `updates/`.
- **What Spine's helper expects of the installers** (`spine_app/update_helper.py`): run without
  arguments (`/bin/sh install.sh`, or `powershell.exe -NoProfile -ExecutionPolicy Bypass -File
  install.ps1`, not `install.cmd`, which waits for a key), without input, also from
  `updates/installer/` or from the copy of it in a backup. They quit the apps, install all three,
  start Spine at the end and exit with 0 only when that worked. The shortcut's app has only the
  system's short `PATH`, so `install.sh` looks for uv in Homebrew's folders too, rather than
  fetch a second one. Spine looks for git and uv in the same places before it begins
  (`_check_tools`), and wants the same oldest uv: change both together.
- **Where the backups lie:** `updates/backup-<new build>/` in Spine's instance, each with a
  `RESTORE.html` that shows the command for the way back. `README.md` names these places.
- **What the helper calls besides:** `spine-app --quit`, `thal app --quit` and `colli app --quit`
  (rc 0 before it copies data), `spine-app --url` (rc 0 within 60 s of the installer: Spine
  answers) and `--backup-list` of all three (each `build` is the new one). The programs stay where
  they were.
- **Instance folders**, which the installers name and never touch, with one exception, the kept
  installer in Spine's `updates/installer/` (above): on macOS `spine`, `thalamus` and `colliculus`
  below `~/Library/Application Support`, on Linux below `$XDG_DATA_HOME` (or `~/.local/share`), on
  Windows below `%LOCALAPPDATA%`.
