# tests/test_install_windows_run.py
"""installer/install.cmd and install.ps1 run for real, under Windows PowerShell 5.1 with the real
uv: tiny wheels instead of the three parts, a throwaway profile and uv folders of its own. Only on
a machine GitHub throws away after the run: the Start menu folder comes from Windows, not from the
environment, so on a computer someone uses this could replace the user's own entry DrThimble.

The update from within Spine runs here as well, with Spine's own helper (update_helper.py), from the
checkout of Spine that SPINE_CHECKOUT names (the workflow makes it); skipped without one."""
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import pytest

INSTALLER = Path(__file__).resolve().parent.parent / "installer"
# GitHub sets RUNNER_ENVIRONMENT, to self-hosted on a runner of one's own.
THROWAWAY_MACHINE = sys.platform == "win32" and os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted"
PARTS = {"spine": "2.0.0", "thalamus": "2.1.0", "colliculus": "0.1.0"}
SCRIPTS = {"spine": "[console_scripts]\nspine = {0}:main\n\n[gui_scripts]\nspine-app = {0}:main\n",
           "thalamus": "[console_scripts]\nthalamus = {0}:main\n",
           "colliculus": "[console_scripts]\ncolli = {0}:main\n"}
COMMANDS = ["spine", "spine-app", "thalamus", "colli"]
PROFILE = "J\u00f6rg Meier [1]"  # all that a path may hold and a script may trip over
# Every program writes down how it was called and ends with rc 0. It answers --backup-list with its
# build, as the update asks for it; `spine detach` starts a child as Spine starts the helper.
PROGRAM = """\
import json, logging, os, sys
from importlib.metadata import version
from pathlib import Path

CHILD = "import sys, time; time.sleep(5); open(sys.argv[1], 'w').close()"

def main():
    with open(os.environ["DRTHIMBLE_CALLS"], "a", encoding="utf-8") as log:
        log.write(" ".join([Path(sys.argv[0]).stem, *sys.argv[1:]]) + "\\n")
    if "--backup-list" in sys.argv:
        print(json.dumps({"build": version(__name__.replace("_", "-")).partition("+")[2]}))
    if sys.argv[1:2] == ["detach"]:
        checkout, marker, output = sys.argv[2:]
        logging.basicConfig(filename=output)
        sys.path.insert(0, checkout)
        from spine_app.companions import _spawn_detached
        with open(output, "ab") as log:
            _spawn_detached([sys._base_executable, "-I", "-c", CHILD, marker], log, "The update")
"""
SPINE_CHECKOUT = Path(os.environ.get("SPINE_CHECKOUT", "missing")).absolute()
HELPERS = ("update_helper.py", "update_data.py")
needs_machine = pytest.mark.skipif(not THROWAWAY_MACHINE,
                                   reason="installs for real: only on GitHub's own Windows machines")
needs_helper = pytest.mark.skipif(
    not all((SPINE_CHECKOUT / "spine_app" / name).is_file() for name in HELPERS),
    reason="SPINE_CHECKOUT names no checkout of Spine with spine_app/update_helper.py and update_data.py")


def tiny_wheel(folder: Path, part: str, version: str, *, commands: bool = True) -> Path:
    """A wheel of the part with its commands (PROGRAM) and nothing else; without `commands` uv
    refuses it, and removes the one that was installed."""
    module = f"drthimble_{part}"
    info = f"{module}-{version}.dist-info"
    files = {f"{module}.py": PROGRAM,
             f"{info}/METADATA": (f"Metadata-Version: 2.1\nName: drthimble-{part}\nVersion: {version}\n"
                                  "Provides-Extra: app\n"),
             f"{info}/WHEEL": "Wheel-Version: 1.0\nGenerator: test\nRoot-Is-Purelib: true\nTag: py3-none-any\n",
             f"{info}/entry_points.txt": SCRIPTS[part].format(module)}
    if not commands:
        del files[f"{info}/entry_points.txt"]
    files[f"{info}/RECORD"] = "".join(f"{name},,\n" for name in [*files, f"{info}/RECORD"])
    path = folder / f"{module}-{version}-py3-none-any.whl"
    with zipfile.ZipFile(path, "w") as z:
        for name, text in files.items():
            z.writestr(name, text)
    return path


def unpacked_zip(folder: Path, build: str | None = None, *, broken: str | None = None) -> Path:
    """The folder of a zip with tiny wheels. With `build` the wheels and the scripts carry it, as
    those of build_zip.py do; the wheel of the part `broken` cannot be installed."""
    folder.mkdir(parents=True)
    for name in ("drthimble.ico", "drthimble-night.ico"):
        shutil.copy(INSTALLER / name, folder / name)
    for name in ("install.cmd", "install.ps1"):
        # With CRLF, as build_zip.py puts them into the zip; git checks them out with LF.
        text = (INSTALLER / name).read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        (folder / name).write_bytes(text if build is None else text.replace(b"{build}", build.encode()))
    for part, version in PARTS.items():
        tiny_wheel(folder, part, version if build is None else f"{version}+{build}", commands=part != broken)
        (folder / f"{part}-constraints.txt").write_text("iniconfig==2.0.0\n", encoding="utf-8")
    return folder


class Machine:
    """A throwaway profile, uv folders of its own, and how programs run with them."""

    def __init__(self, tmp_path: Path) -> None:
        profile = tmp_path / PROFILE
        self.local, roaming = profile / "AppData" / "Local", profile / "AppData" / "Roaming"
        # Should Windows look for the Start menu below the throwaway profile, it must be there.
        (roaming / "Microsoft" / "Windows" / "Start Menu" / "Programs").mkdir(parents=True)
        self.updates = self.local / "spine" / "updates"
        self.log, self.tools = tmp_path / "calls.log", tmp_path / "J\u00f6rg Meier" / "tools"
        self.bin = self.tools.with_name("bin")
        # Without PSModulePath: the one of PowerShell 7, the shell of the workflow, would have
        # Windows PowerShell 5.1 load modules it cannot read.
        self.env = {name: value for name, value in os.environ.items() if name.upper() != "PSMODULEPATH"}
        self.env.update(USERPROFILE=str(profile), LOCALAPPDATA=str(self.local), APPDATA=str(roaming),
                        UV_TOOL_DIR=str(self.tools), UV_TOOL_BIN_DIR=str(self.bin), DRTHIMBLE_CALLS=str(self.log))

    def run(self, command: list[str] | str, *, cwd: Path, path: Path | None = None) -> subprocess.CompletedProcess:
        env = self.env if path is None else {**self.env, "PATH": f"{path}{os.pathsep}{self.env['PATH']}"}
        # No stdin: install.cmd ends with pause.
        return subprocess.run(command, cwd=cwd, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                              encoding="utf-8", errors="replace", timeout=300, check=False)

    def shortcut(self, cwd: Path) -> Path:
        """Where the Start menu entry goes; also checks that this is Windows PowerShell 5."""
        ask = ("[Console]::OutputEncoding = [Text.Encoding]::UTF8; "
               "$PSVersionTable.PSVersion.Major; [Environment]::GetFolderPath('Programs')")
        asked = self.run(["powershell.exe", "-NoProfile", "-Command", ask], cwd=cwd)
        major, programs = asked.stdout.lstrip("\ufeff").splitlines()
        assert major == "5"
        return Path(programs) / "DrThimble.lnk"


@needs_machine
def test_install_update_and_uninstall(tmp_path):
    zipdir = unpacked_zip(tmp_path / "dr thimble (1)")  # a space, as in many a user's folder
    machine = Machine(tmp_path)
    local, bin_dir, log = machine.local, machine.bin, machine.log
    instance = local / "spine" / "spine.toml"
    instance.parent.mkdir(parents=True)
    instance.write_text("", encoding="utf-8")
    kept = machine.updates / "installer"
    (zipdir / "holiday.txt").write_text("not of the zip", encoding="utf-8")

    def run(*command: str, path: Path | None = None) -> subprocess.CompletedProcess:
        return machine.run(list(command), cwd=zipdir, path=path)

    def install(*args: str, path: Path | None = None) -> subprocess.CompletedProcess:
        return run("cmd.exe", "/d", "/c", ".\\install.cmd", *args, path=path)

    def calls() -> list[str]:
        """What was called since the last time; an install starts spine-app without waiting for it."""
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            found = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
            if "spine-app" in found:
                break
            time.sleep(0.2)
        log.unlink(missing_ok=True)
        return found

    shortcut = machine.shortcut(zipdir)
    assert not shortcut.exists()

    # What stops an install before anything changes: a missing file, an old uv.
    for part in PARTS:
        constraints = zipdir / f"{part}-constraints.txt"
        away = constraints.rename(tmp_path / constraints.name)
        out = install()
        assert out.returncode == 1, out.stdout + out.stderr
        assert f"{constraints.name} is missing" in out.stderr
        away.rename(constraints)
    old_uv = tmp_path / "old uv"
    old_uv.mkdir()
    (old_uv / "uv.cmd").write_text("@echo uv 0.12.12 (stub)\n", encoding="ascii")
    out = install(path=old_uv)
    assert out.returncode == 1, out.stdout + out.stderr
    assert "your uv is too old" in out.stderr and "is version 0.12.12" in out.stderr
    assert not bin_dir.exists() and not shortcut.exists() and not log.exists()

    try:
        out = install()
        assert out.returncode == 0, out.stdout + out.stderr
        assert "Spine 2.0.0, Thalamus 2.1.0 and Colliculus 0.1.0 are installed" in out.stdout
        assert all((bin_dir / f"{command}.exe").is_file() for command in COMMANDS)
        assert shortcut.is_file()
        icons = local / "drthimble"
        assert [p.name for p in icons.iterdir()] == ["drthimble.ico"]
        # Nothing was there to quit, and only Spine is started.
        assert calls() == ["spine-app"]
        # It keeps the files it installed from, and nothing else of the folder.
        sources = {p.name for p in zipdir.iterdir()} - {"holiday.txt"}
        assert "could not keep" not in out.stdout
        assert {p.name for p in kept.iterdir()} == sources | {"build.txt"}
        for name in sources:
            assert (kept / name).read_bytes() == (zipdir / name).read_bytes()
        # The build is a placeholder here: only build_zip.py fills it in.
        assert (kept / "build.txt").read_bytes() == b"{build}\n"
        assert [p.name for p in kept.parent.iterdir()] == ["installer"]

        (kept / "drthimble_spine-1.0.0-py3-none-any.whl").write_bytes(b"")
        out = install("-Icon", "night")
        assert out.returncode == 0, out.stdout + out.stderr
        assert calls() == ["spine-app --quit", "thalamus app --quit", "colli app --quit", "spine-app"]
        assert [p.name for p in icons.iterdir()] == ["drthimble-night.ico"]
        assert {p.name for p in kept.iterdir()} == sources | {"build.txt"}
        assert [p.name for p in kept.parent.iterdir()] == ["installer"]

        # The kept one runs itself: the way back of an update that failed.
        out = run("cmd.exe", "/d", "/c", str(kept / "install.cmd"))
        assert out.returncode == 0, out.stdout + out.stderr
        assert "could not keep" not in out.stdout
        assert calls()[-1] == "spine-app"
        assert {p.name for p in kept.iterdir()} == sources | {"build.txt"}

        # A run that was cut off between its two moves left only installer.old.
        old = kept.with_name("installer.old")
        kept.rename(old)
        out = install()
        assert out.returncode == 0, out.stdout + out.stderr
        assert "could not keep" not in out.stdout
        assert {p.name for p in kept.iterdir()} == sources | {"build.txt"}
        assert [p.name for p in kept.parent.iterdir()] == ["installer"]

        # Where it cannot be kept, the install works all the same and says so.
        away = kept.parent.rename(tmp_path / "updates")
        kept.parent.write_text("in the way", encoding="utf-8")
        calls()
        out = install()
        assert out.returncode == 0, out.stdout + out.stderr
        assert "could not keep this installer in" in out.stdout
        assert calls()[-1] == "spine-app"
        assert kept.parent.read_text(encoding="utf-8") == "in the way"
        kept.parent.unlink()
        away.rename(kept.parent)
        backup = kept.parent / "backup"
        backup.mkdir()

        out = install("-Uninstall")
        assert out.returncode == 0, out.stdout + out.stderr
        assert log.read_text(encoding="utf-8").splitlines() == [
            "spine-app --quit", "thalamus app --quit", "colli app --quit"]
        assert not any((bin_dir / f"{command}.exe").exists() for command in COMMANDS)
        assert not shortcut.exists() and not icons.exists()
        assert instance.is_file()
        assert not kept.exists() and backup.is_dir()
    finally:
        shortcut.unlink(missing_ok=True)


OLD, NEW, BROKEN = "26l01a00", "26l02a00", "26l03a00"


@needs_machine
@needs_helper
def test_an_update_from_within_spine_and_its_way_back(tmp_path):
    """Spine's helper, run as Spine runs it, with the real installers: a good update, the command of
    state.json by hand, and an update whose installer fails."""
    machine = Machine(tmp_path)
    local, updates = machine.local, machine.updates
    data = make_data(local)
    before = contents(data)
    first = unpacked_zip(tmp_path / "first", OLD)
    shortcut = machine.shortcut(first)
    assert not shortcut.exists()

    def builds() -> set[str]:
        """Of the programs and of the kept installer."""
        found = {(updates / "installer" / "build.txt").read_text(encoding="utf-8").strip()}
        for command in (["spine-app"], ["thalamus", "app"], ["colli", "app"]):
            program = str(machine.bin / f"{command[0]}.exe")
            out = machine.run([program, *command[1:], "--backup-list"], cwd=tmp_path)
            assert out.returncode == 0, out.stderr
            found.add(json.loads(out.stdout)["build"])
        return found

    def update(build: str, **zip_options: str) -> tuple[int, dict]:
        """What came of the update to `build`: the helper's exit code and state.json."""
        new = updates / "new"
        package = unpacked_zip(new / f"DrThimble-{build}", build, **zip_options)
        for name in HELPERS:
            shutil.copy(SPINE_CHECKOUT / "spine_app" / name, new / name)
        plan = {"version": 1, "from": dict.fromkeys(PARTS, OLD), "to": build, "updates": str(updates),
                "backup": str(updates / f"backup-{build}"), "installer": str(package), "pause": 0.1, "lists": data,
                "programs": {"spine": str(machine.bin / "spine-app.exe"),
                             "thalamus": str(machine.bin / "thalamus.exe"),
                             "colliculus": str(machine.bin / "colli.exe")}}
        (new / "RESTORE.html").write_text("<p>help</p>", encoding="utf-8")
        (new / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
        out = machine.run([python, "-I", str(new / HELPERS[0]), "update", str(new / "plan.json")], cwd=tmp_path)
        print(out.stdout, out.stderr, (local / "spine" / "logs" / "update.log").read_text("utf-8", "replace"))
        return out.returncode, json.loads((updates / "state.json").read_text(encoding="utf-8"))

    try:
        out = machine.run(["cmd.exe", "/d", "/c", ".\\install.cmd"], cwd=first)
        assert out.returncode == 0, out.stdout + out.stderr
        assert builds() == {OLD}
        python = base_python(machine)

        code, state = update(NEW)
        assert (code, state["status"]) == (0, "updated")
        assert builds() == {NEW}
        assert contents(data) == before
        assert not (updates / "new").exists()
        assert (updates / f"backup-{NEW}" / "RESTORE.html").is_file()

        # By hand in a Command Prompt, as printed; /s: only the outer quotes are cmd's own.
        make_data(local, "after the update")
        assert contents(data) != before
        command = subprocess.list2cmdline(state["restore"])
        out = machine.run(f'cmd.exe /d /s /c "{command}"', cwd=tmp_path)
        assert out.returncode == 0, out.stdout + out.stderr
        assert builds() == {OLD}
        assert contents(data) == before

        code, state = update(BROKEN, broken="spine")
        assert (code, state["status"]) == (1, "restored")
        assert "The installer failed" in state["error"]
        assert builds() == {OLD}
        assert contents(data) == before
        assert not (updates / "new").exists() and not (updates / f"backup-{BROKEN}").exists()
        assert shortcut.is_file()
    finally:
        shortcut.unlink(missing_ok=True)


@needs_machine
@needs_helper
def test_the_helper_outlives_the_launcher_that_started_spine(tmp_path):
    """uv's launcher runs Spine in a job that ends its members with it. The helper stops Spine, so
    it must not be one of them."""
    machine = Machine(tmp_path)
    wheel = tiny_wheel(tmp_path, "spine", PARTS["spine"])
    out = machine.run(["uv", "tool", "install", "--python", "3.14", str(wheel)], cwd=tmp_path)
    assert out.returncode == 0, out.stderr
    marker, output = tmp_path / "marker", tmp_path / "output.log"
    out = machine.run([str(machine.bin / "spine.exe"), "detach", str(SPINE_CHECKOUT), str(marker), str(output)],
                      cwd=tmp_path)
    assert out.returncode == 0, out.stderr
    assert not marker.exists()  # the launcher is gone, and the child still sleeps
    if "no breakaway" in output.read_text(encoding="utf-8", errors="replace"):
        pytest.skip("this machine runs the tests in a job that lets nobody go")
    deadline = time.monotonic() + 30
    while not marker.exists() and time.monotonic() < deadline:
        time.sleep(0.2)
    assert marker.exists()


def base_python(machine: Machine) -> str:
    """uv's own Python, which Spine runs the helper with."""
    python = machine.tools / "drthimble-spine" / "Scripts" / "python.exe"
    out = machine.run([str(python), "-I", "-X", "utf8", "-c", "import sys; print(sys._base_executable)"],
                      cwd=machine.tools)
    assert out.returncode == 0, out.stderr
    return out.stdout.strip()


def make_data(local: Path, text: str = "before") -> dict[str, dict]:
    """A database, a settings file and a folder of each part, each with `text`; as the parts list
    them for an update."""
    lists = {}
    for part in PARTS:
        home = local / part
        database, settings, folder = home / f"{part}.db", home / f"{part}.toml", home / "secrets"
        folder.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(database)
        connection.executescript(f"CREATE TABLE IF NOT EXISTS t (x); INSERT INTO t VALUES ('{text}')")
        connection.close()
        for path in (settings, folder / "key"):
            path.write_text(text, encoding="utf-8")
        lists[part] = {"version": 1, "build": OLD, "databases": [str(database)], "files": [str(settings)],
                       "folders": [str(folder)]}
    return lists


def contents(lists: dict[str, dict]) -> dict[str, object]:
    found = {}
    for listed in lists.values():
        for path in listed["databases"]:
            connection = sqlite3.connect(path)
            found[path] = connection.execute("SELECT x FROM t").fetchall()
            connection.close()
        for path in [*map(Path, listed["files"]), *(p for f in listed["folders"] for p in Path(f).iterdir())]:
            found[str(path)] = path.read_bytes()
    return found
