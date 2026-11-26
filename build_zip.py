"""Builds dist/DrThimble-<build>.zip, the zip that colleagues install Dr.Thimble from.

Dr.Thimble is Dr. Thaddeus C. Thimble's Marvellous Remembering Engine, Spine and Thalamus in one
package. The zip holds one folder DrThimble-<build>/ with the wheel of Spine and the wheel of
Thalamus, install.sh (macOS) with drthimble.icns (the icon of its app bundle), install.ps1 plus
install.cmd (Windows) with drthimble.ico (the icon of its Start menu entry) and README.txt. The
build is the local time of the run (26k26p07: 26.11.2026, 15:07); each wheel is built from what
is committed in its checkout (--spine, --thalamus), its release stamped with the build
(2.0.0rc1+26k26p07).

    python3 build_zip.py --spine PATH --thalamus PATH [--out-dir DIR]

Standard library only; the checkouts are exported with git, the wheels built with uv (uv build);
both must be on PATH.
"""
# Runs under macOS's /usr/bin/python3 (3.9) as well: the PEP 604 annotations stay unevaluated,
# and pyproject.toml is read with patterns, not tomllib (3.11+).
from __future__ import annotations

import argparse
import io
import os
import re
import subprocess
import sys
import tarfile
import tempfile
import time
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INSTALLER = ROOT / "installer"

_SPINE_WHEEL = re.compile(r"^spine-([^-]+)-py3-none-any\.whl$")
_THALAMUS_WHEEL = re.compile(r"^thalamus-([^-]+)-py3-none-any\.whl$")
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
_BINARIES = ["drthimble.icns", "drthimble.ico"]


def build_number(when: datetime) -> str:
    """The build number of a zip built at when (local time): the year in two digits, the month
    as a letter (a for January to l for December), the day in two digits, the hour as a letter
    (a for 0 to x for 23) and the minute in two digits; 26.11.2026 15:07 gives 26k26p07. Always
    eight characters, so that the numbers sort as text in the order of time."""
    return (f"{when.year % 100:02d}{chr(ord('a') + when.month - 1)}{when.day:02d}"
            f"{chr(ord('a') + when.hour)}{when.minute:02d}")


def _git(checkout: Path, *args: str) -> bytes:
    """The output of git -C checkout <args>. Raises RuntimeError, in one line with git's own
    reason, when git is missing or fails (e.g. checkout is no git checkout). Without optional
    locks: git status would otherwise refresh the index of a checkout someone works in."""
    try:
        done = subprocess.run(["git", "--no-optional-locks", "-C", str(checkout), *args],
                              capture_output=True)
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


def stamp_version(pyproject: Path, build: str) -> str:
    """Turns version = "<release>" in the [project] table of pyproject into
    "<release>+<build>" (a local version of PEP 440, in the same quotes), writes the file and
    returns the new version. Raises OSError when the file cannot be read or written, ValueError
    (and leaves it as it was) when its [project] has no version (or one with a quote or space in
    it) or the release already has a local version (a +); its message names no file, the caller
    knows which checkout the file was exported from."""
    text = pyproject.read_text(encoding="utf-8")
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
    pyproject.write_text(text[:start] + stamped + text[start + len(release):], encoding="utf-8")
    return stamped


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


def assemble(build: str, spine_wheel: Path, thalamus_wheel: Path, dest_dir: Path) -> Path:
    """Writes dest_dir/DrThimble-<build>.zip (dest_dir is created when missing) and returns its
    path. The zip holds the folder DrThimble-<build>/ with both wheels, the three install
    scripts and README.txt (in all four `{build}` replaced by build, `{spine_version}` and
    `{thalamus_version}` by the releases in the wheels' names, without their +<build>) and the
    icons, all from INSTALLER. An existing zip of that name is replaced; an interrupted run
    leaves it as it was. Raises ValueError, before anything is written, when a name is not that
    of a pure-Python wheel of its project (spine-<version>-py3-none-any.whl,
    thalamus-<version>-py3-none-any.whl)."""
    spine_match = _SPINE_WHEEL.match(spine_wheel.name)
    if spine_match is None:
        raise ValueError(f"not a spine wheel: {spine_wheel.name} "
                         "(expected spine-<version>-py3-none-any.whl)")
    thalamus_match = _THALAMUS_WHEEL.match(thalamus_wheel.name)
    if thalamus_match is None:
        raise ValueError(f"not a thalamus wheel: {thalamus_wheel.name} "
                         "(expected thalamus-<version>-py3-none-any.whl)")
    values = {"{build}": build, "{spine_version}": spine_match.group(1).split("+")[0],
              "{thalamus_version}": thalamus_match.group(1).split("+")[0]}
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
            for w in (spine_wheel, thalamus_wheel):
                z.writestr(_zip_info(folder + w.name, 0o100644), w.read_bytes())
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


def main(argv: list[str] | None = None) -> int:
    """Checks the checkouts given with --spine and --thalamus (both required: the zip installs
    both), the Python pin and that neither checkout has uncommitted changes; then exports what
    is committed in each into a temporary folder, stamps its release with the build of this run
    (local time), builds its wheel there and assembles the zip in --out-dir (default dist/ next
    to this script, created when missing); prints the zip's path. When a path is no checkout of
    its project, a requires-python floor is not the installers' pin, the installers disagree, a
    checkout has uncommitted changes or is no git checkout, a release has no version or already
    a local one, git or uv is missing, a build fails or a wheel is not a pure-Python one of its
    project, it says so in one line on stderr and returns 2; the out folder is then not touched,
    and uv does not run while a check fails. The checkouts themselves are never changed."""
    parser = argparse.ArgumentParser(prog="build_zip.py", description=__doc__.splitlines()[0])
    parser.add_argument("--spine", type=Path, required=True, metavar="PATH",
                        help="a checkout of Spine, whose wheel goes into the zip")
    parser.add_argument("--thalamus", type=Path, required=True, metavar="PATH",
                        help="a checkout of Thalamus, whose wheel goes into the zip")
    parser.add_argument("--out-dir", type=Path, default=ROOT / "dist",
                        help="where the zip goes (default: dist/ next to this script)")
    args = parser.parse_args(argv)
    # (shown name, project name, path as given, path) of each checkout, in build order.
    checkouts = [("Spine", "spine", args.spine, args.spine.resolve()),
                 ("Thalamus", "thalamus", args.thalamus, args.thalamus.resolve())]
    for title, name, given, path in checkouts:
        if not is_checkout(path, name):
            print(f"build_zip.py: {given} is not a checkout of {title} (a folder with a "
                  f'pyproject.toml whose [project] has name = "{name}")', file=sys.stderr)
            return 2
    try:
        pin = installer_pin()
    except (OSError, ValueError) as exc:
        print(f"build_zip.py: {exc}", file=sys.stderr)
        return 2
    # The installers install both wheels with exactly this Python. Equal, not just compatible:
    # with a higher floor uv refuses the install, and a lower one means the pin and the project
    # went apart (one was moved, the other not); either way the zip waits until they agree.
    for title, _, given, path in checkouts:
        floor = requires_python_floor(path)
        if floor != pin:
            found = "has none" if floor is None else f"is >={floor}"
            print(f"build_zip.py: the requires-python floor of {title} in {given} {found}; it "
                  f"must be >={pin}, the Python the installers pin", file=sys.stderr)
            return 2
    # git archive takes what is committed, so an uncommitted change would be left out without a
    # word; unversioned files (.idea/) are not part of the project and do not count.
    for _, _, given, path in checkouts:
        try:
            dirty = has_uncommitted_changes(path)
        except RuntimeError as exc:
            print(f"build_zip.py: {exc}", file=sys.stderr)
            return 2
        if dirty:
            print(f"build_zip.py: {given} has uncommitted changes; commit them first: the zip "
                  "is built from what is committed", file=sys.stderr)
            return 2
    build = build_number(datetime.now())
    with tempfile.TemporaryDirectory(prefix="drthimble-build-") as tmp:
        # Both exported and stamped before either is built, so that uv does not run while a
        # check (a release that already has a local version) fails.
        exports = []
        for title, name, given, path in checkouts:
            export = Path(tmp) / name / "src"
            export.mkdir(parents=True)
            try:
                export_checkout(path, export)
            except RuntimeError as exc:
                print(f"build_zip.py: {exc}", file=sys.stderr)
                return 2
            try:
                stamp_version(export / "pyproject.toml", build)
            except (OSError, ValueError) as exc:
                print(f"build_zip.py: the pyproject.toml of {title} in {given}: {exc}",
                      file=sys.stderr)
                return 2
            exports.append((title, given, export))
        wheels = []
        for title, given, export in exports:
            out = export.parent / "dist"
            out.mkdir()
            try:
                wheels.append(build_wheel(out, export))
            except FileNotFoundError:
                print("build_zip.py: uv is missing; install it (https://docs.astral.sh/uv/) "
                      "and run this again", file=sys.stderr)
                return 2
            except subprocess.CalledProcessError as exc:
                print(f"build_zip.py: uv build of {title} (exported from {given}) failed "
                      f"(rc {exc.returncode}); its output is above", file=sys.stderr)
                return 2
            except RuntimeError as exc:
                print(f"build_zip.py: {exc}", file=sys.stderr)
                return 2
        try:
            print(assemble(build, wheels[0], wheels[1], args.out_dir))
        except ValueError as exc:
            print(f"build_zip.py: {exc}", file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
