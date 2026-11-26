# DrThimble auslagern: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Der Installer von Spine (Zip-Bau, `install.sh`/`install.ps1`/`install.cmd`, Icons, Tests) lebt als eigenes Projekt `drthimble`, heißt dort Dr.Thimble, und Spine räumt das Umgezogene weg.

**Architecture:** Erst eine wortgetreue Übernahme der Dateien aus knowledge-pipeline `da6a659` in das neue Layout (ein Commit mit Vermerk), dann je Datei-Gruppe ein Umbau-Task mit Tests: Icons, `build_zip.py` (zwei gleichrangige Checkouts, eigene Version, Platzhalter, Pin-Prüfung), `install.sh`, `install.ps1`/`install.cmd`, README. Zuletzt räumt Spine im Worktree auf.

**Tech Stack:** Python-Standardbibliothek (Build-Skripte laufen auch unter `/usr/bin/python3` 3.9), POSIX-`sh`, Windows PowerShell 5.1, pytest über `uv`, Chrome headless + `iconutil` für die Icons.

**Spec:** `docs/superpowers/specs/2026-11-26-drthimble-auslagern-design.md` (im drthimble-Repo)

**Orte:**
- drthimble: `~/PycharmProjects/drthimble`, Branch `main` (lokal, nicht pushen). Tests: `uv run --with pytest pytest -q`.
- Spine-Quelle und Aufräumen: `/Users/me/PycharmProjects/knowledge-pipeline/.claude/worktrees/drthimble-auslagern-c75dc8` (Branch `claude/drthimble-auslagern-c75dc8`, Stand `da6a659`). Im Folgenden `$KP`. Volle Suite dort: `uv run --extra app --with pytest pytest -q`.

## Global Constraints

- Voller Name exakt: `Dr. Thaddeus C. Thimble's Marvellous Remembering Engine`. Anzeigename: `Dr.Thimble`. Dateinamen: `DrThimble` (kein Punkt). Bezeichner: `drthimble`.
- Unverändert: uv-Werkzeuge `spine` und `thalamus`, Befehle `spine`, `spine-app`, `thalamus`, `spine-app --quit`, `thalamus app --quit`, Extra `spine[app]`, Instanz-Ordner (`~/Library/Application Support/spine|thalamus`, `$XDG_DATA_HOME/…`, `%LOCALAPPDATA%\spine|thalamus`).
- Python-Pin in beiden Installern: `'3.14'`, mit `UV_PYTHON_PREFERENCE=only-managed`, `uv tool install --force`.
- `build_zip.py` und `icon/build_icons.py` laufen unter macOS `/usr/bin/python3` 3.9: `from __future__ import annotations`, kein `tomllib`, kein `match`.
- `install.ps1` und `install.cmd` bleiben reines ASCII.
- Code, Kommentare und Texte für Nutzer der Skripte auf Englisch (wie die Quelle); Kommentare erklären das Warum, so dicht wie in der Quelle.
- Keine Migrationshilfe: die Installer fassen `Spine.app` / `Spine.lnk` nie an; keine Kommentare über die alte Lage.
- Jede Commit-Nachricht endet mit `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- Nicht pushen, in keinem der beiden Repos.

## Review Focus

1. **Drei Versionen verwechselt** (DrThimble vs. Spine vs. Thalamus) in Zip-Name, Ordner, `README.txt`, Begrüßung, Info.plist: Tests nehmen überall drei verschiedene Versionen (DrThimble `0.2.0`, Spine `0.1.0`, Thalamus `0.3.0`). → Task 3, 4.
2. **Platzhalter bleibt stehen**: ein `{version}` o. ä. in einer ausgelieferten Datei des Zips. → Task 3 (`test_no_placeholder_is_left_in_the_zip`).
3. **Ein altes `Spine.app` liegt noch da**: Installieren und Deinstallieren lassen es unberührt. → Task 4 (`test_an_old_spine_bundle_is_left_alone`), Task 5 (statisch: kein `Spine.lnk`).
4. **`requires-python` in anderer Schreibweise** (`">= 3.14"`, `'>=3.14'`, `">=3.14,<4"`, fehlt ganz, `">=3.15"`): Untergrenze korrekt gelesen, Abweichung oder Fehlen stoppt den Bau mit rc 2, bevor `uv` läuft. → Task 3.
5. **`drthimble.ico` fehlt im entpackten Ordner (Windows)**: Abbruch vor jeder Änderung, wie `drthimble.icns` unter macOS. → Task 4 (sh), Task 5 (statisch).

---

### Task 1: Wortgetreue Übernahme

**Files (Quelle `$KP/…` → Ziel `~/PycharmProjects/drthimble/…`):**
- `tools/build_app_zip.py` → `build_zip.py`
- `tools/installer/install.sh` → `installer/install.sh`
- `tools/installer/install.ps1` → `installer/install.ps1`
- `tools/installer/install.cmd` → `installer/install.cmd`
- `tools/installer/README.txt` → `installer/README.txt`
- `icon/build_app_icons.py` → `icon/build_icons.py`
- `icon/drthimble_logo.py`, `icon/drthimble-logo.svg`, `icon/drthimble-logo-violet.svg` → `icon/` (gleiche Namen)
- `tests/test_app_zip.py` → `tests/test_build_zip.py`
- `tests/test_installer_sh.py` → `tests/test_install_sh.py`
- `tests/test_installer_windows.py` → `tests/test_install_windows.py`
- Create: `pyproject.toml`, `.gitignore`
- **Nicht** übernehmen: `tools/installer/spine.icns` (Task 2 ersetzt es).

**Interfaces:** Produces: das Layout oben; `pyproject.toml` mit `[project] version = "0.1.0"`.

- [ ] **Step 1: Kopieren** mit `cp -p` (Modi erhalten, `install.sh` bleibt ausführbar), Inhalte byte-gleich.
- [ ] **Step 2: `pyproject.toml` anlegen** (kein `[build-system]`: uv installiert das Projekt nicht, es ist kein Paket):

```toml
[project]
name = "drthimble"
version = "0.1.0"
description = "Dr. Thaddeus C. Thimble's Marvellous Remembering Engine: installs Spine and Thalamus"
requires-python = ">=3.14"

[tool.pytest.ini_options]
testpaths = ["tests"]
```

- [ ] **Step 3: `.gitignore`**: `/dist/`, `__pycache__/`, `.pytest_cache/`, `.venv/`, `/uv.lock` (das Projekt hat keine Abhängigkeiten; Spine committet seine `uv.lock` auch nicht).
- [ ] **Step 4: Prüfen**: `for f in …; do cmp $KP/<quelle> <ziel>; done` liefert keine Ausgabe; `ls -l installer/install.sh` zeigt `x`.
- [ ] **Step 5: Commit** (Tests laufen hier noch nicht; die Pfade passen erst nach Task 2–5):

```
chore: übernommen aus knowledge-pipeline da6a659

Installer, Zip-Bau, Tests und DrThimble-Icons aus knowledge-pipeline
(Spine) v2/develop da6a659, wortgetreu, ohne Historie. Neue Orte:
<Zuordnung Quelle → Ziel, eine Zeile je Datei>

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

---

### Task 2: Paket-Icons

**Files:**
- Modify: `icon/build_icons.py`
- Modify: `icon/drthimble_logo.py` (nur Docstring: Verweis „Sister icon of Spine (knowledge-pipeline/icon/spine_logo.py) …“ darf bleiben, Aufrufpfade prüfen)
- Create (generiert, committet): `installer/drthimble.icns`, `installer/drthimble.ico`
- Test: `tests/test_icons.py`

**Interfaces:** Produces: `installer/drthimble.icns`, `installer/drthimble.ico` (Tasks 3–5 legen sie ins Zip bzw. ins Bundle).

- [ ] **Step 1: Failing test** `tests/test_icons.py`:

```python
def test_icns_is_an_icns():
    assert (ROOT / "installer" / "drthimble.icns").read_bytes()[:4] == b"icns"

def test_ico_holds_the_seven_sizes():
    data = (ROOT / "installer" / "drthimble.ico").read_bytes()
    assert struct.unpack("<HHH", data[:6]) == (0, 1, 7)

def test_build_icons_draws_the_drthimble_logo():
    spec = importlib.util.spec_from_file_location("build_icons", ROOT / "icon" / "build_icons.py")
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    assert mod.LOGO == ROOT / "icon" / "drthimble-logo.svg"
    assert mod.ICNS == ROOT / "installer" / "drthimble.icns"
    assert mod.ICO == ROOT / "installer" / "drthimble.ico"
```

- [ ] **Step 2: Run** `uv run --with pytest pytest tests/test_icons.py -q` → FAIL (Dateien fehlen, Pfade alt).
- [ ] **Step 3: `icon/build_icons.py` umstellen**: `LOGO`, `ICNS`, `ICO` wie im Test; Temp-Präfix `drthimble-icons-`, Iconset `drthimble.iconset`; Docstring: baut das Paket-Icon (Bundle `DrThimble.app`, Windows-Verknüpfung `DrThimble.lnk`), Aufruf `python3 icon/build_icons.py`; Spine-Bezüge (Favicon, `spine_app/…`) raus. Sonst unverändert (Chrome headless, ohne 1024 px).
- [ ] **Step 4: Generieren**: `/usr/bin/python3 icon/build_icons.py` (3.9-Lauf zugleich als Prüfung). Ein gerendertes PNG ansehen (z. B. `qlmanage -t -s 256 installer/drthimble.icns -o <scratch>` oder `sips -s format png installer/drthimble.icns --out <scratch>/i.png`, dann mit dem Read-Werkzeug ansehen): Gentleman-Fingerhut, nicht schwarz, nicht leer.
- [ ] **Step 5: Run** Tests → PASS.
- [ ] **Step 6: Commit** `feat(icon): Paket-Icon drthimble.icns und .ico aus dem Gentleman-Logo`.

---

### Task 3: `build_zip.py`

**Files:**
- Modify: `build_zip.py`, `installer/README.txt`
- Test: `tests/test_build_zip.py`

**Interfaces:**
- Consumes: `installer/drthimble.icns`, `installer/drthimble.ico` (Task 2).
- Produces (Tasks 4/5/6 verlassen sich darauf):
  - `ROOT = Path(__file__).resolve().parent`, `INSTALLER = ROOT / "installer"`
  - `_BINARIES = ["drthimble.icns", "drthimble.ico"]`; `_SCRIPTS` wie bisher (Name, Zeilenende, Modus)
  - Platzhalter, ersetzt in **allen vier** `_SCRIPTS`-Dateien: `{version}` → DrThimble, `{spine_version}`, `{thalamus_version}`
  - `read_version(pyproject: Path) -> str` — `version` aus der `[project]`-Tabelle; `ValueError`, wenn keine.
  - `is_checkout(path: Path, name: str) -> bool` — ersetzt `is_thalamus_checkout`; `name = "<name>"` oder `'<name>'` in `[project]` (bestehende Regex verallgemeinern, `re.escape(name)`).
  - `requires_python_floor(path: Path) -> str | None` — aus `[project] requires-python`: die Version hinter dem ersten `>=` (Leerzeichen erlaubt, weitere Klauseln nach `,` egal), z. B. `"3.14"`; `None`, wenn kein Eintrag oder kein `>=`.
  - `installer_pin() -> str` — liest `--python '<X.Y>'` aus `INSTALLER/install.sh` und `'--python', '<X.Y>'` aus `INSTALLER/install.ps1`; alle Treffer gleich, sonst `ValueError`. Gibt `"3.14"` zurück.
  - `build_wheel(out_dir: Path, project: Path) -> Path` — `project` jetzt Pflicht, sonst unverändert (sdist-first).
  - `assemble(version: str, spine_wheel: Path, thalamus_wheel: Path, dest_dir: Path) -> Path` — schreibt `dest_dir/DrThimble-<version>.zip` mit Ordner `DrThimble-<version>/`; Wheel-Namen weiter geprüft (`ValueError`), Spine-/Thalamus-Version aus den Wheel-Namen.
  - `main(argv) -> int` — `--spine PATH` (Pflicht), `--thalamus PATH` (Pflicht), `--out-dir` (Default `ROOT / "dist"`). Reihenfolge: beide Checkouts prüfen → Pin prüfen (jede Untergrenze == `installer_pin()`) → `read_version(ROOT / "pyproject.toml")` → bauen → `assemble`. Jeder Fehler: eine Zeile auf stderr, rc 2, `--out-dir` unberührt, `uv` nicht aufgerufen, solange eine Prüfung scheitert.

- [ ] **Step 1: Tests umbauen/ergänzen** in `tests/test_build_zip.py` (Modul `ROOT / "build_zip.py"` laden; Versionen: DrThimble `0.2.0`, Spine-Wheel `spine-0.1.0-py3-none-any.whl`, Thalamus-Wheel `thalamus-0.3.0-py3-none-any.whl`; Checkout-Fixture `_checkout(folder, name, requires=">=3.14")`). Bestehende Tests sinngemäß übernehmen (Zeilenenden, Modi, Ersetzen, Wheel-Namen, uv fehlt, Build scheitert, `build_wheel` genau ein Wheel, unbekannte Argumente, 3.9-Lauf mit `ROOT / "build_zip.py"`). Neu bzw. geändert:

```python
def test_zip_holds_the_wheels_the_scripts_and_the_icons(tmp_path):
    # names[0] == "DrThimble-0.2.0/"; Rest == DrThimble-0.2.0/{beide Wheels, 4 Skripte,
    # drthimble.icns, drthimble.ico}; icns/ico byte-gleich mit INSTALLER
def test_readme_names_all_three_versions(tmp_path):
    # README.txt im Zip enthält "0.2.0", "spine-0.1.0-py3-none-any.whl", "thalamus-0.3.0-…"
def test_no_placeholder_is_left_in_the_zip(tmp_path):
    # in keiner der vier Textdateien: "{version}", "{spine_version}", "{thalamus_version}"
def test_install_scripts_get_drthimbles_version(tmp_path):
    # install.sh und install.ps1 im Zip enthalten "0.2.0"
def test_spine_and_thalamus_are_required(capsys):          # parametrize: je eines fehlt → SystemExit 2
def test_path_must_be_a_checkout_of_its_project(...):      # parametrize spine/thalamus: falscher Name → rc 2, Meldung nennt den Pfad, uv nie aufgerufen
def test_main_builds_both_checkouts(tmp_path, monkeypatch, capsys):
    # build-cwds == {spine checkout, thalamus checkout}; nicht ROOT; Zip-Name DrThimble-<pyproject-Version>.zip
@pytest.mark.parametrize("line,floor", [('">=3.14"', "3.14"), ('">= 3.14"', "3.14"),
    ("'>=3.14'", "3.14"), ('">=3.14,<4"', "3.14"), ('"<4"', None)])
def test_requires_python_floor(tmp_path, line, floor): ...
def test_requires_python_floor_without_entry_is_none(tmp_path): ...
@pytest.mark.parametrize("which", ["spine", "thalamus"])
@pytest.mark.parametrize("requires", [">=3.15", ">=3.13", None])
def test_a_floor_other_than_the_pin_stops_before_building(...):
    # rc 2, stderr nennt Projekt, gefundene Angabe und "3.14"; uv nie aufgerufen
def test_installer_pin_is_314():
    assert build_zip.installer_pin() == "3.14"
def test_installer_pins_must_agree(tmp_path, monkeypatch):
    # Kopie von INSTALLER, in install.ps1 3.14→3.13 → ValueError
def test_read_version(tmp_path): ...                       # "0.2.0"; ohne version → ValueError
```

- [ ] **Step 2: Run** `uv run --with pytest pytest tests/test_build_zip.py -q` → FAIL.
- [ ] **Step 3: `build_zip.py` umbauen** nach den Interfaces. Docstring: baut `dist/DrThimble-<version>.zip`, das Paket Dr.Thimble (voller Name), Aufruf `python3 build_zip.py --spine PATH --thalamus PATH [--out-dir DIR]`. Temp-Präfix `drthimble-build-`.
- [ ] **Step 4: `installer/README.txt` neu**: Titelzeile `Dr.Thimble {version}: Dr. Thaddeus C. Thimble's Marvellous Remembering Engine`; dann: der Ordner installiert Spine `{spine_version}` (`spine-{spine_version}-py3-none-any.whl`) und Thalamus `{thalamus_version}` (`thalamus-{thalamus_version}-…`). Inhalt sonst wie bisher, aber: Verknüpfung heißt Dr.Thimble (macOS `~/Applications/DrThimble.app`, Windows Startmenü `DrThimble`) und öffnet Spine; Deinstallieren entfernt auch die Verknüpfung (Windows: und `%LOCALAPPDATA%\drthimble`).
- [ ] **Step 5: Run** → PASS; zusätzlich `/usr/bin/python3 -I build_zip.py --help` rc 0.
- [ ] **Step 6: Commit** `feat: build_zip.py baut DrThimble-<version>.zip aus --spine und --thalamus`.

---

### Task 4: `install.sh`

**Files:**
- Modify: `installer/install.sh`
- Test: `tests/test_install_sh.py`

**Interfaces:**
- Consumes: Platzhalter `{version}` (Task 3 ersetzt ihn im Zip); `installer/drthimble.icns` (Task 2).
- Produces: `~/Applications/DrThimble.app` (Task 6 dokumentiert es).

Änderungen in `install.sh`:
- oben `drthimble_version='{version}'`; `app_bundle="$HOME/Applications/DrThimble.app"`.
- erste Ausgabe von Installieren **und** Deinstallieren: `say "Dr. Thaddeus C. Thimble's Marvellous Remembering Engine (Dr.Thimble $drthimble_version)"`.
- Icon `drthimble.icns` (Prüfung in `check_bundle`, Kopie nach `Contents/Resources/drthimble.icns`).
- Info.plist: `CFBundleExecutable` `DrThimble`, `CFBundleIdentifier` `local.drthimble.app`, `CFBundleName` `DrThimble`, `CFBundleDisplayName` `Dr.Thimble`, `CFBundleIconFile` `drthimble`, `CFBundleShortVersionString`/`CFBundleVersion` `$drthimble_version`, neu `NSHumanReadableCopyright` und `CFBundleGetInfoString` mit dem vollen Namen; Rest (LSUIElement, LSArchitecturePriority) bleibt. Programm `Contents/MacOS/DrThimble` startet weiter `"$bin/spine-app"` im Hintergrund.
- Usage-Text und Meldungen: Kopfzeile nennt Dr.Thimble und was es installiert (Spine und Thalamus); „shortcut ~/Applications/DrThimble.app (start Dr.Thimble from there, Launchpad or Spotlight; it opens Spine)“. Meldungen über Spine selbst (Quit, rc 2, `uv tool uninstall spine`) bleiben über Spine.

- [ ] **Step 1: Tests anpassen/ergänzen**: `SCRIPT = ROOT / "installer" / "install.sh"`, `ICNS = ROOT / "installer" / "drthimble.icns"`; `tomllib`/`REQUIRES_PYTHON` raus, `INSTALLER_PYTHON = "3.14"`; die Kit kopiert `install.sh` mit `{version}` → `"0.2.0"` ersetzt (wie `build_zip`), `kit.bundle` → `DrThimble.app`. `test_the_python_uv_installs_with_is_the_projects` → `test_both_installs_pin_314` (beide `--python '3.14'`, zweimal `UV_PYTHON_PREFERENCE=only-managed `). Neu:

```python
@darwin_only
def test_install_makes_an_app_bundle(kit):
    # zusätzlich zu den bisherigen Prüfungen (plutil -lint, Programm, Icon == ICNS):
    # plist via plistlib: CFBundleDisplayName == "Dr.Thimble", CFBundleName == "DrThimble",
    # CFBundleExecutable == "DrThimble", CFBundleIdentifier == "local.drthimble.app",
    # CFBundleIconFile == "drthimble", CFBundleShortVersionString == "0.2.0",
    # FULL_NAME in NSHumanReadableCopyright und in CFBundleGetInfoString
def test_install_greets_with_the_full_name(kit):
    # erste stdout-Zeile: "install.sh: Dr. Thaddeus C. Thimble's Marvellous Remembering Engine (Dr.Thimble 0.2.0)"
@darwin_only
@pytest.mark.parametrize("args", [[], ["--uninstall"]])
def test_an_old_spine_bundle_is_left_alone(kit, args):
    # ~/Applications/Spine.app mit Datei darin vorher anlegen → nachher unverändert da
def test_uninstall_removes_the_drthimble_bundle(kit): ...   # bestehender Uninstall-Test, Pfad angepasst
def test_script_holds_the_version_placeholder():
    assert "drthimble_version='{version}'" in SCRIPT.read_text(encoding="utf-8")
```

`test_a_missing_icon_stops_before_anything_changes`: `drthimble.icns` löschen, Meldung `drthimble.icns is missing`.

- [ ] **Step 2: Run** `uv run --with pytest pytest tests/test_install_sh.py -q` → FAIL.
- [ ] **Step 3: `install.sh` ändern** wie oben.
- [ ] **Step 4: Run** → PASS. Außerdem `sh -n installer/install.sh`.
- [ ] **Step 5: Commit** `feat(installer): install.sh installiert Dr.Thimble mit ~/Applications/DrThimble.app`.

---

### Task 5: `install.ps1` und `install.cmd`

**Files:**
- Modify: `installer/install.ps1`, `installer/install.cmd`
- Test: `tests/test_install_windows.py`

**Interfaces:**
- Consumes: Platzhalter `{version}` (Task 3); `installer/drthimble.ico` (Task 2, liegt im Zip neben dem Skript).

Änderungen in `install.ps1`:
- oben `$drthimbleVersion = '{version}'`; Begrüßung wie in Task 4 (`Say "Dr. Thaddeus C. Thimble's Marvellous Remembering Engine (Dr.Thimble $drthimbleVersion)"`) bei Installieren und Deinstallieren.
- `Get-ShortcutPath` → `DrThimble.lnk`.
- `Get-IconDir` → `Join-Path <LOCALAPPDATA wie Get-InstanceDir> 'drthimble'`.
- `Get-AppIcon` (Spines `spine.ico` im uv-Environment) **entfällt**. Neu `Find-Icon`: `Join-Path $PSScriptRoot 'drthimble.ico'`, fehlt sie → `Die "drthimble.ico is missing in $PSScriptRoot (extract the whole zip)"`; wird in `Install-Spine` (umbenennen: `Install-DrThimble`) vor jeder Änderung aufgerufen (neben `Find-Wheel`). Nach den Installs: Ordner anlegen (`New-Item -ItemType Directory -Force`), `Copy-Item -LiteralPath … -Force`, dann `New-Shortcut $lnk $app $bin $iconCopy`.
- `New-Shortcut`: `Description = "Dr.Thimble (Dr. Thaddeus C. Thimble's Marvellous Remembering Engine): opens Spine in the browser"`.
- `Uninstall-Spine` → `Uninstall-DrThimble`: entfernt zusätzlich `Get-IconDir`, wenn vorhanden (`Remove-Item -LiteralPath … -Recurse -Force`, Meldung).
- Usage-Text und Meldungen wie in Task 4.
- `install.cmd`: Kommentar „Installs, updates or uninstalls Dr.Thimble (Spine and Thalamus)“; sonst unverändert.

- [ ] **Step 1: Tests anpassen/ergänzen**: `PS1`/`CMD` unter `ROOT / "installer"`; `tomllib` raus; `test_ps1_installs_with_a_python_of_uvs_own_matching_the_project` → vergleicht mit `"3.14"`; Env-Variable `SPINE_PS1` → `DRTHIMBLE_PS1`. Neu (statisch, über `_code_lines()`):

```python
def test_ps1_makes_the_drthimble_shortcut_with_its_own_icon():
    # code enthält "'DrThimble.lnk'", "'drthimble.ico'", "'drthimble'" (Icon-Ordner);
    # kein "spine.ico", kein "Spine.lnk"
def test_ps1_checks_the_icon_before_anything_changes():
    # Index von Find-Icon-Aufruf in Install-DrThimble < Index des ersten Stop-RunningApp-Aufrufs
def test_ps1_uninstall_removes_the_icon_folder():
    # Uninstall-DrThimble-Körper enthält Remove-Item auf Get-IconDir mit -Recurse
def test_ps1_greets_with_the_full_name():
    # "Dr. Thaddeus C. Thimble's Marvellous Remembering Engine" und "$drthimbleVersion = '{version}'" im Skript
```

`test_ps1_and_cmd_are_ascii` bleibt und muss grün sein.

- [ ] **Step 2: Run** `uv run --with pytest pytest tests/test_install_windows.py -q` → FAIL (pwsh-Tests werden übersprungen, das ist erwartet).
- [ ] **Step 3: `install.ps1`/`install.cmd` ändern** wie oben. Achtung PowerShell: `"$drthimbleVersion)"` ist sicher; kein `"$var:"` (eigener Test).
- [ ] **Step 4: Run** → PASS (pwsh-Tests SKIP).
- [ ] **Step 5: Commit** `feat(installer): install.ps1 installiert Dr.Thimble mit DrThimble.lnk und eigenem Icon`.

---

### Task 6: README von DrThimble

**Files:**
- Modify: `README.md` (ersetzt „# drthimble“)
- Test: volle Suite

**Interfaces:** Consumes: CLI von `build_zip.py` (Task 3), Namen aus Tasks 4/5.

Aufbau (Englisch, Ton wie `$KP/docs/app.md`):
- `# Dr. Thaddeus C. Thimble's Marvellous Remembering Engine`, darunter: Dr.Thimble in Kürze — das Paket aus Spine (lokale App) und Thalamus (Wikis und Banken für Claude Desktop/Code), später der News-Radar; übernommen aus knowledge-pipeline `da6a659`.
- `## Installing` — aus `$KP/docs/app.md` „From the zip“, umbenannt (Zip `DrThimble-<version>.zip`, Verknüpfung Dr.Thimble, Windows-Icon-Ordner, Deinstallieren); Verweise in Spines Doku als absolute Links auf das knowledge-pipeline-Projekt nur, wo nötig, sonst Text.
- `## Building the zip` — `python3 build_zip.py --spine ../knowledge-pipeline --thalamus ../knowledge-proxy [--out-dir DIR]`; beide Pflicht, Checkouts im Stand, der ausgeliefert wird; Pin-Prüfung; Version aus `pyproject.toml` (vor jedem weitergegebenen Zip erhöhen); rc 2 bei Fehlern.
- `## Icons` — `python3 icon/build_icons.py` (macOS, Chrome, iconutil), danach beide Dateien committen; `python3 icon/drthimble_logo.py icon/drthimble-logo.svg [violet]`.
- `## The contract with Spine and Thalamus` — Liste: Projektnamen `spine`/`thalamus` in `pyproject.toml`, Wheels `<projekt>-<version>-py3-none-any.whl`; `requires-python = ">=3.14"` = Pin; uv-Werkzeuge `spine`, `thalamus`, Befehle `spine`, `spine-app`, `thalamus`; Extra `spine[app]`; `spine-app --quit` (rc 0 beendet oder lief nicht, rc 2 hat nicht beendet bzw. Instanz unlesbar, alles andere: lief nicht); `thalamus app --quit` (Fehler hält nicht auf); Thalamus-Start von Hand `thalamus app --include <spine.toml>`, danach `thalamus app`; Instanz-Ordner.
- `## Development` — `uv run --with pytest pytest -q`; `build_zip.py` und `icon/build_icons.py` müssen unter `/usr/bin/python3` 3.9 laufen; Windows gebaut, nicht erprobt.

- [ ] **Step 1: README schreiben.**
- [ ] **Step 2: Prüfen**: jede genannte Datei/Option existiert (`grep -o` gegen den Baum); volle Suite `uv run --with pytest pytest -q` grün.
- [ ] **Step 3: Commit** `docs: README mit Installieren, Zip-Bau und Vertrag`.

---

### Task 7: Spine räumt auf (in `$KP`)

**Files:**
- Delete: `tools/build_app_zip.py`, `tools/installer/` (ganz, mit `spine.icns`), `tests/test_app_zip.py`, `tests/test_installer_sh.py`, `tests/test_installer_windows.py`, `icon/drthimble_logo.py`, `icon/drthimble-logo.svg`, `icon/drthimble-logo-violet.svg`
- Modify: `icon/build_app_icons.py`, `docs/app.md` (§ „Installing“), `README.md` (§ „Install“), `.gitignore` (Kommentar zu `/dist/`)

**Interfaces:** Consumes: README-Abschnitte von DrThimble (Task 6) als Ziel der Verweise: `https://git.example.com/tcgoellnitz/drthimble`.

- [ ] **Step 1: `git rm`** der Dateien oben (alles im Worktree `$KP`).
- [ ] **Step 2: `icon/build_app_icons.py`** baut nur noch `spine_app/web/static/spine.ico` (das Favicon): `ICNS`, `ICNS_SIZES`, `iconutil` und die macOS-Prüfung auf `iconutil` raus (Chrome bleibt), Docstring entsprechend. Prüfen: `/usr/bin/python3 icon/build_app_icons.py` erzeugt ein `spine.ico`, das byte-gleich mit dem committeten ist **oder** sich nur durch Rendering unterscheidet — dann die committete Datei behalten (`git checkout -- spine_app/web/static/spine.ico`).
- [ ] **Step 3: `docs/app.md`**: „Installing“ → kurzer Absatz: Nutzer installieren Spine mit dem Paket Dr.Thimble (Link), das Spine und Thalamus zusammen installiert, eine Verknüpfung Dr.Thimble anlegt und Spine startet; was das Paket von Spine erwartet (Befehle, `spine-app --quit`, Extra `app`), steht dort im Abschnitt „The contract with Spine and Thalamus“. „Building the zip“ entfällt. „For development“ bleibt unverändert. Andere Stellen in `docs/app.md`, die „the shortcut Spine“ o. ä. erwähnen, per `grep -n "shortcut\|zip\|install.sh\|install.cmd" docs/app.md` finden und auf Dr.Thimble umstellen bzw. auf das DrThimble-README verweisen.
- [ ] **Step 4: `README.md`** § „Install“: Absatz „For colleagues: the zip“ → ein Satz mit Link aufs DrThimble-Projekt; Instanz-Ordner-Satz bleibt.
- [ ] **Step 5: `.gitignore`**: Kommentar über `/dist/` nennt nur noch `uv build`.
- [ ] **Step 6: Prüfen**: `git grep -n -e build_app_zip -e tools/installer -e spine.icns -e "spine-app-<" -e "Spine.app" -e "Spine.lnk" -e drthimble_logo -- . ':!docs/superpowers'` → keine Treffer; volle Suite `uv run --extra app --with pytest pytest -q` grün (Zahl der Tests vorher/nachher notieren: nachher = vorher − die drei entfernten Dateien).
- [ ] **Step 7: Commit** `chore: Installer zieht nach DrThimble um` (Text: was wegfiel, wohin, Verweis auf drthimble).

---

## Nach den Tasks (Orchestrator, kein Subagent-Task)

- Gesamt-Review beider Repos (drthimble `8413a4f..main`, `$KP` `da6a659..HEAD`).
- Dem Nutzer den ersten Stand zeigen; Push von drthimble erst nach seinem OK.
- Merge/Push in knowledge-pipeline nur nach Rückfrage.
- Zip bauen (`--spine $KP --thalamus <Worktree von knowledge-proxy auf v2/develop>`) und installieren nur nach Rückfrage.
