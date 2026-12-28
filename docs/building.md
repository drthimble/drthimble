# Building the zip

```bash
# dist/DrThimble-<build>.zip, or in DIR with --out-dir DIR
python3 build_zip.py --spine ../spine --thalamus ../thalamus --colliculus ../colliculus
```

A zip that is published is built on GitHub (`.github/workflows/release.yml`), from a tag:

1. Spine, Thalamus and Colliculus have their release tags `v<release>`, also in their repositories
   on GitHub, and those are public: the workflow reads them without a token of its own. Without
   one of them it fails before it publishes anything.
2. `CHANGELOG.md` gets a row for the new zip: its build (the local time, see
   [Versions](versions.md)), the three releases and a note.
3. The commit with that row goes to `main`, and the tag `build-<build>` onto it. The workflow
   takes the three parts at their tags, builds the zip with `--build <build>` and publishes it as a
   release with its checksum.

`--spine`, `--thalamus` and `--colliculus` are all required: a git checkout of each part, checked
out at the state that is to ship. There is no zip without all three. The script needs git
and uv on `PATH`.

A zip comes out only when every check below passes. When a check fails (or git or uv is
missing, or an export or a build fails), the script says what is wrong in one line on stderr and
stops with rc 2; the out folder is then not touched, and nothing is left in the temporary
folder. The checks that need no uv come first, so that uv does not run while one of them fails:

- **The right checkouts:** `--spine` is a folder whose `pyproject.toml` names the project
  `drthimble-spine` in `[project]`, `--thalamus` one that names `drthimble-thalamus`,
  `--colliculus` one that names `drthimble-colliculus`.
- **One Python:** the floor of `requires-python` (`>=X.Y`) in every checkout is exactly the
  Python that `install.sh` and `install.ps1` pin (`3.14`), and the two installers pin the same
  one. When a part moves to another Python, the pin in both installers moves with it,
  or there is no zip.
- **Built from what is committed:** each wheel is built from `HEAD` of its checkout. The script
  exports it with `git archive` into a temporary folder, adds the build to the release there and
  builds the wheel from that copy; the checkout itself does not change. A checkout with
  uncommitted changes to versioned files (changed or staged) stops it, since they would be
  missing from the zip without a word. Unversioned files (`.idea/`, a stale `build/`) do not stop
  it and never get into the zip. A release without a `version`, or one that already carries a
  local version (`+`), stops it as well.
- **Shared files:** some files are the same, byte for byte, in several parts, so that a fix in one of
  them reaches all. When one is missing on a side or two differ, the message names both places and
  the `cp` command from one to the other; copy the newer one, run the other part's tests and commit
  it. What is a part's own in shared code stands in a `names.py` beside it, which is not compared.
  The list is `_SHARED_FILES` in `build_zip.py`:

  | Files | In |
  |---|---|
  | `static/base.css`, `static/htmx.min.js`, `static/spine-day.svg`, `static/spine-logo.svg`, `templates/locked.html`, `templates/bye.html` | the web folders of all three: `spine_app/web/`, `src/thalamus/interfaces/web/`, `colliculus_app/web/` |
  | `static/thalamus-day.svg`, `static/thalamus-logo.svg` | the web folders of Spine and Thalamus |
  | `static/colliculus-day.svg`, `static/colliculus-logo.svg` | the web folders of Spine and Colliculus |
  | `instance.py` (the instance folder, its lock and key), `running.py` (finding and quitting a running app) | `spine_app/`, `src/thalamus/app/`, `colliculus_app/` |
  | `toml_file.py` (changing a config file) | `spine_app/`, `src/thalamus/core/`, `colliculus/` |
  | `security.py` (the guard of the pages), `session.py`, `language.py`, `sidebar.py`, `templates/forbidden.html` | the web folders of Thalamus and Colliculus (Spine's run on Flask) |
  | `__init__.py` of the texts | `src/thalamus/interfaces/web/i18n/`, `colliculus_app/i18n/` |
  | `same-contradiction.json` | `tests/fixtures/` of Spine and Colliculus: the cases both test their rule with (see [The contract](contract.md)) |
- **Pinned installs:** every checkout commits its `uv.lock` (Thalamus's container installs
  from it as well, with `uv sync --locked`). In each export the script checks with
  `uv lock --check` that the lock is up to date with that `pyproject.toml`, then exports the
  locked versions with `uv export --frozen --no-hashes --no-emit-project --no-default-groups`
  (Spine's with `--extra app`) into `spine-constraints.txt`, `thalamus-constraints.txt` and
  `colliculus-constraints.txt` in the zip; the installers pass them to `uv tool install -c`, so every install of one zip gets the
  same packages. A checkout without a committed `uv.lock`, or with one that is out of date,
  stops the script.
- **Connection keys:** Spine's and Thalamus' exports are asked which keys they take (`uv sync --frozen --no-dev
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
- **Spine and Colliculus:** Spine's export is asked for the headings of the sections in its language
  packs (`spine/wiki/lang/*/chat.md`), Colliculus' for those it knows (`HEADINGS` in
  `colliculus/chats.py`): the user's questions, the open questions, the decisions and the rejected
  must be known under the right name in every language. Both also name the version of the format of
  `colli corrections` (`VERSION` in `spine/colliculus.py` and `colliculus/corrections.py`), which
  must be the same. Without this check a renamed heading gives no error: Colliculus would find no
  questions.
- **Wheels:** checked on each wheel as soon as it is built (`uv build`, in its export): Spine's
  must declare the console script `spine`, the gui script `spine-app` and the extra `app`,
  Thalamus' the console script `thalamus`, Colliculus' the console script `colli` (read from the `entry_points.txt` and `METADATA` in the
  wheel). The message names what is missing.

Then the script puts the wheels and the constraints into the zip with the files of
`installer/`, fills in the build and the releases (`{build}`, `{spine_version}`,
`{thalamus_version}` and `{colliculus_version}` in the scripts and `README.txt`; the releases without the build) and the
commits it was built from (`{spine_commit}`, `{thalamus_commit}`, `{colliculus_commit}` and `{drthimble_commit}` in
`README.txt`; Dr.Thimble's own with "with uncommitted changes" when its checkout has some, or
"unknown" outside a git checkout), sets the line endings of the scripts itself, and prints the
zip's path.

To update the dependencies of a part, run `uv lock --upgrade` (or
`uv lock --upgrade-package NAME`) in that part's repository, run its suite, commit `uv.lock`,
then build a new zip.
