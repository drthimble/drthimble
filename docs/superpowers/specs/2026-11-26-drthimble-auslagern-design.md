# Den Installer als DrThimble auslagern: Entwurf (kurz)

Status: **Freigegeben (2026-11-26).**
Quelle: knowledge-pipeline (Spine) `v2/develop` `da6a659`; Thalamus (knowledge-proxy) `v2/develop`.

## Warum

Das installierbare Paket aus Spine, Thalamus und später dem News-Radar heißt **Dr.Thimble**
(voll: **Dr. Thaddeus C. Thimble's Marvellous Remembering Engine**). Bisher baut Spine das Paket
für alle (`tools/build_app_zip.py`, `tools/installer/`). Der Nutzer will den Installer
auslagern statt in Spine umzubenennen: ordentlicher, ein Umbau statt zwei, und Spine baut nicht
mehr das Paket für alle. Spine und Thalamus werden zu gleichrangigen Teilen.

## Ziele

- Eigenes Projekt `drthimble` mit Zip-Bau, Installern (macOS/Linux `install.sh`, Windows
  `install.ps1` + `install.cmd`), Icons und Tests.
- Direkt umbenannt: Anzeigename „Dr.Thimble“, voller Name sichtbar (README-Titel,
  Installer-Begrüßung, Bundle-Metadaten, README im Zip, Beschreibung der Verknüpfung).
- Dateinamen ohne Punkt: `DrThimble-<version>.zip`, Ordner `DrThimble-<version>/`,
  `~/Applications/DrThimble.app`, Startmenü `DrThimble.lnk`; Bezeichner `drthimble`.
- Paket-Icon überall das Gentleman-Icon (`icon/drthimble-logo.svg`, Minze): `drthimble.icns`
  im Bundle, `drthimble.ico` für die Windows-Verknüpfung. Das Spine-Icon kommt im Paket nicht vor.
- In Spine verschwindet, was umgezogen ist; `docs/app.md` und `README.md` verweisen auf
  DrThimble.

## Nicht-Ziele

- Keine Änderung an Spine oder Thalamus selbst: uv-Werkzeuge `spine`, `thalamus`, Befehle
  `spine`, `spine-app`, `thalamus`, Instanz-Ordner, Spines Schalter/Karte/Seitenleiste für
  Thalamus und Spines eigene Icons bleiben.
- Keine Migrationshilfe: ein altes `~/Applications/Spine.app` bzw. `Spine.lnk` löscht der Nutzer
  von Hand; der Installer räumt es nicht weg.
- Keine übernommene Git-Historie (kein `filter-repo`): Neustart mit Vermerk „übernommen aus
  knowledge-pipeline da6a659“.
- Windows bleibt „gebaut, nicht erprobt“ (pwsh fehlt auf dem Mac).

## Wege

- **A, gewählt (vom Nutzer):** eigenes Repo, Dateien kopiert und dort umbenannt; Spine räumt auf.
- **B, verworfen (vom Nutzer):** in Spine umbenennen. Zwei Umbauten, und Spine bliebe der Bauer
  des Pakets für alle.
- **C, verworfen (vom Nutzer):** Historie per `filter-repo`/Subtree mitnehmen. Lohnt nicht.

## Aufbau

```
drthimble/
  README.md        Titel mit vollem Namen; Installieren, Zip bauen, Vertrag
  pyproject.toml   [project] name = "drthimble", version = "0.1.0"; kein Paket, nur Version + pytest
  build_zip.py     --spine PATH --thalamus PATH [--out-dir DIR]  → dist/DrThimble-<version>.zip
  installer/       install.sh, install.ps1, install.cmd, README.txt, drthimble.icns, drthimble.ico
  icon/            drthimble_logo.py, drthimble-logo.svg, drthimble-logo-violet.svg, build_icons.py
  tests/           test_build_zip.py, test_install_sh.py, test_install_windows.py
  docs/superpowers/  dieser Entwurf und der Plan
```

## Festlegungen

1. **Version (Wahl):** Das Zip trägt DrThimble' eigene Version aus `pyproject.toml` (Regex,
   kein `tomllib`: `build_zip.py` läuft auch unter macOS `/usr/bin/python3` 3.9). `README.txt`
   im Zip nennt alle drei: `{version}`, `{spine_version}`, `{thalamus_version}`.
2. **Zwei gleichrangige Checkouts:** `--spine` und `--thalamus` sind beide Pflicht; jeder muss
   ein Ordner mit `pyproject.toml` sein, dessen `[project]` `name = "spine"` bzw.
   `name = "thalamus"` hat. Beide Wheels sdist-first mit `uv build`, wie bisher.
3. **Python-Pin beim Bauen prüfen (Wahl):** Die Skripte pinnen `3.14`. `build_zip.py` bricht mit
   rc 2 ab, wenn die Untergrenze von `requires-python` (`>=X.Y`) in Spine oder Thalamus nicht
   genau diese Version ist, oder wenn `install.sh` und `install.ps1` verschiedene Pins haben.
   Das ersetzt den bisherigen Test gegen Spines `pyproject.toml`.
4. **Skriptnamen (Wahl):** `install.sh`, `install.ps1`, `install.cmd` bleiben so; der Name
   steckt im Ordner `DrThimble-<version>/`.
5. **macOS-Bundle:** `~/Applications/DrThimble.app`, `CFBundleExecutable` `DrThimble`,
   `CFBundleName` `DrThimble`, `CFBundleDisplayName` `DrThimble` mit
   `LSHasLocalizedDisplayName` true und `CFBundleDevelopmentRegion` `en`, `CFBundleIdentifier`
   `local.drthimble.app`, `CFBundleIconFile` `drthimble`, voller Name in
   `NSHumanReadableCopyright` und `CFBundleGetInfoString`. Der Finder zeigt „Dr.Thimble“ über
   `en.lproj/InfoPlist.strings` (`CFBundleDisplayName = "Dr.Thimble";`), denn macOS zeigt einen
   Anzeigenamen nur lokalisiert und nur, wenn sein unlokalisierter Wert dem Dateinamen gleicht.
   Das Programm startet weiter
   `spine-app` im Hintergrund. Linux: keine Verknüpfung, wie bisher.
6. **Windows-Verknüpfung (Wahl):** Der Installer kopiert `drthimble.ico` nach
   `%LOCALAPPDATA%\drthimble\drthimble.ico`; `DrThimble.lnk` im Startmenü zeigt darauf, Ziel ist
   weiter `spine-app.exe`, die Beschreibung nennt den vollen Namen. Deinstallieren entfernt den
   Ordner `%LOCALAPPDATA%\drthimble`. `install.ps1` bleibt ASCII (der volle Name ist ASCII).
7. **Begrüßung:** Installer-Ausgabe beginnt mit dem vollen Namen und der DrThimble-Version,
   danach wie bisher „installing Spine … / Thalamus …“. Die Version setzt `build_zip.py` ein:
   es ersetzt `{version}`, `{spine_version}` und `{thalamus_version}` in allen vier Textdateien
   des Zips (bisher nur in `README.txt`). Die Info.plist trägt so DrThimbles Version.
8. **Icons:** `icon/build_icons.py` (macOS, Chrome headless + iconutil, wie bisher) baut aus
   `icon/drthimble-logo.svg` `installer/drthimble.icns` und `installer/drthimble.ico`; beide
   werden committet und vom Zip mitgenommen.
9. **Vertrag im README:** Werkzeugnamen `spine`/`thalamus` und Befehle `spine`, `spine-app`,
   `thalamus`; `spine-app --quit` (rc 0 beendet, rc 2 nicht beendet/Instanz unlesbar);
   `thalamus app --quit` (Fehler hält nicht auf); Extra `spine[app]`; Thalamus-Start mit
   `thalamus app --include <spine.toml>`; Wheel-Namen `<projekt>-<version>-py3-none-any.whl`;
   Projektnamen in `pyproject.toml`; Python-Pin; Instanz-Ordner.
10. **Spine räumt auf:** weg sind `tools/build_app_zip.py`, `tools/installer/` (mit
    `spine.icns`), `tests/test_app_zip.py`, `tests/test_installer_sh.py`,
    `tests/test_installer_windows.py`, `icon/drthimble*`. `icon/build_app_icons.py` baut nur
    noch `spine_app/web/static/spine.ico` (Favicon). `docs/app.md` „Installing“ verweist auf
    DrThimble (Abschnitt „For development“ bleibt), `README.md` ebenso, `.gitignore`-Kommentar
    angepasst.
11. **Git:** drthimble auf `main` lokal, erst Entwurf + Plan, dann die Übernahme mit Vermerk;
    Push nach Sichtung durch den Nutzer. Spine im Worktree-Branch; Merge/Push nur nach
    Rückfrage. Zip bauen und installieren nur nach Rückfrage.

## Dem Umsetzer überlassen

Formulierungen der Texte, genaue Testaufteilung, wie die Tests ohne Spines `pyproject.toml`
auskommen (z. B. feste `"3.14"` in den Tests), Feinheiten des Info.plist.
