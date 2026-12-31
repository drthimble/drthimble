"""build_zip.py: assemble() against small fake wheels, main() against small git repositories
(the checkouts) and a missing uv, a stub uv (a sh script that writes fake wheels and constraints)
or a fake build_wheel, so no test runs the real build. check_lock and export_constraints also
run once against the real uv, on a project without dependencies (offline)."""
import importlib.util
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import warnings
import zipfile
from datetime import datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("build_zip", ROOT / "build_zip.py")
build_zip = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build_zip)

# 26.11.2026 15:07, as build_number() writes it. The parts have different releases, so
# that a mix-up shows.
PARTS = ["spine", "thalamus", "colliculus"]
NOW = datetime(2026, 11, 26, 15, 7, 41)
# Of a run without --build: a zip that is no release (NOW, and the mark).
BUILD = "26k26p07.dev"
SPINE_RELEASE = "2.0.0rc1"
THALAMUS_RELEASE = "2.1.0"
COLLICULUS_RELEASE = "0.1.0"
RELEASES = {"spine": SPINE_RELEASE, "thalamus": THALAMUS_RELEASE, "colliculus": COLLICULUS_RELEASE}
FOLDER = f"DrThimble-{BUILD}"
ZIP = f"{FOLDER}.zip"
WHEEL = f"drthimble_spine-{SPINE_RELEASE}+{BUILD}-py3-none-any.whl"
THALAMUS_WHEEL = f"drthimble_thalamus-{THALAMUS_RELEASE}+{BUILD}-py3-none-any.whl"
COLLICULUS_WHEEL = f"drthimble_colliculus-{COLLICULUS_RELEASE}+{BUILD}-py3-none-any.whl"
WHEELS = {"spine": WHEEL, "thalamus": THALAMUS_WHEEL, "colliculus": COLLICULUS_WHEEL}
TITLES = {"spine": "Spine", "thalamus": "Thalamus", "colliculus": "Colliculus"}
TEXTS = ["install.sh", "install.ps1", "install.cmd", "README.txt"]
ICONS = ["drthimble.icns", "drthimble.ico", "drthimble-night.icns", "drthimble-night.ico"]
CONSTRAINTS = [f"{part}-constraints.txt" for part in PARTS]
FILES = {*WHEELS.values(), *CONSTRAINTS, *TEXTS, *ICONS}
PLACEHOLDERS = ["{build}", "{version}", "{drthimble_commit}",
                *(f"{{{part}_{what}}}" for part in PARTS for what in ("version", "commit"))]
# What both parts answer when asked for their keys (connection_keys): the same connection keys,
# and Spine's Hindsight sinks take hindsight and bank.
KEYS = {"wikis": ["branch", "forge", "web_url"], "hindsight": ["token_env", "url"],
        "hindsight sinks": ["bank", "hindsight", "timeout"]}
# The shared files of the fake checkouts: {part: {path in its checkout: content}}.
SHARED = {part: {f"{folders[part]}/{name}": f"shared {name}\n".encode()
                 for folders, names in build_zip._SHARED_FILES if part in folders for name in names}
          for part in PARTS}
# What both answer when asked for what they share (seam_answer): the sections of a chat file in two
# languages, and the version of `colli corrections`.
SEAMS = {
    "spine": {"version": 1, "headings": {
        "de": {"summary": "Kurz", "user_questions": "Fragen", "open_questions": "Offen",
               "decisions": "Entschieden", "rejected": "Verworfen"},
        "en": {"user_questions": "Questions", "open_questions": "Open", "decisions": "Decided",
               "rejected": "Rejected"}}},
    "colliculus": {"version": 1, "headings": {
        "Fragen": "asked", "Offen": "open", "Entschieden": "decided", "Verworfen": "rejected",
        "Questions": "asked", "Open": "open", "Decided": "decided", "Rejected": "rejected"}}}
# What Spine answers when asked for the wiki-schema.toml it writes (wiki_schemas), and Thalamus
# when asked which of them it refuses (wiki_schema_problems): none.
WIKI_SCHEMAS = {"no forge": "base = 1\n", "github": "base = 1\n"}
posix_only = pytest.mark.skipif(os.name == "nt", reason="the stub uv is a sh script")


def _fake_wheel(folder: Path, name: str = WHEEL) -> Path:
    wheel = folder / name
    wheel.write_bytes(b"PK\x03\x04 not a real wheel \r\n\x00\xff")
    return wheel


def _fake_constraints(folder: Path) -> dict[str, Path]:
    """The constraints files of the parts in folder (named unlike the ones in the zip), Spine's
    with CRLF."""
    texts = {"spine": b"flask==3.1.2\r\npywin32==312 ; sys_platform == 'win32'\r\n",
             "thalamus": b"fastmcp==4.0.11\n", "colliculus": b"httpx2==2.13\n"}
    for part, text in texts.items():
        (folder / f"{part[0]}.txt").write_bytes(text)
    return {part: folder / f"{part[0]}.txt" for part in texts}


def _assemble_into(tmp_path: Path, out: Path, **names: str) -> Path:
    """assemble() of fake wheels (named as in WHEELS, or as names says; each in a folder of its
    own, so that the names may be equal) and _fake_constraints into out."""
    wheels = {}
    for part, name in (WHEELS | names).items():
        folder = tmp_path / f"wheel of {part}"
        folder.mkdir(exist_ok=True)
        wheels[part] = _fake_wheel(folder, name)
    (tmp_path / "c").mkdir(exist_ok=True)
    return build_zip.assemble(BUILD, wheels, _fake_constraints(tmp_path / "c"), out)


def _assemble(tmp_path: Path) -> zipfile.ZipFile:
    out = tmp_path / "out"
    out.mkdir()
    path = _assemble_into(tmp_path, out)
    assert path == out / ZIP
    return zipfile.ZipFile(path)


def _filled(data: bytes) -> bytes:
    """data with the placeholders replaced as _assemble() has them replaced."""
    for placeholder, value in (("{build}", BUILD), ("{drthimble_commit}", "unknown"),
                               *((f"{{{part}_version}}", RELEASES[part]) for part in PARTS),
                               *((f"{{{part}_commit}}", "unknown") for part in PARTS)):
        data = data.replace(placeholder.encode(), value.encode())
    return data


def _git(folder: Path, *args: str) -> None:
    # Name, mail and no signing given here, so that the user's git config does not matter.
    subprocess.run(["git", "-C", str(folder), "-c", "user.name=Test", "-c", "user.email=t@t",
                    "-c", "commit.gpgsign=false", *args], check=True, capture_output=True)


def _commit_all(folder: Path) -> None:
    _git(folder, "init", "-q")
    _git(folder, "add", "-A")
    _git(folder, "commit", "-q", "-m", "state to ship")


def _checkout(folder: Path, name: str, requires: str | None = ">=3.14",
              release: str | None = None, git: bool = True, lock: bool = True) -> Path:
    """A git repository with one commit of the pyproject.toml of a checkout of the project name,
    with version = release (its release of RELEASES by default) and requires-python =
    requires (none when None), plus a tracked README.md, the shared files (SHARED) and (with lock) a fake uv.lock; with git=False only the folder."""
    folder.mkdir()
    if release is None:
        release = RELEASES[name]
    line = "" if requires is None else f'requires-python = "{requires}"\n'
    (folder / "pyproject.toml").write_text(
        f'[project]\nname = "{build_zip._PROJECT_NAMES[name]}"\nversion = "{release}"\n{line}\n'
        f'[project.scripts]\n{name} = "{name}.cli:main"\n', encoding="utf-8")
    (folder / "README.md").write_text(f"# {name}\n", encoding="utf-8")
    for file, data in SHARED[name].items():
        (folder / file).parent.mkdir(parents=True, exist_ok=True)
        (folder / file).write_bytes(data)
    if lock:
        (folder / "uv.lock").write_text(f"# the lock of {name}\n", encoding="utf-8")
    if git:
        _commit_all(folder)
    return folder


def _checkouts(tmp_path: Path, **requires: str | None) -> dict[str, Path]:
    """A checkout of each part in tmp_path, by its name (folders one/, two/ and three/, so that no
    path names a project), each with requires-python >=3.14 unless requires names another
    (spine=…, thalamus=…, colliculus=…)."""
    return {part: _checkout(tmp_path / folder, part, requires.get(part, ">=3.14"))
            for part, folder in zip(PARTS, ("one", "two", "three"), strict=True)}


class _FixedNow(datetime):
    @classmethod
    def now(cls, tz=None):
        return NOW


@pytest.fixture(autouse=True)
def fixed_now(monkeypatch, tmp_path):
    """main() runs at NOW, so its build is BUILD; and git never looks for a repository above
    tmp_path (a folder without git there stays one)."""
    monkeypatch.setattr(build_zip, "datetime", _FixedNow)
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))


@pytest.fixture
def build_temp(monkeypatch, tmp_path):
    """The folder main() makes its temporary folder in (tempfile's), so that a test can see
    that nothing is left behind there."""
    folder = tmp_path / "temp"
    folder.mkdir()
    monkeypatch.setattr(build_zip.tempfile, "tempdir", str(folder))
    return folder


def _commit_change(checkout: Path, relative: str, data: bytes | None) -> None:
    """Writes data to checkout/relative (deletes it when None) and commits that."""
    path = checkout / relative
    if data is None:
        path.unlink()
    else:
        path.write_bytes(data)
    _git(checkout, "add", "-A")
    _git(checkout, "commit", "-q", "-m", f"change {relative}")


def _git_only(folder: Path) -> Path:
    """folder, holding nothing but a link to the real git: a PATH entry for git without uv."""
    folder.mkdir()
    (folder / "git").symlink_to(shutil.which("git"))
    return folder


# What a wheel of each project declares (console scripts, gui scripts, extras), as the real
# pyproject.toml files do.
_DECLARED = {"spine": ({"spine": "spine.cli:main"}, {"spine-app": "spine_app.launcher:main"},
                       ["app"]),
             "thalamus": ({"thal": "thalamus.cli:main", "thalamus": "thalamus.cli:main"}, {}, []),
             "colliculus": ({"colli": "colliculus_app.cli:main"}, {}, [])}


def _wheel_bytes(name: str, version: str, console: dict | None = None, gui: dict | None = None,
                 extras: list | None = None) -> bytes:
    """A small wheel of the project name at version, its .dist-info with the console scripts,
    gui scripts and extras given (by default those of _DECLARED); the same bytes every time."""
    declared = _DECLARED[name]
    console = declared[0] if console is None else console
    gui = declared[1] if gui is None else gui
    extras = declared[2] if extras is None else extras
    entry_points = "".join(f"[{group}]\n" + "".join(f"{k} = {v}\n" for k, v in items.items())
                           for group, items in (("console_scripts", console),
                                                ("gui_scripts", gui)) if items)
    dist_info = f"drthimble_{name}-{version}.dist-info/"
    files = {f"{name}/__init__.py": "",
             dist_info + "METADATA": (f"Metadata-Version: 2.4\nName: drthimble-{name}\nVersion: {version}\n"
                                      + "".join(f"Provides-Extra: {e}\n" for e in extras)),
             dist_info + "WHEEL": "Wheel-Version: 1.0\nRoot-Is-Purelib: true\nTag: py3-none-any\n"}
    if entry_points:
        files[dist_info + "entry_points.txt"] = entry_points
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as z:
        for path, text in files.items():
            z.writestr(zipfile.ZipInfo(path, date_time=(2026, 11, 26, 15, 7, 0)), text)
    return data.getvalue()


def _fake_build_wheel(built: list, **declared: dict):
    """A stand-in for build_wheel: writes <name>-<version>-py3-none-any.whl (_wheel_bytes) with
    the name and version of the pyproject.toml in the folder it builds (and appends (folder, the
    text of its pyproject.toml) to built); declared[name], when given, holds the console, gui
    and extras arguments of _wheel_bytes for that project."""
    def build_wheel(out_dir: Path, project: Path) -> Path:
        text = (project / "pyproject.toml").read_text(encoding="utf-8")
        built.append((project, text))
        name = re.search(r'^name = "(.*)"$', text, re.MULTILINE).group(1)
        version = re.search(r'^version = "(.*)"$', text, re.MULTILINE).group(1)
        part = name.removeprefix("drthimble-")
        wheel = out_dir / f"{name.replace('-', '_')}-{version}-py3-none-any.whl"
        wheel.write_bytes(_wheel_bytes(part, version, **declared.get(part, {})))
        return wheel
    return build_wheel


def _fake_uv_steps(monkeypatch) -> list:
    """Stand-ins for check_lock (passes), export_constraints (b"constraints of <name>", <name>
    from the pyproject.toml of the project), connection_keys (KEYS), wiki_schemas (WIKI_SCHEMAS),
    wiki_schema_problems (none), _sync and seam_answer (SEAMS); returns the list of
    (step, project, its pyproject.toml's text then) the first two append to."""
    steps = []
    monkeypatch.setattr(build_zip, "connection_keys", lambda project, name, venv: KEYS)
    monkeypatch.setattr(build_zip, "wiki_schemas", lambda project, venv: WIKI_SCHEMAS)
    monkeypatch.setattr(build_zip, "wiki_schema_problems", lambda project, venv, schemas: {})
    monkeypatch.setattr(build_zip, "_sync", lambda project, venv: None)
    monkeypatch.setattr(build_zip, "seam_answer", lambda project, name, venv: SEAMS[name])

    def check_lock(project: Path) -> None:
        steps.append(("check", project, (project / "pyproject.toml").read_text(encoding="utf-8")))

    def export_constraints(project: Path, extras: list[str]) -> bytes:
        text = (project / "pyproject.toml").read_text(encoding="utf-8")
        steps.append(("export", project, text))
        name = re.search(r'^name = "(.*)"$', text, re.MULTILINE).group(1)
        return f"constraints of {name}\n".encode()

    monkeypatch.setattr(build_zip, "check_lock", check_lock)
    monkeypatch.setattr(build_zip, "export_constraints", export_constraints)
    return steps


@pytest.fixture
def uv_calls(monkeypatch):
    """Records every uv run of build_zip (lock checks, exports, builds) instead of running it;
    git runs."""
    calls = []
    real_run = subprocess.run

    def run(cmd, *args, **kwargs):
        if cmd[0] != "uv":
            return real_run(cmd, *args, **kwargs)
        calls.append(cmd)
        raise AssertionError("uv must not be called")

    monkeypatch.setattr(build_zip.subprocess, "run", run)
    return calls


def test_zip_holds_the_wheels_the_scripts_and_the_icons(tmp_path):
    with _assemble(tmp_path) as z:
        names = z.namelist()
        assert names[0] == f"{FOLDER}/"
        assert sorted(names[1:]) == sorted(f"{FOLDER}/{f}" for f in FILES)
        for part, wheel in WHEELS.items():
            assert z.read(f"{FOLDER}/{wheel}") == (
                tmp_path / f"wheel of {part}" / wheel).read_bytes()
        # The constraints under the names the installers look for, with LF.
        assert z.read(f"{FOLDER}/spine-constraints.txt") == (
            b"flask==3.1.2\npywin32==312 ; sys_platform == 'win32'\n")
        assert z.read(f"{FOLDER}/thalamus-constraints.txt") == b"fastmcp==4.0.11\n"
        assert z.read(f"{FOLDER}/colliculus-constraints.txt") == b"httpx2==2.13\n"
        assert z.getinfo(f"{FOLDER}/install.ps1").compress_type == zipfile.ZIP_DEFLATED
        # The bundle's icons, byte for byte.
        for name in ICONS:
            assert z.read(f"{FOLDER}/{name}") == (build_zip.INSTALLER / name).read_bytes()
        assert z.read(f"{FOLDER}/drthimble.icns").startswith(b"icns")


def test_an_existing_zip_is_replaced(tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    (out / ZIP).write_bytes(b"stale")
    path = _assemble_into(tmp_path, out)
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
    assert sorted(p.name for p in out.iterdir()) == [ZIP]


def test_line_endings_and_modes(tmp_path):
    with _assemble(tmp_path) as z:
        def read(name):
            return z.read(f"{FOLDER}/{name}")

        def mode(name):
            return (z.getinfo(f"{FOLDER}/{name}").external_attr >> 16) & 0o777

        for name in ("install.ps1", "install.cmd"):
            data = read(name)
            assert b"\r\n" in data
            assert b"\n" not in data.replace(b"\r\n", b"")
            assert mode(name) == 0o644
        for name in ("install.sh", "README.txt"):
            assert b"\r" not in read(name)
        assert mode("install.sh") == 0o755
        assert mode("README.txt") == 0o644
        for name in (WHEEL, THALAMUS_WHEEL, *CONSTRAINTS, *ICONS):
            assert mode(name) == 0o644
        # The scripts are the repo's, only their placeholders and line endings changed.
        repo = (build_zip.INSTALLER / "install.sh").read_bytes()
        assert read("install.sh") == _filled(repo.replace(b"\r\n", b"\n"))


def test_line_endings_do_not_depend_on_the_checkout(tmp_path, monkeypatch):
    """A checkout with CRLF everywhere (git's autocrlf on Windows) gives the same zip."""
    installer = tmp_path / "installer"
    installer.mkdir()
    for name in TEXTS:
        text = (build_zip.INSTALLER / name).read_bytes().replace(b"\r\n", b"\n")
        (installer / name).write_bytes(text.replace(b"\n", b"\r\n"))
    for name in ICONS:
        shutil.copy(build_zip.INSTALLER / name, installer)
    monkeypatch.setattr(build_zip, "INSTALLER", installer)
    with _assemble(tmp_path) as z:
        assert b"\r" not in z.read(f"{FOLDER}/install.sh")
        assert b"\r" not in z.read(f"{FOLDER}/README.txt")
        cmd = z.read(f"{FOLDER}/install.cmd")
        assert b"\r\r" not in cmd and b"\n" not in cmd.replace(b"\r\n", b"")


def test_zip_names_the_build_and_the_releases(tmp_path):
    with _assemble(tmp_path) as z:
        readme = z.read(f"{FOLDER}/README.txt").decode("utf-8")
    assert readme.startswith(f"Dr.Thimble build {BUILD}: "
                             "Dr. Thaddeus C. Thimble's Marvellous Remembering Engine\n")
    # The releases without the build, which the wheels carry as their local version.
    for part in PARTS:
        assert f"{TITLES[part]} {RELEASES[part]}" in readme
        assert f"drthimble_{part}-*.whl" in readme
    assert not re.search(r"(Spine|Thalamus|Colliculus) [0-9][^\s]*\+", readme)


def test_no_placeholder_is_left_in_the_zip(tmp_path):
    with _assemble(tmp_path) as z:
        for name in TEXTS:
            data = z.read(f"{FOLDER}/{name}").decode("utf-8")
            for placeholder in PLACEHOLDERS:
                assert placeholder not in data, (name, placeholder)


def test_install_scripts_get_the_build(tmp_path):
    with _assemble(tmp_path) as z:
        sh = z.read(f"{FOLDER}/install.sh").decode("utf-8")
        ps1 = z.read(f"{FOLDER}/install.ps1").decode("ascii")
    assert f"\ndrthimble_build='{BUILD}'\n" in sh
    assert f"\r\n$drthimbleBuild = '{BUILD}'\r\n" in ps1


@pytest.mark.parametrize("name", ["other-1.0-py3-none-any.whl",
                                  "spine-1.0-cp311-cp311-macosx_14_0_arm64.whl",
                                  "spine-1.0-py3-none-any.whl.part"])
def test_wheel_name_must_match(tmp_path, name):
    out = tmp_path / "out"
    with pytest.raises(ValueError, match="spine wheel"):
        _assemble_into(tmp_path, out, spine=name)
    # Nothing written, not even the folder.
    assert not out.exists()


@pytest.mark.parametrize("name", [WHEEL, "thalamus-1.0-cp314-cp314-macosx_14_0_arm64.whl",
                                  "knowledge_proxy-1.0-py3-none-any.whl"])
def test_thalamus_wheel_name_must_match(tmp_path, name):
    out = tmp_path / "out"
    with pytest.raises(ValueError, match="thalamus wheel"):
        _assemble_into(tmp_path, out, thalamus=name)
    assert not out.exists()


def test_colliculus_wheel_name_must_match(tmp_path):
    out = tmp_path / "out"
    with pytest.raises(ValueError, match="not a colliculus wheel: drthimble_thalamus"):
        _assemble_into(tmp_path, out, colliculus=THALAMUS_WHEEL)
    assert not out.exists()


def test_assemble_creates_the_out_folder(tmp_path):
    out = tmp_path / "a" / "b"
    path = _assemble_into(tmp_path, out)
    assert path == out / ZIP


@posix_only
def test_build_reports_a_missing_uv(tmp_path, monkeypatch, capsys):
    checkouts = _checkouts(tmp_path)
    monkeypatch.setenv("PATH", str(_git_only(tmp_path / "git only")))
    assert _main(tmp_path, checkouts) == 2
    captured = capsys.readouterr()
    assert "uv" in captured.err
    assert len(captured.err.splitlines()) == 1
    assert captured.out == ""
    assert not (tmp_path / "out").exists()


def _stub_uv(folder: Path, body: str) -> None:
    folder.mkdir()
    uv = folder / "uv"
    uv.write_text("#!/bin/sh\n" + body, encoding="utf-8")
    uv.chmod(0o755)


@posix_only
def test_build_reports_a_failed_build(tmp_path, monkeypatch, capsys):
    # The lock checks and exports pass; the build fails.
    _stub_uv(tmp_path / "stubs", 'case "$1" in lock|export|sync) exit 0 ;;\n'
                                 '  run) case "$*" in\n'
                                 f"    *render_wiki_schema*) printf '%s\\n' '{json.dumps(WIKI_SCHEMAS)}' ;;\n"
                                 "    *load_schema*) echo '{}' ;;\n"
                                 f"    *spine.colliculus*) echo '{json.dumps(SEAMS['spine'])}' ;;\n"
                                 f"    *colliculus.chats*) echo '{json.dumps(SEAMS['colliculus'])}' ;;\n"
                                 f"    *) echo '{json.dumps(KEYS)}' ;; esac; exit 0 ;; esac\n"
                                 "echo 'build backend failed' >&2\nexit 1\n")
    checkouts = _checkouts(tmp_path)
    monkeypatch.setenv("PATH", f"{tmp_path / 'stubs'}:{_git_only(tmp_path / 'git only')}:"
                               "/usr/bin:/bin")
    assert _main(tmp_path, checkouts) == 2
    captured = capsys.readouterr()
    assert "uv build" in captured.err
    assert captured.out == ""
    assert not (tmp_path / "out").exists()


# The stub logs its working folder, its arguments (newlines as spaces) and the version line of
# the pyproject.toml there (one line per call), sync and run also their UV_PROJECT_ENVIRONMENT
# (to $LOG.env). lock --check fails (rc 1) when that pyproject.toml names the project in $STALE;
# export prints two constraint lines naming the project and its arguments; sync passes; run
# prints $SPINE_KEYS or $THALAMUS_KEYS (by that pyproject.toml's name), asked about the wiki
# format $SPINE_WIKI or $THALAMUS_WIKI, about the seam $SPINE_SEAM or $COLLICULUS_SEAM (by the
# probe's code); build writes an sdist and
# the given wheels into the folder after --out-dir: $SPINE_WHEELS when that pyproject.toml names
# spine, $THALAMUS_WHEELS when it names thalamus, $COLLICULUS_WHEELS when it names colliculus, else
# $WHEELS.
_WRITE_WHEELS = """\
printf '%s|%s|%s\\n' "$PWD" "$(printf '%s' "$*" | tr '\\n' ' ')" \\
  "$(grep '^version' pyproject.toml 2>/dev/null)" >> "$LOG"
name=$(sed -n 's/^name = "drthimble-\\(.*\\)"$/\\1/p' pyproject.toml 2>/dev/null)
case "$1" in
  lock)
    if [ -n "$name" ] && [ "$name" = "${STALE-}" ]; then
      echo "error: The lockfile at uv.lock needs to be updated" >&2; exit 1
    fi
    exit 0 ;;
  export)
    printf 'pinned-%s==1.0\\n# args: %s\\n' "$name" "$*"
    exit 0 ;;
  sync)
    printf '%s|%s\\n' "$1" "${UV_PROJECT_ENVIRONMENT-}" >> "$LOG.env"
    exit 0 ;;
  run)
    printf '%s|%s\\n' "$1" "${UV_PROJECT_ENVIRONMENT-}" >> "$LOG.env"
    keys=$THALAMUS_KEYS
    if [ "$name" = spine ]; then keys=$SPINE_KEYS; fi
    case "$*" in
      *render_wiki_schema*) keys=$SPINE_WIKI ;;
      *load_schema*) keys=$THALAMUS_WIKI ;;
      *spine.colliculus*) keys=$SPINE_SEAM ;;
      *colliculus.chats*) keys=$COLLICULUS_SEAM ;;
    esac
    printf '%s\\n' "$keys"
    exit 0 ;;
  build) ;;
  *) echo "uv stub: unexpected call: $*" >&2; exit 99 ;;
esac
wheels=$WHEELS
if [ "$name" = spine ]; then wheels=$SPINE_WHEELS; fi
if [ "$name" = thalamus ]; then wheels=$THALAMUS_WHEELS; fi
if [ "$name" = colliculus ]; then wheels=$COLLICULUS_WHEELS; fi
while [ "$1" != --out-dir ]; do shift; done
touch "$2/project-0.1.0.tar.gz"
for name in $wheels; do
  if [ -f "${WHEEL_DIR-}/$name" ]; then cp "$WHEEL_DIR/$name" "$2/$name"
  else printf "wheel of $name" > "$2/$name"; fi
done
"""


def _use_stub(tmp_path: Path, monkeypatch, spine_wheels: str = WHEEL) -> Path:
    """Puts the stub uv first on PATH (then git), building spine_wheels for Spine and
    the wheels of WHEELS for the others; returns its log."""
    _stub_uv(tmp_path / "stubs", _WRITE_WHEELS)
    monkeypatch.setenv("PATH", f"{tmp_path / 'stubs'}:{_git_only(tmp_path / 'git only')}:"
                               "/usr/bin:/bin")
    monkeypatch.setenv("LOG", str(tmp_path / "uv.log"))
    monkeypatch.setenv("WHEELS", "")
    monkeypatch.setenv("SPINE_WHEELS", spine_wheels)
    monkeypatch.setenv("THALAMUS_WHEELS", THALAMUS_WHEEL)
    monkeypatch.setenv("COLLICULUS_WHEELS", COLLICULUS_WHEEL)
    monkeypatch.setenv("SPINE_KEYS", json.dumps(KEYS))
    monkeypatch.setenv("THALAMUS_KEYS", json.dumps(KEYS))
    monkeypatch.setenv("SPINE_WIKI", json.dumps(WIKI_SCHEMAS))
    monkeypatch.setenv("THALAMUS_WIKI", "{}")
    monkeypatch.setenv("SPINE_SEAM", json.dumps(SEAMS["spine"]))
    monkeypatch.setenv("COLLICULUS_SEAM", json.dumps(SEAMS["colliculus"]))
    # The wheels it builds, the real kind (whatever their names say).
    wheel_dir = tmp_path / "wheels"
    wheel_dir.mkdir()
    for wheel in [*spine_wheels.split(), THALAMUS_WHEEL, COLLICULUS_WHEEL]:
        name, version = wheel.split("-")[:2]
        (wheel_dir / wheel).write_bytes(_wheel_bytes(name.removeprefix("drthimble_"), version))
    monkeypatch.setenv("WHEEL_DIR", str(wheel_dir))
    return tmp_path / "uv.log"


@posix_only
def test_main_builds_every_checkout(tmp_path, monkeypatch, capsys):
    spine = _checkout(tmp_path / "spine checkout", "spine").resolve()
    thalamus = _checkout(tmp_path / "thalamus checkout", "thalamus").resolve()
    colliculus = _checkout(tmp_path / "colliculus checkout", "colliculus").resolve()
    log = _use_stub(tmp_path, monkeypatch)
    monkeypatch.chdir(tmp_path)
    out = tmp_path / "out dir"
    # Relative paths are taken from the folder the script is started in.
    assert build_zip.main(["--spine", "spine checkout", "--thalamus", "thalamus checkout",
                           "--colliculus", "colliculus checkout", "--out-dir", str(out)]) == 0
    assert capsys.readouterr().out == f"{out / ZIP}\n"
    assert sorted(p.name for p in out.iterdir()) == [ZIP]
    calls = [line.split("|") for line in log.read_text(encoding="utf-8").splitlines()]
    # Every lock checked and its constraints exported, on the unstamped exports (uv lock --check
    # would take the stamped version for a change), then Spine and Thalamus asked for their keys,
    # then Spine for its wiki schemas and Thalamus whether it reads them, then Spine and Colliculus
    # for what they share, before any wheel is built.
    assert [args.split()[0] for _, args, _ in calls] == [
        "lock", "export", "lock", "export", "lock", "export", "sync", "run", "sync", "run",
        "run", "run", "run", "sync", "run", "build", "build", "build"]
    for _, args, version in calls[:15]:
        assert "+" not in version
    # Spine, Thalamus and Colliculus, each in one export of its own.
    for own in ((0, 1, 6, 7, 10, 12, 15), (2, 3, 8, 9, 11, 16), (4, 5, 13, 14, 17)):
        assert len({calls[i][0] for i in own}) == 1
    assert len({cwd for cwd, _, _ in calls}) == 3
    assert "render_wiki_schema" in calls[10][1] and "load_schema" in calls[11][1]
    assert "spine.colliculus" in calls[12][1] and "colliculus.chats" in calls[14][1]
    assert [args for _, args, _ in calls[:6]] == [
        "lock --check",
        "export --frozen --no-hashes --no-emit-project --no-default-groups --extra app",
        "lock --check",
        "export --frozen --no-hashes --no-emit-project --no-default-groups",
        "lock --check",
        "export --frozen --no-hashes --no-emit-project --no-default-groups"]
    # The keys come from the export's own folder (Thalamus' src/), with only the locked
    # dependencies installed, into an environment beside the export, never into it.
    for (cwd, sync, _), (_, run, _), folder in ((calls[6], calls[7], "."),
                                                (calls[8], calls[9], "src"),
                                                (calls[13], calls[14], ".")):
        assert sync == "sync --frozen --quiet --no-dev --no-install-project"
        assert run.startswith("run --frozen --no-sync python -I -B -c ")
        assert Path(run.split()[-1]).resolve() == Path(cwd).resolve() / folder
    envs = [line.split("|") for line in
            (tmp_path / "uv.log.env").read_text(encoding="utf-8").splitlines()]
    assert [(step, Path(venv).resolve()) for step, venv in envs] == [
        (step, Path(calls[i][0]).resolve().parent / "venv")
        for i in (6, 8) for step in ("sync", "run")] + [
        (calls[i][1].split()[0], Path(calls[i][0]).resolve().parent / "venv") for i in range(10, 15)]
    calls = calls[15:]
    # uv builds the stamped exports, never a checkout, nor this repository.
    assert [version for _, _, version in calls] == [
        f'version = "{RELEASES[part]}+{BUILD}"' for part in PARTS]
    for cwd, _, _ in calls:
        assert cwd not in (str(spine), str(thalamus), str(colliculus), str(build_zip.ROOT))
        assert not cwd.startswith(str(tmp_path))
    # Not --wheel: uv builds the wheel from the sdist, never from the tree (a stale build/lib).
    for _, args, _ in calls:
        assert args.split()[:2] == ["build", "--out-dir"]
    with zipfile.ZipFile(out / ZIP) as z:
        for wheel in WHEELS.values():
            assert z.read(f"{FOLDER}/{wheel}") == (tmp_path / "wheels" / wheel).read_bytes()
        # What uv export printed for each part, Spine's with its extra app.
        assert z.read(f"{FOLDER}/spine-constraints.txt") == (
            b"pinned-spine==1.0\n# args: export --frozen --no-hashes --no-emit-project "
            b"--no-default-groups --extra app\n")
        assert z.read(f"{FOLDER}/thalamus-constraints.txt") == (
            b"pinned-thalamus==1.0\n# args: export --frozen --no-hashes --no-emit-project "
            b"--no-default-groups\n")


@posix_only
@pytest.mark.parametrize("which", PARTS)
def test_a_stale_lock_stops_before_building(tmp_path, monkeypatch, capsys, which):
    checkouts = _checkouts(tmp_path)
    log = _use_stub(tmp_path, monkeypatch)
    monkeypatch.setenv("STALE", which)
    assert _main(tmp_path, checkouts) == 2
    captured = capsys.readouterr()
    path = checkouts[which]
    title = TITLES[which]
    assert captured.err.splitlines()[-1] == (
        f"build_zip.py: the uv.lock of {title} in {path} is out of date with its "
        "pyproject.toml (uv lock --check: rc 1, its output is above); run uv lock there and "
        "commit uv.lock")
    assert captured.out == ""
    assert not any(line.split("|")[1].startswith("build")
                   for line in log.read_text(encoding="utf-8").splitlines())
    assert not (tmp_path / "out").exists()


@posix_only
def test_a_failed_export_stops_before_building(tmp_path, monkeypatch, capsys):
    checkouts = _checkouts(tmp_path)
    _stub_uv(tmp_path / "stubs", 'case "$1" in lock) exit 0 ;; export) exit 2 ;; esac\n'
                                 'echo "uv must not build" >&2; exit 99\n')
    monkeypatch.setenv("PATH", f"{tmp_path / 'stubs'}:{_git_only(tmp_path / 'git only')}:"
                               "/usr/bin:/bin")
    assert _main(tmp_path, checkouts) == 2
    captured = capsys.readouterr()
    assert captured.err == (f"build_zip.py: uv export of Spine (exported from {checkouts['spine']}) failed "
                            "(rc 2); its output is above\n")
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("which", PARTS)
def test_a_checkout_without_a_committed_lock_stops_before_uv(tmp_path, capsys, uv_calls, which):
    checkouts = {part: _checkout(tmp_path / f"{i}", part, lock=which != part)
                 for i, part in enumerate(PARTS)}
    path = checkouts[which]
    # A lock that is only in the checkout (Spine's .gitignore once held uv.lock) does not count:
    # the wheel and its constraints come from what is committed.
    (path / ".gitignore").write_text("uv.lock\n", encoding="utf-8")
    _git(path, "add", ".gitignore")
    _git(path, "commit", "-q", "-m", "ignore the lock")
    (path / "uv.lock").write_text("# not committed\n", encoding="utf-8")
    assert _main(tmp_path, checkouts) == 2
    captured = capsys.readouterr()
    assert captured.err == (f"build_zip.py: {path} has no committed uv.lock; run uv lock there "
                            "and commit uv.lock: the installs get the versions it locks\n")
    assert captured.out == ""
    assert uv_calls == []
    assert not (tmp_path / "out").exists()


def test_the_installers_look_for_the_constraints_the_zip_holds():
    # assemble() names them; each installer passes its own to uv tool install -c.
    sh = (build_zip.INSTALLER / "install.sh").read_text(encoding="utf-8")
    ps1 = (build_zip.INSTALLER / "install.ps1").read_text(encoding="ascii")
    assert 'found_constraints="$here/$1-constraints.txt"' in sh
    for part in PARTS:
        assert f"find_one_wheel {part}" in sh and f"Get-Constraints '{part}'" in ps1
    assert "($Project + '-constraints.txt')" in ps1


_needs_uv = pytest.mark.skipif(shutil.which("uv") is None, reason="needs uv on PATH")


def _real_project(folder: Path, monkeypatch) -> Path:
    """A project without dependencies, with an extra app and a group dev (both empty), locked by
    the real uv offline (its cache in tmp_path)."""
    monkeypatch.setenv("UV_OFFLINE", "1")
    monkeypatch.setenv("UV_CACHE_DIR", str(folder.parent / "uv cache"))
    folder.mkdir()
    (folder / "pyproject.toml").write_text(
        '[project]\nname = "spine"\nversion = "2.0.0rc1"\nrequires-python = ">=3.9"\n\n'
        '[project.optional-dependencies]\napp = []\n\n[dependency-groups]\ndev = []\n',
        encoding="utf-8")
    subprocess.run(["uv", "lock"], cwd=folder, check=True, capture_output=True)
    return folder


@_needs_uv
def test_check_lock_and_export_constraints_with_the_real_uv(tmp_path, monkeypatch):
    # The flags exist in the uv on PATH, and the export holds no hash and not the project.
    project = _real_project(tmp_path / "project", monkeypatch)
    build_zip.check_lock(project)
    exported = build_zip.export_constraints(project, ["app"]).decode("utf-8")
    assert "--extra app" in exported
    assert "--hash" not in exported
    assert not [line for line in exported.splitlines()
                if line.strip() and not line.startswith("#")]
    assert sorted(p.name for p in project.iterdir()) == ["pyproject.toml", "uv.lock"]


@_needs_uv
def test_check_lock_refuses_a_stale_lock_with_the_real_uv(tmp_path, monkeypatch):
    project = _real_project(tmp_path / "project", monkeypatch)
    pyproject = project / "pyproject.toml"
    pyproject.write_text(pyproject.read_text(encoding="utf-8").replace("2.0.0rc1", "2.0.0rc2"),
                         encoding="utf-8")
    with pytest.raises(subprocess.CalledProcessError):
        build_zip.check_lock(project)


@posix_only
def test_a_wheel_of_the_wrong_kind_stops_before_the_out_folder(tmp_path, monkeypatch, capsys):
    checkouts = _checkouts(tmp_path)
    _use_stub(tmp_path, monkeypatch,
              spine_wheels=f"drthimble_spine-{SPINE_RELEASE}+{BUILD}-cp314-cp314-macosx_14_0_arm64.whl")
    assert _main(tmp_path, checkouts) == 2
    captured = capsys.readouterr()
    assert "spine wheel" in captured.err
    assert len(captured.err.splitlines()) == 1
    assert captured.out == ""
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("missing", ["--spine", "--thalamus", "--colliculus"])
def test_every_part_is_required(tmp_path, capsys, uv_calls, missing):
    args = {f"--{part}": str(tmp_path / part) for part in PARTS}
    del args[missing]
    argv = [part for pair in args.items() for part in pair]
    with pytest.raises(SystemExit) as exc:
        build_zip.main(argv + ["--out-dir", str(tmp_path / "out")])
    assert exc.value.code == 2
    assert missing in capsys.readouterr().err
    assert uv_calls == []
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("line", ["name = 'thalamus'", 'name = "thalamus"',
                                  "name='thalamus'  # the agents' access"])
def test_single_quoted_name_is_a_checkout(tmp_path, line):
    # TOML's literal string ('…') names the project as well as a basic one ("…").
    (tmp_path / "pyproject.toml").write_text(f"[project]\n{line}\nversion = '0.1.0'\n",
                                             encoding="utf-8")
    assert build_zip.is_checkout(tmp_path, "thalamus")
    assert not build_zip.is_checkout(tmp_path, "spine")


@pytest.mark.parametrize("line", ["name = 'spine\"", "name = \"spine'", "name = 'spine-x'",
                                  "name = 'spinex'"])
def test_a_mismatched_or_other_name_is_no_checkout(tmp_path, line):
    (tmp_path / "pyproject.toml").write_text(f"[project]\n{line}\n", encoding="utf-8")
    assert not build_zip.is_checkout(tmp_path, "spine")


def test_the_name_must_be_in_the_project_table(tmp_path):
    (tmp_path / "pyproject.toml").write_text('[project]\nversion = "1"\n\n[tool.x]\n'
                                             'name = "spine"\n', encoding="utf-8")
    assert not build_zip.is_checkout(tmp_path, "spine")


def test_the_name_is_taken_literally(tmp_path):
    # re.escape: a "." in the name is a dot, not any character.
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "aXb"\n', encoding="utf-8")
    assert not build_zip.is_checkout(tmp_path, "a.b")


@pytest.mark.parametrize("which", PARTS)
@pytest.mark.parametrize("kind", ["missing", "a file", "no pyproject", "another project"])
def test_path_must_be_a_checkout_of_its_project(tmp_path, capsys, uv_calls, which, kind):
    checkouts = _checkouts(tmp_path)
    path = tmp_path / "checkout"
    if kind == "a file":
        path.write_text(f'[project]\nname = "{which}"\n', encoding="utf-8")
    elif kind == "no pyproject":
        path.mkdir()
    elif kind == "another project":
        # Another part's: a Thalamus checkout given as --spine, Spine's as --thalamus.
        _checkout(path, "thalamus" if which == "spine" else "spine")
    assert _main(tmp_path, checkouts | {which: path}) == 2
    captured = capsys.readouterr()
    assert str(path) in captured.err
    assert f'name = "drthimble-{which}"' in captured.err
    assert len(captured.err.splitlines()) == 1
    assert captured.out == ""
    assert uv_calls == []
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("line,floor", [('">=3.14"', "3.14"), ('">= 3.14"', "3.14"),
                                        ("'>=3.14'", "3.14"), ('">=3.14,<4"', "3.14"),
                                        ('"<4,>=3.15"', "3.15"), ('"<4"', None)])
def test_requires_python_floor(tmp_path, line, floor):
    (tmp_path / "pyproject.toml").write_text(
        f'[project]\nname = "spine"\nrequires-python = {line}\n', encoding="utf-8")
    assert build_zip.requires_python_floor(tmp_path) == floor


def test_requires_python_floor_without_entry_is_none(tmp_path):
    # One outside [project] does not count.
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "spine"\n\n[tool.x]\nrequires-python = ">=3.14"\n', encoding="utf-8")
    assert build_zip.requires_python_floor(tmp_path) is None


@pytest.mark.parametrize("which", PARTS)
@pytest.mark.parametrize("requires", [">=3.15", ">=3.13", None])
def test_a_floor_other_than_the_pin_stops_before_building(tmp_path, capsys, uv_calls, which,
                                                          requires):
    checkouts = _checkouts(tmp_path, **{which: requires})
    assert _main(tmp_path, checkouts) == 2
    err = capsys.readouterr().err
    assert len(err.splitlines()) == 1
    assert TITLES[which] in err
    assert "requires-python" in err
    if requires is not None:
        assert requires in err
    assert "3.14" in err
    assert uv_calls == []
    assert not (tmp_path / "out").exists()


def _installer_copy(tmp_path: Path, monkeypatch) -> Path:
    installer = tmp_path / "installer"
    shutil.copytree(build_zip.INSTALLER, installer)
    monkeypatch.setattr(build_zip, "INSTALLER", installer)
    return installer


def test_installer_pins_must_agree(tmp_path, monkeypatch):
    ps1 = _installer_copy(tmp_path, monkeypatch) / "install.ps1"
    text = ps1.read_text(encoding="ascii")
    assert "'--python', '3.14'" in text
    ps1.write_text(text.replace("'--python', '3.14'", "'--python', '3.13'", 1), encoding="ascii")
    with pytest.raises(ValueError, match="3.13"):
        build_zip.installer_pin()


@pytest.mark.parametrize("name,pin", [("install.sh", "--python '3.14'"),
                                      ("install.ps1", "'--python', '3.14'")])
def test_an_installer_without_a_pin_is_an_error(tmp_path, monkeypatch, name, pin):
    script = _installer_copy(tmp_path, monkeypatch) / name
    script.write_text(script.read_text(encoding="utf-8").replace(pin, "--python x"),
                      encoding="utf-8")
    with pytest.raises(ValueError, match=name):
        build_zip.installer_pin()


def test_disagreeing_installers_stop_before_building(tmp_path, monkeypatch, capsys, uv_calls):
    sh = _installer_copy(tmp_path, monkeypatch) / "install.sh"
    sh.write_text(sh.read_text(encoding="utf-8").replace("--python '3.14'", "--python '3.15'"),
                  encoding="utf-8")
    checkouts = _checkouts(tmp_path)
    assert _main(tmp_path, checkouts) == 2
    err = capsys.readouterr().err
    assert len(err.splitlines()) == 1
    assert "install.sh pins 3.15" in err and "install.ps1 pins 3.14" in err
    assert uv_calls == []
    assert not (tmp_path / "out").exists()


@posix_only
@pytest.mark.parametrize("wheels", ["", f"{WHEEL} spine-2.0.0-py3-none-any.whl"])
def test_build_wheel_wants_exactly_one_wheel(tmp_path, monkeypatch, wheels):
    _stub_uv(tmp_path / "stubs", _WRITE_WHEELS)
    monkeypatch.setenv("PATH", f"{tmp_path / 'stubs'}:/usr/bin:/bin")
    monkeypatch.setenv("LOG", str(tmp_path / "uv.log"))
    monkeypatch.setenv("WHEELS", wheels)
    project = tmp_path / "project"
    project.mkdir()
    out = tmp_path / "out"
    out.mkdir()
    with pytest.raises(RuntimeError, match="expected exactly one"):
        build_zip.build_wheel(out, project)


@posix_only
def test_build_wheel_builds_in_the_given_project(tmp_path, monkeypatch):
    _stub_uv(tmp_path / "stubs", _WRITE_WHEELS)
    project = tmp_path / "project"
    project.mkdir()
    project = project.resolve()
    monkeypatch.setenv("PATH", f"{tmp_path / 'stubs'}:/usr/bin:/bin")
    monkeypatch.setenv("LOG", str(tmp_path / "uv.log"))
    (project / "pyproject.toml").write_text('[project]\nname = "drthimble-thalamus"\n', encoding="utf-8")
    monkeypatch.setenv("THALAMUS_WHEELS", THALAMUS_WHEEL)
    monkeypatch.setenv("COLLICULUS_WHEELS", COLLICULUS_WHEEL)
    out = tmp_path / "out"
    out.mkdir()
    assert build_zip.build_wheel(out, project) == out / THALAMUS_WHEEL
    cwd, args, _ = (tmp_path / "uv.log").read_text(encoding="utf-8").strip().split("|")
    assert cwd == str(project)
    assert args == f"build --out-dir {out}"


def test_main_rejects_unknown_arguments(capsys):
    with pytest.raises(SystemExit) as exc:
        build_zip.main(["--spine", "x", "--thalamus", "y", "--colliculus", "z", "--bogus"])
    assert exc.value.code == 2
    assert "--bogus" in capsys.readouterr().err


@pytest.mark.skipif(not Path("/usr/bin/python3").exists(), reason="needs /usr/bin/python3")
def test_the_script_runs_under_the_system_python():
    # On a Mac, python3 may be /usr/bin/python3, which is 3.9: PEP 604 annotations would fail at
    # import there, and there is no tomllib.
    out = subprocess.run(["/usr/bin/python3", "-I", str(ROOT / "build_zip.py"), "--help"],
                         capture_output=True, text=True, timeout=60, check=False)
    assert out.returncode == 0, out.stderr
    assert "--out-dir" in out.stdout
    assert "--spine" in out.stdout
    assert "--thalamus" in out.stdout


@pytest.mark.parametrize("when,expected", [
    (datetime(2026, 11, 26, 15, 7), "26k26p07"), (datetime(2026, 1, 1, 0, 5), "26a01a05"),
    (datetime(2026, 12, 31, 23, 59), "26l31x59")])
def test_build_number(when, expected):
    assert build_zip.build_number(when) == expected


@pytest.mark.parametrize("when", [datetime(2026, 1, 1, 0, 0), datetime(2026, 12, 31, 23, 59)])
def test_the_build_can_be_given(when):
    build = build_zip.build_number(when)
    assert build_zip.build_argument(build) == build


@pytest.mark.parametrize("text", ["", "2.0.0", "26m01a00", "26a32a00", "26a01y00", "26a01a60",
                                  "26k26p07x", "26K26P07", "26k26p07.dev", "../x"])
def test_no_other_text_is_a_build(text, capsys):
    with pytest.raises(SystemExit):
        build_zip.main(["--spine", "s", "--thalamus", "t", "--build", text])
    assert "is no build number" in capsys.readouterr().err


def test_build_numbers_sort_in_time():
    # Across a day, a month, a year and from 23:59 to 00:00: sorted as text is sorted in time.
    ds = [datetime(2026, 12, 31, 23, 59), datetime(2027, 1, 1, 0, 0), datetime(2026, 9, 30, 9, 5),
          datetime(2026, 10, 1, 10, 0), datetime(2026, 10, 1, 9, 59), datetime(2026, 1, 9, 23, 0),
          datetime(2026, 1, 10, 0, 0), datetime(2026, 11, 26, 15, 7), datetime(2030, 2, 1, 1, 1)]
    numbers = [build_zip.build_number(d) for d in sorted(ds)]
    assert sorted(map(build_zip.build_number, ds)) == numbers
    assert all(len(n) == 8 for n in numbers)


def test_stamp_version():
    text = ('[build-system]\nrequires = ["setuptools>=61"]\n\n'
            '[project]\nname = "spine"\nversion = "2.0.0rc1"\n'
            'requires-python = ">=3.14"\n\n[tool.x]\nversion = "9"\n')
    # Only the version in [project] changes, nothing else.
    assert build_zip.stamp_version(text, BUILD) == (
        '[build-system]\nrequires = ["setuptools>=61"]\n\n'
        f'[project]\nname = "spine"\nversion = "2.0.0rc1+{BUILD}"\n'
        'requires-python = ">=3.14"\n\n[tool.x]\nversion = "9"\n')


def test_stamp_version_keeps_single_quotes():
    text = "[project]\nname = 'thalamus'\nversion = '2.1.0'  # the release\n"
    assert build_zip.stamp_version(text, BUILD) == (
        f"[project]\nname = 'thalamus'\nversion = '2.1.0+{BUILD}'  # the release\n")


def test_stamp_version_refuses_a_local_version():
    with pytest.raises(ValueError, match=r"2\.0\.0\+x"):
        build_zip.stamp_version('[project]\nname = "spine"\nversion = "2.0.0+x"\n', BUILD)


@pytest.mark.parametrize("text", ['[project]\nname = "spine"\n',
                                  '[project]\nname = "x"\n\n[tool.x]\nversion = "1.0"\n',
                                  '[project]\nversion = "1.0\'\n',
                                  '[project]\nversion = "1 0"\n'])
def test_stamp_version_without_a_version_is_an_error(text):
    with pytest.raises(ValueError, match="version"):
        build_zip.stamp_version(text, BUILD)


def test_export_checkout_takes_only_what_is_committed(tmp_path):
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    (checkout / "a.txt").write_text("committed\n", encoding="utf-8")
    (checkout / "sub").mkdir()
    (checkout / "sub" / "b.txt").write_text("also committed\n", encoding="utf-8")
    _commit_all(checkout)
    (checkout / "a.txt").write_text("changed\n", encoding="utf-8")
    (checkout / "new.txt").write_text("not versioned\n", encoding="utf-8")
    dest = tmp_path / "export"
    dest.mkdir()
    build_zip.export_checkout(checkout, dest)
    assert (dest / "a.txt").read_text(encoding="utf-8") == "committed\n"
    assert (dest / "sub" / "b.txt").read_text(encoding="utf-8") == "also committed\n"
    assert not (dest / "new.txt").exists()
    assert not (dest / ".git").exists()


def test_export_checkout_warns_nothing(tmp_path):
    # Python 3.12 and 3.13 warn on extractall() without a filter (two lines on stderr, besides
    # the one line build_zip.py promises); 3.9 and 3.14 do not, so on 3.14 this guards nothing
    # but the run itself. The fix report shows it under 3.13.
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    (checkout / "a.txt").write_text("committed\n", encoding="utf-8")
    _commit_all(checkout)
    dest = tmp_path / "export"
    dest.mkdir()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        build_zip.export_checkout(checkout, dest)
    assert [str(w.message) for w in caught] == []
    assert (dest / "a.txt").read_text(encoding="utf-8") == "committed\n"


def test_export_checkout_of_a_folder_without_git_is_an_error(tmp_path):
    folder = _checkout(tmp_path / "plain", "spine", git=False)
    dest = tmp_path / "export"
    dest.mkdir()
    with pytest.raises(RuntimeError, match="git") as exc:
        build_zip.export_checkout(folder, dest)
    assert str(folder) in str(exc.value)
    assert "\n" not in str(exc.value)


def test_has_uncommitted_changes(tmp_path):
    checkout = _checkout(tmp_path / "checkout", "spine")
    assert not build_zip.has_uncommitted_changes(checkout)
    (checkout / ".idea").mkdir()
    (checkout / ".idea" / "workspace.xml").write_text("<x/>", encoding="utf-8")
    assert not build_zip.has_uncommitted_changes(checkout)
    (checkout / "README.md").write_text("changed\n", encoding="utf-8")
    assert build_zip.has_uncommitted_changes(checkout)


def _main(tmp_path: Path, checkouts: dict[str, Path]) -> int:
    paths = [arg for part, path in checkouts.items() for arg in (f"--{part}", str(path))]
    return build_zip.main([*paths, "--out-dir", str(tmp_path / "out")])


@pytest.mark.parametrize("which", PARTS)
@pytest.mark.parametrize("change", ["changed", "staged"])
def test_uncommitted_changes_stop_before_building(tmp_path, capsys, uv_calls, which, change):
    checkouts = _checkouts(tmp_path)
    path = checkouts[which]
    (path / "README.md").write_text("not committed yet\n", encoding="utf-8")
    if change == "staged":
        _git(path, "add", "README.md")
    assert _main(tmp_path, checkouts) == 2
    captured = capsys.readouterr()
    assert captured.err == (f"build_zip.py: {path} has uncommitted changes; commit them first: "
                            "the zip is built from what is committed\n")
    assert captured.out == ""
    assert uv_calls == []
    assert not (tmp_path / "out").exists()


def test_untracked_files_do_not_stop_the_build(tmp_path, monkeypatch, capsys):
    checkouts = _checkouts(tmp_path)
    for path in checkouts.values():
        (path / ".idea").mkdir()
        (path / ".idea" / "workspace.xml").write_text("<x/>", encoding="utf-8")
    built = []
    monkeypatch.setattr(build_zip, "build_wheel", _fake_build_wheel(built))
    _fake_uv_steps(monkeypatch)
    assert _main(tmp_path, checkouts) == 0, capsys.readouterr().err
    assert capsys.readouterr().out == f"{tmp_path / 'out' / ZIP}\n"
    # Not in the export either: only what is committed.
    for project, _ in built:
        assert not (project / ".idea").exists()


@pytest.mark.parametrize("which", PARTS)
def test_a_folder_without_git_stops_with_one_line(tmp_path, capsys, uv_calls, which):
    checkouts = _checkouts(tmp_path)
    plain = _checkout(tmp_path / "plain", which, git=False)
    assert _main(tmp_path, checkouts | {which: plain}) == 2
    captured = capsys.readouterr()
    assert len(captured.err.splitlines()) == 1
    assert captured.err.startswith(f"build_zip.py: {plain}")
    assert "git" in captured.err
    assert captured.out == ""
    assert uv_calls == []
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("which", PARTS)
def test_a_release_with_a_local_version_stops_before_building(tmp_path, capsys, uv_calls,
                                                               which):
    checkouts = {part: _checkout(tmp_path / f"{i}", part,
                                 release=f"{RELEASES[part]}+x" if which == part else None)
                 for i, part in enumerate(PARTS)}
    assert _main(tmp_path, checkouts) == 2
    captured = capsys.readouterr()
    assert len(captured.err.splitlines()) == 1
    assert "+x" in captured.err
    assert captured.out == ""
    assert uv_calls == []
    assert not (tmp_path / "out").exists()


def test_main_stamps_every_wheel_with_one_build(tmp_path, monkeypatch, capsys):
    checkouts = _checkouts(tmp_path)
    before = {p: (p / "pyproject.toml").read_text(encoding="utf-8") for p in checkouts.values()}
    built = []
    monkeypatch.setattr(build_zip, "build_wheel", _fake_build_wheel(built))
    _fake_uv_steps(monkeypatch)
    assert _main(tmp_path, checkouts) == 0, capsys.readouterr().err
    out = tmp_path / "out"
    assert capsys.readouterr().out == f"{out / ZIP}\n"
    # All from an export (never the checkout itself), each stamped with the one build.
    projects = [project for project, _ in built]
    assert len(projects) == 3
    assert not set(projects) & {p for c in checkouts.values() for p in (c, c.resolve())}
    for part, (_, text) in zip(PARTS, built, strict=True):
        assert f'version = "{RELEASES[part]}+{BUILD}"' in text
    # The checkouts stay as they were.
    for path, text in before.items():
        assert (path / "pyproject.toml").read_text(encoding="utf-8") == text
        assert not build_zip.has_uncommitted_changes(path)
    assert sorted(p.name for p in out.iterdir()) == [ZIP]
    with zipfile.ZipFile(out / ZIP) as z:
        for part, wheel in WHEELS.items():
            assert z.read(f"{FOLDER}/{wheel}") == _wheel_bytes(part, f"{RELEASES[part]}+{BUILD}")


@posix_only
def test_only_a_given_build_is_a_release(tmp_path, monkeypatch, capsys):
    # The release workflow gives the build of its tag; without one the zip is a build for
    # development, which Spine offers no release to.
    checkouts = _checkouts(tmp_path)
    monkeypatch.setattr(build_zip, "build_wheel", _fake_build_wheel([]))
    _fake_uv_steps(monkeypatch)
    out = tmp_path / "given"
    args = [arg for part, path in checkouts.items() for arg in (f"--{part}", str(path))]
    assert build_zip.main([*args, "--out-dir", str(out), "--build", "26k26p08"]) == 0, \
        capsys.readouterr().err
    assert [p.name for p in out.iterdir()] == ["DrThimble-26k26p08.zip"]
    with zipfile.ZipFile(out / "DrThimble-26k26p08.zip") as z:
        assert not [name for name in z.namelist() if ".dev" in name]
        assert "drthimble_build='26k26p08'" in z.read("DrThimble-26k26p08/install.sh").decode()


def test_the_shared_files_and_where_each_part_keeps_them():
    of = {part: {path.rpartition("/")[2] for path in SHARED[part]} for part in PARTS}
    icons = {f"{part}-{time}.svg" for part in PARTS for time in ("day", "logo")}
    look = {"base.css", "htmx.min.js", "locked.html", "bye.html"} | icons
    code = {"instance.py", "running.py", "toml_file.py"}
    pages = {"security.py", "session.py", "language.py", "sidebar.py", "companion.py",
             "forbidden.html", "companion.html", "_companion.html", "__init__.py"}
    assert of == {
        "spine": look | code | {"same-contradiction.json"},
        "thalamus": look | code | pages,
        "colliculus": look | code | pages | {"same-contradiction.json"}}


_CASES = ["differs", "missing in one", "missing in two"]


@pytest.mark.parametrize("one,two,first,second,case", [
    *((*pair, case) for case in [*_CASES, "missing in both", "only in the folder of one"] for pair in (
        ("spine", "thalamus", "spine_app/web/static/base.css",
         "src/thalamus/interfaces/web/static/base.css"),
        ("spine", "thalamus", "spine_app/running.py", "src/thalamus/app/running.py"),
        ("thalamus", "colliculus", "src/thalamus/interfaces/web/security.py",
         "colliculus_app/web/security.py"),
        ("spine", "colliculus", "tests/fixtures/same-contradiction.json",
         "tests/fixtures/same-contradiction.json"))),
    # Of a file all three share, one missing in Spine is told of Thalamus, which comes first.
    *(("spine", "colliculus", "spine_app/toml_file.py", "colliculus/toml_file.py", case)
      for case in ("differs", "missing in two"))])
def test_shared_files_must_be_equal(tmp_path, capsys, uv_calls, build_temp, one, two, first, second,
                                    case):
    checkouts = _checkouts(tmp_path)
    if case in ("missing in one", "missing in both", "only in the folder of one"):
        _commit_change(checkouts[one], first, None)
    if case in ("missing in two", "missing in both"):
        _commit_change(checkouts[two], second, None)
    if case == "only in the folder of one":
        # The build takes what is committed: a file only in the folder is missing there.
        (checkouts[one] / first).write_bytes(SHARED[one][first])
    if case == "differs":
        _commit_change(checkouts[two], second, SHARED[two][second] + b"# newer\n")
    assert _main(tmp_path, checkouts) == 2
    captured = capsys.readouterr()
    name = next(n for folders, names in build_zip._SHARED_FILES for n in names
                if folders.get(one) and f"{folders[one]}/{n}" == first)
    where = f"({TITLES[one]}: {first}, {TITLES[two]}: {second})"
    a, b = (shlex.quote(str(checkouts[part].resolve() / file)) for part, file in ((one, first), (two, second)))
    missing = f"{name} is missing in %s {where}; it is the same file in both: cp %s %s, then commit it"
    expected = {
        "differs": f"{name} differs between {TITLES[one]} and {TITLES[two]} {where}; it is the same file "
                   f"in both. If {TITLES[one]} has the newer one: cp {a} {b}, else the other way round; "
                   "then commit it",
        "missing in one": missing % (TITLES[one], b, a),
        "missing in two": missing % (TITLES[two], a, b),
        "missing in both": f"{name} is missing in both {TITLES[one]} and {TITLES[two]} {where}; both need it",
    }
    expected["only in the folder of one"] = expected["missing in one"]
    assert captured.err == f"build_zip.py: {expected[case]}\n"
    assert captured.out == ""
    # Checked before uv runs; the exports are gone.
    assert uv_calls == []
    assert list(build_temp.iterdir()) == []
    assert not (tmp_path / "out").exists()


def test_every_shared_file_is_compared(tmp_path):
    """One byte more in any part, in any of its shared files, stops the build."""
    exports = {part: tmp_path / part for part in PARTS}
    for part, files in SHARED.items():
        for file, data in files.items():
            (exports[part] / file).parent.mkdir(parents=True, exist_ok=True)
            (exports[part] / file).write_bytes(data)
    build_zip.check_shared_files(exports, exports)
    for part, files in SHARED.items():
        for file, data in files.items():
            (exports[part] / file).write_bytes(data + b"x")
            with pytest.raises(ValueError, match=re.escape(file)):
                build_zip.check_shared_files(exports, exports)
            (exports[part] / file).write_bytes(data)


def _seam(name: str, **changes) -> dict:
    return {**json.loads(json.dumps(SEAMS[name])), **changes}


def test_equal_seams_pass():
    # What Colliculus does not read (Spine's summary) and what Spine no longer writes do not matter.
    old = {**SEAMS["colliculus"]["headings"], "Asked": "asked"}
    build_zip.check_seam(SEAMS["spine"], _seam("colliculus", headings=old))


@pytest.mark.parametrize("language,change,problem", [
    ("de", {"user_questions": "Was du wissen wolltest"},
     'de: Colliculus does not read "## Was du wissen wolltest" as asked'),
    ("en", {"open_questions": "Decided"}, 'en: Colliculus does not read "## Decided" as open'),
    ("en", {"rejected": None}, "en: Spine's chat.md has no section with $rejected"),
    ("fr", dict(SEAMS["spine"]["headings"]["en"], decisions="Décisions"),
     'fr: Colliculus does not read "## Décisions" as decided')])
def test_a_section_colliculus_does_not_know_is_named(language, change, problem):
    spine = _seam("spine")
    headings = {**spine["headings"].get(language, {}), **change}
    spine["headings"][language] = {key: value for key, value in headings.items() if value is not None}
    with pytest.raises(ValueError) as exc:
        build_zip.check_seam(spine, SEAMS["colliculus"])
    assert str(exc.value) == (
        f"Colliculus does not know the sections of Spine's chat files ({problem}), and would find no "
        "questions without an error; change HEADINGS in colliculus/chats.py or "
        "spine/wiki/lang/*/chat.md and commit it")


@posix_only
@pytest.mark.parametrize("answer,expected", [
    (json.dumps(_seam("colliculus", version=2)),
     ("Spine and Colliculus speak different versions of `colli corrections` (Spine 1, "
     "spine/colliculus.py; Colliculus 2, colliculus/corrections.py); change the side that is behind "
     "and commit it")),
    ("loading", ("asking Colliculus (exported from {given}) what it shares with the other: it printed no "
                "headings and version but b'loading\\n'"))])
def test_a_seam_that_does_not_fit_stops_before_building(tmp_path, monkeypatch, capsys, build_temp,
                                                        answer, expected):
    checkouts = _checkouts(tmp_path)
    log = _use_stub(tmp_path, monkeypatch)
    monkeypatch.setenv("COLLICULUS_SEAM", answer)
    assert _main(tmp_path, checkouts) == 2
    captured = capsys.readouterr()
    assert captured.err == f"build_zip.py: {expected.format(given=checkouts['colliculus'])}\n"
    assert captured.out == "" and _no_build(log)
    assert list(build_temp.iterdir()) == [] and not (tmp_path / "out").exists()


def test_equal_connection_keys_pass():
    build_zip.check_connection_keys(KEYS, {"wikis": list(reversed(KEYS["wikis"])),
                                           "hindsight": KEYS["hindsight"]})


@pytest.mark.parametrize("thalamus,spine_sinks,expected", [
    ({"wikis": ["branch", "web_url", "description"], "hindsight": KEYS["hindsight"]},
     KEYS["hindsight sinks"],
     "([wikis.*]: only Spine takes forge; only Thalamus takes description)"),
    ({"wikis": KEYS["wikis"], "hindsight": ["token_env", "token_file", "url"]},
     KEYS["hindsight sinks"],
     "([hindsight.*]: only Thalamus takes token_file)"),
    ({"wikis": KEYS["wikis"], "hindsight": KEYS["hindsight"]}, ["hindsight", "timeout"],
     ("(Spine's Hindsight sinks no longer take bank, which Thalamus reads from Spine's "
      "[sinks.*])")),
    ({"wikis": KEYS["wikis"], "hindsight": ["url"]}, ["timeout"],
     ("([hindsight.*]: only Spine takes token_env | Spine's Hindsight sinks no longer take "
      "hindsight, bank, which Thalamus reads from Spine's [sinks.*])")),
])
def test_connection_keys_must_agree(thalamus, spine_sinks, expected):
    spine = dict(KEYS, **{"hindsight sinks": spine_sinks})
    with pytest.raises(ValueError) as exc:
        build_zip.check_connection_keys(spine, thalamus)
    assert str(exc.value) == (f"Spine and Thalamus no longer read the same blocks {expected}; "
                              "change the side that is behind and commit it")


def _no_build(log: Path) -> bool:
    return not any(line.split("|")[1].startswith("build")
                   for line in log.read_text(encoding="utf-8").splitlines())


@posix_only
def test_differing_connection_keys_stop_before_building(tmp_path, monkeypatch, capsys,
                                                        build_temp):
    checkouts = _checkouts(tmp_path)
    log = _use_stub(tmp_path, monkeypatch)
    monkeypatch.setenv("THALAMUS_KEYS", json.dumps(dict(KEYS, wikis=["branch", "web_url"])))
    assert _main(tmp_path, checkouts) == 2
    captured = capsys.readouterr()
    assert captured.err == ("build_zip.py: Spine and Thalamus no longer read the same blocks "
                            "([wikis.*]: only Spine takes forge); change the side that is "
                            "behind and commit it\n")
    assert captured.out == ""
    assert _no_build(log)
    # The exports and the environments the parts were asked in are gone.
    assert list(build_temp.iterdir()) == []
    assert not (tmp_path / "out").exists()


@posix_only
@pytest.mark.parametrize("failing", ["sync", "run"])
def test_a_failed_question_for_the_keys_stops_before_building(tmp_path, monkeypatch, capsys,
                                                              build_temp, failing):
    checkouts = _checkouts(tmp_path)
    _stub_uv(tmp_path / "stubs", 'case "$1" in lock|export|sync|run) ;; *) exit 99 ;; esac\n'
                                 f'if [ "$1" = {failing} ]; then\n'
                                 '  echo "ModuleNotFoundError: No module named spine.config" >&2\n'
                                 "  exit 1\nfi\n")
    monkeypatch.setenv("PATH", f"{tmp_path / 'stubs'}:{_git_only(tmp_path / 'git only')}:"
                               "/usr/bin:/bin")
    assert _main(tmp_path, checkouts) == 2
    captured = capsys.readouterr()
    # The step that failed; a sync needs what installs need.
    detail = {"sync": "(uv sync: rc 1, its output is above); uv sync installs the locked "
                      "dependencies: it needs the network or a warm uv cache",
              "run": "(uv run: rc 1, its output is above)"}[failing]
    assert captured.err.splitlines()[-1] == (
        f"build_zip.py: asking Spine (exported from {checkouts['spine']}) for the keys it takes failed "
        f"{detail}")
    assert captured.out == ""
    assert list(build_temp.iterdir()) == []
    assert not (tmp_path / "out").exists()


@posix_only
def test_an_answer_without_keys_stops_before_building(tmp_path, monkeypatch, capsys,
                                                      build_temp):
    checkouts = _checkouts(tmp_path)
    log = _use_stub(tmp_path, monkeypatch)
    monkeypatch.setenv("THALAMUS_KEYS", "loading plugins...")
    assert _main(tmp_path, checkouts) == 2
    captured = capsys.readouterr()
    assert captured.err == (f"build_zip.py: asking Thalamus (exported from {checkouts['thalamus']}) for the "
                            "keys it takes: it printed no keys but b'loading plugins...\\n'\n")
    assert _no_build(log)
    assert list(build_temp.iterdir()) == []


# Stand-ins for the modules connection_keys imports: Spine's config (flat layout) and
# Thalamus' connection models (src layout; model_fields as pydantic's, without pydantic).
_FAKE_SPINE_CONFIG = """\
WIKI_CONNECTION_KEYS = frozenset({"web_url", "forge"})
HINDSIGHT_CONNECTION_KEYS = frozenset({"url"})
SINK_PROVIDER_KEYS = {"hindsight": frozenset({"hindsight", "bank"}), "radar": frozenset()}
"""
_FAKE_THALAMUS_CONNECTIONS = """\
class WikiConnection:
    model_fields = {"web_url": None, "forge": None, "branch": None}


class HindsightConnection:
    model_fields = {"url": None}
"""


@_needs_uv
@pytest.mark.parametrize("name,module,source", [
    ("spine", "spine/config.py", _FAKE_SPINE_CONFIG),
    ("thalamus", "src/thalamus/core/connections.py", _FAKE_THALAMUS_CONNECTIONS)])
def test_connection_keys_with_the_real_uv(tmp_path, monkeypatch, name, module, source):
    project = _real_project(tmp_path / "project", monkeypatch)
    for package in Path(module).parents[:-1]:
        (project / package).mkdir(parents=True, exist_ok=True)
        if package.name != "src":
            (project / package / "__init__.py").write_text("", encoding="utf-8")
    (project / module).write_text(source, encoding="utf-8")
    before = sorted(p.relative_to(project) for p in project.rglob("*"))
    keys = build_zip.connection_keys(project, name, tmp_path / "venv")
    expected = {"spine": {"wikis": ["forge", "web_url"], "hindsight": ["url"],
                          "hindsight sinks": ["bank", "hindsight"]},
                "thalamus": {"wikis": ["branch", "forge", "web_url"], "hindsight": ["url"]}}
    assert keys == expected[name]
    # Nothing written into the export (no .venv, no __pycache__ of the probe's imports).
    assert sorted(p.relative_to(project) for p in project.rglob("*")) == before
    assert (tmp_path / "venv").is_dir()


@pytest.mark.parametrize("which,declared,lacks", [
    ("spine", {"console": {"spine-cli": "spine.cli:main"}}, "the console script spine"),
    # spine-app as a console script: on Windows it would open a console window.
    ("spine", {"console": {"spine": "spine.cli:main", "spine-app": "spine_app.launcher:main"},
               "gui": {}}, "the gui script spine-app"),
    ("spine", {"extras": ["web"]}, "the extra app"),
    ("spine", {"console": {}, "gui": {}, "extras": []},
     "the console script spine, the gui script spine-app, the extra app"),
    ("thalamus", {"console": {"thalamus": "thalamus.cli:main"}}, "the console script thal"),
    ("thalamus", {"console": {"thal": "thalamus.cli:main", "Thalamus": "thalamus.cli:main"}},
     "the console script thalamus"),
    ("colliculus", {"console": {"colliculus": "colliculus_app.cli:main"}}, "the console script colli"),
])
def test_a_wheel_without_what_the_installers_run_stops_before_the_zip(
        tmp_path, monkeypatch, capsys, build_temp, which, declared, lacks):
    checkouts = _checkouts(tmp_path)
    built = []
    monkeypatch.setattr(build_zip, "build_wheel", _fake_build_wheel(built, **{which: declared}))
    _fake_uv_steps(monkeypatch)
    assert _main(tmp_path, checkouts) == 2
    captured = capsys.readouterr()
    title, given, wheel = TITLES[which], checkouts[which], WHEELS[which]
    assert captured.err == (
        f"build_zip.py: the wheel of {title} ({wheel}, exported from {given}) lacks {lacks}; "
        "the installers need them: declare them in its pyproject.toml ([project.scripts], "
        "[project.gui-scripts], [project.optional-dependencies])\n")
    assert captured.out == ""
    # Each wheel is checked before the next one is built.
    assert len(built) == PARTS.index(which) + 1
    assert list(build_temp.iterdir()) == []
    assert not (tmp_path / "out").exists()


def test_a_wheel_that_is_no_zip_stops_before_the_zip(tmp_path, monkeypatch, capsys, build_temp):
    checkouts = _checkouts(tmp_path)
    built = []
    fake = _fake_build_wheel(built)

    def build_wheel(out_dir: Path, project: Path) -> Path:
        wheel = fake(out_dir, project)
        wheel.write_bytes(b"not a zip")
        return wheel

    monkeypatch.setattr(build_zip, "build_wheel", build_wheel)
    _fake_uv_steps(monkeypatch)
    assert _main(tmp_path, checkouts) == 2
    assert capsys.readouterr().err == (f"build_zip.py: the wheel of Spine: {WHEEL} is no wheel "
                                       "(not a zip)\n")
    assert list(build_temp.iterdir()) == []
    assert not (tmp_path / "out").exists()


def test_wheel_lacks_reads_the_dist_info(tmp_path):
    wheel = tmp_path / WHEEL
    wheel.write_bytes(_wheel_bytes("spine", SPINE_RELEASE))
    assert build_zip.wheel_lacks(wheel, "spine") == []
    # Spine's wheel declares nothing Thalamus' must.
    assert build_zip.wheel_lacks(wheel, "thalamus") == [
        "the console script thal", "the console script thalamus"]
    wheel.write_bytes(_wheel_bytes("spine", SPINE_RELEASE, console={}, gui={}, extras=[]))
    assert build_zip.wheel_lacks(wheel, "spine") == [
        "the console script spine", "the gui script spine-app", "the extra app"]


def test_wheel_lacks_wants_one_dist_info(tmp_path):
    wheel = tmp_path / WHEEL
    with zipfile.ZipFile(wheel, "w") as z:
        z.writestr("spine/__init__.py", "")
    with pytest.raises(ValueError, match=r"holds 0 \.dist-info/METADATA, expected exactly one"):
        build_zip.wheel_lacks(wheel, "spine")


def test_wheel_lacks_names_an_unreadable_entry_points_txt(tmp_path):
    wheel = tmp_path / WHEEL
    with zipfile.ZipFile(wheel, "w") as z:
        z.writestr("spine-1.dist-info/METADATA", "Name: spine\n")
        z.writestr("spine-1.dist-info/entry_points.txt", "spine = spine.cli:main\n")
    with pytest.raises(ValueError, match="entry_points.txt cannot be read") as exc:
        build_zip.wheel_lacks(wheel, "spine")
    assert "\n" not in str(exc.value)


def test_wiki_schemas_thalamus_reads_pass():
    build_zip.check_wiki_schemas({})


def test_a_wiki_schema_thalamus_refuses_is_named_per_forge():
    with pytest.raises(ValueError) as exc:
        build_zip.check_wiki_schemas({"no forge": "wiki-schema.toml: base = 2 is newer",
                                      "github": "wiki-schema.toml: base = 2 is newer",
                                      "gitlab": "wiki-schema.toml: anchors"})
    assert str(exc.value) == (
        "Thalamus does not read the wiki-schema.toml Spine writes (github, no forge: "
        "wiki-schema.toml: base = 2 is newer; gitlab: wiki-schema.toml: anchors); Spine writes the "
        "wiki format and Thalamus reads it: change the side that is behind (the base in "
        "wiki-schema.toml says which format) and commit it")


@posix_only
@pytest.mark.parametrize("spine_wiki,thalamus_wiki,expected", [
    (json.dumps(WIKI_SCHEMAS), json.dumps({"github": "wiki-schema.toml: base = 2"}),
     ("Thalamus does not read the wiki-schema.toml Spine writes (github: wiki-schema.toml: "
      "base = 2); Spine writes the wiki format and Thalamus reads it: change the side that is "
      "behind (the base in wiki-schema.toml says which format) and commit it")),
    ("{}", "{}", "asked about the wiki format, Spine printed no wiki schemas but b'{}\\n'"),
    (json.dumps(WIKI_SCHEMAS), "[]",
     "asked about the wiki format, Thalamus printed no answer but b'[]\\n'"),
])
def test_a_wiki_format_thalamus_does_not_read_stops_before_building(
        tmp_path, monkeypatch, capsys, build_temp, spine_wiki, thalamus_wiki, expected):
    checkouts = _checkouts(tmp_path)
    log = _use_stub(tmp_path, monkeypatch)
    monkeypatch.setenv("SPINE_WIKI", spine_wiki)
    monkeypatch.setenv("THALAMUS_WIKI", thalamus_wiki)
    assert _main(tmp_path, checkouts) == 2
    captured = capsys.readouterr()
    assert captured.err == f"build_zip.py: {expected}\n"
    assert captured.out == ""
    assert _no_build(log)
    assert list(build_temp.iterdir()) == []
    assert not (tmp_path / "out").exists()


# Stand-ins for the modules the wiki probes import: Spine's forges and its renderer (flat
# layout), Thalamus' schema loader (src layout), which refuses a base other than 1.
_FAKE_SPINE_WIKI = {
    "spine/wiki/forges.py": 'FORGES = {"gitlab": None, "github": None}\n',
    "spine/wiki/pagefile.py": ("def render_wiki_schema(forge):\n"
                               "    return f'base = 1\\nanchors = \"{forge or \"forgejo\"}\"\\n'\n"),
}
_FAKE_THALAMUS_SCHEMA = {
    "src/thalamus/sources/wiki/schema/model.py": (
        "import tomllib\n\n\n"
        "class ValidateError(ValueError):\n    pass\n\n\n"
        "def load_schema(path):\n"
        "    base = tomllib.loads(path.read_text(encoding='utf-8'))['base']\n"
        "    if base != 1:\n"
        "        raise ValidateError(f'{path}: base = {base} is newer')\n"),
}


def _fake_modules(project: Path, modules: dict[str, str]) -> None:
    for module, source in modules.items():
        for package in Path(module).parents[:-1]:
            (project / package).mkdir(parents=True, exist_ok=True)
            if package.name != "src":
                (project / package / "__init__.py").write_text("", encoding="utf-8")
        (project / module).write_text(source, encoding="utf-8")


@_needs_uv
@pytest.mark.parametrize("base,problems", [
    (1, {}),
    (2, {forge: "wiki-schema.toml: base = 2 is newer" for forge in ("github", "gitlab",
                                                                   "no forge")}),
])
def test_the_wiki_probes_with_the_real_uv(tmp_path, monkeypatch, base, problems):
    spine = _real_project(tmp_path / "spine", monkeypatch)
    thalamus = _real_project(tmp_path / "thalamus", monkeypatch)
    _fake_modules(spine, _FAKE_SPINE_WIKI)
    _fake_modules(thalamus, _FAKE_THALAMUS_SCHEMA)
    for project in (spine, thalamus):
        subprocess.run(["uv", "sync", "--frozen", "--quiet", "--no-dev", "--no-install-project"],
                       cwd=project, check=True,
                       env=dict(os.environ,
                                UV_PROJECT_ENVIRONMENT=str(tmp_path / f"{project.name}-venv")))
    before = sorted(p.relative_to(tmp_path) for p in (*spine.rglob("*"), *thalamus.rglob("*")))
    schemas = build_zip.wiki_schemas(spine, tmp_path / "spine-venv")
    assert schemas == {"no forge": 'base = 1\nanchors = "forgejo"\n',
                       "github": 'base = 1\nanchors = "github"\n',
                       "gitlab": 'base = 1\nanchors = "gitlab"\n'}
    given = {forge: text.replace("base = 1", f"base = {base}") for forge, text in schemas.items()}
    assert build_zip.wiki_schema_problems(thalamus, tmp_path / "thalamus-venv", given) == problems
    # Nothing written into the exports; the schemas went to Thalamus beside its environment.
    after = sorted(p.relative_to(tmp_path) for p in (*spine.rglob("*"), *thalamus.rglob("*")))
    assert after == before
    assert (tmp_path / "spine-wiki-schemas.json").is_file()


@posix_only
def test_the_zip_names_the_commits_it_is_built_from(tmp_path, monkeypatch, capsys):
    checkouts = _checkouts(tmp_path)
    _use_stub(tmp_path, monkeypatch)
    assert _main(tmp_path, checkouts) == 0
    zip_path = Path(capsys.readouterr().out.strip())
    heads = {name: subprocess.run(["git", "-C", str(path), "rev-parse", "HEAD"], check=True,
                                  capture_output=True, text=True).stdout.strip()
             for name, path in checkouts.items()}
    with zipfile.ZipFile(zip_path) as z:
        readme = z.read(f"{FOLDER}/README.txt").decode("utf-8")
    assert f"  Spine      {heads['spine']}\n" in readme
    assert f"  Thalamus   {heads['thalamus']}\n" in readme
    assert f"  Colliculus {heads['colliculus']}\n" in readme
    # This repository's own commit (a checkout here, possibly with changes being made).
    assert re.search(r"  Dr\.Thimble ([0-9a-f]{40}( with uncommitted changes)?|unknown)\n",
                     readme)


@_needs_uv
def test_the_seam_probes_with_the_real_uv(tmp_path, monkeypatch):
    spine = _real_project(tmp_path / "spine", monkeypatch)
    colliculus = _real_project(tmp_path / "colliculus", monkeypatch)
    _fake_modules(spine, {"spine/colliculus.py": "VERSION = 1\n"})
    for language, heading in (("de", "Fragen des Nutzers"), ("en", "User questions")):
        pack = spine / "spine" / "wiki" / "lang" / language / "chat.md"
        pack.parent.mkdir(parents=True)
        pack.write_text(f"# $title\n\n$source\n\n## {heading}\n\n$user_questions\n\n## More\n$rejected\n",
                        encoding="utf-8")
    _fake_modules(colliculus, {"colliculus/chats.py": 'HEADINGS = {"User questions": "asked"}\n',
                               "colliculus/corrections.py": "VERSION = 1\n"})
    answers = {}
    for project in (spine, colliculus):
        venv = tmp_path / f"{project.name}-venv"
        build_zip._sync(project, venv)
        answers[project.name] = build_zip.seam_answer(project, project.name, venv)
    assert answers == {
        "spine": {"version": 1, "headings": {
            "de": {"user_questions": "Fragen des Nutzers", "rejected": "More"},
            "en": {"user_questions": "User questions", "rejected": "More"}}},
        "colliculus": {"version": 1, "headings": {"User questions": "asked"}}}
