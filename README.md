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

- **Users:** [install it](#install) in three steps.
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

The wikis also need git.

### Everything on one Mac

All of these can run on one computer: [the example](docs/example-mac.md) shows the maintainer's
Mac mini M4 Pro with 64 GB, with the commands, the settings in Spine and Thalamus, and measured
times.

## Install

1. Install git, download the zip of the [latest release](https://github.com/drthimble/drthimble/releases/latest)
   and extract it.
2. In the extracted folder, run `sh install.sh` (macOS, Linux) or double-click `install.cmd` (Windows).
3. Spine opens in your browser: add your first source on the settings page **Sources**. From then on, start
   it with the shortcut **Dr.Thimble** (on Linux with `spine-app`).

When a newer version is out, Spine's overview offers **Update Dr.Thimble**: one click, with a backup first.

[Every detail](docs/install.md): what the script does, updating by hand or
[when an update fails](docs/install.md#if-an-update-fails), uninstalling, the night icon, the network.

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

- [docs/install.md](docs/install.md): installing, updating and uninstalling in every detail.
- [docs/example-mac.md](docs/example-mac.md): all models on one Mac, step by step.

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
