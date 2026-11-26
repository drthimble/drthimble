"""build_zip.py: assemble() against small fake wheels, main() against a missing uv and a stub uv
(a sh script that writes fake wheels), so no test runs the real build."""
import importlib.util
import os
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("build_zip", ROOT / "build_zip.py")
build_zip = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build_zip)

VERSION = "0.2.0"
FOLDER = f"DrThimble-{VERSION}"
ZIP = f"{FOLDER}.zip"
WHEEL = "spine-0.1.0-py3-none-any.whl"
THALAMUS_WHEEL = "thalamus-0.3.0-py3-none-any.whl"
TEXTS = ["install.sh", "install.ps1", "install.cmd", "README.txt"]
ICONS = ["drthimble.icns", "drthimble.ico"]
FILES = {WHEEL, THALAMUS_WHEEL, *TEXTS, *ICONS}
PLACEHOLDERS = ["{version}", "{spine_version}", "{thalamus_version}"]
posix_only = pytest.mark.skipif(os.name == "nt", reason="the stub uv is a sh script")


def _fake_wheel(folder: Path, name: str = WHEEL) -> Path:
    wheel = folder / name
    wheel.write_bytes(b"PK\x03\x04 not a real wheel \r\n\x00\xff")
    return wheel


def _assemble(tmp_path: Path, thalamus: str = THALAMUS_WHEEL) -> zipfile.ZipFile:
    out = tmp_path / "out"
    out.mkdir()
    path = build_zip.assemble(VERSION, _fake_wheel(tmp_path), _fake_wheel(tmp_path, thalamus),
                              out)
    assert path == out / ZIP
    return zipfile.ZipFile(path)


def _filled(data: bytes) -> bytes:
    """data with the placeholders replaced as _assemble() has them replaced."""
    for placeholder, value in (("{version}", VERSION), ("{spine_version}", "0.1.0"),
                               ("{thalamus_version}", "0.3.0")):
        data = data.replace(placeholder.encode(), value.encode())
    return data


def _checkout(folder: Path, name: str, requires: str | None = ">=3.14") -> Path:
    """A folder with the pyproject.toml of a checkout of the project name, with requires-python
    = requires (none when None)."""
    folder.mkdir()
    line = "" if requires is None else f'requires-python = "{requires}"\n'
    (folder / "pyproject.toml").write_text(
        f'[project]\nname = "{name}"\nversion = "0.1.0"\n{line}\n'
        f'[project.scripts]\n{name} = "{name}.cli:main"\n', encoding="utf-8")
    return folder


def _checkouts(tmp_path: Path, **requires: str | None) -> tuple[Path, Path]:
    """A Spine and a Thalamus checkout in tmp_path (folders one/ and two/, so that no path names
    either project), each with requires-python >=3.14 unless requires names another (spine=…,
    thalamus=…)."""
    return (_checkout(tmp_path / "one", "spine", requires.get("spine", ">=3.14")),
            _checkout(tmp_path / "two", "thalamus", requires.get("thalamus", ">=3.14")))


@pytest.fixture
def uv_calls(monkeypatch):
    """Records every subprocess.run of build_zip (the uv builds) instead of running it."""
    calls = []

    def run(*args, **kwargs):
        calls.append(args)
        raise AssertionError("uv must not be called")

    monkeypatch.setattr(build_zip.subprocess, "run", run)
    return calls


def test_zip_holds_the_wheels_the_scripts_and_the_icons(tmp_path):
    with _assemble(tmp_path) as z:
        names = z.namelist()
        assert names[0] == f"{FOLDER}/"
        assert sorted(names[1:]) == sorted(f"{FOLDER}/{f}" for f in FILES)
        assert z.read(f"{FOLDER}/{WHEEL}") == (tmp_path / WHEEL).read_bytes()
        assert z.read(f"{FOLDER}/{THALAMUS_WHEEL}") == (tmp_path / THALAMUS_WHEEL).read_bytes()
        assert z.getinfo(f"{FOLDER}/install.ps1").compress_type == zipfile.ZIP_DEFLATED
        # The bundle's icons, byte for byte.
        for name in ICONS:
            assert z.read(f"{FOLDER}/{name}") == (build_zip.INSTALLER / name).read_bytes()
        assert z.read(f"{FOLDER}/drthimble.icns").startswith(b"icns")


def test_an_existing_zip_is_replaced(tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    (out / ZIP).write_bytes(b"stale")
    path = build_zip.assemble(VERSION, _fake_wheel(tmp_path),
                              _fake_wheel(tmp_path, THALAMUS_WHEEL), out)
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
        for name in (WHEEL, THALAMUS_WHEEL, *ICONS):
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


def test_readme_names_all_three_versions(tmp_path):
    with _assemble(tmp_path) as z:
        readme = z.read(f"{FOLDER}/README.txt").decode("utf-8")
    assert readme.startswith(f"Dr.Thimble {VERSION}: "
                             "Dr. Thaddeus C. Thimble's Marvellous Remembering Engine\n")
    assert "Spine 0.1.0" in readme
    assert "Thalamus 0.3.0" in readme
    assert WHEEL in readme
    assert THALAMUS_WHEEL in readme


def test_no_placeholder_is_left_in_the_zip(tmp_path):
    with _assemble(tmp_path) as z:
        for name in TEXTS:
            data = z.read(f"{FOLDER}/{name}").decode("utf-8")
            for placeholder in PLACEHOLDERS:
                assert placeholder not in data, (name, placeholder)


def test_install_scripts_get_drthimbles_version(tmp_path):
    with _assemble(tmp_path) as z:
        sh = z.read(f"{FOLDER}/install.sh").decode("utf-8")
        ps1 = z.read(f"{FOLDER}/install.ps1").decode("ascii")
    assert f"\ndrthimble_version='{VERSION}'\n" in sh
    assert f"\r\n$drthimbleVersion = '{VERSION}'\r\n" in ps1


@pytest.mark.parametrize("name", ["other-1.0-py3-none-any.whl",
                                  "spine-1.0-cp311-cp311-macosx_14_0_arm64.whl",
                                  "spine-1.0-py3-none-any.whl.part"])
def test_wheel_name_must_match(tmp_path, name):
    out = tmp_path / "out"
    with pytest.raises(ValueError, match="spine wheel"):
        build_zip.assemble(VERSION, _fake_wheel(tmp_path, name),
                           _fake_wheel(tmp_path, THALAMUS_WHEEL), out)
    # Nothing written, not even the folder.
    assert not out.exists()


@pytest.mark.parametrize("name", [WHEEL, "thalamus-1.0-cp314-cp314-macosx_14_0_arm64.whl",
                                  "knowledge_proxy-1.0-py3-none-any.whl"])
def test_thalamus_wheel_name_must_match(tmp_path, name):
    out = tmp_path / "out"
    (tmp_path / "t").mkdir()
    with pytest.raises(ValueError, match="thalamus wheel"):
        build_zip.assemble(VERSION, _fake_wheel(tmp_path), _fake_wheel(tmp_path / "t", name),
                           out)
    assert not out.exists()


def test_assemble_creates_the_out_folder(tmp_path):
    out = tmp_path / "a" / "b"
    path = build_zip.assemble(VERSION, _fake_wheel(tmp_path),
                              _fake_wheel(tmp_path, THALAMUS_WHEEL), out)
    assert path == out / ZIP


def test_build_reports_a_missing_uv(tmp_path, monkeypatch, capsys):
    empty = tmp_path / "empty"
    empty.mkdir()
    monkeypatch.setenv("PATH", str(empty))
    spine, thalamus = _checkouts(tmp_path)
    assert build_zip.main(["--spine", str(spine), "--thalamus", str(thalamus),
                           "--out-dir", str(tmp_path / "out")]) == 2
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
    _stub_uv(tmp_path / "stubs", "echo 'build backend failed' >&2\nexit 1\n")
    monkeypatch.setenv("PATH", f"{tmp_path / 'stubs'}:/usr/bin:/bin")
    spine, thalamus = _checkouts(tmp_path)
    assert build_zip.main(["--spine", str(spine), "--thalamus", str(thalamus),
                           "--out-dir", str(tmp_path / "out")]) == 2
    captured = capsys.readouterr()
    assert "uv build" in captured.err
    assert captured.out == ""
    assert not (tmp_path / "out").exists()


# The stub logs its working folder and arguments (one line per call) and writes an sdist and the
# given wheels into the folder after --out-dir: $SPINE_WHEELS when it runs in $SPINE,
# $THALAMUS_WHEELS when it runs in $THALAMUS, else $WHEELS.
_WRITE_WHEELS = """\
printf '%s|%s\\n' "$PWD" "$*" >> "$LOG"
wheels=$WHEELS
if [ "$PWD" = "$SPINE" ]; then wheels=$SPINE_WHEELS; fi
if [ "$PWD" = "$THALAMUS" ]; then wheels=$THALAMUS_WHEELS; fi
while [ "$1" != --out-dir ]; do shift; done
touch "$2/project-0.1.0.tar.gz"
for name in $wheels; do printf "wheel of $name" > "$2/$name"; done
"""


def _use_stub(tmp_path: Path, monkeypatch, spine: Path, thalamus: Path,
              spine_wheels: str = WHEEL) -> Path:
    """Puts the stub uv first on PATH, building spine_wheels in spine and THALAMUS_WHEEL in
    thalamus; returns its log."""
    _stub_uv(tmp_path / "stubs", _WRITE_WHEELS)
    monkeypatch.setenv("PATH", f"{tmp_path / 'stubs'}:/usr/bin:/bin")
    monkeypatch.setenv("LOG", str(tmp_path / "uv.log"))
    monkeypatch.setenv("WHEELS", "")
    monkeypatch.setenv("SPINE", str(spine.resolve()))
    monkeypatch.setenv("SPINE_WHEELS", spine_wheels)
    monkeypatch.setenv("THALAMUS", str(thalamus.resolve()))
    monkeypatch.setenv("THALAMUS_WHEELS", THALAMUS_WHEEL)
    return tmp_path / "uv.log"


@posix_only
def test_main_builds_both_checkouts(tmp_path, monkeypatch, capsys):
    real_root = build_zip.ROOT
    # The zip's version is the one in ROOT's pyproject.toml (one no other test uses).
    root = tmp_path / "root"
    root.mkdir()
    (root / "pyproject.toml").write_text('[project]\nname = "drthimble"\nversion = "0.9.1"\n',
                                         encoding="utf-8")
    monkeypatch.setattr(build_zip, "ROOT", root)
    spine = _checkout(tmp_path / "spine checkout", "spine").resolve()
    thalamus = _checkout(tmp_path / "thalamus checkout", "thalamus").resolve()
    log = _use_stub(tmp_path, monkeypatch, spine, thalamus)
    monkeypatch.chdir(tmp_path)
    out = tmp_path / "out dir"
    # Relative paths are taken from the folder the script is started in.
    assert build_zip.main(["--spine", "spine checkout", "--thalamus", "thalamus checkout",
                           "--out-dir", str(out)]) == 0
    assert capsys.readouterr().out == f"{out / 'DrThimble-0.9.1.zip'}\n"
    assert sorted(p.name for p in out.iterdir()) == ["DrThimble-0.9.1.zip"]
    calls = [line.split("|", 1) for line in log.read_text(encoding="utf-8").splitlines()]
    cwds = sorted(cwd for cwd, _ in calls)
    assert cwds == sorted([str(spine), str(thalamus)])
    assert str(real_root) not in cwds
    # Not --wheel: uv builds the wheel from the sdist, never from the tree (a stale build/lib).
    for _, args in calls:
        assert args.split()[:2] == ["build", "--out-dir"]
    with zipfile.ZipFile(out / "DrThimble-0.9.1.zip") as z:
        assert z.read(f"DrThimble-0.9.1/{WHEEL}") == f"wheel of {WHEEL}".encode()
        assert z.read(f"DrThimble-0.9.1/{THALAMUS_WHEEL}") == f"wheel of {THALAMUS_WHEEL}".encode()


@posix_only
def test_a_wheel_of_the_wrong_kind_stops_before_the_out_folder(tmp_path, monkeypatch, capsys):
    spine, thalamus = _checkouts(tmp_path)
    _use_stub(tmp_path, monkeypatch, spine, thalamus,
              spine_wheels="spine-0.1.0-cp314-cp314-macosx_14_0_arm64.whl")
    assert build_zip.main(["--spine", str(spine), "--thalamus", str(thalamus),
                           "--out-dir", str(tmp_path / "out")]) == 2
    captured = capsys.readouterr()
    assert "spine wheel" in captured.err
    assert len(captured.err.splitlines()) == 1
    assert captured.out == ""
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("missing", ["--spine", "--thalamus"])
def test_spine_and_thalamus_are_required(tmp_path, capsys, uv_calls, missing):
    args = {"--spine": str(tmp_path / "s"), "--thalamus": str(tmp_path / "t")}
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


@pytest.mark.parametrize("which", ["spine", "thalamus"])
@pytest.mark.parametrize("kind", ["missing", "a file", "no pyproject", "another project"])
def test_path_must_be_a_checkout_of_its_project(tmp_path, capsys, uv_calls, which, kind):
    spine, thalamus = _checkouts(tmp_path)
    path = tmp_path / "checkout"
    if kind == "a file":
        path.write_text(f'[project]\nname = "{which}"\n', encoding="utf-8")
    elif kind == "no pyproject":
        path.mkdir()
    elif kind == "another project":
        # The other one of the two: a Thalamus checkout given as --spine, and vice versa.
        _checkout(path, "thalamus" if which == "spine" else "spine")
    paths = {"spine": spine, "thalamus": thalamus, which: path}
    assert build_zip.main(["--spine", str(paths["spine"]), "--thalamus", str(paths["thalamus"]),
                           "--out-dir", str(tmp_path / "out")]) == 2
    captured = capsys.readouterr()
    assert str(path) in captured.err
    assert f'name = "{which}"' in captured.err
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


@pytest.mark.parametrize("which", ["spine", "thalamus"])
@pytest.mark.parametrize("requires", [">=3.15", ">=3.13", None])
def test_a_floor_other_than_the_pin_stops_before_building(tmp_path, capsys, uv_calls, which,
                                                          requires):
    spine, thalamus = _checkouts(tmp_path, **{which: requires})
    assert build_zip.main(["--spine", str(spine), "--thalamus", str(thalamus),
                           "--out-dir", str(tmp_path / "out")]) == 2
    err = capsys.readouterr().err
    assert len(err.splitlines()) == 1
    assert {"spine": "Spine", "thalamus": "Thalamus"}[which] in err
    assert "requires-python" in err
    if requires is not None:
        assert requires in err
    assert "3.14" in err
    assert uv_calls == []
    assert not (tmp_path / "out").exists()


def test_installer_pin_is_314():
    assert build_zip.installer_pin() == "3.14"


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
    spine, thalamus = _checkouts(tmp_path)
    assert build_zip.main(["--spine", str(spine), "--thalamus", str(thalamus),
                           "--out-dir", str(tmp_path / "out")]) == 2
    err = capsys.readouterr().err
    assert len(err.splitlines()) == 1
    assert "install.sh pins 3.15" in err and "install.ps1 pins 3.14" in err
    assert uv_calls == []
    assert not (tmp_path / "out").exists()


def test_read_version(tmp_path):
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text(f"[project]\nname = 'drthimble'\nversion = '{VERSION}'  # ours\n",
                         encoding="utf-8")
    assert build_zip.read_version(pyproject) == VERSION


@pytest.mark.parametrize("text", ['[project]\nname = "drthimble"\n',
                                  '[project]\nname = "x"\n\n[tool.x]\nversion = "1.0"\n',
                                  '[project]\nversion = "1.0\'\n',
                                  '[project]\nversion = "1 0"\n'])
def test_read_version_without_one_is_an_error(tmp_path, text):
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text(text, encoding="utf-8")
    with pytest.raises(ValueError, match="version"):
        build_zip.read_version(pyproject)


def test_a_root_without_a_version_stops_before_building(tmp_path, monkeypatch, capsys,
                                                        uv_calls):
    root = tmp_path / "root"
    root.mkdir()
    (root / "pyproject.toml").write_text('[project]\nname = "drthimble"\n', encoding="utf-8")
    monkeypatch.setattr(build_zip, "ROOT", root)
    spine, thalamus = _checkouts(tmp_path)
    assert build_zip.main(["--spine", str(spine), "--thalamus", str(thalamus),
                           "--out-dir", str(tmp_path / "out")]) == 2
    err = capsys.readouterr().err
    assert len(err.splitlines()) == 1
    assert "version" in err
    assert uv_calls == []
    assert not (tmp_path / "out").exists()


@posix_only
@pytest.mark.parametrize("wheels", ["", f"{WHEEL} spine-0.2.0-py3-none-any.whl"])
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
    monkeypatch.setenv("THALAMUS", str(project))
    monkeypatch.setenv("THALAMUS_WHEELS", THALAMUS_WHEEL)
    out = tmp_path / "out"
    out.mkdir()
    assert build_zip.build_wheel(out, project) == out / THALAMUS_WHEEL
    cwd, args = (tmp_path / "uv.log").read_text(encoding="utf-8").strip().split("|", 1)
    assert cwd == str(project)
    assert args == f"build --out-dir {out}"


def test_main_rejects_unknown_arguments(capsys):
    with pytest.raises(SystemExit) as exc:
        build_zip.main(["--spine", "x", "--thalamus", "y", "--bogus"])
    assert exc.value.code == 2
    assert "--bogus" in capsys.readouterr().err


@pytest.mark.skipif(not Path("/usr/bin/python3").exists(), reason="needs /usr/bin/python3")
def test_the_script_runs_under_the_system_python():
    # On a Mac, python3 may be /usr/bin/python3, which is 3.9: PEP 604 annotations would fail at
    # import there, and there is no tomllib.
    out = subprocess.run(["/usr/bin/python3", "-I", str(ROOT / "build_zip.py"), "--help"],
                         capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    assert "--out-dir" in out.stdout
    assert "--spine" in out.stdout
    assert "--thalamus" in out.stdout
