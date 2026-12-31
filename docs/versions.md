# Versions

Dr.Thimble itself has no version. Spine, Thalamus and Colliculus each count their own **release**,
and every zip gets a **build number**.

- **Release** of a part: major.feature.bugfix (`2.1.3`), in `version` of the part's own
  `pyproject.toml`. Pre-releases are written the way Python (PEP 440) writes them, as `rc`, `b`
  or `a` (`2.0.0rc1`, `2.1.0b2`), never as `-pre`, which Python silently rewrites. Raise it in
  that part's repository as soon as a feature or bugfix there is done: the bugfix number for a
  fix, the feature number (bugfix back to 0) for a feature. Each part counts on its own; a zip
  may well bring a new Spine and the same Thalamus as before. While a part is a pre-release, a
  fix raises its rc number (`2.0.0rc1` -> `2.0.0rc2`); the final release drops the suffix
  (`2.0.0`), and from then on major.feature.bugfix counts as above.
- **Build** of a zip: when `build_zip.py` ran, in local time. Two digits for the year, the month
  as a letter (`a` for January to `l` for December), two digits for the day, the hour as a
  letter (`a` for 0 to `x` for 23) and two digits for the minute: 26.11.2026 at 15:07 gives
  `26k26p07`. It always has eight characters and sorts as text in the order of time. Nothing to
  raise by hand: every run makes a new one, and only a zip to be published gets its number
  beforehand (`--build`, from its tag). Any other zip is a build for development and carries
  `.dev` behind its number (`26k26p07.dev`): Spine does not look for new versions then, since a
  release built later may hold less than the branch it was built from.

What fits together is not told by equal releases but by what `build_zip.py` checks (see
[Building the zip](building.md)): the wiki format's `base`, the connection keys, the
shared files. A fix in Spine raises only Spine's release; the next zip brings it with the same
Thalamus as before. A published zip is named after its build (the tag `build-<build>` in this
repository), and its entry in `CHANGELOG.md` names the releases it holds.

The build is stamped into the wheels as a local version (`2.0.0rc1+26k26p07`). Spine, Thalamus
and Colliculus show their release under their name; Spine shows the build as well, on the card
**Instance** of its settings page **Data & instance**. The zip names the build in its file name,
in `README.txt`, in the installer's first line and as the version of the macOS shortcut.
