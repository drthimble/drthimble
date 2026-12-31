# tests/test_install_windows.py
"""installer/install.ps1 and install.cmd, checked without Windows: the static tests guard
the Windows pitfalls the scripts must avoid (Windows PowerShell 5.1 reads a script without BOM
in the ANSI code page, indexes "$x[app]", aborts on redirected native stderr, does not stop on
native exit codes, and & neither waits for a GUI program nor sets its exit code). With pwsh on
PATH the script is also parsed and its argument check run; test_install_windows_run.py runs it for
real, on GitHub's Windows machines only."""
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PS1 = ROOT / "installer" / "install.ps1"
CMD = ROOT / "installer" / "install.cmd"
FULL_NAME = "Dr. Thaddeus C. Thimble's Marvellous Remembering Engine"
needs_pwsh = pytest.mark.skipif(shutil.which("pwsh") is None, reason="needs pwsh on PATH")


def _code_lines() -> list[str]:
    """The lines of install.ps1 without whole-line comments and without the here-string of the
    usage text (it is text, not code)."""
    lines, in_here_string = [], False
    for line in PS1.read_text(encoding="ascii").splitlines():
        if in_here_string:
            in_here_string = not line.startswith("'@")
            continue
        if line.rstrip().endswith("@'"):
            in_here_string = True
        if not line.lstrip().startswith("#"):
            lines.append(line)
    return lines


def _double_quoted_strings() -> list[str]:
    return [s for line in _code_lines() for s in re.findall(r'"[^"]*"', line)]


def test_ps1_and_cmd_are_ascii():
    for path in (PS1, CMD):
        path.read_bytes().decode("ascii")


def test_ps1_never_indexes_the_wheel_path():
    # In PowerShell "$wheel[app]" is the element app of $wheel, not the path followed by [app].
    offenders = [s for s in _double_quoted_strings() if re.search(r"\$\w+(\.\w+)*\[app\]", s)]
    assert offenders == []
    # The extra is appended outside a string, so the check above is not vacuous.
    assert "'[app]'" in PS1.read_text(encoding="ascii")


def test_ps1_never_follows_a_variable_with_a_colon_in_a_string():
    # "$name: text" is a parse error in PowerShell ($name: reads as a drive-qualified variable).
    offenders = [s for s in _double_quoted_strings() if re.search(r"\$\w+:(\s|\"|$)", s)]
    assert offenders == []


def test_ps1_declares_the_uninstall_switch_and_strict_errors():
    text = PS1.read_text(encoding="ascii")
    assert "[switch]$Uninstall" in text
    assert "$ErrorActionPreference = 'Stop'" in text


def test_ps1_rejects_extra_arguments_itself():
    # Without [CmdletBinding()] every argument the param block does not bind lands in $args,
    # also an unknown -Name; with it PowerShell would reject them itself, with exit code 1. The
    # first positional argument is bound to -Icon, whose own check refuses a wrong word.
    code = "\n".join(_code_lines())
    assert "CmdletBinding" not in code
    assert re.search(r"\$args\.Count -gt 0", code)
    assert "exit 2" in code


def test_ps1_checks_the_exit_code_of_every_native_call():
    # $ErrorActionPreference = 'Stop' ignores native exit codes: every call of a program held in
    # a variable goes through the one helper that checks $LASTEXITCODE. Only uv --version does
    # not: a failure there must not stop the install.
    code = "\n".join(_code_lines())
    assert re.findall(r"&\s*\$\w+.*", code) == ["& $FilePath @ArgumentList", "& $Uv --version)) {"]
    assert "$LASTEXITCODE" in code


def test_ps1_never_redirects_native_stderr():
    # Under 5.1, 2>&1 or 2>$null turns each stderr line of a native program into an error
    # record, and with Stop the first progress line of uv would abort the script.
    offenders = [line for line in _code_lines() if re.search(r"2>|\*>", line)]
    assert offenders == []


def test_ps1_quits_the_gui_program_with_start_process():
    # spine-app.exe is a GUI program: & would neither wait for it nor set $LASTEXITCODE.
    # The companion apps are console programs, quit the same way with their window hidden.
    quit_lines = [line for line in _code_lines() if "'--quit'" in line]
    assert len(quit_lines) == 2, quit_lines
    for line in quit_lines:
        assert "Start-Process" in line and "-Wait" in line and "-PassThru" in line, line
    [companion] = [line for line in quit_lines if "'app','--quit'" in line]
    assert "-WindowStyle Hidden" in companion, companion


def test_ps1_quits_every_companion_before_it_changes_anything():
    quits = ["Stop-Companion 'Thalamus' 'thalamus' $bin", "Stop-Companion 'Colliculus' 'colli' $bin"]
    for function, change in (("Install-DrThimble", "'tool', 'install'"),
                             ("Uninstall-DrThimble", "'tool', 'uninstall'")):
        body = _function_body(function)
        at = [body.index(line) for line in ("Stop-RunningApp ", *quits, change)]
        assert at == sorted(at), function
    # One that is not installed, or does not stop, holds nothing up.
    body = _function_body("Stop-Companion")
    assert "Join-Path $Bin ($Command + '.exe')" in body and "Test-Path -LiteralPath $program" in body
    assert "Die" not in body and body.count("going on") == 2
    # Its window is hidden and its own message with it, so ours says how to see it.
    assert ("did not stop ($Command app --quit: rc $($process.ExitCode); run it in a terminal to see "
            "why, or quit $Title on its page); going on") in body


def test_ps1_checks_the_uv_version_before_anything_changes():
    # As install.sh (test_an_old_uv_stops_before_anything_changes): only an uv that was already
    # there, and only for an install.
    get = _function_body("Get-OrInstallUv")
    assert get.index("$uv = Find-Uv\n") < get.index("Assert-UvVersion $uv") < get.index("return $uv")
    assert "Assert-UvVersion" not in _function_body("Uninstall-DrThimble")
    install = _function_body("Install-DrThimble")
    assert install.index("Get-OrInstallUv") < install.index("Stop-RunningApp ")
    # The same bound and the same words in both installers.
    sh = (PS1.parent / "install.sh").read_text(encoding="utf-8")
    ps1 = PS1.read_text(encoding="ascii")
    assert "\nuv_min_minor=13\n" in sh and "\n$uvMinMinor = 13\n" in ps1
    for words in ("your uv is too old: ", "or newer is needed. Nothing was changed. Update it with ",
                  "with the package manager it came from (e.g. ", "then run this script again"):
        assert words in sh and words in ps1, words


def test_ps1_enables_tls12_in_the_process_that_fetches_uv():
    # The official uv installer runs in its own powershell.exe: TLS 1.2 switched on in this
    # process would not reach it.
    assert "'https://astral.sh/uv/0.14.0/install.ps1'" in PS1.read_text(encoding="ascii")
    lines = [line for line in _code_lines() if "irm " in line]
    assert lines, "no irm call"
    for line in lines:
        assert "powershell.exe" in line and "Tls12" in line, line


def test_ps1_installs_with_a_python_of_uvs_own_matching_the_project():
    # A fresh machine may only have a Python older than requires-python, which uv would pick, or
    # none at all, where a range would let uv fetch a newer Python than the suite is tested on.
    # So one exact minor version, the floor of requires-python (build_zip.py checks that).
    code = "\n".join(_code_lines())
    # Every part gets the same one.
    pins = re.findall(r"'--python', '([^']*)'", code)
    assert len(pins) == 3 and len(set(pins)) == 1
    # Set around the installs only, and restored, so that the app started after them does not
    # inherit it.
    set_at = code.index("$env:UV_PYTHON_PREFERENCE = 'only-managed'")
    installs_at = [m.start() for m in re.finditer("'--python'", code)]
    restore_at = code.index("$env:UV_PYTHON_PREFERENCE = $savedPreference")
    assert set_at < min(installs_at) and max(installs_at) < restore_at
    assert restore_at < code.index("Start-Process -FilePath $app ")
    assert code.count("$env:UV_PYTHON_PREFERENCE = 'only-managed'") == 1


def test_ps1_quit_messages_tell_rc_2_from_a_spine_app_that_did_not_run():
    code = "\n".join(_code_lines())
    assert ("Die 'Spine did not stop, or its instance folder could not be read (spine-app "
            "--quit: rc 2); quit it with Quit (Beenden) and run this script again'") in code
    assert ('Die "could not run spine-app --quit (rc $rc). If Spine is not running, remove the '
            'broken installation with `"$Uv`" tool uninstall drthimble-spine and run this script again"'
            ) in code
    # Both callers hand uv over, so the message names it.
    assert len(re.findall(r"Stop-RunningApp .+ \$uv$", code, re.MULTILINE)) == 2


def test_ps1_failed_install_points_to_quit_and_uninstall():
    # A command of Spine that still runs (one that outlived an app ended in the Task Manager)
    # keeps a file of the environment in use, which uv cannot replace; a failed install may leave
    # the environment half removed. The message says the failure first, then what to do.
    code = "\n".join(_code_lines())
    installs = [line for line in _code_lines() if "@('tool', 'install'" in line]
    assert len(installs) == 3, installs
    [spine] = [line for line in installs if line.rstrip().endswith(" $installHint")]
    assert "$wheel.FullName + '[app]'" in spine, spine
    # Each with the versions its part locked (the constraints build_zip.py puts into the zip).
    assert "'-c', $constraints, ($wheel.FullName + '[app]')" in spine, spine
    for title in ("Thalamus", "Colliculus"):
        part = title.lower()
        [install] = [line for line in installs if line.rstrip().endswith(f" ${part}Hint")]
        assert f"'-c', ${part}Constraints, ${part}Wheel.FullName)" in install, install
        # The hint names this app, not Spine.
        companion_hint = re.search(rf'^\s*\${part}Hint = "(.*)"$', code, re.MULTILINE).group(1)
        assert f"{title} may still be running" in companion_hint
        assert (f'remove its installation with `"$uv`" tool uninstall drthimble-{part} and run this '
                'script again') in companion_hint
        assert "uninstall drthimble-spine" not in companion_hint
        assert "run of Spine" not in companion_hint
        # Both ways to quit it: on its own page, or with Stop on Spine's overview. The uninstall
        # says the same.
        quit_it = "quit it on its page or with Stop (Stoppen) on the overview of Spine"
        assert quit_it in companion_hint
        [uninstall] = [line for line in _code_lines()
                       if f"@('tool', 'uninstall', 'drthimble-{part}')" in line]
        assert quit_it in uninstall, uninstall
        assert f"'If Windows reported a file in use, {title} may still be running" in uninstall
    hint = re.search(r'^\s*\$installHint = "(.*)"$', code, re.MULTILINE).group(1)
    assert ("quit Spine first with Quit -> Cancel the run and quit "
            "(Beenden -> Lauf abbrechen und beenden)") in hint
    assert ('remove the installation with `"$uv`" tool uninstall drthimble-spine and run this script '
            'again') in hint
    # The same for the uninstall, which a file in use stops as well.
    [uninstall] = [line for line in _code_lines() if "@('tool', 'uninstall', 'drthimble-spine')" in line]
    assert "'If Windows reported a file in use, a run of Spine may still be going on" in uninstall
    helper = code[code.index("function Invoke-Native"):code.index("function Find-Wheel")]
    assert "[string]$Hint" in helper
    told, hinted = helper.index('WriteLine("install.ps1: $reason")'), helper.index("Die $Hint")
    assert told < hinted < helper.index("Die $reason")


def _function_body(name: str) -> str:
    """The code of the function name, up to the next function or the end of the script."""
    code = "\n".join(_code_lines())
    start = re.search(rf"^function {re.escape(name)}[ (]", code, re.MULTILINE).start()
    end = code.find("\nfunction ", start + 1)
    return code[start:] if end < 0 else code[start:end]


def test_ps1_makes_the_drthimble_shortcut_with_its_own_icon():
    # The icon lies next to the script in the zip; the shortcut points to a copy of it in
    # %LOCALAPPDATA%\drthimble, which outlives the unpacked zip.
    code = "\n".join(_code_lines())
    assert "'DrThimble.lnk'" in code
    assert "'drthimble.ico'" in code
    assert "'drthimble'" in code
    assert "spine.ico" not in PS1.read_text(encoding="ascii")
    assert "Spine.lnk" not in PS1.read_text(encoding="ascii")
    assert "function Get-AppIcon" not in code
    find_icon = _function_body("Find-Icon")
    assert "Join-Path $PSScriptRoot $name" in find_icon
    assert 'Die "$name is missing in $PSScriptRoot (extract the whole zip)"' in find_icon
    install = _function_body("Install-DrThimble")
    # Copied after the installs, then the shortcut points to the copy.
    made_at = install.index("New-Item -ItemType Directory -Force")
    copied_at = install.index("Copy-Item -LiteralPath $icon ")
    shortcut_at = install.index("New-Shortcut $lnk $app $bin $iconCopy")
    assert install.rindex("'--python'") < made_at < copied_at < shortcut_at
    assert "-Force" in install[copied_at:install.index("\n", copied_at)]
    shortcut = _function_body("New-Shortcut")
    assert ('$shortcut.Description = "Dr.Thimble ($fullName): opens Spine in the browser"'
            ) in shortcut


def test_ps1_icon_day_or_night_and_an_update_keeps_it():
    text = PS1.read_text(encoding="ascii")
    assert "param([string]$Icon, [switch]$Uninstall, [switch]$Help)" in text
    assert "$Icon -notin 'day', 'night'" in text
    names = _function_body("Get-IconName")
    assert "'drthimble-night.ico'" in names and "'drthimble.ico'" in names
    # Without -Icon, the icon folder tells which one the last install chose.
    choice = _function_body("Resolve-IconChoice")
    assert "Join-Path (Get-IconDir) 'drthimble-night.ico'" in choice
    install = _function_body("Install-DrThimble")
    # Only the chosen icon stays in the icon folder, so the choice is read back right.
    removed_at = install.index("Remove-Item -LiteralPath $path -Force")
    assert removed_at < install.index("Copy-Item -LiteralPath $icon ")
    assert "install.cmd -Icon night switches" in install
    assert "install.cmd -Icon day switches" in install


def test_ps1_checks_the_icon_before_anything_changes():
    install = _function_body("Install-DrThimble")
    assert install.index("$icon = Find-Icon") < install.index("Stop-RunningApp ")
    # Next to the wheel checks.
    for find in ("Find-ThalamusWheel", "Find-ColliculusWheel"):
        assert install.index(find) < install.index("$icon = Find-Icon")


def test_ps1_checks_the_constraints_before_anything_changes():
    install = _function_body("Install-DrThimble")
    assert (install.index("Find-ThalamusWheel")
            < install.index("$constraints = Get-Constraints 'spine'"))
    for part in ("thalamus", "colliculus"):
        assert (install.index(f"${part}Constraints = Get-Constraints '{part}'")
                < install.index("Stop-RunningApp "))
    body = _function_body("Get-Constraints")
    assert "Join-Path $PSScriptRoot ($Project + '-constraints.txt')" in body
    assert "Test-Path -LiteralPath $constraints -PathType Leaf" in body
    assert ('Die "$Project-constraints.txt is missing in $PSScriptRoot (extract the whole zip)"'
            ) in body


def test_ps1_uninstall_removes_the_icon_folder():
    uninstall = _function_body("Uninstall-DrThimble")
    assert "$iconDir = Get-IconDir" in uninstall
    assert "Remove-Item -LiteralPath $iconDir -Recurse -Force" in uninstall
    assert "Test-Path -LiteralPath $iconDir" in uninstall
    # It lies where the instance folders lie, in %LOCALAPPDATA%.
    assert "Get-InstanceDir 'drthimble'" in _function_body("Get-IconDir")


def test_ps1_keeps_the_installer_after_the_install_and_before_the_start():
    install = _function_body("Install-DrThimble")
    kept_at = install.index("Save-Installer $uv @(")
    assert install.index("New-Shortcut $lnk ") < kept_at < install.index("Start-Process -FilePath $app ")
    # The files it installed from, named one by one: never the whole folder.
    call = install[kept_at:install.index(")", kept_at)]
    for file in ("$wheel.FullName", "$thalamusWheel.FullName", "$colliculusWheel.FullName",
                 "$constraints", "$thalamusConstraints", "$colliculusConstraints"):
        assert file in call, file
    save = _function_body("Save-Installer")
    assert "Get-ChildItem" not in save
    for name in ("install.sh", "install.ps1", "install.cmd", "README.txt", "drthimble.icns",
                 "drthimble-night.icns", "drthimble.ico", "drthimble-night.ico"):
        assert f"'{name}'" in save, name


def test_ps1_swaps_the_kept_installer_only_when_the_copy_is_whole():
    save = _function_body("Save-Installer")
    steps = ["Copy-Item -LiteralPath $file -Destination $new", "'build.txt'", "Write-PathFile $new $Uv",
             "Move-Item -LiteralPath $kept -Destination $old",
             "Move-Item -LiteralPath $new -Destination $kept"]
    at = [save.index(step) for step in steps]
    assert at == sorted(at)
    # A second move that fails brings the former one back.
    assert "Move-Item -LiteralPath $old -Destination $kept" in save[at[-1]:]
    # Run from the kept folder itself, only path.txt is written, before anything is removed.
    assert save.index("Write-PathFile $kept $Uv") < save.index("Remove-Item")


def test_ps1_an_installer_that_cannot_be_kept_does_not_fail_the_install():
    save = _function_body("Save-Installer")
    assert 'Say "could not keep this installer in $($kept): ' in save
    assert "Die" not in save and "exit" not in save
    # Everything that can fail stands inside the try.
    assert save.index("try {") < save.index("New-Item") < save.rindex("} catch {")


def test_ps1_writes_the_kept_texts_as_utf8_without_bom():
    # Set-Content and Out-File of 5.1 write the ANSI code page, UTF-16 or a BOM.
    code = "\n".join(_code_lines())
    assert "[IO.File]::WriteAllText($Path, $Text, (New-Object System.Text.UTF8Encoding $false))" in (
        _function_body("Write-Utf8"))
    assert "Set-Content" not in code and "Out-File" not in code
    path_file = _function_body("Write-PathFile")
    assert "$env:PATH" in path_file and "$folder + ';' + $value" in path_file


def test_ps1_uninstall_removes_the_kept_installer_and_no_backup():
    uninstall = _function_body("Uninstall-DrThimble")
    assert uninstall.index("'drthimble-colliculus')") < uninstall.index("Remove-KeptInstaller")
    remove = _function_body("Remove-KeptInstaller")
    assert "$kept, ($kept + '.new'), ($kept + '.old')" in remove
    assert "Remove-Item -LiteralPath $path -Recurse -Force" in remove
    assert "backup" not in remove
    # Windows cannot remove the folder a running install.cmd is read from.
    assert "Test-RunsFrom $kept" in remove
    assert "'updates\\installer'" in _function_body("Get-KeptInstallerDir")


def test_ps1_greets_with_the_full_name():
    text = PS1.read_text(encoding="ascii")
    assert f'$fullName = "{FULL_NAME}"' in text
    assert "\n$drthimbleBuild = '{build}'\n" in text
    assert "{version}" not in text
    greeting = 'Say "$fullName (Dr.Thimble build $drthimbleBuild)"'
    assert greeting in _function_body("Write-Greeting")
    # The first line of an install and of an uninstall, before any check.
    for name in ("Install-DrThimble", "Uninstall-DrThimble"):
        first = _function_body(name).splitlines()[1].strip()
        assert first == "Write-Greeting", (name, first)
    # The usage text names Dr.Thimble and its build first.
    usage = _function_body("Show-Usage")
    assert '"Dr.Thimble build $($drthimbleBuild): installs Spine, Thalamus and Colliculus."' in usage


def test_ps1_wheel_version_is_the_release_only():
    # The wheels carry the build as a local version (drthimble_spine-2.0.0rc1+26k26p07-...); the messages
    # show the release only, the greeting names the build.
    body = _function_body("Get-WheelVersion")
    assert "-replace '\\+.*$', ''" in body
    assert body.index("-replace '-py3-none-any\\.whl$', ''") < body.index("-replace '\\+.*$', ''")


def test_cmd_names_drthimble():
    assert "Installs, updates or uninstalls Dr.Thimble (Spine, Thalamus and Colliculus)" in CMD.read_text(
        encoding="ascii")


def test_cmd_stops_when_the_ps1_is_not_next_to_it():
    # Opened from inside the zip, Windows extracts install.cmd alone to a temporary folder.
    text = CMD.read_text(encoding="ascii")
    check = text.index('if not exist "%~dp0install.ps1" (')
    block = text[check:text.index(")", check)]
    assert "extract the whole zip first" in block
    assert "pause" in block and "exit /b 1" in block
    assert check < text.index("powershell.exe")


def test_cmd_starts_the_ps1_with_bypass_and_passes_arguments():
    text = CMD.read_text(encoding="ascii")
    assert '-ExecutionPolicy Bypass -File "%~dp0install.ps1" %*' in text
    assert "pause" in text
    assert re.search(r"exit /b %\w+%", text)


@needs_pwsh
def test_ps1_parses():
    command = ("$errors = $null; "
               "[void][System.Management.Automation.Language.Parser]::ParseFile("
               "$env:DRTHIMBLE_PS1, [ref]$null, [ref]$errors); "
               "if ($errors) { $errors | ForEach-Object { $_.ToString() }; exit 1 }")
    out = subprocess.run(["pwsh", "-NoProfile", "-NonInteractive", "-Command", command],
                         env={**os.environ, "DRTHIMBLE_PS1": str(PS1)}, capture_output=True,
                         text=True, timeout=60, check=False)
    assert out.returncode == 0, out.stdout + out.stderr


@needs_pwsh
def test_ps1_argument_errors_and_help(tmp_path):
    # The argument check comes before anything else, so these runs touch nothing.
    def run(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run(["pwsh", "-NoProfile", "-NonInteractive", "-File", str(PS1),
                               *args], cwd=tmp_path, capture_output=True, text=True, timeout=60,
                              check=False)

    for args in (["-Bogus"], ["extra"], ["-Uninstall", "-Help"], ["-Icon", "dusk"],
                 ["-Icon", "night", "-Uninstall"]):
        out = run(*args)
        assert out.returncode == 2, (args, out.stdout, out.stderr)
        assert "install.ps1: " in out.stderr
    help_ = run("-Help")
    assert help_.returncode == 0, help_.stderr
    assert "-Uninstall" in help_.stdout
    assert "-Icon day|night" in help_.stdout


def test_both_installers_fetch_the_same_uv_version():
    import re
    sh = (PS1.parent / "install.sh").read_text(encoding="utf-8")
    pin = re.compile(r"https://astral\.sh/uv/(\d+\.\d+\.\d+)/install\.")
    assert pin.findall(sh) == pin.findall(PS1.read_text(encoding="ascii")) != []
