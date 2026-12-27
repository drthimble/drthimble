# Colliculus gehört zu Dr.Thimble: Umsetzungsplan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Colliculus wird mit Dr.Thimble installiert, von Spine gestartet und verlinkt und bekommt eine Übersicht wie die Geschwister.

**Architecture:** In Spine wird aus `spine_app/thalamus.py` ein Teil für beide Begleit-Apps (`spine_app/companions.py`); Schalter, Zeile, Link und Karte laufen über dieselbe Liste. Dr.Thimble führt Colliculus als dritten Teil durch dieselben Prüfungen. Colliculus übernimmt `overview.py` und `spine.py` aus Thalamus.

**Tech Stack:** Python ≥ 3.14 (`build_zip.py`: 3.9), Flask, Starlette, Jinja, htmx, POSIX-sh, PowerShell 5.1, pytest.

**Spec:** [2026-12-27-colliculus-einbau-design.md](../specs/2026-12-27-colliculus-einbau-design.md)

## Global Constraints

- Nur private Branches; kein Merge nach und kein Push auf `develop` oder `main`, kein Push an einen neuen Ort ohne Rückfrage.
- Code, Doku auf Englisch, Seiten Deutsch und Englisch, nichts Privates in den Dateien.
- Die laufenden Apps und Instanzordner des Nutzers bleiben unberührt; Versuche nur mit eigenem `HOME` und eigenen Ports.
- `install.ps1` und `install.cmd` bleiben ASCII; `build_zip.py` läuft unter Python 3.9.
- Was Thalamus betrifft, verhält sich danach wie vorher: Adressen, `[app] thalamus`, Texte, `logs/thalamus.log`.
- Colliculus wird erst angefasst, wenn die startende Session es freigibt.

## Review Focus

1. Beide Apps sind an, eine fehlt oder startet noch: Die andere Zeile stimmt trotzdem, und nur die startende lädt sich neu (Task 2).
2. Ein Schalter geht aus: Der andere bleibt in `[app]` stehen, und nur die eine App stoppt (Task 2).
3. Ein Update von einem Dr.Thimble ohne Colliculus: Der Installer übergeht das fehlende `colli` (Task 4).
4. Colliculus beendet sich beim Update nicht (eine Suche läuft): Der Installer sagt es und macht weiter (Task 4).
5. Die eingetragene `spine.toml` gibt es nicht mehr: Colliculus' Übersicht zeigt sich, sagt was fehlt, und bietet kein Starten an, das scheitern muss (Task 5).

---

### Task 1: Spine: ein Teil für beide Begleit-Apps

**Files:** Rename `spine_app/thalamus.py` → `spine_app/companions.py`, `spine_app/web/thalamus_switch.py` → `companion_switch.py`, `tests/test_app_thalamus.py` → `test_app_companions.py`, `tests/app_fake_thalamus.py` → `app_fake_companion.py`; Modify `spine_app/launcher.py`, `web/overview.py`, `web/settings/data.py`, `tests/app_helpers.py` und die Tests, die sie nutzen

**Produces:**

```python
class CompanionError(Exception): ...
class Companion:
    key: str; title: str; command: str      # "colliculus", "Colliculus", "colli"
    log_name: str                            # f"{key}.log"
    def find(self, argv0: str | None = None) -> Path | None
    def running_url(self, exe: Path) -> str | None
    def start(self, exe: Path, config_path: Path, logs_dir: Path) -> str
    def start_in_background(self, exe: Path, config_path: Path, logs_dir: Path) -> None
    def starting(self) -> bool
    def wait_for_start(self, timeout: float = START_TIMEOUT) -> None
    def stop(self, exe: Path) -> bool
THALAMUS: Companion; COLLICULUS: Companion; COMPANIONS: tuple[Companion, ...]   # in dieser Reihenfolge
# web/companion_switch.py
def switch(app: Companion, start: bool, not_started: str, not_stopped: str) -> Switched
```

- [x] Umbenennen, Tests auf `THALAMUS` umstellen, dazu `test_the_companions` (Schlüssel, Titel, Programm, Logdatei beider) und die Such-, Start- und Stopp-Tests für beide Apps parametrisieren; rot
- [x] Umsetzen; jede App hat ihren eigenen Zustand „startet gerade“ (`test_one_start_does_not_mark_the_other`)
- [x] Ganze Suite grün, Commit `refactor(app): one part starts and stops a companion app`

### Task 2: Spine: Schalter, Zeile, Link für Colliculus

**Files:** Modify `spine_app/app_table.py`, `launcher.py`, `web/overview.py`, `web/settings/__init__.py`, `web/settings/data.py`, `web/templates/{base,overview,_settings_data}.html`, `i18n/{de,en}.toml`; Create `web/static/colliculus-favicon.svg` (Kopie aus Colliculus)

**Produces:** `AppSettings.colliculus: bool`, `AppSettings.companions() -> tuple[Companion, ...]` nicht hier, sondern `companions.switched_on(settings) -> list[Companion]`; Routen `/colliculus`, `/colliculus/start`, `/colliculus/stop`, `/settings/colliculus`, Karte `colliculus`.

- [x] Tests: `[app] colliculus` muss ein bool sein; die Übersichts-, Seitenleisten- und Schaltertests von Thalamus auch für Colliculus; beide an ergibt zwei Zeilen in einer Karte, Thalamus zuerst; einen ausschalten lässt den anderen Schlüssel stehen; der Start der App startet beide; rot
- [x] Texte: `[thalamus]` wird `[apps]` mit `{name}`; je App nur Zweck und Hilfe. Colliculus: „findet die Fragen, über die es sich zu sprechen lohnt“ / „finds the questions worth talking about“
- [x] Umsetzen, Suite grün, Commit `feat(app): start Colliculus with Spine, open it and stop it`

### Task 3: Spine: Doku und Blick im Browser

**Files:** Modify `docs/app.md`, `docs/app-daily-work.md`, `docs/app-settings.md`, `docs/install.md`, `README.md`, `CHANGELOG.md`

- [x] Überall, wo Thalamus als Begleit-App steht, Colliculus dazu; Changelog unter Unreleased
- [x] Instanz mit eigenem `HOME` und Port: Schalter an und aus, Übersicht, Seitenleiste, hell, dunkel, schmal; Colliculus aus einer Kopie des letzten Commits
- [x] Commit `docs(app): Colliculus as a companion app`

### Task 4: Dr.Thimble: Zip, Installer, Doku

**Files:** Modify `build_zip.py`, `installer/{install.sh,install.ps1,README.txt}`, `docs/{contract,building,versions}.md`, `README.md`, `pyproject.toml`, `tests/*`

**Produces:** `--colliculus PATH`; `assemble(build, wheels: dict[str, Path], constraints: dict[str, Path], dest_dir, commits=None)`; `check_shared_files(exports: dict[str, Path])`; Platzhalter `{colliculus_version}`, `{colliculus_commit}`; `quit_companion`/`Stop-Companion`.

- [x] Tests für den Zip-Bau: die nach Teil parametrisierten bekommen `colliculus`; die Dateien im Zip; je gemeinsamer Datei genau die Teile, die sie haben; rot, umsetzen, grün, Commit `feat(build): Colliculus goes into the zip`
- [x] Tests für die Installer: Reihenfolge Spine, Thalamus, Colliculus; nicht gestartet; fehlendes `colli` übergangen; gescheitertes Beenden hält nichts auf; Deinstallieren; rot, umsetzen, grün, Commit `feat(installer): install Colliculus with Spine and Thalamus`
- [x] Doku, Commit `docs: Colliculus in the contract, the build and the README`

### Task 5: Colliculus: Übersicht und Link (nach Freigabe)

**Files:** Create `src/colliculus/interfaces/web/{spine,overview}.py`, `templates/{overview,_companions,spine}.html`, `static/spine-favicon.svg`, Tests `tests/interfaces/web/test_{spine,overview}.py`; Modify `web/__init__.py`, `state.py`, `render.py`, `questions.py`, `settings.py`, `session.py`, Vorlagen, Texte, Doku

Colliculus ist inzwischen umgebaut (`colliculus/`, `colliculus_app/`); die Dateien liegen deshalb in `colliculus_app/web/`, die Tests in `tests/test_app_{spine,overview}.py`.

**Produces:** `Store.last_born() -> tuple[str, int] | None`, `Store.last_answered() -> str | None`; Routen `/overview`, `/overview/companions`, `/overview/spine/start`, `/spine` wie bei Thalamus.

- [x] Vorher den dann aktuellen Stand lesen und diesen Task daran anpassen
- [x] Tests für `spine.py` aus Thalamus übernehmen; Übersicht: leer, mit Fragen, Suche ohne Fund, gescheiterte Suche, laufende Suche, fehlende `spine.toml`; **keine Zahl offener Fragen**; Startseite ist `/overview`; Einstellungen haben kein Feld `include`, und ein trotzdem gesendetes ändert nichts; rot
- [x] Umsetzen, Suite und `uvx ruff check` grün, Blick im Browser, Doku, Commits

### Task 6: Alles zusammen

- [x] Zip aus den drei Branches bauen; mit eigenem `HOME` installieren, aus Spine starten, in beide Richtungen öffnen, Update, Deinstallieren
- [x] Prüfung über alle Branches, Befunde beheben, Liste für den Nutzer
