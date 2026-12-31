# tests/test_install_windows_run.py
"""installer/install.cmd and install.ps1 run for real, under Windows PowerShell 5.1 with the real
uv: tiny wheels instead of the three parts, a throwaway profile and uv folders of its own. Only on
a machine GitHub throws away after the run: the Start menu folder comes from Windows, not from the
environment, so on a computer someone uses this could replace the user's own entry DrThimble."""
import os
import shutil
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
# Every program writes down how it was called and ends with rc 0.
PROGRAM = """\
import os, sys
from pathlib import Path

def main():
    with open(os.environ["DRTHIMBLE_CALLS"], "a", encoding="utf-8") as log:
        log.write(" ".join([Path(sys.argv[0]).stem, *sys.argv[1:]]) + "\\n")
"""


def tiny_wheel(folder: Path, part: str, version: str) -> Path:
    """A wheel of the part with its commands (PROGRAM) and nothing else."""
    module = f"drthimble_{part}"
    info = f"{module}-{version}.dist-info"
    files = {f"{module}.py": PROGRAM,
             f"{info}/METADATA": (f"Metadata-Version: 2.1\nName: drthimble-{part}\nVersion: {version}\n"
                                  "Provides-Extra: app\n"),
             f"{info}/WHEEL": "Wheel-Version: 1.0\nGenerator: test\nRoot-Is-Purelib: true\nTag: py3-none-any\n",
             f"{info}/entry_points.txt": SCRIPTS[part].format(module)}
    files[f"{info}/RECORD"] = "".join(f"{name},,\n" for name in [*files, f"{info}/RECORD"])
    path = folder / f"{module}-{version}-py3-none-any.whl"
    with zipfile.ZipFile(path, "w") as z:
        for name, text in files.items():
            z.writestr(name, text)
    return path


@pytest.mark.skipif(not THROWAWAY_MACHINE, reason="installs for real: only on GitHub's own Windows machines")
def test_install_update_and_uninstall(tmp_path):
    zipdir = tmp_path / "dr thimble (1)"  # a space, as in many a user's folder
    zipdir.mkdir()
    for name in ("drthimble.ico", "drthimble-night.ico"):
        shutil.copy(INSTALLER / name, zipdir / name)
    for name in ("install.cmd", "install.ps1"):
        # With CRLF, as build_zip.py puts them into the zip; git checks them out with LF.
        text = (INSTALLER / name).read_bytes().replace(b"\r\n", b"\n")
        (zipdir / name).write_bytes(text.replace(b"\n", b"\r\n"))
    for part, version in PARTS.items():
        tiny_wheel(zipdir, part, version)
        (zipdir / f"{part}-constraints.txt").write_text("iniconfig==2.0.0\n", encoding="utf-8")

    profile = tmp_path / "profile"
    local, roaming = profile / "AppData" / "Local", profile / "AppData" / "Roaming"
    # Should Windows look for the Start menu below the throwaway profile, it must be there.
    (roaming / "Microsoft" / "Windows" / "Start Menu" / "Programs").mkdir(parents=True)
    instance = local / "spine" / "spine.toml"
    instance.parent.mkdir(parents=True)
    instance.write_text("", encoding="utf-8")
    kept = instance.parent / "updates" / "installer"
    (zipdir / "holiday.txt").write_text("not of the zip", encoding="utf-8")
    bin_dir, log = tmp_path / "bin", tmp_path / "calls.log"
    # Without PSModulePath: the one of PowerShell 7, the shell of the workflow, would have
    # Windows PowerShell 5.1 load modules it cannot read.
    env = {name: value for name, value in os.environ.items() if name.upper() != "PSMODULEPATH"}
    env.update(USERPROFILE=str(profile), LOCALAPPDATA=str(local), APPDATA=str(roaming),
               UV_TOOL_DIR=str(tmp_path / "tools"), UV_TOOL_BIN_DIR=str(bin_dir),
               DRTHIMBLE_CALLS=str(log))

    def run(*command: str, path: Path | None = None) -> subprocess.CompletedProcess:
        run_env = env if path is None else {**env, "PATH": f"{path}{os.pathsep}{env['PATH']}"}
        # No stdin: install.cmd ends with pause.
        return subprocess.run(command, cwd=zipdir, env=run_env, stdin=subprocess.DEVNULL, capture_output=True,
                              encoding="utf-8", errors="replace", timeout=300, check=False)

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

    asked = run("powershell.exe", "-NoProfile", "-Command",
                "$PSVersionTable.PSVersion.Major; [Environment]::GetFolderPath('Programs')")
    major, programs = asked.stdout.splitlines()
    assert major == "5"
    shortcut = Path(programs) / "DrThimble.lnk"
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
        assert {p.name for p in kept.iterdir()} == sources | {"build.txt", "path.txt"}
        for name in sources:
            assert (kept / name).read_bytes() == (zipdir / name).read_bytes()
        # The build is a placeholder here: only build_zip.py fills it in.
        assert (kept / "build.txt").read_bytes() == b"{build}\n"
        path_txt = (kept / "path.txt").read_bytes().decode("utf-8")
        assert path_txt.endswith("\n") and path_txt.count("\n") == 1
        folders = [Path(p) for p in path_txt.strip().split(";") if p]
        assert not path_txt.startswith("\ufeff") and any((p / "uv.exe").is_file() for p in folders)
        assert [p.name for p in kept.parent.iterdir()] == ["installer"]

        (kept / "drthimble_spine-1.0.0-py3-none-any.whl").write_bytes(b"")
        out = install("-Icon", "night")
        assert out.returncode == 0, out.stdout + out.stderr
        assert calls() == ["spine-app --quit", "thalamus app --quit", "colli app --quit", "spine-app"]
        assert [p.name for p in icons.iterdir()] == ["drthimble-night.ico"]
        assert {p.name for p in kept.iterdir()} == sources | {"build.txt", "path.txt"}
        assert [p.name for p in kept.parent.iterdir()] == ["installer"]

        # The kept one runs itself: the way back of an update that failed.
        (kept / "path.txt").unlink()
        out = run("cmd.exe", "/d", "/c", str(kept / "install.cmd"))
        assert out.returncode == 0, out.stdout + out.stderr
        assert "could not keep" not in out.stdout
        assert calls()[-1] == "spine-app"
        assert (kept / "path.txt").read_bytes().decode("utf-8") == path_txt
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
