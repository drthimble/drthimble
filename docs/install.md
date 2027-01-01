# Installing, updating, uninstalling

The short way is in the [README](../README.md#install); here is every detail.

## Install

Users install Dr.Thimble from `DrThimble-<build>.zip`: download it from the
[latest release](https://github.com/drthimble/drthimble/releases/latest). It holds one folder,
`DrThimble-<build>/`, with the wheels of Spine, Thalamus and Colliculus, the versions of the
packages each of them locked (`spine-constraints.txt`, `thalamus-constraints.txt`,
`colliculus-constraints.txt`), `install.sh` with `drthimble.icns` and `drthimble-night.icns`
(macOS), `install.cmd` and `install.ps1` with `drthimble.ico` and `drthimble-night.ico` (Windows)
and a short `README.txt`. Extract the whole zip first.

Install git once (the wikis are git repositories); the scripts check for it but do not install
it:

```bash
xcode-select --install                      # macOS
winget install Git.Git                      # Windows
```

On Linux, install git with the distribution's package manager.

Then, in the extracted folder:

- **macOS:** in the Terminal, `sh install.sh`. A double-click opens the script instead of
  running it.
- **Linux:** in a terminal, `sh install.sh`.
- **Windows:** double-click `install.cmd`. If SmartScreen says it protected your PC, click
  *More info*, then *Run anyway*; if a company policy refuses scripts, ask your IT.

## What the script does

The script first names itself (the full name and the zip's build). It checks for git, fetches
[uv](https://docs.astral.sh/uv/) when it is missing (one that is there must be 0.13.0 or newer; with
an older one the script stops, before anything has changed, and says how to update it:
`uv self update`, or the package manager it came from), quits a running Spine (`spine-app --quit`),
Thalamus (`thal app --quit`) and Colliculus (`colli app --quit`), installs each wheel into an
environment of its own with a Python 3.14 that uv fetches and manages itself (it never uses a Python
the machine has installed) and exactly the package versions in its constraints file (every install
of one zip gets the same packages), makes the shortcut **Dr.Thimble** and starts Spine. From then
on, start Dr.Thimble with that shortcut; it opens Spine.

- **macOS:** the shortcut is `~/Applications/DrThimble.app` (shown as Dr.Thimble; also in
  Launchpad and Spotlight).
- **Windows:** the shortcut is the Start menu entry `DrThimble` (`DrThimble.lnk`). Its icon is
  copied to `%LOCALAPPDATA%\drthimble\` (`drthimble.ico` or `drthimble-night.ico`), so the
  extracted folder may be deleted.
- **Linux:** `install.sh` makes no shortcut; start Spine with `spine-app`.

## The icon

The shortcut's icon is the light day icon unless you ask for the painted night logo:
`sh install.sh --icon night` (macOS) or `install.cmd -Icon night` (Windows); `day` switches
back. An app icon does not change with the system's mode, so it is one or the other. An update
without the option keeps the icon chosen last (macOS reads it from the bundle's `Info.plist`,
Windows from the icon folder), and the script's last lines name the icon and how to switch.

## Starting Thalamus and Colliculus

Thalamus gets no shortcut and does not start: it runs when the switch **Start Thalamus with Spine**
is on (Spine's settings page **Data & instance**), or by hand with
`thal app --include <spine.toml>` (the path of `spine.toml` is on the card **Instance** of that
page); after that (or once the switch has been on), `thal app` is enough. The same holds for
Colliculus: the switch **Start Colliculus with Spine**, or `colli app --include <spine.toml>`. A
Thalamus or Colliculus that does not quit does not stop the script; it says so and goes on. A Spine
that does not quit stops it, before anything has changed. The commands `spine`, `spine-app`,
`thal` and `colli` land in uv's folder for tools; when that folder is not on your `PATH`, the
script says how to add it.

## Update

When a newer zip is published, Spine's overview offers **Update Dr.Thimble**. It backs
up your data, installs the new version and brings the former one back when that does not work:
[Updating with one click](https://github.com/drthimble/spine/blob/main/docs/update.md).
By hand, which makes **no backup** and is needed for the first version with the button: extract
the new zip and run its script the same way. It quits Spine (a run that is
going on ends with it), Thalamus and Colliculus, installs the new wheels over the old ones, makes
the shortcut again and starts Spine. Of the instance folders it writes only `updates/installer/`
in Spine's, a copy of itself for the way back. A Thalamus or
Colliculus you started by hand is not started again: only its switch in Spine starts it. If it
keeps failing, `uv tool uninstall drthimble-spine` (or `drthimble-thalamus` or
`drthimble-colliculus`, when the failing wheel is theirs) and run the script again.

## If an update fails

The former version usually comes back by itself. If it does not, open `RESTORE.html` in your browser
and run the command it shows in a terminal (Windows: a Command Prompt), with a network connection.
It lies in the folder of the backup, `updates/backup-<new build>/`, in Spine's instance folder:

- macOS: `~/Library/Application Support/spine/`
- Windows: `%LOCALAPPDATA%\spine\`
- Linux: `~/.local/share/spine/` (or `$XDG_DATA_HOME/spine/`)

The command installs the former version with its data and **replaces everything that came after the
backup**. The last resort: install the former zip from the
[releases page](https://github.com/drthimble/drthimble/releases) by hand; your data stay as they are
then, they are not put back to the backup. Details:
[Updating with one click](https://github.com/drthimble/spine/blob/main/docs/update.md#if-the-update-fails).

## Uninstall

Run `sh install.sh --uninstall` (macOS, Linux) or `install.cmd -Uninstall` in a Command
Prompt (Windows), in the extracted folder. It quits Spine, Thalamus and Colliculus and removes
their environments and the shortcut (on Windows also the folder `%LOCALAPPDATA%\drthimble` with
the shortcut's icon) and the kept installer. uv, its Python and the instance folders with your
data (next to each other: `spine`, `thalamus` and `colliculus`) stay; delete them yourself when
you no longer need them. The backup of the last update stays with them, in `spine/updates/`;
it holds your keys.

## Network

The scripts need astral.sh (for uv), GitHub (uv's Python, on the first install)
and PyPI (the packages); uv uses the proxy in `HTTPS_PROXY`. An offline zip does not exist yet.
Once installed, Spine asks GitHub at most once a day whether there is a newer zip, when you open
its overview; it sends nothing about you, and its settings switch it off (**New versions**). An
update from Spine downloads the zip from GitHub and needs what an install needs; a proxy set
only in macOS' network settings is not enough for uv.

## Windows

On Windows `spine-app` is a GUI program: it opens no console window and prints nothing in a
terminal; what a start reports is in Spine's log. Installing, updating and removing Dr.Thimble was
tried on Windows Server 2022 and 2025, not yet on Windows 10 or 11; updating from Spine has run there
only in the automatic tests on GitHub.
