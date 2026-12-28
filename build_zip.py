"""Builds dist/DrThimble-<build>.zip, the zip that users install Dr.Thimble from.

Dr.Thimble is Dr. Thaddeus C. Thimble's Marvellous Remembering Engine, Spine, Thalamus and
Colliculus in one package. The zip holds one folder DrThimble-<build>/ with the wheel of each, the
versions of their dependencies each has locked (spine-constraints.txt, thalamus-constraints.txt,
colliculus-constraints.txt), install.sh (macOS) with drthimble.icns and drthimble-night.icns (the day and the night icon of
its app bundle), install.ps1 plus install.cmd (Windows) with drthimble.ico and drthimble-night.ico
(those of its Start menu entry) and README.txt. The build is the local time of the run (26k26p07: 26.11.2026, 15:07); each wheel is
built from what is committed in its checkout (--spine, --thalamus, --colliculus), its release stamped with the
build (2.0.0rc1+26k26p07), and its constraints are exported from the uv.lock committed with it.

    python3 build_zip.py --spine PATH --thalamus PATH --colliculus PATH [--out-dir DIR]

Standard library only; the checkouts are exported with git, the wheels built, the locks checked
and exported and the exports asked for their connection keys with uv (uv build, uv lock --check,
uv export, uv sync and uv run); both must be on PATH.
"""
# Runs under macOS's /usr/bin/python3 (3.9) as well: the PEP 604 annotations stay unevaluated,
# and pyproject.toml is read with patterns, not tomllib (3.11+).
from __future__ import annotations

import argparse
import configparser
import contextlib
import io
import json
import os
import re
import shlex
import subprocess
import sys
import tarfile
import tempfile
import time
import zipfile
from datetime import datetime
from email.parser import HeaderParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INSTALLER = ROOT / "installer"

# The parts of the zip by their names, in the order they are checked, built and installed.
_TITLES = {"spine": "Spine", "thalamus": "Thalamus", "colliculus": "Colliculus"}
# The extras each part is installed with (install.sh and install.ps1 install spine[app]); its
# constraints cover the dependencies of exactly these.
_EXTRAS = {"spine": ["app"], "thalamus": [], "colliculus": []}
# The project name in each part's pyproject.toml (PyPI has other projects called spine and
# thalamus); it is also the name of its uv tool. Its wheel starts with it, - as _.
_PROJECT_NAMES = {name: f"drthimble-{name}" for name in _TITLES}
_WHEELS = {name: re.compile(rf"^drthimble_{name}-([^-]+)-py3-none-any\.whl$") for name in _TITLES}
# The [project] table of a pyproject.toml (up to the next table). Its entries are matched with
# either of TOML's quotes, "…" (basic string) or '…' (literal string), the same one on both sides.
_PROJECT_TABLE = re.compile(r"^\[project\][ \t]*$(.*?)(?=^\[|\Z)", re.MULTILINE | re.DOTALL)
# version = "…": only the characters of a PEP 440 version pass, no quote and no space (the
# stamped one ends up in the wheel's file name).
_VERSION = re.compile(r'^version[ \t]*=[ \t]*(["\'])([0-9A-Za-z.+!_-]+)\1[ \t]*(#.*)?$',
                      re.MULTILINE)
_REQUIRES_PYTHON = re.compile(r'^requires-python[ \t]*=[ \t]*(["\'])(.*?)\1', re.MULTILINE)
_FLOOR = re.compile(r">=[ \t]*([0-9]+(?:\.[0-9]+)*)")
# How the installers pin the Python of uv's tool environments: --python '3.14' in install.sh,
# '--python', '3.14' (an argument array) in install.ps1.
_PINS = [("install.sh", re.compile(r"--python '([^']*)'")),
         ("install.ps1", re.compile(r"'--python', '([^']*)'"))]

# (name in the zip, line ending, mode). The line endings are set here, whatever git checked out:
# cmd.exe misreads a batch file with bare LF (a label or a line may be cut), and sh fails on a
# script with CRLF (the \r ends up in every command).
_SCRIPTS = [
    ("install.sh", b"\n", 0o755),
    ("install.ps1", b"\r\n", 0o644),
    ("install.cmd", b"\r\n", 0o644),
    ("README.txt", b"\n", 0o644),
]
# Binary files, copied as they are.
_BINARIES = ["drthimble.icns", "drthimble.ico", "drthimble-night.icns", "drthimble-night.ico"]
# What each wheel must declare, by kind: install.sh and install.ps1 run the commands spine,
# spine-app (a gui script, see docs/contract.md), thalamus and colli and install spine[app].
_WHEEL_NEEDS = {
    "spine": {"console script": ["spine"], "gui script": ["spine-app"], "extra": ["app"]},
    "thalamus": {"console script": ["thalamus"], "gui script": [], "extra": []},
    "colliculus": {"console script": ["colli"], "gui script": [], "extra": []},
}
# The files that are the same, byte for byte, in several parts: ({part: folder in its checkout},
# names). First what the apps serve (one look: the style, htmx, each other's icons for the links, the
# pages of a locked and of a stopped app), then the code they share (what is a part's own in it stands
# in a names.py beside it), then the cases both sides of a contradiction are tested with.
_WEB_DIRS = {"spine": "spine_app/web", "thalamus": "src/thalamus/interfaces/web",
             "colliculus": "colliculus_app/web"}


def _of(folders: dict[str, str], *parts: str) -> dict[str, str]:
    return {part: folders[part] for part in parts}


_SHARED_FILES = [
    (_WEB_DIRS, ["static/base.css", "static/htmx.min.js", "static/spine-day.svg",
                 "static/spine-logo.svg", "templates/locked.html", "templates/bye.html"]),
    (_of(_WEB_DIRS, "spine", "thalamus"), ["static/thalamus-day.svg", "static/thalamus-logo.svg"]),
    (_of(_WEB_DIRS, "spine", "colliculus"), ["static/colliculus-day.svg",
                                             "static/colliculus-logo.svg"]),
    ({"spine": "spine_app", "thalamus": "src/thalamus/app", "colliculus": "colliculus_app"},
     ["instance.py", "running.py"]),
    ({"spine": "spine_app", "thalamus": "src/thalamus/core", "colliculus": "colliculus"},
     ["toml_file.py"]),
    (_of(_WEB_DIRS, "thalamus", "colliculus"), ["security.py", "session.py", "language.py",
                                                "sidebar.py", "templates/forbidden.html"]),
    ({"thalamus": "src/thalamus/interfaces/web/i18n", "colliculus": "colliculus_app/i18n"},
     ["__init__.py"]),
    ({"spine": "tests/fixtures", "colliculus": "tests/fixtures"}, ["same-contradiction.json"]),
]
# How Spine and Thalamus are asked for the keys they take (Colliculus passes over what it does not
# know): (folder of its packages in the checkout, code
# that prints them as JSON, {block: sorted keys}). Both read the connection blocks [wikis.*] and
# [hindsight.*] of one file; Thalamus also reads hindsight and bank from Spine's Hindsight sinks
# (its --include of spine.toml).
_KEY_PROBES = {
    "spine": (".", ("from spine.config import (HINDSIGHT_CONNECTION_KEYS, SINK_PROVIDER_KEYS,\n"
                    "                          WIKI_CONNECTION_KEYS)\n"
                    "keys = {'wikis': WIKI_CONNECTION_KEYS,\n"
                    "        'hindsight': HINDSIGHT_CONNECTION_KEYS,\n"
                    "        'hindsight sinks': SINK_PROVIDER_KEYS['hindsight']}\n")),
    "thalamus": ("src", ("from thalamus.core.connections import (HindsightConnection,\n"
                         "                                     WikiConnection)\n"
                         "keys = {'wikis': WikiConnection.model_fields,\n"
                         "        'hindsight': HindsightConnection.model_fields}\n")),
}
_CONNECTION_BLOCKS = ["wikis", "hindsight"]
_SINK_KEYS_THALAMUS_READS = ["hindsight", "bank"]
# The wiki format: Spine writes wiki-schema.toml into each wiki it keeps (rendered per forge, whose
# anchor rule it names) and Thalamus' wiki check reads it. Spine is asked for its renderings
# ({forge, or "no forge": text}), Thalamus to load each of them ({forge: why it refuses it}).
_SPINE_WIKI_PROBE = ("from spine.wiki.forges import FORGES\n"
                     "from spine.wiki.pagefile import render_wiki_schema\n"
                     "answer = {forge or 'no forge': render_wiki_schema(forge)\n"
                     "          for forge in [None, *sorted(FORGES)]}\n")
_THALAMUS_WIKI_PROBE = ("import pathlib, tempfile\n"
                        "from thalamus.sources.wiki.schema.model import ValidateError, load_schema\n"
                        "texts = json.loads(pathlib.Path(sys.argv[2]).read_text(encoding='utf-8'))\n"
                        "answer = {}\n"
                        "with tempfile.TemporaryDirectory() as tmp:\n"
                        "    path = pathlib.Path(tmp, 'wiki-schema.toml')\n"
                        "    for forge, text in texts.items():\n"
                        "        path.write_text(text, encoding='utf-8')\n"
                        "        try:\n"
                        "            load_schema(path)\n"
                        "        except ValidateError as exc:\n"
                        "            answer[forge] = str(exc).replace(str(path), path.name)\n")
# What Spine and Colliculus must agree on without an error of their own when they do not: the
# sections of a chat file Colliculus reads, by the placeholder that fills them in Spine's language
# packs (spine/wiki/lang/*/chat.md) and the name Colliculus knows them by (colliculus.chats.HEADINGS),
# and the version of the format of `colli corrections`. Both are asked the same way; Spine answers
# with {language: {placeholder: heading}}, Colliculus with {heading: name}.
_SECTIONS = {"user_questions": "asked", "open_questions": "open", "decisions": "decided",
             "rejected": "rejected"}
_SEAM_PROBES = {
    "spine": ("import pathlib, re\n"
              "from spine.colliculus import VERSION\n"
              "packs = pathlib.Path(sys.argv[1], 'spine/wiki/lang').glob('*/chat.md')\n"
              "headings = {pack.parent.name: {name: heading for heading, name in re.findall(\n"
              "    r'^## (.+?)[ ]*\\n\\s*\\$(\\w+)', pack.read_text(encoding='utf-8'), re.MULTILINE)}\n"
              "    for pack in sorted(packs)}\n"
              "answer = {'version': VERSION, 'headings': headings}\n"),
    "colliculus": ("from colliculus.chats import HEADINGS\n"
                   "from colliculus.corrections import VERSION\n"
                   "answer = {'version': VERSION, 'headings': HEADINGS}\n"),
}


def build_number(when: datetime) -> str:
    """The build number of a zip built at when (local time): the year in two digits, the month
    as a letter (a for January to l for December), the day in two digits, the hour as a letter
    (a for 0 to x for 23) and the minute in two digits; 26.11.2026 15:07 gives 26k26p07. Always
    eight characters, so that the numbers sort as text in the order of time."""
    return (f"{when.year % 100:02d}{chr(ord('a') + when.month - 1)}{when.day:02d}"
            f"{chr(ord('a') + when.hour)}{when.minute:02d}")


def build_argument(text: str) -> str:
    """text, when it has the form of a build number (build_number): --build takes no other."""
    if re.fullmatch(r"[0-9]{2}[a-l](0[1-9]|[12][0-9]|3[01])[a-x][0-5][0-9]", text) is None:
        raise argparse.ArgumentTypeError(f"{text!r} is no build number (e.g. 26k26p07)")
    return text


def _git(checkout: Path, *args: str) -> bytes:
    """The output of git -C checkout <args>. Raises RuntimeError, in one line with git's own
    reason, when git is missing or fails (e.g. checkout is no git checkout). Without optional
    locks: git status would otherwise refresh the index of a checkout someone works in."""
    try:
        done = subprocess.run(["git", "--no-optional-locks", "-C", str(checkout), *args],
                              capture_output=True, check=False)
    except FileNotFoundError:
        raise RuntimeError("git is missing; install it and run this again") from None
    if done.returncode != 0:
        lines = done.stderr.decode("utf-8", "replace").strip().splitlines()
        reason = lines[0] if lines else f"rc {done.returncode}"
        raise RuntimeError(f"{checkout}: git {args[0]} failed ({reason}); the zip is built "
                           "from a git checkout")
    return done.stdout


def export_checkout(checkout: Path, dest: Path) -> None:
    """Unpacks what is committed in checkout (git archive of HEAD) into dest: no uncommitted
    change, no unversioned file (.idea/, a stale build/) and no .git. Raises RuntimeError, in
    one line, when git fails (e.g. checkout is no git checkout) or the archive cannot be
    unpacked."""
    archive = _git(checkout, "archive", "--format=tar", "HEAD")
    # The "data" filter where there is one: 3.14 takes it by default, and 3.12 and 3.13 warn on
    # extractall() without a filter (two more lines on stderr). 3.9.6 has none and unpacks as
    # it is, which is fine as well: the archive comes from the checkout of our own project. A
    # member the filter rejects (a symlink out of the tree) raises a TarError.
    try:
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            if hasattr(tarfile, "data_filter"):
                tar.extraction_filter = tarfile.data_filter
            tar.extractall(dest)
    except (tarfile.TarError, OSError) as exc:
        raise RuntimeError(f"{checkout}: could not unpack its git archive ({exc})") from None


def has_uncommitted_changes(checkout: Path) -> bool:
    """Whether a versioned file of checkout differs from HEAD (changed or staged, not yet
    committed); unversioned files do not count. Raises RuntimeError like export_checkout."""
    return _git(checkout, "status", "--porcelain", "--untracked-files=no").strip() != b""


def stamp_version(text: str, build: str) -> str:
    """The text of a pyproject.toml with version = "<release>" in its [project] table turned
    into "<release>+<build>" (a local version of PEP 440, in the same quotes). Raises
    ValueError when its [project] has no version (or one with a quote or space in it) or the
    release already has a local version (a +); its message names no file, the caller knows
    which checkout the text was exported from."""
    table = _PROJECT_TABLE.search(text)
    match = None if table is None else _VERSION.search(table.group(1))
    if match is None:
        raise ValueError('its [project] has no version (expected version = "<release>")')
    release = match.group(2)
    if "+" in release:
        raise ValueError(f"its version {release} already has a local version (+); the release "
                         "must have none, the build is added to it")
    stamped = f"{release}+{build}"
    start = table.start(1) + match.start(2)
    return text[:start] + stamped + text[start + len(release):]


def check_lock(project: Path) -> None:
    """Checks with `uv lock --check` in project that its uv.lock is up to date with its
    pyproject.toml. Raises FileNotFoundError when there is no uv, subprocess.CalledProcessError
    when the lock is stale (or missing; uv's own output, which names the cause, goes to the
    terminal)."""
    subprocess.run(["uv", "lock", "--check"], cwd=project, check=True)


def export_constraints(project: Path, extras: list[str]) -> bytes:
    """The versions in project's uv.lock as a requirements file for `uv tool install -c`: every
    package the project needs with extras, at the version locked, with its environment markers.
    Not the project itself (its wheel is installed, not the locked version of it), no dependency
    group (pytest and the like) and no hashes. Does not lock again (--frozen): check_lock has
    checked the lock. Raises FileNotFoundError when there is no uv,
    subprocess.CalledProcessError when the export fails (uv's own output goes to the terminal)."""
    extra_args = [arg for extra in extras for arg in ("--extra", extra)]
    done = subprocess.run(["uv", "export", "--frozen", "--no-hashes", "--no-emit-project",
                           "--no-default-groups", *extra_args],
                          cwd=project, check=True, stdout=subprocess.PIPE)
    return done.stdout


def connection_keys(project: Path, name: str, venv: Path) -> dict[str, list[str]]:
    """The keys the part name (spine or thalamus) takes in its blocks, as _KEY_PROBES asks them
    of the export project: {block: sorted keys}. Installs the dependencies its uv.lock holds
    (Thalamus' models need pydantic), without dev and without the project itself, into an
    environment at venv (`uv sync --frozen --no-dev --no-install-project`, with
    UV_PROJECT_ENVIRONMENT: nothing is written into project, nothing installed anywhere else),
    then runs the probe there (`uv run --frozen --no-sync python -I -B`); it imports the part
    from the export's own folder, put first on sys.path, so the answer is that of what gets
    built. Raises FileNotFoundError when there is no uv, subprocess.CalledProcessError when a
    step fails (its cmd names the step, uv sync or uv run; uv's and Python's output, which names
    the cause, goes to the terminal) and ValueError when the probe prints no such answer."""
    folder, probe = _KEY_PROBES[name]
    _sync(project, venv)
    out = _ask(project, folder, venv,
               probe + "answer = {block: sorted(found) for block, found in keys.items()}\n")
    try:
        return json.loads(out)
    except ValueError:
        raise ValueError(f"printed no keys but {out[:200]!r}") from None


def _sync(project: Path, venv: Path) -> None:
    """Installs the locked dependencies of the export project into venv, as connection_keys says."""
    # --quiet: not the list of every package installed; uv's errors still show.
    subprocess.run(["uv", "sync", "--frozen", "--quiet", "--no-dev", "--no-install-project"],
                   cwd=project, check=True, env=dict(os.environ, UV_PROJECT_ENVIRONMENT=str(venv)))


def _ask(project: Path, folder: str, venv: Path, probe: str, *args: str) -> bytes:
    """What the probe prints, run in the environment venv (as connection_keys synced it) with
    the export's own folder project/folder first on sys.path, and args after it in sys.argv: the
    probe sets answer, which is printed as JSON. Raises FileNotFoundError when there is no uv and
    subprocess.CalledProcessError when the run fails (uv's and Python's output goes to the
    terminal)."""
    code = ("import json, sys\nsys.path.insert(0, sys.argv[1])\n" + probe +
            "print(json.dumps(answer))\n")
    env = dict(os.environ, UV_PROJECT_ENVIRONMENT=str(venv))
    # -B: no __pycache__ of the imports in the export, which is built next.
    done = subprocess.run(["uv", "run", "--frozen", "--no-sync", "python", "-I", "-B", "-c",
                           code, str(project / folder), *args],
                          cwd=project, check=True, stdout=subprocess.PIPE, env=env)
    return done.stdout


def _text_map(out: bytes, what: str, empty: bool = True) -> dict[str, str]:
    """out read as a JSON object of texts (with empty=False, of at least one); ValueError, in one
    line with what (who printed what not), when it is none."""
    try:
        answer = json.loads(out)
    except ValueError:
        answer = None
    if not isinstance(answer, dict) or not (empty or answer) or not all(isinstance(key, str) and isinstance(value, str)
                                               for key, value in answer.items()):
        raise ValueError(f"asked about the wiki format, {what} but {out[:200]!r}")
    return answer


def wiki_schemas(project: Path, venv: Path) -> dict[str, str]:
    """The wiki-schema.toml Spine (the export project) writes into a wiki, rendered for each of
    its forges and for a wiki without one: {forge, or "no forge": text}. Runs in venv, which
    connection_keys synced; raises like _ask, and ValueError when the probe prints no such
    answer."""
    out = _ask(project, _KEY_PROBES["spine"][0], venv, _SPINE_WIKI_PROBE)
    return _text_map(out, "Spine printed no wiki schemas", empty=False)


def wiki_schema_problems(project: Path, venv: Path, schemas: dict[str, str]) -> dict[str, str]:
    """Why Thalamus (the export project) refuses each of the schemas (wiki_schemas) it refuses:
    {forge: its message}, empty when it reads them all. The schemas go to Thalamus in a file
    beside venv, never into the export. Runs in venv, which connection_keys synced; raises like
    _ask, and ValueError when the probe prints no such answer."""
    given = venv.parent / "spine-wiki-schemas.json"
    given.write_text(json.dumps(schemas), encoding="utf-8")
    out = _ask(project, _KEY_PROBES["thalamus"][0], venv, _THALAMUS_WIKI_PROBE, str(given))
    return _text_map(out, "Thalamus printed no answer")


def check_wiki_schemas(problems: dict[str, str]) -> None:
    """Raises ValueError, in one line with Thalamus' reasons (each once, with the forges it was
    given for), when Thalamus refuses a wiki-schema.toml Spine writes (wiki_schema_problems)."""
    if problems:
        forges: dict[str, list[str]] = {}
        for forge, why in sorted(problems.items()):
            forges.setdefault(why, []).append(forge)
        reasons = "; ".join(f"{', '.join(names)}: {why}" for why, names in forges.items())
        raise ValueError(f"Thalamus does not read the wiki-schema.toml Spine writes ({reasons}); "
                         "Spine writes the wiki format and Thalamus reads it: change the side "
                         "that is behind (the base in wiki-schema.toml says which format) and "
                         "commit it")


def seam_answer(project: Path, name: str, venv: Path) -> dict:
    """What the part name (spine or colliculus) says of the seam between the two (_SEAM_PROBES). Runs
    in venv, which holds its locked dependencies (_sync); raises like _ask, and ValueError when the
    probe prints no such answer."""
    out = _ask(project, ".", venv, _SEAM_PROBES[name])
    try:
        answer = json.loads(out)
    except ValueError:
        answer = None
    if not isinstance(answer, dict) or not isinstance(answer.get("headings"), dict) \
            or not answer["headings"] or "version" not in answer:
        raise ValueError(f"printed no headings and version but {out[:200]!r}")
    return answer


def check_seam(spine: dict, colliculus: dict) -> None:
    """Checks the answers of both (seam_answer): Colliculus knows the heading of each section it
    reads (_SECTIONS) in each of Spine's languages, by the right name, and both speak the same
    version of `colli corrections`. Raises ValueError, in one line naming what differs, otherwise."""
    problems = []
    for language, headings in sorted(spine["headings"].items()):
        for placeholder, name in _SECTIONS.items():
            heading = headings.get(placeholder)
            if heading is None:
                problems.append(f"{language}: Spine's chat.md has no section with ${placeholder}")
            elif colliculus["headings"].get(heading) != name:
                problems.append(f'{language}: Colliculus does not read "## {heading}" as {name}')
    if problems:
        raise ValueError("Colliculus does not know the sections of Spine's chat files "
                         f"({'; '.join(problems)}), and would find no questions without an error; "
                         "change HEADINGS in colliculus/chats.py or spine/wiki/lang/*/chat.md and "
                         "commit it")
    if spine["version"] != colliculus["version"]:
        raise ValueError("Spine and Colliculus speak different versions of `colli corrections` "
                         f"(Spine {spine['version']}, spine/colliculus.py; Colliculus "
                         f"{colliculus['version']}, colliculus/corrections.py); change the side that "
                         "is behind and commit it")


def check_connection_keys(spine: dict[str, list[str]], thalamus: dict[str, list[str]]) -> None:
    """Checks the keys of connection_keys of both parts: each block of _CONNECTION_BLOCKS takes
    the same keys in Spine and Thalamus, and Spine's Hindsight sinks still take
    _SINK_KEYS_THALAMUS_READS. Raises ValueError, in one line listing the keys only one side
    has (and the sink keys Spine no longer takes), otherwise."""
    problems = []
    for block in _CONNECTION_BLOCKS:
        spine_keys, thalamus_keys = set(spine[block]), set(thalamus[block])
        if spine_keys != thalamus_keys:
            sides = [f"only {title} takes {', '.join(sorted(keys))}"
                     for title, keys in (("Spine", spine_keys - thalamus_keys),
                                         ("Thalamus", thalamus_keys - spine_keys)) if keys]
            problems.append(f"[{block}.*]: {'; '.join(sides)}")
    gone = [key for key in _SINK_KEYS_THALAMUS_READS if key not in spine["hindsight sinks"]]
    if gone:
        problems.append(f"Spine's Hindsight sinks no longer take {', '.join(gone)}, which "
                        "Thalamus reads from Spine's [sinks.*]")
    if problems:
        raise ValueError("Spine and Thalamus no longer read the same blocks "
                         f"({' | '.join(problems)}); change the side that is behind and "
                         "commit it")


def build_wheel(out_dir: Path, project: Path) -> Path:
    """Builds project with `uv build --out-dir <out_dir>` in it and returns the wheel. uv builds
    the sdist first and the wheel from the unpacked sdist, so nothing outside the sdist (a stale
    build/lib of an earlier build) gets into the wheel; `uv build --wheel` would build from the
    tree and ship it. Raises FileNotFoundError when there is no uv, subprocess.CalledProcessError
    when the build fails (uv's own output goes to the terminal), and RuntimeError when out_dir
    then holds not exactly one wheel."""
    subprocess.run(["uv", "build", "--out-dir", str(out_dir)], cwd=project, check=True)
    wheels = sorted(out_dir.glob("*.whl"))
    if len(wheels) != 1:
        raise RuntimeError(f"found {len(wheels)} wheels in {out_dir}, expected exactly one")
    return wheels[0]


def check_shared_files(exports: dict[str, Path], given: dict[str, Path]) -> None:
    """Checks that the exports (by part) hold each file they share (_SHARED_FILES) byte for byte the
    same. Raises ValueError, in one line naming the file, where it lies and, with the checkouts as
    given, the command that copies it, when one is missing or two differ."""
    for folders, names in _SHARED_FILES:
        first, *others = folders
        for name in names:
            for other in others:
                _check_shared_file(name, {part: f"{folders[part]}/{name}" for part in (first, other)},
                                   exports, given)


def _check_shared_file(name: str, paths: dict[str, str], exports: dict[str, Path],
                       given: dict[str, Path]) -> None:
    data = {}
    for part, path in paths.items():
        with contextlib.suppress(FileNotFoundError):
            data[part] = (exports[part] / path).read_bytes()
    one, two = paths
    titles = f"{_TITLES[one]} and {_TITLES[two]}"
    where = ", ".join(f"{_TITLES[part]}: {path}" for part, path in paths.items())
    if not data:
        raise ValueError(f"{name} is missing in both {titles} ({where}); both need it")

    def copy(source: str, target: str) -> str:
        return " ".join(["cp", *(shlex.quote(str(given[part] / paths[part]))
                                 for part in (source, target))])

    if len(data) == 1:
        there, = data
        missing = two if there == one else one
        raise ValueError(f"{name} is missing in {_TITLES[missing]} ({where}); it is the same file in "
                         f"both: {copy(there, missing)}, then commit it")
    if data[one] != data[two]:
        raise ValueError(f"{name} differs between {titles} ({where}); it is the same file in both. If "
                         f"{_TITLES[one]} has the newer one: {copy(one, two)}, else the other way "
                         "round; then commit it")


def wheel_lacks(wheel: Path, name: str) -> list[str]:
    """What the wheel of the part name (one of _TITLES) lacks of _WHEEL_NEEDS[name], read
    from the entry_points.txt and METADATA of its .dist-info, e.g. ["the gui script spine-app",
    "the extra app"]; empty when it lacks nothing. Raises ValueError, in one line, when wheel
    is no zip, has not exactly one .dist-info/METADATA or an entry_points.txt that cannot be
    read."""
    try:
        with zipfile.ZipFile(wheel) as z:
            metadata = [n for n in z.namelist()
                        if re.fullmatch(r"[^/]+\.dist-info/METADATA", n)]
            if len(metadata) != 1:
                raise ValueError(f"{wheel.name} holds {len(metadata)} .dist-info/METADATA, "
                                 "expected exactly one")
            headers = HeaderParser().parsestr(z.read(metadata[0]).decode("utf-8"))
            entry_points = metadata[0][:-len("METADATA")] + "entry_points.txt"
            text = (z.read(entry_points).decode("utf-8") if entry_points in z.namelist()
                    else "")
    except zipfile.BadZipFile:
        raise ValueError(f"{wheel.name} is no wheel (not a zip)") from None
    # The entry points are an INI file: [console_scripts], [gui_scripts], name = module:object.
    groups = configparser.ConfigParser(delimiters=("=",), interpolation=None)
    groups.optionxform = str  # names as they are, not lower-cased
    try:
        groups.read_string(text)
    except configparser.Error as exc:
        reason = str(exc).splitlines()[0]
        raise ValueError(f"{wheel.name}: its entry_points.txt cannot be read ({reason})") from None

    def group(section: str) -> set[str]:
        return set(groups[section]) if groups.has_section(section) else set()

    found = {"console script": group("console_scripts"), "gui script": group("gui_scripts"),
             "extra": set(headers.get_all("Provides-Extra") or [])}
    return [f"the {kind} {item}" for kind, items in _WHEEL_NEEDS[name].items()
            for item in items if item not in found[kind]]


def _zip_info(name: str, mode: int) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(name, date_time=time.localtime()[:6])
    # Unix, so that unzip and the Finder apply the mode, also to a zip built on Windows.
    info.create_system = 3
    info.external_attr = mode << 16
    # writestr() takes the compression from the ZipInfo, not from the ZipFile.
    info.compress_type = zipfile.ZIP_DEFLATED
    return info


def _with_line_ending(data: bytes, ending: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n").replace(b"\n", ending)


def _project_table(text: str) -> str | None:
    table = _PROJECT_TABLE.search(text)
    return None if table is None else table.group(1)


def _checkout_project(path: Path) -> str | None:
    """The [project] table of path/pyproject.toml; None when there is none or it is unreadable."""
    try:
        text = (path / "pyproject.toml").read_text(encoding="utf-8")
    except OSError:
        return None
    return _project_table(text)


def is_checkout(path: Path, name: str) -> bool:
    """Whether path is a folder whose pyproject.toml names the project name in its [project]."""
    table = _checkout_project(path)
    if table is None:
        return False
    pattern = re.compile(r'^name[ \t]*=[ \t]*(["\'])' + re.escape(name) + r'\1[ \t]*(#.*)?$',
                         re.MULTILINE)
    return pattern.search(table) is not None


def requires_python_floor(path: Path) -> str | None:
    """The floor of requires-python in the [project] of path/pyproject.toml: the version after
    the first >= (">=3.14,<4" gives "3.14"). None when there is no requires-python or it has no
    >=."""
    table = _checkout_project(path)
    requires = None if table is None else _REQUIRES_PYTHON.search(table)
    floor = None if requires is None else _FLOOR.search(requires.group(2))
    return None if floor is None else floor.group(1)


def installer_pin() -> str:
    """The Python version that install.sh and install.ps1 (in INSTALLER) pin for uv's tool
    environments, e.g. "3.14". Raises OSError when a script cannot be read, ValueError when one
    of them pins none or they do not all pin the same."""
    found = []
    for name, pattern in _PINS:
        pins = sorted(set(pattern.findall((INSTALLER / name).read_text(encoding="utf-8"))))
        if not pins:
            raise ValueError(f"{name} pins no Python (no {pattern.pattern})")
        found.append((name, pins))
    if len({pin for _, pins in found for pin in pins}) != 1:
        detail = ", ".join(f"{name} pins {' and '.join(pins)}" for name, pins in found)
        raise ValueError(f"the installers pin different Pythons ({detail}); they must pin one")
    return found[0][1][0]


def _fill(data: bytes, values: dict[str, str]) -> bytes:
    for placeholder, value in values.items():
        data = data.replace(placeholder.encode("ascii"), value.encode("ascii"))
    return data


def assemble(build: str, wheels: dict[str, Path], constraints: dict[str, Path], dest_dir: Path,
             commits: dict[str, str] | None = None) -> Path:
    """Writes dest_dir/DrThimble-<build>.zip (dest_dir is created when missing) and returns its
    path. The zip holds the folder DrThimble-<build>/ with the wheel of each part (wheels, by the
    names of _TITLES), its constraints (constraints, as <part>-constraints.txt, with LF, which the
    install scripts pass to uv tool install -c), the three install scripts and README.txt (in all
    four `{build}` replaced by build, `{<part>_version}` by the release in the wheel's name,
    without its +<build>, `{<part>_commit}` and `{drthimble_commit}` by the commits of commits,
    keyed by part and drthimble, the word unknown for one it lacks) and the icons, all from
    INSTALLER. An existing zip of that name is replaced; an interrupted run leaves it as it was.
    Raises ValueError, before anything is written, when a name is not that of a pure-Python wheel
    of its project (drthimble_<part>-<version>-py3-none-any.whl)."""
    values = {"{build}": build}
    for part, pattern in _WHEELS.items():
        match = pattern.match(wheels[part].name)
        if match is None:
            raise ValueError(f"not a {part} wheel: {wheels[part].name} "
                             f"(expected drthimble_{part}-<version>-py3-none-any.whl)")
        values[f"{{{part}_version}}"] = match.group(1).split("+")[0]
    for part in (*_TITLES, "drthimble"):
        values[f"{{{part}_commit}}"] = (commits or {}).get(part, "unknown")
    folder = f"DrThimble-{build}/"
    dest_dir.mkdir(parents=True, exist_ok=True)
    target = dest_dir / f"DrThimble-{build}.zip"
    partial = dest_dir / f".{target.name}.partial"
    try:
        with zipfile.ZipFile(partial, "w") as z:
            directory = _zip_info(folder, 0o40755)
            directory.external_attr |= 0x10  # the MS-DOS directory flag
            directory.compress_type = zipfile.ZIP_STORED
            z.writestr(directory, b"")
            for part in _TITLES:
                z.writestr(_zip_info(folder + wheels[part].name, 0o100644),
                           wheels[part].read_bytes())
                z.writestr(_zip_info(f"{folder}{part}-constraints.txt", 0o100644),
                           _with_line_ending(constraints[part].read_bytes(), b"\n"))
            for name, ending, mode in _SCRIPTS:
                data = _fill((INSTALLER / name).read_bytes(), values)
                z.writestr(_zip_info(folder + name, 0o100000 | mode),
                           _with_line_ending(data, ending))
            for name in _BINARIES:
                z.writestr(_zip_info(folder + name, 0o100644), (INSTALLER / name).read_bytes())
        os.replace(partial, target)
    finally:
        partial.unlink(missing_ok=True)
    return target


class BuildError(Exception):
    """Why there is no zip, in one line: the steps below raise it, main() prints it."""


@contextlib.contextmanager
def _told(*kinds: type[Exception], before: str = ""):
    """Turns an exception of these kinds, whose message says in one line what is wrong, into a
    BuildError with that message after `before`."""
    try:
        yield
    except kinds as exc:
        raise BuildError(f"{before}{exc}") from None


@contextlib.contextmanager
def _running_uv(failed: str):
    """Turns what running uv raises into a BuildError: FileNotFoundError when there is no uv on
    PATH, and CalledProcessError when it fails, with the message failed, its {step} (uv sync, uv
    run, ...) and {rc} filled in. A failed uv sync also gets a hint."""
    try:
        yield
    except FileNotFoundError:
        raise BuildError("uv is missing; install it (https://docs.astral.sh/uv/) and run this "
                         "again") from None
    except subprocess.CalledProcessError as exc:
        step = exc.cmd[1]
        hint = ("; uv sync installs the locked dependencies: it needs the network or a warm uv "
                "cache" if step == "sync" else "")
        told = failed.replace("{step}", f"uv {step}").replace("{rc}", str(exc.returncode))
        raise BuildError(told + hint) from None


# The steps of main(). checkouts holds (shown name, part, path as given, path) of each checkout in
# build order, exports (shown name, part, path as given, export, stamped pyproject.toml) of each.

def _check_checkouts(checkouts: list[tuple]) -> None:
    """Every path is a checkout of its project with the installers' Python as its floor and
    without uncommitted changes."""
    for title, name, given, path in checkouts:
        if not is_checkout(path, _PROJECT_NAMES[name]):
            raise BuildError(f"{given} is not a checkout of {title} (a folder with a pyproject.toml "
                             f'whose [project] has name = "{_PROJECT_NAMES[name]}")')
    with _told(OSError, ValueError):
        pin = installer_pin()
    # The installers install every wheel with exactly this Python. Equal, not just compatible:
    # with a higher floor uv refuses the install, and a lower one means the pin and the project
    # went apart (one was moved, the other not); either way the zip waits until they agree.
    for title, _, given, path in checkouts:
        floor = requires_python_floor(path)
        if floor != pin:
            found = "has none" if floor is None else f"is >={floor}"
            raise BuildError(f"the requires-python floor of {title} in {given} {found}; it must be "
                             f">={pin}, the Python the installers pin")
    # git archive takes what is committed, so an uncommitted change would be left out without a
    # word; unversioned files (.idea/) are not part of the project and do not count.
    for _, _, given, path in checkouts:
        with _told(RuntimeError):
            dirty = has_uncommitted_changes(path)
        if dirty:
            raise BuildError(f"{given} has uncommitted changes; commit them first: the zip is built "
                             "from what is committed")


def _head_commits(checkouts: list[tuple]) -> dict[str, str]:
    """The commits the zip is built from, named in its README.txt: which state a build holds.
    Dr.Thimble's own checkout (its installer files) is not checked; a change there is named."""
    commits = {}
    for _, name, _, path in checkouts:
        with _told(RuntimeError):
            commits[name] = _git(path, "rev-parse", "HEAD").decode("ascii").strip()
    try:
        commits["drthimble"] = _git(ROOT, "rev-parse", "HEAD").decode("ascii").strip()
        if has_uncommitted_changes(ROOT):
            commits["drthimble"] += " with uncommitted changes"
    except RuntimeError:
        pass  # not a git checkout (a copy): README.txt says unknown
    return commits


def _export_all(checkouts: list[tuple], build: str, tmp: Path) -> list[tuple]:
    """Exports every checkout below tmp, finds its lock and stamps its release (in memory) before
    uv runs, so that uv does not run while such a check fails."""
    exports = []
    for title, name, given, path in checkouts:
        export = tmp / name / "src"
        export.mkdir(parents=True)
        with _told(RuntimeError):
            export_checkout(path, export)
        # The installs get exactly the versions the lock holds, as the container of Thalamus
        # does with uv sync --locked; a lock that is only in the checkout (ignored or not
        # yet committed) is not in the export either.
        if not (export / "uv.lock").is_file():
            raise BuildError(f"{given} has no committed uv.lock; run uv lock there and commit "
                             "uv.lock: the installs get the versions it locks")
        with _told(OSError, ValueError, before=f"the pyproject.toml of {title} in {given}: "):
            stamped = stamp_version((export / "pyproject.toml").read_text(encoding="utf-8"), build)
        exports.append((title, name, given, export, stamped))
    # A change on one side only would give the apps of one zip different looks, or a fix (of the
    # guard of the pages, say) that one of them lacks.
    with _told(ValueError):
        check_shared_files({name: export for _, name, _, export, _ in exports},
                           {name: path for _, name, _, path in checkouts})
    return exports


def _export_locks(exports: list[tuple]) -> dict[str, Path]:
    """The constraints of every part, beside its export. Every lock is checked and exported before
    the releases are stamped (uv lock --check takes the stamped version for a change of the
    project) and before any wheel is built."""
    constraints = {}
    for title, name, given, export, _ in exports:
        with _running_uv(f"the uv.lock of {title} in {given} is out of date with its pyproject.toml "
                         "({step} --check: rc {rc}, its output is above); run uv lock there and "
                         "commit uv.lock"):
            check_lock(export)
        with _running_uv(f"{{step}} of {title} (exported from {given}) failed (rc {{rc}}); its "
                         "output is above"):
            data = export_constraints(export, _EXTRAS[name])
        constraints[name] = export.parent / f"{name}-constraints.txt"
        constraints[name].write_bytes(data)
    return constraints


def _check_what_both_read(exports: list[tuple]) -> None:
    """What Spine and Thalamus take in the blocks both read, asked of the exports (not built yet):
    a key one side gained or dropped would be refused, or ignored, by the other. Then the wiki
    format, as Spine renders it, loaded by Thalamus: a Spine that writes a newer (or older) base
    than Thalamus reads would stop Thalamus' wiki check. In the environments connection_keys
    synced."""
    keys, projects = {}, {}
    for title, name, given, export, _ in exports:
        if name not in _KEY_PROBES:
            continue
        asking = f"asking {title} (exported from {given}) for the keys it takes"
        failed = asking + " failed ({step}: rc {rc}, its output is above)"
        with _running_uv(failed), _told(ValueError, before=f"{asking}: it "):
            keys[name] = connection_keys(export, name, export.parent / "venv")
        projects[name] = (export, export.parent / "venv")
    with _told(ValueError):
        check_connection_keys(keys["spine"], keys["thalamus"])
    with _told(ValueError), _running_uv("asking Spine and Thalamus about the wiki format failed "
                                        "({step}: rc {rc}, its output is above)"):
        schemas = wiki_schemas(*projects["spine"])
        check_wiki_schemas(wiki_schema_problems(*projects["thalamus"], schemas))


def _check_seam(exports: list[tuple]) -> None:
    """What Spine and Colliculus read of each other without noticing a change (_SEAM_PROBES). Spine
    is asked in the environment connection_keys synced, Colliculus in one of its own."""
    answers = {}
    for title, name, given, export, _ in exports:
        if name not in _SEAM_PROBES:
            continue
        venv = export.parent / "venv"
        asking = f"asking {title} (exported from {given}) what it shares with the other"
        with _running_uv(asking + " failed ({step}: rc {rc}, its output is above)"), \
                _told(ValueError, before=f"{asking}: it "):
            if name not in _KEY_PROBES:
                _sync(export, venv)
            answers[name] = seam_answer(export, name, venv)
    with _told(ValueError):
        check_seam(answers["spine"], answers["colliculus"])


def _build_wheels(exports: list[tuple]) -> dict[str, Path]:
    """Stamps and builds every export. What the installers run and install is checked in each
    wheel itself (as built from the pyproject.toml), before the next one is built."""
    wheels = {}
    for title, name, given, export, stamped in exports:
        (export / "pyproject.toml").write_text(stamped, encoding="utf-8")
        out = export.parent / "dist"
        out.mkdir()
        with _told(RuntimeError), _running_uv(f"{{step}} of {title} (exported from {given}) failed "
                                              "(rc {rc}); its output is above"):
            wheels[name] = build_wheel(out, export)
        with _told(ValueError, before=f"the wheel of {title}: "):
            lacks = wheel_lacks(wheels[name], name)
        if lacks:
            raise BuildError(f"the wheel of {title} ({wheels[name].name}, exported from {given}) lacks "
                             f"{', '.join(lacks)}; the installers need them: declare them in its "
                             "pyproject.toml ([project.scripts], [project.gui-scripts], "
                             "[project.optional-dependencies])")
    return wheels


def main(argv: list[str] | None = None) -> int:
    """Checks the checkouts given with --spine, --thalamus and --colliculus (all required: the zip
    installs all three), the Python pin and that no checkout has uncommitted changes; then exports
    what is committed in each into a temporary folder, checks that the exports hold the same shared
    files, checks that each committed uv.lock is up to date and exports its constraints from it,
    asks Spine's and Thalamus' for the keys of their connection blocks and Spine's and Colliculus' for
    the sections of a chat file and the format of the answers, and checks that they agree,
    stamps each release with the build of this run (local time), builds each wheel there and checks
    that it declares what the installers run and install (wheel_lacks), and assembles the zip in --out-dir
    (default dist/ next to this script, created when missing); prints the zip's path. When a path is
    no checkout of its project, a requires-python floor is not the installers' pin, the installers
    disagree, a checkout has uncommitted changes or is no git checkout, has no committed uv.lock or
    one that is out of date, a release has no version or already a local one, a shared file
    is missing or differs, the parts do not agree, git or uv is missing, an export, a
    question to a part or a build fails or a wheel lacks an entry point or the extra or is not a
    pure-Python one of its project, it says so in one line on stderr and returns 2; the out folder
    is then not touched, the temporary folder is removed, and uv does not run while a check that
    needs no uv fails. The checkouts themselves are never changed."""
    parser = argparse.ArgumentParser(prog="build_zip.py", description=__doc__.splitlines()[0])
    parser.add_argument("--spine", type=Path, required=True, metavar="PATH",
                        help="a checkout of Spine, whose wheel goes into the zip")
    parser.add_argument("--thalamus", type=Path, required=True, metavar="PATH",
                        help="a checkout of Thalamus, whose wheel goes into the zip")
    parser.add_argument("--colliculus", type=Path, required=True, metavar="PATH",
                        help="a checkout of Colliculus, whose wheel goes into the zip")
    parser.add_argument("--out-dir", type=Path, default=ROOT / "dist",
                        help="where the zip goes (default: dist/ next to this script)")
    parser.add_argument("--build", type=build_argument, metavar="BUILD",
                        help="the zip's build number, e.g. 26k26p07 (default: the local time); "
                             "the release takes it from its tag build-<build>")
    args = parser.parse_args(argv)
    checkouts = [(title, name, getattr(args, name), getattr(args, name).resolve())
                 for name, title in _TITLES.items()]
    try:
        _check_checkouts(checkouts)
        commits = _head_commits(checkouts)
        build = args.build or build_number(datetime.now())
        with tempfile.TemporaryDirectory(prefix="drthimble-build-") as tmp:
            exports = _export_all(checkouts, build, Path(tmp))
            constraints = _export_locks(exports)
            _check_what_both_read(exports)
            _check_seam(exports)
            wheels = _build_wheels(exports)
            with _told(ValueError):
                print(assemble(build, wheels, constraints, args.out_dir, commits))
    except BuildError as exc:
        print(f"build_zip.py: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
