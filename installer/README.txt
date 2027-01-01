Dr.Thimble build {build}: Dr. Thaddeus C. Thimble's Marvellous Remembering Engine

This folder installs Spine {spine_version}, the local app (drthimble_spine-*.whl),
Thalamus {thalamus_version} (drthimble_thalamus-*.whl) and
Colliculus {colliculus_version} (drthimble_colliculus-*.whl) on your computer,
with the scripts that install them. spine-constraints.txt,
thalamus-constraints.txt and colliculus-constraints.txt hold the versions of the
packages each was tested with; the scripts install exactly those. Extract the
zip first; the scripts need these files next to them. The numbers after Spine, Thalamus and
Colliculus are their releases; the build {build} is the time this zip was made
(year, month a-l, day, hour a-x for 0-23, minute) and is also part of the
wheels' names.

Thalamus gives Claude Desktop and Claude Code access to your wikis and banks.
It is installed with Spine and runs when you switch on "Start Thalamus with
Spine" in Spine's settings, page "Data & instance" (then the card "Companion
apps" on Spine's overview and the entry Thalamus in Spine's sidebar open it),
or by hand in a terminal with
thal app --include <path of Spine's spine.toml>; after that (or once the
switch has been on), thal app is enough.

Colliculus finds the questions in your chats that are worth talking about; your
agent asks you. It is installed and switched on in the same way ("Start
Colliculus with Spine"), or started by hand with
colli app --include <path of Spine's spine.toml>, later colli app.

Once, before you start, install git:
  macOS:    xcode-select --install
  Windows:  winget install Git.Git
  Linux:    with your distribution's package manager

The installer needs the network: astral.sh (uv, if it is missing), GitHub
(a Python of uv's own, whatever Python the computer has) and PyPI (the
packages). If it cannot reach them, ask about a proxy. An uv that is already on
the computer must be 0.13.0 or newer; with an older one the installer stops and
says how to update it.

Once installed, Spine asks GitHub at most once a day whether there is a newer
version, when you open its overview. It sends nothing about you; "New versions"
in Spine's settings (Data & instance) switches it off.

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

Update: when a newer version is published, Spine's overview offers "Update
Dr.Thimble". It backs up your data, installs the new version and brings the
former one back when that does not work. The backup holds your keys and lies in
Spine's instance folder, updates/backup-<new build>. If the former version does
not come back by itself, open RESTORE.html there and run its command. The first
version with this button has to be installed by hand.

By hand, which makes no backup: extract the new zip and run the same script
again. It updates Spine,
Thalamus and Colliculus; your data stay. It quits all three and starts Spine;
Thalamus and Colliculus start again with Spine when they are switched on there,
one you started by hand you start again yourself.

Uninstall, in this folder: on macOS and Linux run sh install.sh --uninstall
in a terminal, on Windows install.cmd -Uninstall in a Command Prompt. It
removes Spine, Thalamus, Colliculus and the shortcut Dr.Thimble (on Windows
also %LOCALAPPDATA%\drthimble, where the shortcut's icon lies). uv and its
Python stay. Your data stay in the instance folders spine, thalamus and
colliculus; delete them yourself if you no longer need them. The backup of the
last update, with your keys, stays in spine/updates. The folders lie in
  macOS:    ~/Library/Application Support
  Windows:  %LOCALAPPDATA%
  Linux:    ~/.local/share (or $XDG_DATA_HOME)

On Windows, Dr.Thimble was tried on Windows Server 2022 and 2025, not yet on
Windows 10 or 11. Updating from Spine has run on Windows only in the automatic
tests on GitHub.

Built from these commits (name them when you ask about this build):
  Spine      {spine_commit}
  Thalamus   {thalamus_commit}
  Colliculus {colliculus_commit}
  Dr.Thimble {drthimble_commit}
