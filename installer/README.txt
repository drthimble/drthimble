Dr.Thimble build {build}: Dr. Thaddeus C. Thimble's Marvellous Remembering Engine

This folder installs Spine {spine_version}, the local app (drthimble_spine-*.whl),
and Thalamus {thalamus_version} (drthimble_thalamus-*.whl) on your computer, with the
scripts that install both. spine-constraints.txt and thalamus-constraints.txt
hold the versions of the packages both were tested with; the scripts install
exactly those. Extract the zip first; the scripts need these files next to
them. The numbers after Spine and Thalamus are their releases; the
build {build} is the time this zip was made (year, month a-l, day, hour a-x for
0-23, minute) and is also part of both wheels' names.

Thalamus gives Claude Desktop and Claude Code access to your wikis and banks.
It is installed with Spine and runs when you switch on "Start Thalamus with
Spine" in Spine's settings, page "Data & instance" (then the card "Companion
apps" on Spine's overview and the entry Thalamus in Spine's sidebar open it),
or by hand in a terminal with
thalamus app --include <path of Spine's spine.toml>; after that (or once the
switch has been on), thalamus app is enough.

Once, before you start, install git:
  macOS:    xcode-select --install
  Windows:  winget install Git.Git
  Linux:    with your distribution's package manager

The installer needs the network: astral.sh (uv, if it is missing), GitHub
(a Python of uv's own, whatever Python the computer has) and PyPI (the
packages). If it cannot reach them, ask about a proxy.

macOS: open the Terminal, change into this folder (type cd and a space, drag
the folder onto the window, press Return) and run
  sh install.sh
A double-click does not work: it opens the script instead of running it.
Then start Dr.Thimble (~/Applications/DrThimble.app) from there, Launchpad
or Spotlight; it opens Spine.

Windows: double-click install.cmd. Then start DrThimble from the Start menu;
it opens Spine.

The shortcut gets the light day icon. For the painted night logo instead,
run sh install.sh --icon night (macOS) or install.cmd -Icon night in a
Command Prompt (Windows); day switches back. Updates keep the icon you chose.
If Windows says it protected your PC, click More info, then Run anyway.
If a company policy refuses to run the script, ask your IT.

Linux: in a terminal, in this folder, run sh install.sh. There is no
shortcut: start Spine with spine-app.

Update: extract the new zip and run the same script again. It updates Spine
and Thalamus; your data stay.

Uninstall, in this folder: on macOS and Linux run sh install.sh --uninstall
in a terminal, on Windows install.cmd -Uninstall in a Command Prompt. It
removes Spine, Thalamus and the shortcut Dr.Thimble (on Windows also
%LOCALAPPDATA%\drthimble, where the shortcut's icon lies). uv and its Python
stay. Your data stay in the instance folders of Spine and Thalamus; delete
them yourself if you no longer need them:
  macOS:    ~/Library/Application Support/spine and .../thalamus
  Windows:  %LOCALAPPDATA%\spine and %LOCALAPPDATA%\thalamus
  Linux:    ~/.local/share/spine and .../thalamus (or $XDG_DATA_HOME)

On Windows, Dr.Thimble was tried on Windows Server 2022 and 2025, not yet on
Windows 10 or 11.

Built from these commits (name them when you ask about this build):
  Spine      {spine_commit}
  Thalamus   {thalamus_commit}
  Dr.Thimble {drthimble_commit}
