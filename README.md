# <img src="icon/drthimble-day.svg" alt="" width="72" align="absmiddle"> Dr.Thimble

**A long-term memory for your AI chats, on your own computer.** Dr.Thimble installs three programs
with one script: [Spine](https://github.com/drthimble/spine) collects your chats from ChatGPT,
Claude and other AI tools, [Thalamus](https://github.com/drthimble/thalamus) lets your AI
clients look things up in them, and [Colliculus](https://github.com/drthimble/colliculus) finds the
questions in them worth talking about. No Python setup needed.

[![How Dr. Thimble remembers: you chat, Spine collects, two memories keep it, Thalamus is the gate, your agents answer, and Colliculus finds what you left open](docs/graphic-recording/how-dr-thimble-remembers.png)](docs/graphic-recording/how-dr-thimble-remembers.png)

<details>
<summary><b>See it run:</b> approve a chat for a shared wiki, confirm an edit Spine proposes, and read the topic page it writes</summary>
<br>
<a href="https://github.com/drthimble/spine/blob/main/docs/spine-tour.md"><img src="https://raw.githubusercontent.com/drthimble/spine/main/docs/images/spine-tour.gif" alt="A tour of Spine's app: approve a chat for a shared wiki, confirm an edit Spine proposes, and the topic page it writes"></a>

Too fast? [The same tour, step by step](https://github.com/drthimble/spine/blob/main/docs/spine-tour.md).
</details>

In full: Dr. Thaddeus C. Thimble's Marvellous Remembering Engine. It runs on macOS and Windows,
and on Linux without a shortcut.

- **Why.** For anyone who wants them without setting up Python, uv and package versions: the
  installer fetches uv and a Python of its own, installs each with exactly the package versions it
  locked, and makes the shortcut **Dr.Thimble**. Spine updates all
  three with one click, and `--uninstall` removes the programs again.

This repository holds no program of its own: it holds the installers, the icon and the script
that builds the zip users install from.

- **Users:** download the zip of the
  [latest release](https://github.com/drthimble/drthimble/releases/latest), extract it, run
  `sh install.sh` (macOS, Linux) or double-click `install.cmd` (Windows), then start **Dr.Thimble**.
  See [Install](#install).
- **All models on one Mac:** [the setup, step by step](docs/example-mac.md), on a Mac mini M4 Pro
  with 64 GB: LLM, embedding server, reranker and Hindsight, with the times they take.
- **Maintainers:** `python3 build_zip.py --spine PATH --thalamus PATH --colliculus PATH`
  builds the zip. See [Documentation](#documentation) and [Development](#development).

## Spine, Thalamus, Colliculus and Dr.Thimble

[Spine](https://github.com/drthimble/spine) collects your chats with AI tools and writes them
into Hindsight banks and git wikis; [Thalamus](https://github.com/drthimble/thalamus) is the MCP
server that lets your agents read them, with a token and rights per agent;
[Colliculus](https://github.com/drthimble/colliculus) finds the questions in them that are worth
talking about, and your agent asks you; [Dr.Thimble](https://github.com/drthimble/drthimble)
installs all three together. Spine and Thalamus run on their own as well: Spine without Thalamus,
Thalamus alone (also in a container), Spine's core as a CLI without the app. Which wikis and banks
to set up: [a recommended memory setup](#a-recommended-memory-setup).

Spine and Thalamus read the same connection blocks; Colliculus reads Spine's home wiki and its
language model. Spine can start the other two, and each of them can start Spine.

## What you need besides

These are programs of their own and not included. You run them yourself or use a hosted one, and
enter the address. Each is optional; an LLM is enough to start with.

| | For | Without it |
|---|---|---|
| **An LLM** (any OpenAI-compatible server) | Spine's summaries, tags and wikis, and Colliculus' questions | Spine still collects the chats and passes them on to Hindsight, without tags and wikis; Colliculus finds nothing |
| **[Hindsight](https://github.com/hindsightai/hindsight)**, a memory server | the memory banks | you use the wikis alone |
| **An embedding server and a reranker** | Thalamus' wiki search by meaning, and `memory_search_all`, one search across all sources | the wiki search matches words only, and `memory_search_all` is off |

The wikis also need git (see below).

### Everything on one Mac

All of these can run on one computer: [the example](docs/example-mac.md) shows the maintainer's
Mac mini M4 Pro with 64 GB, with the commands, the settings in Spine and Thalamus, and measured
times.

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

The shortcut's icon is the light day icon unless you ask for the painted night logo:
`sh install.sh --icon night` (macOS) or `install.cmd -Icon night` (Windows); `day` switches
back. An app icon does not change with the system's mode, so it is one or the other. An update
without the option keeps the icon chosen last (macOS reads it from the bundle's `Info.plist`,
Windows from the icon folder), and the script's last lines name the icon and how to switch.

Thalamus gets no shortcut and does not start: it runs when the switch **Start Thalamus with Spine**
is on (Spine's settings page **Data & instance**), or by hand with
`thal app --include <spine.toml>` (the path of `spine.toml` is on the card **Instance** of that
page); after that (or once the switch has been on), `thal app` is enough. The same holds for
Colliculus: the switch **Start Colliculus with Spine**, or `colli app --include <spine.toml>`. A
Thalamus or Colliculus that does not quit does not stop the script; it says so and goes on. A Spine
that does not quit stops it, before anything has changed. The commands `spine`, `spine-app`,
`thal` and `colli` land in uv's folder for tools; when that folder is not on your `PATH`, the
script says how to add it.

- **Update:** when a newer zip is published, Spine's overview offers **Update Dr.Thimble**. It backs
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
- **Uninstall:** `sh install.sh --uninstall` (macOS, Linux) or `install.cmd -Uninstall` in a Command
  Prompt (Windows), in the extracted folder. It quits Spine, Thalamus and Colliculus and removes
  their environments and the shortcut (on Windows also the folder `%LOCALAPPDATA%\drthimble` with
  the shortcut's icon) and the kept installer. uv, its Python and the instance folders with your
  data (next to each other: `spine`, `thalamus` and `colliculus`) stay; delete them yourself when
  you no longer need them. The backup of the last update stays with them, in `spine/updates/`;
  it holds your keys.
- **Network:** the scripts need astral.sh (for uv), GitHub (uv's Python, on the first install)
  and PyPI (the packages); uv uses the proxy in `HTTPS_PROXY`. An offline zip does not exist yet.
  Once installed, Spine asks GitHub at most once a day whether there is a newer zip, when you open
  its overview; it sends nothing about you, and its settings switch it off (**New versions**). An
  update from Spine downloads the zip from GitHub and needs what an install needs; a proxy set
  only in macOS' network settings is not enough for uv.

On Windows `spine-app` is a GUI program: it opens no console window and prints nothing in a
terminal; what a start reports is in Spine's log. Installing, updating and removing Dr.Thimble was
tried on Windows Server 2022 and 2025, not yet on Windows 10 or 11; updating from Spine has run there
only in the automatic tests on GitHub.

### If an update fails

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

## A recommended memory setup

Your agents remember best with three layers, each good at something else:

| Layer | Holds | Strong at | Weak at |
|---|---|---|---|
| **Hindsight** bank, fed by Spine | the why: reasons, experience, how a discussion went | the most detail; synthesis across many chats (`reflect`) | duplicates, smoothed statements, slower queries |
| **Facts wiki**, pages written by you | the current, most important facts: ports, paths, decisions | reviewed (`curated`), wins on conflict, history in git | you keep it; Spine only proposes edits from your chats' facts (beta), and you confirm each |
| **Spine wiki** of chat summaries | a long-term memory people and agents can read, with less detail | the best overview per token, much faster queries | gaps between topics; its syntheses can go out of date (`unverified`) |

Thalamus serves all three through one MCP endpoint. Every answer carries its source and a trust
level, and the server tells your agents which source wins when they disagree: your own facts
first, then the summaries and chats. In a wiki every page names its `author` (a person, a chat,
a topic, an agent); Spine's topic pages rank their sources person > chat > agent and list where
they disagree.

Start with one Spine wiki and one Hindsight bank of whole chats; add the facts wiki once you
notice facts you want to state once and for all; a facts wiki that takes facts
(`accepts = ["facts"]`) gets Spine's proposals, a beta feature
([facts](https://github.com/drthimble/spine/blob/main/docs/facts.md)).
A bank of summaries (`content = "summary"`) costs about a third to fill and suits a team, but
keeps less of the why. If your agents should keep notes of their own, let them write agent pages
in a wiki that allows it (`agents = true`): their pages count as unverified, never touch a
person's page and rank last in the topic pages.

Once the home wiki has some chats, switch on Colliculus: it finds the questions you keep coming
back to, and an agent with access to these layers looks there before it asks you.

## Share what you choose

**Your memory stays yours. Your team gets what you approve.** Everyone runs a Dr.Thimble of their own,
with their own log and their own wiki. What a team shares is one more wiki, in git on your Forgejo,
GitLab or GitHub.

[![How a team remembers: everyone keeps their own chats, approves single ones for the team wiki, and the agents of all of them read it](docs/graphic-recording/how-a-team-remembers.png)](docs/graphic-recording/how-a-team-remembers.png)

- **You approve each chat.** You pick the tags that may go to the team; with the approval set to manual,
  each chat waits for your yes, and you see first exactly what the team would get.
- **Summaries, not chats.** The team wiki gets the summary of a chat, never the chat itself. Correct it
  in your own wiki, and the team's copy follows with the next run.
- **Signed.** Every page names its author. One member's Spine writes the topic pages from everyone's
  summaries, and lists where they disagree.
- **Every agent reads it.** In Thalamus the team wiki is a source like any other, with rights per agent.

You can take a chat back: rejecting it removes its file from the team wiki. Git's history and the clones of
the others keep what was there, so look before you approve.

How to set it up: [a shared wiki](https://github.com/drthimble/spine/blob/main/docs/wiki-sharing.md#a-shared-wiki).
A Hindsight bank can be shared
[the same way](https://github.com/drthimble/spine/blob/main/docs/sinks.md#sharing-chats-with-a-team-bank);
it gets whole chats unless you set it to summaries.

## Documentation

For maintainers:

- [docs/building.md](docs/building.md): building the zip and every check it runs.
- [docs/versions.md](docs/versions.md): the releases of the parts, the build of a zip,
  what fits together.
- [docs/contract.md](docs/contract.md): what the installers and `build_zip.py` rely on in Spine,
  Thalamus and Colliculus.
- [docs/icons.md](docs/icons.md): the icons of the shortcut and how to build them.
- [CHANGELOG.md](CHANGELOG.md): the published zips and the releases they hold.
- [docs/superpowers/](docs/superpowers/): the design specs, plans and reviews (German).

## Development

```bash
uv run --with pytest pytest -q
```

`build_zip.py` and `icon/build_icons.py` must run under macOS's `/usr/bin/python3`, which is
3.9: `from __future__ import annotations`, no `tomllib`, no `match`. `install.ps1` and
`install.cmd` stay ASCII (Windows PowerShell 5.1 reads a script without BOM in the ANSI code
page). Two tests of `install.ps1` need `pwsh` on `PATH` and are skipped without it. The one that
installs, updates and uninstalls with it (`tests/test_install_windows_run.py`) runs on GitHub's own
Windows machines only, since it would write into the Start menu of whoever runs it.

Dr.Thimble has no dependencies of its own, so its `uv.lock` is not committed (`.gitignore`);
the `uv.lock` files that pin the installs are those of the three parts.

This repository's first state came from Spine's repository at `8963548`.

The tests run on Linux and Windows on every push that changes code, and on macOS on the
maintainer's own Mac before every release.

`main` holds the releases, work happens on `develop`.

## About this project

Thalamus, Spine, Colliculus and Dr.Thimble are a private project by Dr. Thimo-Christian Göllnitz.
Most of the code was written by AI coding agents (Claude Code), steered, reviewed and tested by
me; the design documents behind that work are in `docs/superpowers/`, in German.
Support is best effort: issues are welcome, but there are no guarantees on response times, and I
do not take outside contributions for now. To report a security problem, see
[SECURITY.md](SECURITY.md). Licensed under the [Apache License 2.0](LICENSE).
