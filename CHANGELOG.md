# Changelog

Each published zip of Dr.Thimble, by its build, with the releases of Spine, Thalamus and
Colliculus it holds (`–`: a zip without Colliculus). Dr.Thimble itself has no version (see
[Versions](docs/versions.md)); a zip is tagged `build-<build>` in this repository.

| Build | Spine | Thalamus | Colliculus | Notes |
|---|---|---|---|---|
| 27a01u52 | 2.3.0 | 2.1.2 | 0.1.0 | New: Colliculus finds the questions worth asking in your own AI chats, and your agent asks you. Spine says when a new version is out and updates all three apps with one click. Your chats are summarized once more after this update. See the changelogs of Spine, Thalamus and Colliculus. |
| 26l30o11 | 2.2.0 | 2.1.1 | – | Agents see the context of a memory again with Hindsight 1.3.2 and later, and no more warning about a changed Hindsight. See Thalamus' changelog. |
| 26l25n16 | 2.2.0 | 2.1.0 | – | Reads claude.ai's official export again when a chat has an attached file or an image; one Claude source takes every file of claude.ai, from any account. See Spine's changelog. |
| 26l23t10 | 2.1.0 | 2.1.0 | – | Every wiki page names its author; pages of people and agents feed Spine's topic pages; proposals for a facts wiki (beta). From 2.0: see Spine's changelog. |
| 26l23q09 | 2.0.0 | 2.0.1 | – | Security fix for Thalamus on Windows: a client with the right to write to a wiki could write outside it. |
| 26l23n12 | 2.0.0 | 2.0.0 | – | First public release. |

## 27a01u52 (2027-01-01)

- The zip brings a third app, Colliculus, which finds the questions worth talking about in your chats.
  It is installed with Spine and Thalamus and stays off until you switch on **Start Colliculus with
  Spine** in Spine's settings (Data & instance).
- Spine can update all three apps with one click: it says when a newer zip is published, backs up
  the data, installs and brings the former version back when that fails ("If an update fails" in the
  README). For this the installers
  keep a copy of themselves in Spine's instance folder (`updates/installer/`), and `install.sh`
  also finds a uv from Homebrew when the shortcut's short `PATH` does not name it. The first zip
  with this has to be installed by hand. A zip built without `--build` is marked as a build for
  development (`26k26p07.dev`); a Spine installed from it does not look for new versions.
- Thalamus' command is now `thal`; `thalamus` still runs.
- The installers stop, before anything has changed, when the uv on the computer is older than
  0.13.0, and say how to update it. With an older one the install failed in a folder with a space
  in its name, or Thalamus did not run after it.

## 26l23t10 (2026-12-23)

- The recommended memory setup names what 2.1 adds: Spine's proposals for a facts wiki
  (beta), the `author` of every page and agent pages.

## 26l23n12 (2026-12-23)

- The wheels are `drthimble_spine-…` and `drthimble_thalamus-…`, and the uv tools
  `drthimble-spine` and `drthimble-thalamus`, as Spine and Thalamus now call their packages.
  An installation from before keeps its tools `spine` and `thalamus`: remove them with
  `uv tool uninstall spine thalamus` before installing this zip.
- A missing uv is fetched in a fixed version (0.14.0).
- `build_zip.py` also checks that Thalamus reads the wiki format Spine writes, and that both
  favicons and the locked and bye pages are the same in both apps.
- `README.txt` in the zip names the commits of Spine, Thalamus and Dr.Thimble it was built from.
