# Installs, updates or uninstalls Dr.Thimble (Spine, Thalamus and Colliculus) on Windows from the
# unpacked zip: Spine's wheel next to this script goes into its own environment with uv, and a
# Start menu entry DrThimble starts Spine's app. The wheels of Thalamus and Colliculus next to it go
# into environments of their own as well, without an entry.
# Start it with a double-click on install.cmd (next to this file), which runs
#   powershell.exe -NoProfile -ExecutionPolicy Bypass -File install.ps1 [-Icon day|night | -Uninstall | -Help]
#
# This file must stay ASCII: Windows PowerShell 5.1 reads a script without BOM in the ANSI code
# page, so any other character would be garbled or break the parse.
#
# Arguments: no [CmdletBinding()] on purpose. In a script without it, PowerShell binds -Icon,
# -Uninstall and -Help (also by an unambiguous prefix, e.g. -Un), gives the first positional
# argument to -Icon (install.cmd night is install.cmd -Icon night) and puts every other one into
# $args, an unknown -Name as well. The checks below turn a wrong word for -Icon and anything in
# $args into exit code 2 with a message. With [CmdletBinding()] PowerShell would reject the latter
# itself, with its own message and exit code 1.
param([string]$Icon, [switch]$Uninstall, [switch]$Help)

$ErrorActionPreference = 'Stop'

# A missing uv is fetched in this version, so that every first install gets the same uv; an uv
# that is already there is used as it is, if it is new enough (Assert-UvVersion). install.sh names
# the same version.
$uvInstaller = 'https://astral.sh/uv/0.14.0/install.ps1'
# The oldest uv that works is 0.13.0. One before splits the value of -c at a space, so it cannot
# install from a folder with a space in its name; a much older one knows only pre-releases of
# Python 3.14, with which the install ends well but Thalamus and Colliculus do not run.
$uvMinMinor = 13
# The build of this zip (its local time, e.g. 26k26p07); build_zip.py fills it in. Dr.Thimble has
# no version of its own: each part has its releases, the zip is one build of all three.
$drthimbleBuild = '{build}'
$fullName = "Dr. Thaddeus C. Thimble's Marvellous Remembering Engine"

# $(...) around the build: "$name:" would read as a drive-qualified variable.
function Show-Usage {
    "Dr.Thimble build $($drthimbleBuild): installs Spine, Thalamus and Colliculus."
    ''
    @'
usage: install.cmd [-Icon day|night | -Uninstall | -Help]
   or: powershell.exe -NoProfile -ExecutionPolicy Bypass -File install.ps1 [-Icon day|night | -Uninstall | -Help]

Without an argument, installs Spine, Thalamus and Colliculus from the wheels next to this
script, or updates them: quits those that run, installs the wheels with uv (fetching uv first if
it is missing), makes the Start menu entry DrThimble (it opens Spine) and starts Spine once.
Thalamus and Colliculus run when they are switched on in Spine's settings, or by hand with
thal app --include <spine.toml> and colli app --include <spine.toml>; after that (or once the
switch has been on), thal app and colli app are enough.

  -Icon day|night  the icon of the Start menu entry: day is the light icon, night the painted
              logo. An app icon does not change with the system's mode, so pick one; an
              update keeps the one chosen last, without -Icon a first install takes day
  -Uninstall  quits Spine, Thalamus and Colliculus and removes them and the Start menu entry
              DrThimble with its icon; the instance folders with your data and uv itself stay
  -Help       shows this text
'@
}

function Say([string]$Message) {
    Write-Host "install.ps1: $Message"
}

function Die([string]$Message) {
    [Console]::Error.WriteLine("install.ps1: $Message")
    exit 1
}

function Exit-BadArguments([string]$Message) {
    [Console]::Error.WriteLine("install.ps1: $Message")
    [Console]::Error.Write((Show-Usage | Out-String))
    exit 2
}

# The instance folder of spine_app.instance.default_home: %LOCALAPPDATA%\spine; Thalamus and
# Colliculus put their own in the same place, %LOCALAPPDATA%\thalamus and ...\colliculus.
function Get-InstanceDir([string]$Name = 'spine') {
    $local = $env:LOCALAPPDATA
    if (-not $local) {
        $local = Join-Path $env:USERPROFILE 'AppData\Local'
    }
    Join-Path $local $Name
}

# The Start menu entry. 'Programs' is the user's Start menu programs folder; it follows a folder
# redirection (e.g. to a network share), which a path built from %APPDATA% would miss.
function Get-ShortcutPath {
    $programs = [Environment]::GetFolderPath('Programs')
    if (-not $programs) {
        Die 'cannot find the Start menu programs folder of this user'
    }
    Join-Path $programs 'DrThimble.lnk'
}

# The folder of the shortcut's icon, %LOCALAPPDATA%\drthimble: not an instance folder, but in the
# same place. The icon of the unpacked zip is copied there, so that the zip may be deleted.
function Get-IconDir {
    Get-InstanceDir 'drthimble'
}

# Runs a native program and aborts with its command line when its exit code is not 0:
# $ErrorActionPreference = 'Stop' does not look at the exit codes of native programs. Returns
# what the program writes to stdout; its stderr goes to the console untouched (never redirect
# it: under 5.1, 2>&1 or 2>$null turns every stderr line into an error record). A $Hint, when
# given, follows the failure as a line of its own: what to do about it.
function Invoke-Native([string]$Failure, [string]$FilePath, [string[]]$ArgumentList, [string]$Hint) {
    # Here the exit code alone decides. Should the host itself redirect stderr (e.g. when the
    # output of install.ps1 goes to a file), 5.1 makes error records of the program's stderr
    # even so, and with Stop the first progress line of uv would abort the script.
    $ErrorActionPreference = 'Continue'
    # PowerShell decodes the stdout of a native program with [Console]::OutputEncoding, by
    # default the OEM code page; uv writes UTF-8 into a pipe, and the path of a profile folder
    # whose name holds an umlaut would come back garbled.
    $savedEncoding = [Console]::OutputEncoding
    try {
        [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false
    } catch {
        # No console to set it on: the default decoding stays, which garbles only non-ASCII.
    }
    # Reset, so that a program that does not even start (with Continue only an error record)
    # cannot pass with the exit code of an earlier call.
    $global:LASTEXITCODE = $null
    try {
        $output = & $FilePath @ArgumentList
        $rc = $LASTEXITCODE
    } finally {
        try { [Console]::OutputEncoding = $savedEncoding } catch { }
    }
    if ($rc -ne 0) {
        $line = (@($FilePath) + $ArgumentList | ForEach-Object {
            if ($_ -match '\s') { '"' + $_ + '"' } else { $_ }
        }) -join ' '
        if ($null -eq $rc) {
            $reason = "$Failure (it did not start): $line"
        } else {
            $reason = "$Failure (rc $rc): $line"
        }
        if ($Hint) {
            [Console]::Error.WriteLine("install.ps1: $reason")
            Die $Hint
        }
        Die $reason
    }
    $output
}

# The one wheel of the part $Project (spine, thalamus or colliculus) next to this script, as a FileInfo,
# drthimble_$Project-*.whl, as its project is drthimble-$Project: exactly one must lie
# there, so that an update never installs a stale one by accident. -LiteralPath, because a
# folder name may hold [ or ], which -Path would read as a wildcard.
function Find-OneWheel([string]$Project) {
    $here = $PSScriptRoot
    $pattern = 'drthimble_' + $Project + '-*-py3-none-any.whl'
    # -Filter also matches 8.3 short names; -like checks the long name.
    $wheels = @(Get-ChildItem -LiteralPath $here -Filter $pattern -File |
        Where-Object { $_.Name -like $pattern })
    if ($wheels.Count -ne 1) {
        Die "found $($wheels.Count) wheels ($pattern) in $here, expected exactly one"
    }
    $wheels[0]
}

# $Project-constraints.txt next to this script: the versions the project locked (uv.lock), which
# build_zip.py exports into the zip; uv installs exactly those (-c), so that every install of one
# zip gets the same packages. Checked before anything changes, like the wheels.
function Get-Constraints([string]$Project) {
    $constraints = Join-Path $PSScriptRoot ($Project + '-constraints.txt')
    if (-not (Test-Path -LiteralPath $constraints -PathType Leaf)) {
        Die "$Project-constraints.txt is missing in $PSScriptRoot (extract the whole zip)"
    }
    $constraints
}

function Find-Wheel {
    Find-OneWheel 'spine'
}

function Find-ThalamusWheel {
    Find-OneWheel 'thalamus'
}

function Find-ColliculusWheel {
    Find-OneWheel 'colliculus'
}

# The icon of the Start menu entry, day or night: -Icon decides; without it, an update keeps the
# icon it has (the icon folder then holds drthimble-night.ico for the night one), else day.
function Resolve-IconChoice([string]$Choice) {
    if ($Choice) {
        return $Choice
    }
    if (Test-Path -LiteralPath (Join-Path (Get-IconDir) 'drthimble-night.ico') -PathType Leaf) {
        return 'night'
    }
    'day'
}

# The file name of the icon $Choice (day or night).
function Get-IconName([string]$Choice) {
    if ($Choice -eq 'night') { 'drthimble-night.ico' } else { 'drthimble.ico' }
}

# Dr.Thimble's icon $Choice next to this script, checked before anything changes, like the wheels.
function Find-Icon([string]$Choice) {
    $name = Get-IconName $Choice
    $icon = Join-Path $PSScriptRoot $name
    if (-not (Test-Path -LiteralPath $icon -PathType Leaf)) {
        Die "$name is missing in $PSScriptRoot (extract the whole zip)"
    }
    $icon
}

# The release only: the wheel carries the build as a local version (+26k26p07), which the
# greeting names already.
function Get-WheelVersion($Wheel) {
    $Wheel.Name -replace '^drthimble_(spine|thalamus|colliculus)-', '' -replace '-py3-none-any\.whl$', '' -replace '\+.*$', ''
}

function Assert-Git {
    if (-not (Get-Command git -CommandType Application -ErrorAction SilentlyContinue)) {
        [Console]::Error.WriteLine('install.ps1: git is missing. Install it with: winget install Git.Git')
        [Console]::Error.WriteLine('install.ps1: then run this script again.')
        exit 1
    }
}

# Where the official installer of uv puts uv.exe: $env:UV_INSTALL_DIR when set, else
# $env:XDG_BIN_HOME, else $env:XDG_DATA_HOME\..\bin, else %USERPROFILE%\.local\bin; older
# installers used %USERPROFILE%\.cargo\bin.
function Get-UvCandidates {
    $dirs = @()
    if ($env:UV_INSTALL_DIR) {
        $dirs += $env:UV_INSTALL_DIR
        $dirs += Join-Path $env:UV_INSTALL_DIR 'bin'
    }
    if ($env:XDG_BIN_HOME) {
        $dirs += $env:XDG_BIN_HOME
    }
    if ($env:XDG_DATA_HOME) {
        $dirs += Join-Path $env:XDG_DATA_HOME '..\bin'
    }
    $dirs += Join-Path $env:USERPROFILE '.local\bin'
    $dirs += Join-Path $env:USERPROFILE '.cargo\bin'
    $dirs | ForEach-Object { Join-Path $_ 'uv.exe' }
}

# The path of uv.exe in the folders of Get-UvCandidates, or $null.
function Find-UvInstalled {
    foreach ($candidate in Get-UvCandidates) {
        if (Test-Path -LiteralPath $candidate -PathType Leaf) {
            return $candidate
        }
    }
    return $null
}

# The path of the uv on PATH or where its official installer puts it, or $null.
function Find-Uv {
    $command = Get-Command uv -CommandType Application -ErrorAction SilentlyContinue |
        Select-Object -First 1
    if ($command) {
        return $command.Path
    }
    Find-UvInstalled
}

# Stops when the uv that was found is older than 0.$uvMinMinor.0. A version that cannot be read
# (or an uv that does not even start) does not hold the install up.
function Assert-UvVersion([string]$Uv) {
    # Continue for the reason given in Invoke-Native.
    $ErrorActionPreference = 'Continue'
    $old = $null
    try {
        # The first line like "uv 0.14.0 (abcdef123 2026-12-17)", without the rest.
        foreach ($line in @(& $Uv --version)) {
            if ($line -match '^uv[^0-9]*(([0-9]+)\.([0-9]+)[^ ]*)') {
                if ([int]$Matches[2] -eq 0 -and [int]$Matches[3] -lt $uvMinMinor) {
                    $old = $Matches[1]
                }
                break
            }
        }
    } catch { }
    if ($old) {
        Die "your uv is too old: $Uv is version $old, and 0.$uvMinMinor.0 or newer is needed. Nothing was changed. Update it with `"$Uv`" self update, or with the package manager it came from (e.g. winget upgrade astral-sh.uv), then run this script again"
    }
}

# Like Find-Uv, but fetches uv with its official installer when there is none, and checks the
# version of one that is there (Assert-UvVersion). That installer adds its folder to the user's
# PATH for later windows, not to this process, hence the lookup in its folders afterwards.
function Get-OrInstallUv {
    $uv = Find-Uv
    if ($uv) {
        Assert-UvVersion $uv
        return $uv
    }
    Say "uv is missing; fetching it with its official installer ($uvInstaller)"
    # In its own process, as uv documents it. TLS 1.2 is switched on in that process: older
    # .NET defaults offer only TLS 1.0/1.1, which astral.sh and GitHub refuse; setting it here
    # would not reach the child. A failed download or install shows in the check below, with a
    # clearer message, so the exit code is not checked. Continue for the reason given in
    # Invoke-Native; Out-Host keeps the installer's output out of this function's return value.
    & {
        $ErrorActionPreference = 'Continue'
        & powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12; irm $uvInstaller | iex" | Out-Host
    }
    $uv = Find-UvInstalled
    if (-not $uv) {
        Die 'uv could not be installed. Check the network or ask about a proxy, then run this script again.'
    }
    $uv
}

function Get-ToolBin([string]$Uv) {
    $bin = "$(Invoke-Native 'uv tool dir --bin failed' $Uv @('tool', 'dir', '--bin'))".Trim()
    if (-not $bin) {
        Die 'uv tool dir --bin printed no folder'
    }
    $bin
}

# Stops a running Spine before anything changes: an update must not swap the files of a running
# app (Windows would refuse to replace spine-app.exe anyway), and a Spine that does not stop
# leaves everything as it was. spine-app.exe is a GUI program (made by uv for gui-scripts): &
# would neither wait for it nor set $LASTEXITCODE, so Start-Process waits and hands back the
# exit code. The working folder is $bin, not this folder, which a running program would lock.
# rc 2 is spine-app's own answer (it did not stop, or the instance could not be read); any other
# rc means spine-app itself did not run, e.g. an installation whose environment is broken.
function Stop-RunningApp([string]$App, [string]$Bin, [string]$Uv) {
    if (-not (Test-Path -LiteralPath $App -PathType Leaf)) {
        return
    }
    $process = Start-Process -FilePath $App -ArgumentList '--quit' -WorkingDirectory $Bin -Wait -PassThru
    $rc = $process.ExitCode
    if ($rc -eq 2) {
        Die 'Spine did not stop, or its instance folder could not be read (spine-app --quit: rc 2); quit it with Quit (Beenden) and run this script again'
    }
    if ($rc -ne 0) {
        Die "could not run spine-app --quit (rc $rc). If Spine is not running, remove the broken installation with `"$Uv`" tool uninstall drthimble-spine and run this script again"
    }
}

# Stops the running companion app $Title (Thalamus or Colliculus) with its command $Command before
# its files are swapped (Windows would refuse to replace them while it runs); an install from before
# it came along has none. The program is a console program: Start-Process waits for it and hands
# back the exit code, with its window hidden instead of a console flashing up; its own message is
# hidden with it, so the one here says how to see it. Unlike Spine, one that does not stop holds
# nothing up: should it still hold its files, the install below fails with uv's message and the
# hint.
function Stop-Companion([string]$Title, [string]$Command, [string]$Bin) {
    $program = Join-Path $Bin ($Command + '.exe')
    if (-not (Test-Path -LiteralPath $program -PathType Leaf)) {
        return
    }
    try {
        $process = Start-Process -FilePath $program -ArgumentList 'app','--quit' -WorkingDirectory $Bin -Wait -PassThru -WindowStyle Hidden
    } catch {
        Say "could not run $Command app --quit ($($_.Exception.Message)); going on"
        return
    }
    if ($process.ExitCode -ne 0) {
        Say "$Title did not stop ($Command app --quit: rc $($process.ExitCode); run it in a terminal to see why, or quit $Title on its page); going on"
    }
}

# Makes or replaces the Start menu entry; WScript.Shell is the stock way to write a .lnk.
function New-Shortcut([string]$Path, [string]$App, [string]$Bin, [string]$Icon) {
    $shell = New-Object -ComObject WScript.Shell
    $shortcut = $shell.CreateShortcut($Path)
    $shortcut.TargetPath = $App
    $shortcut.WorkingDirectory = $Bin
    $shortcut.Description = "Dr.Thimble ($fullName): opens Spine in the browser"
    $shortcut.IconLocation = "$Icon,0"
    $shortcut.Save()
}

# The first line of every install and uninstall: what this is, and which build.
function Write-Greeting {
    Say "$fullName (Dr.Thimble build $drthimbleBuild)"
}

# Whether $Folder is on the PATH a new window gets: the user and machine PATH from the registry,
# where uv's installer and uv tool update-shell write it, which this process does not see.
function Test-OnPath([string]$Folder) {
    $want = $Folder.TrimEnd('\')
    foreach ($scope in 'Process', 'User', 'Machine') {
        $value = [Environment]::GetEnvironmentVariable('Path', $scope)
        if (-not $value) {
            continue
        }
        foreach ($entry in $value.Split(';')) {
            if ([Environment]::ExpandEnvironmentVariables($entry).TrimEnd('\') -ieq $want) {
                return $true
            }
        }
    }
    return $false
}

# Where the installer that ran last is kept, in Spine's instance: an update from within Spine that
# fails runs it to bring the former version back.
function Get-KeptInstallerDir {
    Join-Path (Get-InstanceDir) 'updates\installer'
}

# Whether this script lies in $Folder.
function Test-RunsFrom([string]$Folder) {
    [IO.Path]::GetFullPath($PSScriptRoot).TrimEnd('\') -ieq [IO.Path]::GetFullPath($Folder).TrimEnd('\')
}

# UTF-8 without BOM: under 5.1, Set-Content and Out-File write the ANSI code page, UTF-16 or a BOM.
function Write-Utf8([string]$Path, [string]$Text) {
    [IO.File]::WriteAllText($Path, $Text, (New-Object System.Text.UTF8Encoding $false))
}

# Writes path.txt into $Folder: the PATH of this run, with uv's folder before it when it is not on
# it. The app may run with another PATH, with which the kept installer would miss this uv and fetch
# a second one.
function Write-PathFile([string]$Folder, [string]$Uv) {
    $uvDir = [IO.Path]::GetDirectoryName($Uv).TrimEnd('\')
    $value = $env:PATH
    $entries = @($value.Split(';') | ForEach-Object { $_.TrimEnd('\') })
    if ($entries -notcontains $uvDir) {
        $value = $uvDir + ';' + $value
    }
    $path = Join-Path $Folder 'path.txt'
    Write-Utf8 ($path + '.new') ($value + "`n")
    Move-Item -LiteralPath ($path + '.new') -Destination $path -Force
}

# Keeps the files this script installed from ($Files: the wheels and constraints; the others by
# name, as the zip may have been unpacked right into Downloads), with build.txt and path.txt. The
# copy is made beside the former one and takes its place once it is whole. The install has worked
# by now, so a failure is one line with the reason, no more.
function Save-Installer([string]$Uv, [string[]]$Files) {
    $kept = Get-KeptInstallerDir
    $new = $kept + '.new'
    $old = $kept + '.old'
    try {
        $null = New-Item -ItemType Directory -Force -Path ([IO.Path]::GetDirectoryName($kept))
        if (Test-RunsFrom $kept) {
            Write-PathFile $kept $Uv
            return
        }
        # A former run that was cut off between the two moves below left only installer.old.
        if (-not (Test-Path -LiteralPath $kept) -and (Test-Path -LiteralPath $old)) {
            Move-Item -LiteralPath $old -Destination $kept
        }
        foreach ($path in $new, $old) {
            if (Test-Path -LiteralPath $path) {
                Remove-Item -LiteralPath $path -Recurse -Force
            }
        }
        $null = New-Item -ItemType Directory -Path $new
        foreach ($name in 'install.sh', 'install.ps1', 'install.cmd', 'README.txt', 'drthimble.icns', 'drthimble-night.icns', 'drthimble.ico', 'drthimble-night.ico') {
            $file = Join-Path $PSScriptRoot $name
            if (Test-Path -LiteralPath $file -PathType Leaf) {
                $Files += $file
            }
        }
        foreach ($file in $Files) {
            Copy-Item -LiteralPath $file -Destination $new
        }
        Write-Utf8 (Join-Path $new 'build.txt') ($drthimbleBuild + "`n")
        Write-PathFile $new $Uv
        if (Test-Path -LiteralPath $kept) {
            Move-Item -LiteralPath $kept -Destination $old
        }
        try {
            Move-Item -LiteralPath $new -Destination $kept
        } catch {
            if (Test-Path -LiteralPath $old) {
                Move-Item -LiteralPath $old -Destination $kept
            }
            throw
        }
        # What cannot be removed goes with the next install.
        if (Test-Path -LiteralPath $old) {
            Remove-Item -LiteralPath $old -Recurse -Force -ErrorAction SilentlyContinue
        }
    } catch {
        Say "could not keep this installer in $($kept): $($_.Exception.Message -replace '\s+', ' ')"
        if (Test-Path -LiteralPath $new) {
            Remove-Item -LiteralPath $new -Recurse -Force -ErrorAction SilentlyContinue
        }
    }
}

# Removes the kept installer, and nothing else of updates\: a backup there is the user's data.
# Not while this script runs from it: cmd.exe still reads install.cmd there.
function Remove-KeptInstaller {
    $kept = Get-KeptInstallerDir
    if (Test-RunsFrom $kept) {
        Say "the kept installer $kept stays, as this script runs from it; delete it yourself"
        return
    }
    try {
        foreach ($path in $kept, ($kept + '.new'), ($kept + '.old')) {
            if (Test-Path -LiteralPath $path) {
                Remove-Item -LiteralPath $path -Recurse -Force
                Say "removed the kept installer $path"
            }
        }
    } catch {
        Say "could not remove the kept installer $($kept): $($_.Exception.Message -replace '\s+', ' '); going on"
    }
}

function Install-DrThimble([string]$Choice) {
    Write-Greeting
    # Every check that can abort comes before anything changes.
    $wheel = Find-Wheel
    $version = Get-WheelVersion $wheel
    $thalamusWheel = Find-ThalamusWheel
    $thalamusVersion = Get-WheelVersion $thalamusWheel
    $colliculusWheel = Find-ColliculusWheel
    $colliculusVersion = Get-WheelVersion $colliculusWheel
    $constraints = Get-Constraints 'spine'
    $thalamusConstraints = Get-Constraints 'thalamus'
    $colliculusConstraints = Get-Constraints 'colliculus'
    $iconChoice = Resolve-IconChoice $Choice
    $icon = Find-Icon $iconChoice
    Assert-Git
    $lnk = Get-ShortcutPath
    $uv = Get-OrInstallUv
    $bin = Get-ToolBin $uv
    $app = Join-Path $bin 'spine-app.exe'
    Stop-RunningApp $app $bin $uv
    Stop-Companion 'Thalamus' 'thalamus' $bin
    Stop-Companion 'Colliculus' 'colli' $bin

    Say "installing Spine $version with uv"
    # A command of a run that outlived the app keeps files of the environment in use, which uv
    # cannot replace: spine-app --quit cancels a running command, but one of an app ended
    # otherwise (the Task Manager, a crash) may run on. A failed install may also leave the
    # environment half removed.
    $installHint = "If Windows reported a file in use, a run of Spine may still be going on: wait a few minutes (or sign out of Windows and in again) and run this script again; to update during a run, quit Spine first with Quit -> Cancel the run and quit (Beenden -> Lauf abbrechen und beenden). If it keeps failing, remove the installation with `"$uv`" tool uninstall drthimble-spine and run this script again; your data stay."
    # The same for the companion apps: one that did not quit (Stop-Companion goes on) keeps its
    # files in use.
    $thalamusHint = "If Windows reported a file in use, Thalamus may still be running: quit it on its page or with Stop (Stoppen) on the overview of Spine (or sign out of Windows and in again) and run this script again. If it keeps failing, remove its installation with `"$uv`" tool uninstall drthimble-thalamus and run this script again; your data stay."
    $colliculusHint = "If Windows reported a file in use, Colliculus may still be running: quit it on its page or with Stop (Stoppen) on the overview of Spine (or sign out of Windows and in again) and run this script again. If it keeps failing, remove its installation with `"$uv`" tool uninstall drthimble-colliculus and run this script again; your data stay."
    # The extra is appended outside a string: in PowerShell "$wheel[app]" would index $wheel.
    # --force also takes a rebuilt wheel of the version that is already installed. uv uses a
    # Python of its own (only-managed, fetched from GitHub once): otherwise it would take
    # whatever Python it finds first, which the wheel's requires-python may refuse. The variable
    # is set for these calls and restored, so that the app started below does not inherit it.
    # Everyone gets the one minor version the suite is tested on (uv takes its newest patch):
    # requires-python is only a floor, and a range would let uv pick the newest Python on a
    # fresh machine, for which a dependency may have no wheel yet. Thalamus and Colliculus go
    # into environments of their own, with the same Python; no Start menu entry and no start: each
    # runs when it is switched on in Spine's settings, or by hand (thal app --include
    # <spine.toml> once, then thal app; the same with colli). -c: the versions each part locked (Get-Constraints).
    $savedPreference = $env:UV_PYTHON_PREFERENCE
    $env:UV_PYTHON_PREFERENCE = 'only-managed'
    try {
        Invoke-Native "uv could not install $($wheel.FullName)" $uv @('tool', 'install', '--force', '--python', '3.14', '-c', $constraints, ($wheel.FullName + '[app]')) $installHint
        Say "installing Thalamus $thalamusVersion with uv"
        Invoke-Native "uv could not install $($thalamusWheel.FullName)" $uv @('tool', 'install', '--force', '--python', '3.14', '-c', $thalamusConstraints, $thalamusWheel.FullName) $thalamusHint
        Say "installing Colliculus $colliculusVersion with uv"
        Invoke-Native "uv could not install $($colliculusWheel.FullName)" $uv @('tool', 'install', '--force', '--python', '3.14', '-c', $colliculusConstraints, $colliculusWheel.FullName) $colliculusHint
    } finally {
        $env:UV_PYTHON_PREFERENCE = $savedPreference
    }
    # Only the chosen icon stays in the icon folder: Resolve-IconChoice reads the choice from it.
    $iconDir = Get-IconDir
    $iconCopy = Join-Path $iconDir (Get-IconName $iconChoice)
    $null = New-Item -ItemType Directory -Force -Path $iconDir
    foreach ($other in 'drthimble.ico', 'drthimble-night.ico') {
        $path = Join-Path $iconDir $other
        if ($path -ne $iconCopy -and (Test-Path -LiteralPath $path)) {
            Remove-Item -LiteralPath $path -Force
        }
    }
    Copy-Item -LiteralPath $icon -Destination $iconCopy -Force
    New-Shortcut $lnk $app $bin $iconCopy
    Save-Installer $uv @($wheel.FullName, $thalamusWheel.FullName, $colliculusWheel.FullName, $constraints, $thalamusConstraints, $colliculusConstraints)

    Say 'starting Spine'
    Start-Process -FilePath $app -WorkingDirectory $bin

    Say "Spine $version, Thalamus $thalamusVersion and Colliculus $colliculusVersion are installed: the commands spine, spine-app, thal and colli are in $bin"
    Say "shortcut: $lnk (start DrThimble from the Start menu; it opens Spine)"
    if ($iconChoice -eq 'night') {
        Say 'icon: night (the painted logo); install.cmd -Icon day switches to the light one'
    } else {
        Say 'icon: day; install.cmd -Icon night switches to the painted night logo'
    }
    Say "your data stay in the instance folder $(Get-InstanceDir)"
    if (-not (Test-OnPath $bin)) {
        Say "$bin is not on your PATH: to use spine, spine-app, thal and colli in a terminal, run `"$uv`" tool update-shell in a Command Prompt and open a new one"
    }
}

# Never installs uv: without uv there is no uv environment to remove.
function Uninstall-DrThimble {
    Write-Greeting
    $lnk = Get-ShortcutPath
    $uv = Find-Uv
    if ($uv) {
        $bin = Get-ToolBin $uv
        Stop-RunningApp (Join-Path $bin 'spine-app.exe') $bin $uv
        Stop-Companion 'Thalamus' 'thalamus' $bin
        Stop-Companion 'Colliculus' 'colli' $bin
        $tools = Invoke-Native 'uv tool list failed' $uv @('tool', 'list')
        if (@($tools) -match '^drthimble-spine ') {
            Invoke-Native 'uv could not uninstall drthimble-spine' $uv @('tool', 'uninstall', 'drthimble-spine') 'If Windows reported a file in use, a run of Spine may still be going on: wait a few minutes (or sign out of Windows and in again) and run this script again.'
            Say 'removed Spine'
        }
        if (@($tools) -match '^drthimble-thalamus ') {
            Invoke-Native 'uv could not uninstall drthimble-thalamus' $uv @('tool', 'uninstall', 'drthimble-thalamus') 'If Windows reported a file in use, Thalamus may still be running: quit it on its page or with Stop (Stoppen) on the overview of Spine (or sign out of Windows and in again) and run this script again.'
            Say 'removed Thalamus'
        }
        if (@($tools) -match '^drthimble-colliculus ') {
            Invoke-Native 'uv could not uninstall drthimble-colliculus' $uv @('tool', 'uninstall', 'drthimble-colliculus') 'If Windows reported a file in use, Colliculus may still be running: quit it on its page or with Stop (Stoppen) on the overview of Spine (or sign out of Windows and in again) and run this script again.'
            Say 'removed Colliculus'
        }
    }
    if (Test-Path -LiteralPath $lnk) {
        Remove-Item -LiteralPath $lnk -Force
        Say "removed the shortcut $lnk"
    }
    $iconDir = Get-IconDir
    if (Test-Path -LiteralPath $iconDir) {
        Remove-Item -LiteralPath $iconDir -Recurse -Force
        Say "removed the icon folder $iconDir"
    }
    Remove-KeptInstaller
    Say "the instance folders $(Get-InstanceDir), $(Get-InstanceDir 'thalamus') and $(Get-InstanceDir 'colliculus') stay; delete them yourself if you no longer need your data"
}

if ($args.Count -gt 0) {
    Exit-BadArguments "unknown argument: $($args -join ' ')"
}
if (@($Icon, $Uninstall, $Help | Where-Object { $_ }).Count -gt 1) {
    Exit-BadArguments 'expected at most one of -Icon, -Uninstall and -Help'
}
if ($PSBoundParameters.ContainsKey('Icon') -and $Icon -notin 'day', 'night') {
    Exit-BadArguments "-Icon takes day or night, not: $Icon"
}
if ($Help) {
    Show-Usage
    exit 0
}
try {
    if ($Uninstall) {
        Uninstall-DrThimble
    } else {
        Install-DrThimble $Icon.ToLowerInvariant()
    }
} catch {
    # An unexpected failure (Start-Process, the icon, the shortcut, a file that cannot be
    # removed): one line with the reason instead of a stack of PowerShell error records.
    Die $_.Exception.Message
}
exit 0
