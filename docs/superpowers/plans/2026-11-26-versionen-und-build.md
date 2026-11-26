# Release-Nummern und Build-Nummer: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Spine und Thalamus tragen getrennte Release-Nummern (`2.0.0rc1`). Das DrThimble-Paket stempelt eine Build-Nummer (`26k26p07`) in beide Wheels. Spine und Thalamus zeigen Release und Build an.

**Architecture:** `build_zip.py` erzeugt die Build-Nummer und baut jeden Teil aus `git archive HEAD` in einem temporären Ordner. Dort setzt es `version = "<release>+<build>"` (eine lokale Version nach PEP 440). Spine und Thalamus lesen ihre Version aus den installierten Metadaten und teilen sie am `+`.

**Tech Stack:** Python-Standardbibliothek (`build_zip.py` läuft auch unter `/usr/bin/python3` 3.9), git, POSIX-`sh`, PowerShell 5.1, Flask/Jinja (Spine), Starlette/Jinja (Thalamus), pytest.

**Spec:** `/Users/me/PycharmProjects/drthimble/docs/superpowers/specs/2026-11-26-versionen-und-build-design.md`

**Orte:**
- **drthimble:** `/Users/me/PycharmProjects/drthimble`, Branch `main`. Tests: `uv run --with pytest pytest -q`.
- **Spine:** `/Users/me/PycharmProjects/knowledge-pipeline/.claude/worktrees/drthimble-auslagern-c75dc8`, Branch `claude/versionen-build` (von `v2/develop` `5de5eba`). Volle Suite: `uv run --extra app --with pytest pytest -q`.
- **Thalamus:** `/Users/me/PycharmProjects/knowledge-proxy/.claude/worktrees/versionen-build`, Branch `claude/versionen-build` (von `v2/develop` `758e3cf`). Volle Suite: `uv run pytest -q`.

## Global Constraints

- Release-Nummern nach PEP 440, Start `2.0.0rc1` für Spine und Thalamus; nie `-pre`.
- Build-Nummer: `YY` + Monat `a`–`l` + `DD` + Stunde `a`(0)–`x`(23) + `MM`, Ortszeit, immer 8 Zeichen, Beispiel 26.11.2026 15:07 → `26k26p07`.
- Gestempelte Version: `<release>+<build>`, z. B. `2.0.0rc1+26k26p07`. Anzeige: `<Name> <release> · Build <build>`, ohne Build nur `<Name> <release>`.
- `build_zip.py` läuft unter macOS `/usr/bin/python3` 3.9 (kein `tomllib`, kein `match`, `from __future__ import annotations`).
- `install.ps1`/`install.cmd` reines ASCII. Code, Kommentare und Nutzertexte der Skripte und Apps auf Englisch, UI-Texte von Spine und Thalamus zusätzlich auf Deutsch (beide i18n-Dateien synchron).
- Jede Zahl, die eine Oberfläche zeigt, sagt, was sie bedeutet (Release des Teils, Build des Pakets).
- Keine Migrationshilfen, keine Kommentare über die alte Lage.
- Commits enden mit `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Nicht pushen, nicht mergen.

## Review Focus

1. **Stunde 0 und Monatsgrenzen**: 00:05 → `…a05`, 23:59 → `…x59`, Januar `a`, Dezember `l`; Nummern sortieren als Text zeitlich. → Task 1.
2. **Unkommittete Änderungen** an versionierten Dateien stoppen den Bau (rc 2), unversionierte (`.idea/`) nicht; kein git-Checkout (`git archive` scheitert) → rc 2 mit einer Zeile. → Task 1.
3. **Release mit `+`** im Checkout → rc 2 statt `2.0.0+x+y`. → Task 1.
4. **Start aus dem Quellcode** (`uv run`, keine lokale Version) zeigt nur die Release, ohne „· Build“ und ohne Fehler; ein nicht installiertes Paket (`PackageNotFoundError`) bricht die Seite nicht. → Task 2, 3.
5. **Platzhalter**: kein `{version}` mehr irgendwo, kein `{build}` bleibt im Zip stehen. → Task 1.

---

### Task 1: Build-Nummer im Paket (drthimble)

**Files:**
- Modify: `build_zip.py`, `installer/install.sh`, `installer/install.ps1`, `installer/README.txt`, `README.md`, `pyproject.toml`
- Test: `tests/test_build_zip.py`, `tests/test_install_sh.py`, `tests/test_install_windows.py`

**Interfaces:**
- Produces:
  - `build_number(when: datetime) -> str`: Schema aus den Global Constraints.
  - `export_checkout(checkout: Path, dest: Path) -> None`: `git -C checkout archive --format=tar HEAD`, entpackt nach `dest`. `RuntimeError` mit lesbarer Meldung, wenn git scheitert, etwa weil das kein git-Checkout ist.
  - `has_uncommitted_changes(checkout: Path) -> bool`: `git -C checkout status --porcelain --untracked-files=no` ist nicht leer.
  - `stamp_version(pyproject: Path, build: str) -> str`: ersetzt in `[project]` den Wert `version = "<r>"` durch `"<r>+<build>"` (Anführungszeichen beibehalten), schreibt die Datei und gibt die neue Version zurück. `ValueError`, wenn keine Version da ist oder `<r>` schon ein `+` enthält.
  - `assemble(build: str, spine_wheel: Path, thalamus_wheel: Path, dest_dir: Path) -> Path`: schreibt `DrThimble-<build>.zip` mit dem Ordner `DrThimble-<build>/`. Platzhalter: `{build}`, `{spine_version}` und `{thalamus_version}`. Die beiden Versionen sind die Releases ohne `+…`, gelesen aus den Wheel-Namen.
  - `main`: Reihenfolge der Schritte: Checkouts prüfen, Pin prüfen, unkommittete Änderungen prüfen (rc 2: „<path> has uncommitted changes; commit them first: the zip is built from what is committed“), Build-Nummer (`datetime.now()`), je Teil exportieren, stempeln und `build_wheel` auf dem Export, dann `assemble`. Jeder Fehler wird als eine stderr-Zeile gemeldet und endet mit rc 2. `--out-dir` bleibt dabei unberührt.
  - `read_version` und die Version von drthimble selbst entfallen. In `pyproject.toml` von drthimble bleibt `version` nur, wenn `uv run` ohne nicht läuft, dann als `"0"` mit Kommentar.
  - Installer: `drthimble_build='{build}'` (sh) bzw. `$drthimbleBuild = '{build}'` (ps1) statt der bisherigen Versionsvariablen. Begrüßung `… (Dr.Thimble build <build>)`. Usage-Kopf `Dr.Thimble build <build>: installs Spine and Thalamus.`. Info.plist: `CFBundleShortVersionString`/`CFBundleVersion` = Build, `CFBundleGetInfoString` = `<full name>, build <build>`.
  - `README.txt`: Titel `Dr.Thimble build {build}: <full name>`. Es nennt „Spine {spine_version}“ und „Thalamus {thalamus_version}“. Die Wheel-Dateinamen stehen nicht mehr mit Version darin, sondern als `spine-….whl`/`thalamus-….whl`, weil sie die Build-Nummer tragen.

- [ ] **Step 1: Tests anpassen und ergänzen.** Zahlen in den Fixtures: Build `26k26p07`; Wheels `spine-2.0.0rc1+26k26p07-py3-none-any.whl` und `thalamus-2.1.0+26k26p07-…` (verschiedene Releases). Neu:

```python
@pytest.mark.parametrize("when,expected", [
    (datetime(2026, 11, 26, 15, 7), "26k26p07"), (datetime(2026, 1, 1, 0, 5), "26a01a05"),
    (datetime(2026, 12, 31, 23, 59), "26l31x59")])
def test_build_number(when, expected): ...
def test_build_numbers_sort_in_time():
    # Liste von datetimes über Tag-, Monats- und Jahresgrenzen sowie 23:59 → 00:00:
    # sorted(map(build_number, ds)) == [build_number(d) for d in sorted(ds)]
def test_stamp_version(tmp_path): ...            # '"2.0.0rc1"' → '"2.0.0rc1+26k26p07"', auch '…' in einfachen Anführungszeichen; nur in [project]
def test_stamp_version_refuses_a_local_version(tmp_path): ...   # "2.0.0+x" → ValueError
def test_export_checkout_takes_only_what_is_committed(tmp_path):
    # echtes `git init` in tmp, Datei committen, danach ändern + neue unversionierte Datei →
    # Export enthält den committeten Inhalt, keine unversionierte Datei
def test_uncommitted_changes_stop_before_building(tmp_path, ...):   # rc 2, Meldung nennt Pfad und "commit", uv nie aufgerufen
def test_untracked_files_do_not_stop_the_build(tmp_path, ...): ...
def test_a_folder_without_git_stops_with_one_line(tmp_path, ...): ...  # rc 2
def test_main_stamps_both_wheels_with_one_build(tmp_path, monkeypatch, capsys):
    # build_wheel gepatcht: liest die pyproject.toml des übergebenen Exports; beide tragen "+<gleiche build>";
    # Checkouts selbst unverändert (Inhalt ihrer pyproject.toml vorher == nachher); Zip DrThimble-<build>.zip
def test_zip_names_the_build_and_both_releases(tmp_path):
    # README.txt: "Dr.Thimble build 26k26p07", "Spine 2.0.0rc1", "Thalamus 2.1.0"; kein "+" vor einer Release-Angabe
def test_no_placeholder_is_left_in_the_zip(tmp_path): ...   # weder {build} noch {version} noch {spine_version} noch {thalamus_version}
```

Die bisherigen Tests für `read_version`, `0.2.0` usw. werden angepasst oder entfallen. Die Checkout-Fixtures der main-Tests werden echte git-Repos mit einem Commit, weil `main` jetzt exportiert. In `test_install_sh.py` und `test_install_windows.py` werden die Platzhalter `{build}`/`drthimble_build`/`$drthimbleBuild` geprüft, Kit-Ersetzung `{build}` → `26k26p07`. Die Plist-Erwartungen: Versionsschlüssel = Build.

- [ ] **Step 2: Run** `uv run --with pytest pytest -q` → FAIL.
- [ ] **Step 3: Umsetzen** nach den Interfaces. `tarfile` für das Entpacken: Unter 3.9.6 gibt es kein `filter=`. Unter 3.14 ist der Filter `data` Standard. Beides ist in Ordnung, weil die Quelle der eigene Checkout ist. Ein Kommentar sagt das.
- [ ] **Step 4: README.md von drthimble:** Der Abschnitt „Building the zip“ beschreibt die Build-Nummer (Schema, Beispiel, Ortszeit), `git archive` und dass erst committet werden muss. Ein neuer Abschnitt „Versions“ beschreibt die Release-Nummern der Teile (Haupt.Feature.Bugfix, Vorabversionen `rc`/`b`/`a`, nie `-pre`) und wann man sie erhöht: in der `pyproject.toml` des Teils, sobald ein Feature oder Bugfix fertig ist. Der Satz „raise version before every zip“ fällt weg.
- [ ] **Step 5: Run** → PASS; `sh -n installer/install.sh`; `/usr/bin/python3 -I build_zip.py --help` rc 0; ASCII-Test grün.
- [ ] **Step 6: Commit** `feat: Build-Nummer statt Paketversion; Wheels aus git archive, gestempelt`.

---

### Task 2: Version in Spine

**Files (Spine-Worktree):**
- Modify: `pyproject.toml` (`version = "2.0.0rc1"`), `spine_app/web/templates/_settings_data.html` (Karte Instance), `spine_app/i18n/en.toml`, `spine_app/i18n/de.toml`, die View, die `_settings_data.html` ihren Kontext gibt (`grep -n "instance_home" spine_app/web/*.py`), `docs/app.md` (Abschnitt *Data & instance*, ein Satz)
- Create: `spine_app/version.py`
- Test: `tests/test_app_version.py` sowie ein Seitentest in der bestehenden Testdatei der Einstellungsseite (`grep -ln "settings.data.instance\|instance_home" tests/`)

**Interfaces:**
- Produces: `spine_app/version.py` mit
  - `split_version(version: str) -> tuple[str, str | None]`: `"2.0.0rc1+26k26p07"` → `("2.0.0rc1", "26k26p07")`, `"2.0.0rc1"` → `("2.0.0rc1", None)`.
  - `installed_version() -> str | None`: `importlib.metadata.version("spine")`, bei `PackageNotFoundError` `None`.
- In der Karte **Instance** steht als erste Zeile „Version“. Ihr Wert lautet „Spine 2.0.0rc1 · Build 26k26p07“, ohne Build nur „Spine 2.0.0rc1“, ohne Metadaten „–“. Der Erklärtext sagt, was die Nummern bedeuten: die Release von Spine und die Build-Nummer des Dr.Thimble-Pakets, aus dem es installiert wurde. Ohne Build-Nummer stammt Spine aus dem Quellcode. Die Texte gibt es auf Englisch und Deutsch.

- [ ] **Step 1: Failing tests:** `split_version` mit und ohne `+`; `installed_version` mit gepatchtem `importlib.metadata.version` (Wert und `PackageNotFoundError`); Seitentest: gepatcht auf `"2.0.0rc1+26k26p07"` zeigt die Seite „Spine 2.0.0rc1 · Build 26k26p07“, gepatcht auf `"2.0.0rc1"` zeigt sie „Spine 2.0.0rc1“ und kein „Build“; EN- und DE-Schlüssel sind beide vorhanden (wie die bestehenden i18n-Tests es prüfen).
- [ ] **Step 2: Run** die neuen Tests → FAIL.
- [ ] **Step 3: Umsetzen.** `pyproject.toml` auf `2.0.0rc1`. Prüfen, ob ein Test oder Code `0.1.0` erwartet (`git grep -n "0\.1\.0"`), und das anpassen.
- [ ] **Step 4: Run** die volle Suite → PASS (die Zahl der Tests vorher und nachher notieren).
- [ ] **Step 5: Commit** `feat(app): Version und Build in der Karte Instance; Spine 2.0.0rc1`.

---

### Task 3: Version in Thalamus

**Files (Thalamus-Worktree):**
- Modify: `pyproject.toml` (`version = "2.0.0rc1"`), `src/thalamus/__init__.py` (`__version__` aus den Metadaten), `src/thalamus/interfaces/web/templates/base.html` (Seitenleiste), `src/thalamus/interfaces/web/i18n/en.toml`, `…/de.toml`, die Stelle, die Templates ihren gemeinsamen Kontext gibt (`grep -rn "language_names" src/thalamus/interfaces/web/*.py`), `README.md` von Thalamus, falls es eine Version nennt
- Test: neue oder bestehende Tests unter `tests/` für die Web-Oberfläche (`grep -rln "base.local\|language_names" tests/`)

**Interfaces:**
- `thalamus.__version__`: `importlib.metadata.version("thalamus")`, bei `PackageNotFoundError` `"0+unknown"`. Der MCP-Server liest ihn weiter wie bisher.
- Seitenleiste: Unter dem Markennamen steht in der `<small>`-Zeile oder in `side-foot` „2.0.0rc1 · Build 26k26p07“, ohne Build nur „2.0.0rc1“. Ist die Leiste eingeklappt, ist der Text versteckt (wie die anderen Labels). Ein `title` bzw. Erklärtext sagt, was die Nummern sind; auf Englisch und Deutsch. Die Aufteilung ist dieselbe wie bei Spine, mit einer eigenen kleinen Funktion in Thalamus, ohne Abhängigkeit zu Spine.
- Klein halten: Ein anderer Branch (`v2/plan-19-ui-log`) ändert gerade die Oberfläche. Nur die nötigen Zeilen in `base.html` anfassen.

- [ ] **Step 1: Failing tests:** Die Aufteilung mit und ohne `+`. Eine Seite rendert mit gepatchter Version „2.0.0rc1 · Build 26k26p07“ bzw. ohne „Build“. `__version__` bei `PackageNotFoundError` ist `"0+unknown"` (über das Neuladen des Moduls mit Patch oder über eine Funktion, die die Implementierung dafür anbietet).
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Umsetzen**; `pyproject.toml` auf `2.0.0rc1`; `git grep -n "0\.1\.0"` prüfen.
- [ ] **Step 4: Run** die volle Suite `uv run pytest -q` → PASS.
- [ ] **Step 5: Commit** `feat: Version und Build in der Seitenleiste; Thalamus 2.0.0rc1`.

---

## Nach den Tasks (Orchestrator)

- Gesamt-Review über alle drei Repos. Ein Ende-zu-Ende-Lauf: ein Zip aus den drei Branches in den Scratchpad bauen, das ist harmlos (`build_zip.py --spine <Spine-Worktree> --thalamus <Thalamus-Worktree> --out-dir <scratch>`). Die Wheel-Namen und die Platzhalter prüfen. Nicht installieren.
- Den Stand dem Nutzer zeigen. Merge und Push von Spine und Thalamus, Push von drthimble sowie Bau und Installation des Zips nur nach Rückfrage.
