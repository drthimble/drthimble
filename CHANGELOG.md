# Changelog

Each published zip of Dr.Thimble, by its build, with the releases of Spine and Thalamus it
holds. Dr.Thimble itself has no version (see [Versions](docs/versions.md)); a zip is tagged
`build-<build>` in this repository.

| Build | Spine | Thalamus | Notes |
|---|---|---|---|
| (the first public zip, unreleased) | 2.0.0 | 2.0.0 | First public release. |

## Unreleased (with Spine and Thalamus 2.1.0)

- The recommended memory setup names what 2.1 adds: Spine's proposals for a facts wiki, the
  `author` of every page and agent pages.

## Unreleased

- The wheels are `drthimble_spine-…` and `drthimble_thalamus-…`, and the uv tools
  `drthimble-spine` and `drthimble-thalamus`, as Spine and Thalamus now call their packages.
  An installation from before keeps its tools `spine` and `thalamus`: remove them with
  `uv tool uninstall spine thalamus` before installing this zip.
- A missing uv is fetched in a fixed version (0.14.0).
- `build_zip.py` also checks that Thalamus reads the wiki format Spine writes, and that both
  favicons and the locked and bye pages are the same in both apps.
- `README.txt` in the zip names the commits of Spine, Thalamus and Dr.Thimble it was built from.
