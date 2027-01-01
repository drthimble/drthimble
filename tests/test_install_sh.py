# tests/test_install_sh.py
"""installer/install.sh against stubs: uv, git, curl, open, spine-app, thalamus and colli are small
sh scripts that append their call to $HOME/calls.log. HOME is a tmp folder, PATH holds the stubs and the
system folders only, and the environment is otherwise empty, so no run touches the real profile
(the open stub keeps LaunchServices out of it)."""
import plistlib
import re
import shutil
import stat
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "installer" / "install.sh"
ICNS = ROOT / "installer" / "drthimble.icns"
NIGHT_ICNS = ROOT / "installer" / "drthimble-night.icns"
# The build number of the zip, which build_zip.py fills into the script (the kit does the
# same) and stamps into the wheels as their local version.
BUILD = "26k26p07"
WHEEL = f"drthimble_spine-2.0.0rc1+{BUILD}-py3-none-any.whl"
THALAMUS_WHEEL = f"drthimble_thalamus-2.1.0+{BUILD}-py3-none-any.whl"
COLLICULUS_WHEEL = f"drthimble_colliculus-0.1.0+{BUILD}-py3-none-any.whl"
CONSTRAINTS = ["spine-constraints.txt", "thalamus-constraints.txt", "colliculus-constraints.txt"]
# The companion apps: (title, command, wheel).
COMPANIONS = [("Thalamus", "thalamus", THALAMUS_WHEEL), ("Colliculus", "colli", COLLICULUS_WHEEL)]
FULL_NAME = "Dr. Thaddeus C. Thimble's Marvellous Remembering Engine"
# The one minor version every install pins; build_zip.py checks its value against the projects.
INSTALLER_PYTHON = re.search(r"--python '([^']*)'", SCRIPT.read_text(encoding="utf-8")).group(1)
# The line of install.sh that names the package managers' folders for uv. The kit puts a folder of
# its own there, as this computer may have a real uv in them.
MORE_FOLDERS = re.compile(r"^uv_more_folders=.*$", re.MULTILINE)
# Windows has install.ps1 (test_install_windows.py).
pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="install.sh is for macOS and Linux")
darwin_only = pytest.mark.skipif(sys.platform != "darwin", reason="the shortcut is macOS-only")


def _write_stub(path: Path, body: str) -> None:
    path.write_text("#!/bin/sh\n" + body, encoding="utf-8")
    path.chmod(0o755)


@dataclass
class Kit:
    home: Path          # HOME, with a space in its name
    zipdir: Path        # the unpacked zip: install.sh and the wheel, with a space in its name
    stubs: Path         # first on PATH
    templates: Path     # stubs that uv and curl install, not on PATH
    brew: Path          # stands for the folders of Homebrew (uv_more_folders), not on PATH

    @property
    def bin(self) -> Path:
        return self.home / ".local" / "bin"

    @property
    def wheel(self) -> Path:
        return self.zipdir / WHEEL

    @property
    def bundle(self) -> Path:
        return self.home / "Applications" / "DrThimble.app"

    @property
    def install_call(self) -> str:
        # With the versions Spine locked (spine-constraints.txt, which build_zip.py puts into
        # the zip).
        return (f"uv tool install --force --python {INSTALLER_PYTHON} "
                f"-c {self.zipdir / 'spine-constraints.txt'} {self.wheel}[app]")

    def companion_install_call(self, title: str) -> str:
        wheel = {title: wheel for title, _, wheel in COMPANIONS}[title]
        return (f"uv tool install --force --python {INSTALLER_PYTHON} "
                f"-c {self.zipdir / f'{title.lower()}-constraints.txt'} {self.zipdir / wheel}")

    def run(self, *args: str, env: dict[str, str] | None = None, cwd: Path | None = None,
            script: str | None = None) -> subprocess.CompletedProcess:
        """install.sh with `args`; `env` adds to the minimal environment, `script` is the path
        sh gets (default: the absolute one), `cwd` its working folder."""
        full_env = {"HOME": str(self.home), "PATH": f"{self.stubs}:/usr/bin:/bin", **(env or {})}
        return subprocess.run(["/bin/sh", script or str(self.zipdir / "install.sh"), *args],
                              env=full_env, cwd=cwd, capture_output=True, text=True, timeout=60, check=False)

    def calls(self) -> list[str]:
        log = self.home / "calls.log"
        return log.read_text(encoding="utf-8").splitlines() if log.exists() else []

    def forget_calls(self) -> None:
        (self.home / "calls.log").unlink(missing_ok=True)

    def wait_for_start(self) -> list[str]:
        """The calls once the background start has logged `spine-app` (up to 5 s)."""
        deadline = time.monotonic() + 5
        while "spine-app" not in self.calls() and time.monotonic() < deadline:
            time.sleep(0.05)
        calls = self.calls()
        assert "spine-app" in calls, calls
        return calls

    def without_uv(self) -> None:
        (self.stubs / "uv").unlink()


@pytest.fixture
def kit(tmp_path) -> Kit:
    home = tmp_path / "home dir"
    zipdir = tmp_path / f"dr thimble {BUILD}"
    stubs = tmp_path / "stubs"
    templates = tmp_path / "templates"
    brew = tmp_path / "brew"
    for folder in (home, zipdir, stubs, templates, brew):
        folder.mkdir()
    # As build_zip.py puts it into the zip, with the placeholder filled in; and never with the real
    # folders of Homebrew, whose uv a test would run.
    text, replaced = MORE_FOLDERS.subn(lambda _: f"uv_more_folders='{brew}'",
                                       SCRIPT.read_text(encoding="utf-8"))
    assert replaced == 1, f"install.sh has {replaced} lines uv_more_folders=, expected one"
    assert "brew/bin" not in text and "/usr/local/bin" not in text, "a real folder is left"
    (zipdir / "install.sh").write_text(text.replace("{build}", BUILD), encoding="utf-8")
    shutil.copy(ICNS, zipdir / "drthimble.icns")
    shutil.copy(NIGHT_ICNS, zipdir / "drthimble-night.icns")
    for name in (WHEEL, THALAMUS_WHEEL, COLLICULUS_WHEEL, *CONSTRAINTS):
        (zipdir / name).write_bytes(b"")

    _write_stub(templates / "spine-app", """\
printf '%s\\n' "spine-app${*:+ $*}" >> "$HOME/calls.log"
if [ -f "$HOME/quit_rc" ]; then exit "$(cat "$HOME/quit_rc")"; fi
""")
    for _, command, _ in COMPANIONS:
        _write_stub(templates / command, f"""\
printf '%s\\n' "{command}${{*:+ $*}}" >> "$HOME/calls.log"
if [ -f "$HOME/{command}_quit_rc" ]; then exit "$(cat "$HOME/{command}_quit_rc")"; fi
""")
    # uv --version changes nothing and is not logged; $HOME/uv_version holds another answer.
    _write_stub(templates / "uv", f"""\
if [ "$*" = --version ]; then
  if [ -f "$HOME/uv_version" ]; then cat "$HOME/uv_version"; else echo "uv 0.14.0 (stub)"; fi
  if [ -f "$HOME/uv_version_rc" ]; then exit "$(cat "$HOME/uv_version_rc")"; fi
  exit 0
fi
printf '%s\\n' "uv $*" >> "$HOME/calls.log"
bin="$HOME/.local/bin"
# $HOME/install_fails names the part whose install fails.
case "$*" in
  "tool install "*"/drthimble_$(cat "$HOME/install_fails" 2>/dev/null)-"*) echo "error: no network" >&2; exit 2 ;;
esac
case "$*" in
  "tool dir --bin")
    if [ -f "$HOME/bin_dir" ]; then cat "$HOME/bin_dir"; else printf '%s\\n' "$bin"; fi ;;
  "tool install --force --python "*/drthimble_thalamus-*-py3-none-any.whl)
    printf '%s\\n' "uv python preference: ${{UV_PYTHON_PREFERENCE-unset}}" >> "$HOME/calls.log"
    mkdir -p "$bin"
    cp '{templates}/thalamus' "$bin/thalamus" ;;
  "tool install --force --python "*/drthimble_colliculus-*-py3-none-any.whl)
    printf '%s\\n' "uv python preference: ${{UV_PYTHON_PREFERENCE-unset}}" >> "$HOME/calls.log"
    mkdir -p "$bin"
    cp '{templates}/colli' "$bin/colli" ;;
  "tool install --force --python "*)
    printf '%s\\n' "uv python preference: ${{UV_PYTHON_PREFERENCE-unset}}" >> "$HOME/calls.log"
    mkdir -p "$bin"
    cp '{templates}/spine-app' "$bin/spine-app" ;;
  "tool list")
    if [ -f "$HOME/list_rc" ]; then exit "$(cat "$HOME/list_rc")"; fi
    if [ -e "$bin/spine-app" ]; then printf 'drthimble-spine v0.1.0\\n- spine\\n- spine-app\\n'; fi
    if [ -e "$bin/thalamus" ]; then printf 'drthimble-thalamus v0.1.0\\n- thalamus\\n'; fi
    if [ -e "$bin/colli" ]; then printf 'drthimble-colliculus v0.1.0\\n- colli\\n'; fi ;;
  "tool uninstall drthimble-spine") rm -f "$bin/spine-app" ;;
  "tool uninstall drthimble-thalamus") rm -f "$bin/thalamus" ;;
  "tool uninstall drthimble-colliculus") rm -f "$bin/colli" ;;
  *) echo "uv stub: unexpected call: $*" >&2; exit 99 ;;
esac
""")
    shutil.copy(templates / "uv", stubs / "uv")
    _write_stub(stubs / "git", 'printf \'%s\\n\' "git $*" >> "$HOME/calls.log"\n')
    # Prints a script that does what the official installer does to the stub world: uv in
    # $XDG_BIN_HOME, or in ~/.local/bin without it.
    _write_stub(stubs / "curl", f"""\
printf '%s\\n' "curl $*" >> "$HOME/calls.log"
cat <<'EOS'
dir="${{XDG_BIN_HOME:-$HOME/.local/bin}}"
mkdir -p "$dir"
cp '{templates}/uv' "$dir/uv"
EOS
""")
    # open --env HOME=<home> <bundle>: logs the call and runs the bundle's program, as
    # LaunchServices would; the real open would register the tmp bundle in the user's session.
    _write_stub(stubs / "open", """\
printf '%s\\n' "open $*" >> "$HOME/calls.log"
for last in "$@"; do :; done
exec "$last/Contents/MacOS/DrThimble"
""")
    return Kit(home=home, zipdir=zipdir, stubs=stubs, templates=templates, brew=brew)


def test_install_runs_the_steps_in_order(kit):
    out = kit.run()
    assert out.returncode == 0, out.stderr
    calls = kit.wait_for_start()
    install = kit.install_call
    assert install in calls
    assert calls.index(install) < calls.index("spine-app")
    # A Python of uv's own, whatever Python the machine has (a fresh Mac: /usr/bin/python3 3.9).
    assert calls[calls.index(install) + 1] == "uv python preference: only-managed"
    # There was no spine-app yet, so nothing to quit.
    assert "spine-app --quit" not in calls
    assert str(kit.bin) in out.stdout


@pytest.mark.parametrize("part", ["spine", "thalamus", "colliculus"])
def test_a_failed_install_says_what_to_do(kit, part):
    (kit.home / "install_fails").write_text(part)
    out = kit.run()
    assert out.returncode == 1
    wheel = {"spine": WHEEL, "thalamus": THALAMUS_WHEEL, "colliculus": COLLICULUS_WHEEL}[part]
    # uv's own reason first.
    assert out.stderr == (
        "error: no network\n"
        f"install.sh: uv could not install {kit.zipdir / wheel}; its reason is above. Run this script "
        "again once that is solved: it installs all three anew, your data stay. If it keeps failing, "
        f'remove the installation with "{kit.stubs}/uv" tool uninstall drthimble-{part} and run this '
        "script again\n")
    # Stopped there: nothing is started, and it does not say it is installed.
    calls = kit.calls()
    assert "spine-app" not in calls
    assert sum(c.startswith("uv tool install") for c in calls) == (
        1 + ["spine", "thalamus", "colliculus"].index(part))
    assert "are installed" not in out.stdout
    # Run again, it repairs the installation.
    (kit.home / "install_fails").unlink()
    out = kit.run()
    assert out.returncode == 0, out.stderr
    kit.wait_for_start()
    assert all((kit.bin / command).exists() for command in ("spine-app", "thalamus", "colli"))


def test_every_install_pins_one_python():
    # One exact minor version, quoted: a range would let uv pick a newer Python than the suite is
    # tested on. The companion apps get the same one (build_zip.py checks the value and that all agree).
    text = SCRIPT.read_text(encoding="utf-8")
    assert len(re.findall(r"--python '[^']*'", text)) == 2
    assert text.count("UV_PYTHON_PREFERENCE=only-managed ") == 2


def test_script_holds_the_build_placeholder():
    text = SCRIPT.read_text(encoding="utf-8")
    assert "\ndrthimble_build='{build}'\n" in text
    assert "{version}" not in text


@pytest.mark.parametrize("args", [(), ("--uninstall",)])
def test_install_greets_with_the_full_name(kit, args):
    out = kit.run(*args)
    assert out.returncode == 0, out.stderr
    if not args:
        kit.wait_for_start()
    assert out.stdout.splitlines()[0] == (
        f"install.sh: {FULL_NAME} (Dr.Thimble build {BUILD})")


def test_install_installs_the_companions_after_spine(kit):
    out = kit.run()
    assert out.returncode == 0, out.stderr
    # The releases only: the greeting names the build, the wheels carry it as +<build>.
    for part in ("Spine 2.0.0rc1", "Thalamus 2.1.0", "Colliculus 0.1.0"):
        assert f"install.sh: installing {part} with uv" in out.stdout.splitlines()
    assert "Spine 2.0.0rc1, Thalamus 2.1.0 and Colliculus 0.1.0 are installed" in out.stdout
    assert f"+{BUILD}" not in out.stdout
    calls = kit.wait_for_start()
    thalamus, colliculus = map(kit.companion_install_call, ("Thalamus", "Colliculus"))
    assert (calls.index(kit.install_call) < calls.index(thalamus) < calls.index(colliculus)
            < calls.index("spine-app"))
    for call in (thalamus, colliculus):
        assert calls[calls.index(call) + 1] == "uv python preference: only-managed"
    for _, command, _ in COMPANIONS:
        assert (kit.bin / command).exists()
        # There was none yet, so nothing to quit; and it is never started.
        assert not any(c.startswith(command) for c in calls), calls


@darwin_only
def test_install_makes_an_app_bundle(kit):
    out = kit.run()
    assert out.returncode == 0, out.stderr
    kit.wait_for_start()
    plist = kit.bundle / "Contents" / "Info.plist"
    lint = subprocess.run(["/usr/bin/plutil", "-lint", str(plist)], capture_output=True,
                          text=True, check=False)
    assert lint.returncode == 0, lint.stdout + lint.stderr

    info = plistlib.loads(plist.read_bytes())
    # Finder shows Dr.Thimble through the localized name; the plist's value is the file name.
    assert info["CFBundleDisplayName"] == "DrThimble"
    assert info["LSHasLocalizedDisplayName"] is True
    assert info["CFBundleDevelopmentRegion"] == "en"
    assert info["CFBundleName"] == "DrThimble"
    assert info["CFBundleExecutable"] == "DrThimble"
    assert info["CFBundleIdentifier"] == "local.drthimble.app"
    assert info["CFBundleIconFile"] == "drthimble"
    # The build of the zip, not Spine's release (the wheel's 2.0.0rc1).
    assert info["CFBundleShortVersionString"] == BUILD
    assert info["CFBundleVersion"] == BUILD
    assert FULL_NAME in info["NSHumanReadableCopyright"]
    assert info["CFBundleGetInfoString"] == f"{FULL_NAME}, build {BUILD}"
    assert info["LSUIElement"] is True
    assert info["LSArchitecturePriority"] == ["arm64", "x86_64"]
    strings = kit.bundle / "Contents" / "Resources" / "en.lproj" / "InfoPlist.strings"
    lint = subprocess.run(["/usr/bin/plutil", "-lint", str(strings)], capture_output=True,
                          text=True, check=False)
    assert lint.returncode == 0, lint.stdout + lint.stderr
    assert 'CFBundleDisplayName = "Dr.Thimble";' in strings.read_text(encoding="utf-8")
    icon = kit.bundle / "Contents" / "Resources" / "drthimble.icns"
    assert icon.read_bytes() == ICNS.read_bytes()
    program = kit.bundle / "Contents" / "MacOS" / "DrThimble"
    assert program.stat().st_mode & stat.S_IXUSR
    # Detached from the bundle's program, which ends at once.
    assert (f'"{kit.bin}/spine-app" </dev/null >/dev/null 2>&1 &\n'
            in program.read_text(encoding="utf-8"))
    assert str(kit.bundle) in out.stdout


@darwin_only
def test_first_start_goes_through_launch_services(kit):
    out = kit.run()
    assert out.returncode == 0, out.stderr
    calls = kit.wait_for_start()
    opened = f"open --env HOME={kit.home} {kit.bundle}"
    assert calls.index(kit.install_call) < calls.index(opened) < calls.index("spine-app")


@darwin_only
def test_first_start_runs_the_program_when_open_fails(kit):
    # open --env needs macOS 13.
    _write_stub(kit.stubs / "open", 'printf \'%s\\n\' "open $*" >> "$HOME/calls.log"\nexit 1\n')
    out = kit.run()
    assert out.returncode == 0, out.stderr
    calls = kit.wait_for_start()
    assert calls.index(f"open --env HOME={kit.home} {kit.bundle}") < calls.index("spine-app")
    assert "starting its program directly" in out.stdout


@darwin_only
def test_a_missing_icon_stops_before_anything_changes(kit):
    (kit.zipdir / "drthimble.icns").unlink()
    out = kit.run()
    assert out.returncode == 1
    assert "drthimble.icns is missing" in out.stderr
    assert kit.calls() == ["uv tool dir --bin"]
    assert not kit.bundle.exists()


def _bundle_icon(kit: Kit) -> str:
    """The icon the bundle names (CFBundleIconFile); its .icns must lie in Resources."""
    with (kit.bundle / "Contents" / "Info.plist").open("rb") as f:
        name = plistlib.load(f)["CFBundleIconFile"]
    icons = sorted(p.name for p in (kit.bundle / "Contents" / "Resources").glob("*.icns"))
    assert icons == [f"{name}.icns"]
    return name


@darwin_only
def test_icon_night_makes_the_bundle_with_the_painted_logo(kit):
    out = kit.run("--icon", "night")
    assert out.returncode == 0, out.stderr
    kit.wait_for_start()
    assert _bundle_icon(kit) == "drthimble-night"
    icon = kit.bundle / "Contents" / "Resources" / "drthimble-night.icns"
    assert icon.read_bytes() == NIGHT_ICNS.read_bytes()
    assert "icon: night" in out.stdout
    assert "--icon day" in out.stdout


@darwin_only
def test_an_update_keeps_the_icon_chosen_last(kit):
    assert kit.run("--icon", "night").returncode == 0
    kit.wait_for_start()
    kit.forget_calls()
    out = kit.run()
    assert out.returncode == 0, out.stderr
    kit.wait_for_start()
    assert _bundle_icon(kit) == "drthimble-night"
    kit.forget_calls()
    out = kit.run("--icon", "day")
    assert out.returncode == 0, out.stderr
    kit.wait_for_start()
    assert _bundle_icon(kit) == "drthimble"
    assert "icon: day; sh install.sh --icon night" in out.stdout


@darwin_only
def test_a_missing_night_icon_stops_before_anything_changes(kit):
    (kit.zipdir / "drthimble-night.icns").unlink()
    out = kit.run("--icon", "night")
    assert out.returncode == 1
    assert "drthimble-night.icns is missing" in out.stderr
    assert kit.calls() == ["uv tool dir --bin"]
    assert not kit.bundle.exists()


@pytest.mark.parametrize("args", [["--icon"], ["--icon", "dusk"], ["--icon", "night", "x"],
                                  ["--uninstall", "night"]])
def test_a_wrong_icon_argument_is_an_error(kit, args):
    out = kit.run(*args)
    assert out.returncode == 2
    assert "usage:" in out.stderr
    assert kit.calls() == []


@darwin_only
def test_a_bin_folder_the_shortcut_cannot_name_stops_before_anything_changes(kit):
    assert kit.run().returncode == 0
    kit.wait_for_start()
    kit.forget_calls()
    (kit.home / "bin_dir").write_text(f'{kit.home}/b"in\n', encoding="utf-8")
    out = kit.run()
    assert out.returncode == 1
    assert "cannot make the shortcut" in out.stderr
    assert kit.calls() == ["uv tool dir --bin"]


def test_update_quits_the_running_app_first(kit):
    assert kit.run().returncode == 0
    kit.wait_for_start()
    kit.forget_calls()
    out = kit.run()
    assert out.returncode == 0, out.stderr
    calls = kit.wait_for_start()
    install = kit.install_call
    assert calls.index("spine-app --quit") < calls.index(install) < calls.index("spine-app")


def test_update_quits_the_companions_first(kit):
    assert kit.run().returncode == 0
    kit.wait_for_start()
    kit.forget_calls()
    out = kit.run()
    assert out.returncode == 0, out.stderr
    calls = kit.wait_for_start()
    assert (calls.index("spine-app --quit") < calls.index("thalamus app --quit")
            < calls.index("colli app --quit") < calls.index(kit.install_call))
    # Quit, never started.
    assert [c for c in calls if c.startswith(("thalamus", "colli"))] == [
        "thalamus app --quit", "colli app --quit"]


def test_update_from_a_build_without_colliculus(kit):
    # The zips before had Spine and Thalamus only: nothing to quit, and it is installed.
    assert kit.run().returncode == 0
    kit.wait_for_start()
    (kit.bin / "colli").unlink()
    kit.forget_calls()
    out = kit.run()
    assert out.returncode == 0, out.stderr
    calls = kit.wait_for_start()
    assert "thalamus app --quit" in calls and "colli app --quit" not in calls
    assert kit.companion_install_call("Colliculus") in calls
    assert (kit.bin / "colli").exists()


@pytest.mark.parametrize("title,command", [(title, command) for title, command, _ in COMPANIONS])
@pytest.mark.parametrize("args", [(), ("--uninstall",)])
def test_a_companion_that_does_not_quit_does_not_stop_the_install(kit, args, title, command):
    # Neither an update nor an uninstall waits on it: the script says so and goes on.
    assert kit.run().returncode == 0
    kit.wait_for_start()
    kit.forget_calls()
    (kit.home / f"{command}_quit_rc").write_text("1")
    out = kit.run(*args)
    assert out.returncode == 0, out.stderr
    if args:
        calls = kit.calls()
        after = f"uv tool uninstall drthimble-{title.lower()}"
    else:
        calls = kit.wait_for_start()
        after = kit.companion_install_call(title)
    assert calls.index(f"{command} app --quit") < calls.index(after)
    assert f"{title} did not stop ({command} app --quit: rc 1); going on" in out.stdout


QUIT_RC2 = ("install.sh: Spine did not stop, or its instance folder could not be read "
            "(spine-app --quit: rc 2); quit it with Quit (Beenden) and run this script again\n")


def _quit_failed(kit: Kit, rc: int) -> str:
    """The message of install.sh when spine-app --quit ends with `rc` (not 0)."""
    if rc == 2:
        return QUIT_RC2
    return (f"install.sh: could not run spine-app --quit (rc {rc}). If Spine is not running, "
            f'remove the broken installation with "{kit.stubs}/uv" tool uninstall drthimble-spine and '
            "run this script again\n")


@pytest.mark.parametrize("rc", [2, 1])
def test_update_stops_when_the_app_does_not_quit(kit, rc):
    assert kit.run().returncode == 0
    kit.wait_for_start()
    kit.forget_calls()
    (kit.home / "quit_rc").write_text(str(rc))
    out = kit.run()
    assert out.returncode == 1
    assert out.stderr == _quit_failed(kit, rc)
    calls = kit.calls()
    assert "spine-app --quit" in calls
    assert not any(c.startswith("uv tool install") for c in calls), calls


@darwin_only
def test_missing_git_stops_with_the_one_liner(kit):
    # Without a git stub the script finds /usr/bin/git, Apple's placeholder, which counts only
    # when xcode-select -p succeeds.
    (kit.stubs / "git").unlink()
    _write_stub(kit.stubs / "xcode-select",
                'printf \'%s\\n\' "xcode-select $*" >> "$HOME/calls.log"\nexit 1\n')
    out = kit.run()
    assert out.returncode == 1
    assert "xcode-select --install" in out.stderr
    assert "xcode-select -p" in kit.calls()
    assert not any(c.startswith("uv") for c in kit.calls())



def test_missing_git_on_linux_names_the_package_manager(kit, tmp_path):
    # uname says Linux; PATH holds the stubs (without git) and only the system tools the script
    # runs before it looks for git, so no git of the machine is found.
    (kit.stubs / "git").unlink()
    _write_stub(kit.stubs / "uname", "echo Linux\n")
    system = tmp_path / "system"
    system.mkdir()
    (system / "dirname").symlink_to(shutil.which("dirname"))
    out = kit.run(env={"PATH": f"{kit.stubs}:{system}"})
    assert out.returncode == 1
    assert "package manager" in out.stderr and "sudo apt install git" in out.stderr
    assert "xcode-select" not in out.stderr
    assert not any(c.startswith("uv") for c in kit.calls())

def test_missing_uv_is_fetched_with_the_official_installer(kit):
    kit.without_uv()
    out = kit.run()
    assert out.returncode == 0, out.stderr
    calls = kit.wait_for_start()
    fetch = "curl -LsSf https://astral.sh/uv/0.14.0/install.sh"
    install = kit.install_call
    assert calls.index(fetch) < calls.index(install) < calls.index("spine-app")


def test_fetched_uv_is_found_in_xdg_bin_home(kit):
    # uv's installer puts uv in $XDG_BIN_HOME when it is set, as install.ps1 knows as well.
    kit.without_uv()
    xdg_bin = kit.home / "xdg bin"
    out = kit.run(env={"XDG_BIN_HOME": str(xdg_bin)})
    assert out.returncode == 0, out.stderr
    calls = kit.wait_for_start()
    assert kit.install_call in calls
    assert (xdg_bin / "uv").exists()
    assert not (kit.bin / "uv").exists()


def test_a_relative_script_path_ignores_cdpath(kit, tmp_path):
    # With CDPATH set, cd "spine app 0.1.0" would go to the decoy folder of that name (no wheel).
    decoy = tmp_path / "decoy"
    (decoy / kit.zipdir.name).mkdir(parents=True)
    out = kit.run(env={"CDPATH": str(decoy)}, cwd=kit.zipdir.parent,
                  script=f"{kit.zipdir.name}/install.sh")
    assert out.returncode == 0, out.stderr
    assert kit.install_call in kit.wait_for_start()


@pytest.mark.parametrize("printed,version", [
    ("uv 0.12.12 (Homebrew 2026-11-02 aarch64-apple-darwin)", "0.12.12"),
    ("uv 0.7.0", "0.7.0"),
    ("uv version 0.12.0rc1", "0.12.0rc1"),
    ("warning: something else\nuv 0.9.2\nuv 0.14.0", "0.9.2"),
])
def test_an_old_uv_stops_before_anything_changes(kit, printed, version):
    # An uv before 0.13 splits the path of the constraints at a space, and a much older one
    # brings a pre-release of Python 3.14, with which Thalamus and Colliculus do not run.
    assert kit.run().returncode == 0
    kit.wait_for_start()
    kit.forget_calls()
    (kit.home / "uv_version").write_text(printed + "\n", encoding="utf-8")
    out = kit.run()
    assert out.returncode == 1
    assert out.stderr == (
        f"install.sh: your uv is too old: {kit.stubs}/uv is version {version}, and 0.13.0 or newer "
        f'is needed. Nothing was changed. Update it with "{kit.stubs}/uv" self update, or with the '
        "package manager it came from (e.g. brew upgrade uv), then run this script again\n")
    # Nothing asked to quit, nothing installed.
    assert kit.calls() == []


@pytest.mark.parametrize("printed,rc", [
    ("uv 0.13.0", 0), ("uv 0.13.0-alpha.1", 0), ("uv 0.100.2 (x)", 0), ("uv 1.2.0", 0),
    ("", 0), ("", 3), ("uv", 0), ("uv next", 3), ("uv 0.x", 0), ("uv 0.99999999999999999999.0", 0),
    ("\udcff", 0),
])
def test_a_new_or_unreadable_uv_version_does_not_stop_the_install(kit, printed, rc):
    (kit.home / "uv_version").write_text(printed + "\n", encoding="utf-8", errors="surrogateescape")
    (kit.home / "uv_version_rc").write_text(str(rc))
    out = kit.run()
    assert out.returncode == 0, out.stderr
    assert kit.install_call in kit.wait_for_start()


def test_uninstall_works_with_an_old_uv(kit):
    assert kit.run().returncode == 0
    kit.wait_for_start()
    (kit.home / "uv_version").write_text("uv 0.7.0\n", encoding="utf-8")
    out = kit.run("--uninstall")
    assert out.returncode == 0, out.stderr
    assert not (kit.bin / "spine-app").exists()


def test_missing_uv_that_the_installer_does_not_bring_stops(kit):
    kit.without_uv()
    _write_stub(kit.stubs / "curl", 'printf \'%s\\n\' "curl $*" >> "$HOME/calls.log"\nexit 7\n')
    out = kit.run()
    assert out.returncode == 1
    assert "proxy" in out.stderr
    assert not any(c.startswith("uv") for c in kit.calls())


@pytest.mark.parametrize("wheels", [[], [WHEEL, "drthimble_spine-0.2.0-py3-none-any.whl"]])
def test_wheel_count_must_be_one(kit, wheels):
    kit.wheel.unlink()
    for name in wheels:
        (kit.zipdir / name).write_bytes(b"")
    out = kit.run()
    assert out.returncode == 1
    assert str(kit.zipdir) in out.stderr
    assert f"found {len(wheels)}" in out.stderr
    assert kit.calls() == []


@pytest.mark.parametrize("part,wheel", [("thalamus", THALAMUS_WHEEL),
                                        ("colliculus", COLLICULUS_WHEEL)])
@pytest.mark.parametrize("count", [0, 2])
def test_companion_wheel_count(kit, part, wheel, count):
    if count:
        (kit.zipdir / f"drthimble_{part}-0.2.0-py3-none-any.whl").write_bytes(b"")
    else:
        (kit.zipdir / wheel).unlink()
    out = kit.run()
    assert out.returncode == 1
    assert out.stderr == (f"install.sh: found {count} wheels (drthimble_{part}-*-py3-none-any.whl) "
                          f"in {kit.zipdir}, expected exactly one\n")
    assert kit.calls() == []


@pytest.mark.parametrize("name", CONSTRAINTS)
def test_missing_constraints_stop_before_anything_changes(kit, name):
    (kit.zipdir / name).unlink()
    out = kit.run()
    assert out.returncode == 1
    assert out.stderr == (f"install.sh: {name} is missing in {kit.zipdir} "
                          "(extract the whole zip)\n")
    assert kit.calls() == []


def test_unknown_argument_is_an_error(kit):
    out = kit.run("--uninstal")
    assert out.returncode == 2
    assert "--uninstal" in out.stderr
    assert kit.calls() == []
    two = kit.run("--uninstall", "--help")
    assert two.returncode == 2
    assert kit.calls() == []


def test_help_prints_the_usage(kit):
    out = kit.run("--help")
    assert out.returncode == 0
    assert out.stdout.splitlines()[0] == f"Dr.Thimble build {BUILD}: installs Spine, Thalamus and Colliculus."
    assert "--uninstall" in out.stdout
    assert "--icon day|night" in out.stdout
    assert kit.calls() == []


def test_uninstall_removes_the_drthimble_bundle(kit):
    assert kit.run().returncode == 0
    kit.wait_for_start()
    instance = kit.home / "Library" / "Application Support" / "spine"
    # On macOS the install made it, for the installer it keeps there.
    instance.mkdir(parents=True, exist_ok=True)
    (instance / "spine.toml").write_text("")
    kit.forget_calls()
    out = kit.run("--uninstall")
    assert out.returncode == 0, out.stderr
    calls = kit.calls()
    assert calls.index("spine-app --quit") < calls.index("uv tool uninstall drthimble-spine")
    assert not (kit.bin / "spine-app").exists()
    assert not kit.bundle.exists()
    assert (instance / "spine.toml").exists()
    if sys.platform == "darwin":
        for part in ("spine", "thalamus", "colliculus"):
            assert str(instance.parent / part) in out.stdout


def test_uninstall_removes_the_companions(kit):
    assert kit.run().returncode == 0
    kit.wait_for_start()
    kit.forget_calls()
    out = kit.run("--uninstall")
    assert out.returncode == 0, out.stderr
    calls = kit.calls()
    for title, command, _ in COMPANIONS:
        assert (calls.index("spine-app --quit") < calls.index(f"{command} app --quit")
                < calls.index(f"uv tool uninstall drthimble-{title.lower()}"))
        assert not (kit.bin / command).exists()
        assert f"removed {title}" in out.stdout


@pytest.mark.parametrize("title,command", [(title, command) for title, command, _ in COMPANIONS])
def test_uninstall_without_a_companion_leaves_it_alone(kit, title, command):
    # An install from before it came along: nothing to quit or remove.
    assert kit.run().returncode == 0
    kit.wait_for_start()
    (kit.bin / command).unlink()
    kit.forget_calls()
    out = kit.run("--uninstall")
    assert out.returncode == 0, out.stderr
    calls = kit.calls()
    assert "uv tool uninstall drthimble-spine" in calls
    assert not any(command in c or title.lower() in c for c in calls), calls
    assert f"removed {title}" not in out.stdout


@pytest.mark.parametrize("rc", [2, 1])
def test_uninstall_stops_when_the_app_does_not_quit(kit, rc):
    assert kit.run().returncode == 0
    kit.wait_for_start()
    kit.forget_calls()
    (kit.home / "quit_rc").write_text(str(rc))
    out = kit.run("--uninstall")
    assert out.returncode == 1
    assert out.stderr == _quit_failed(kit, rc)
    assert "uv tool uninstall drthimble-spine" not in kit.calls()
    assert (kit.bin / "spine-app").exists()


def test_uninstall_stops_when_uv_cannot_list_its_tools(kit):
    # Not a silent skip: Spine would stay installed while the script reports success.
    assert kit.run().returncode == 0
    kit.wait_for_start()
    kit.forget_calls()
    (kit.home / "list_rc").write_text("1")
    out = kit.run("--uninstall")
    assert out.returncode == 1
    assert "uv tool list failed" in out.stderr
    assert "uv tool uninstall drthimble-spine" not in kit.calls()
    assert (kit.bin / "spine-app").exists()


def test_uninstall_without_install_is_clean(kit):
    kit.without_uv()
    out = kit.run("--uninstall")
    assert out.returncode == 0, out.stderr
    assert not any(c.startswith("curl") for c in kit.calls())
    assert not (kit.home / "Library" / "Application Support" / "spine").exists()
    assert not (kit.home / ".local" / "bin" / "uv").exists()


def kept(kit: Kit) -> Path:
    base = kit.home / ("Library/Application Support" if sys.platform == "darwin" else ".local/share")
    return base / "spine" / "updates" / "installer"


def _snapshot(folder: Path) -> dict[str, bytes]:
    return {p.name: p.read_bytes() for p in folder.iterdir()}


def test_an_install_keeps_its_own_files_for_the_way_back(kit):
    assert kit.run().returncode == 0
    names = {p.name for p in kept(kit).iterdir()}
    assert {WHEEL, THALAMUS_WHEEL, COLLICULUS_WHEEL, *CONSTRAINTS, "install.sh",
            "build.txt"} <= names
    assert (kept(kit) / "build.txt").read_text() == f"{BUILD}\n"
    assert stat.S_IMODE(kept(kit).parent.stat().st_mode) == 0o700
    # Nothing of the way there is left.
    assert [p.name for p in kept(kit).parent.iterdir()] == ["installer"]


def test_only_the_files_of_the_zip_are_kept(kit):
    # Someone may have unpacked the zip right into Downloads.
    rest = ["install.ps1", "install.cmd", "README.txt", "drthimble.ico", "drthimble-night.ico"]
    for name in (*rest, "holiday.jpg", "other-1.0-py3-none-any.whl"):
        (kit.zipdir / name).write_text(name)
    (kit.zipdir / "photos").mkdir()
    assert kit.run().returncode == 0
    files = {WHEEL, THALAMUS_WHEEL, COLLICULUS_WHEEL, *CONSTRAINTS, "install.sh", "drthimble.icns",
             "drthimble-night.icns", *rest}
    assert set(_snapshot(kept(kit))) == files | {"build.txt"}
    for name in files:
        assert (kept(kit) / name).read_bytes() == (kit.zipdir / name).read_bytes()


def test_the_installer_is_kept_before_spine_starts(kit):
    # Spine may look for it as soon as it runs.
    _write_stub(kit.templates / "spine-app", f"""\
if [ -f '{kept(kit)}/build.txt' ]; then echo kept >> "$HOME/calls.log"; fi
echo spine-app >> "$HOME/calls.log"
""")
    assert kit.run().returncode == 0
    assert "kept" in kit.wait_for_start()


def test_the_next_install_replaces_them(kit):
    kit.run()
    (kept(kit) / "drthimble_spine-1.0.0+25a01a00-py3-none-any.whl").write_bytes(b"")
    assert kit.run().returncode == 0
    assert len(list(kept(kit).glob("drthimble_spine-*.whl"))) == 1


def test_an_updates_folder_others_can_read_becomes_private(kit):
    kept(kit).parent.mkdir(parents=True)
    kept(kit).parent.chmod(0o755)
    assert kit.run().returncode == 0
    assert stat.S_IMODE(kept(kit).parent.stat().st_mode) == 0o700


def test_the_kept_installer_can_be_run_itself(kit):
    kit.run()
    before = _snapshot(kept(kit))
    out = kit.run(script=str(kept(kit) / "install.sh"))
    assert out.returncode == 0, out.stderr
    assert (kept(kit) / WHEEL).is_file()
    assert "could not keep" not in out.stdout
    assert _snapshot(kept(kit)) == before


def test_a_failed_install_keeps_the_former_installer(kit):
    assert kit.run().returncode == 0
    (kept(kit) / "build.txt").write_text("26a01a00\n")
    before = _snapshot(kept(kit))
    (kit.home / "install_fails").write_text("colliculus")
    assert kit.run().returncode == 1
    assert _snapshot(kept(kit)) == before


def test_an_installer_that_cannot_be_kept_does_not_fail_the_install(kit):
    updates = kept(kit).parent
    updates.parent.mkdir(parents=True)
    updates.write_text("")
    out = kit.run()
    assert out.returncode == 0, out.stderr
    assert out.stderr == ""
    [line] = [x for x in out.stdout.splitlines() if "could not keep" in x]
    assert line.startswith(f"install.sh: could not keep this installer in {kept(kit)}: mkdir: ")
    kit.wait_for_start()
    assert updates.is_file()


def test_a_copy_that_fails_keeps_the_former_installer(kit):
    assert kit.run().returncode == 0
    (kept(kit) / "build.txt").write_text("26a01a00\n")
    before = _snapshot(kept(kit))
    _write_stub(kit.stubs / "cp", """\
case "$*" in *installer.new*) printf 'cp: No space left on device\\ncp: more\\n' >&2; exit 1 ;; esac
exec /bin/cp "$@"
""")
    out = kit.run()
    assert out.returncode == 0, out.stderr
    assert (f"install.sh: could not keep this installer in {kept(kit)}: cp: No space left on device"
            in out.stdout.splitlines())
    assert "cp: more" not in out.stdout + out.stderr
    assert _snapshot(kept(kit)) == before
    # The half-made copy is gone as well.
    assert [p.name for p in kept(kit).parent.iterdir()] == ["installer"]


def test_a_swap_that_fails_brings_the_former_installer_back(kit):
    assert kit.run().returncode == 0
    (kept(kit) / "build.txt").write_text("26a01a00\n")
    before = _snapshot(kept(kit))
    _write_stub(kit.stubs / "mv", """\
case "$*" in *"/installer.new "*) echo "mv: not now" >&2; exit 1 ;; esac
exec /bin/mv "$@"
""")
    out = kit.run()
    assert out.returncode == 0, out.stderr
    assert "mv: not now" in out.stdout
    assert _snapshot(kept(kit)) == before


def test_an_interrupted_swap_does_not_lose_the_former_installer(kit):
    # The computer went off between the two moves, and this time the copy fails.
    assert kit.run().returncode == 0
    before = _snapshot(kept(kit))
    kept(kit).rename(kept(kit).with_name("installer.old"))
    _write_stub(kit.stubs / "cp", """\
case "$*" in *installer.new*) exit 1 ;; esac
exec /bin/cp "$@"
""")
    assert kit.run().returncode == 0
    assert _snapshot(kept(kit)) == before


def test_a_uv_from_homebrew_is_found_without_path(kit):
    # An app started from the shortcut has only the system's short PATH: the installer it runs for
    # an update must not fetch a second uv.
    (kit.stubs / "uv").rename(kit.brew / "uv")
    out = kit.run()
    assert out.returncode == 0, out.stderr
    calls = kit.wait_for_start()
    assert kit.install_call in calls
    assert not any(c.startswith("curl") for c in calls), calls
    assert "uv is missing" not in out.stdout
    assert f'run "{kit.brew}/uv" tool update-shell' in out.stdout


def test_the_uv_of_the_official_installer_comes_before_homebrews(kit):
    kit.bin.mkdir(parents=True)
    (kit.stubs / "uv").rename(kit.bin / "uv")
    _write_stub(kit.brew / "uv", 'echo "brew uv" >> "$HOME/calls.log"\nexit 99\n')
    out = kit.run()
    assert out.returncode == 0, out.stderr
    assert "brew uv" not in kit.wait_for_start()


def test_install_sh_names_the_folders_of_homebrew():
    # Apple silicon, Intel, Linux. The kit replaces them, so only this test sees them.
    [line] = MORE_FOLDERS.findall(SCRIPT.read_text(encoding="utf-8"))
    assert line == "uv_more_folders='/opt/homebrew/bin /usr/local/bin /home/linuxbrew/.linuxbrew/bin'"


def test_uninstall_removes_the_kept_installer_and_no_backup(kit):
    assert kit.run().returncode == 0
    kit.wait_for_start()
    backup = kept(kit).parent / "backup"
    backup.mkdir()
    (backup / "manifest.json").write_text("{}")
    kept(kit).with_name("installer.new").mkdir()
    out = kit.run("--uninstall")
    assert out.returncode == 0, out.stderr
    assert f"install.sh: removed the kept installer {kept(kit)}" in out.stdout.splitlines()
    assert [p.name for p in kept(kit).parent.iterdir()] == ["backup"]
    assert (backup / "manifest.json").is_file()


def test_the_kept_installer_can_uninstall(kit):
    assert kit.run().returncode == 0
    kit.wait_for_start()
    out = kit.run("--uninstall", script=str(kept(kit) / "install.sh"), cwd=kept(kit))
    assert out.returncode == 0, out.stderr
    assert not kept(kit).exists() and not (kit.bin / "spine-app").exists()
    assert "stay; delete them yourself" in out.stdout.splitlines()[-1]
