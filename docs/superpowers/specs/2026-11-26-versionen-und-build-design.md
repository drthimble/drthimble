# Release-Nummern und Build-Nummer: Entwurf (kurz)

Status: **Freigegeben (2026-11-26).**
Stand: drthimble `main` `c02df6c`, Spine `v2/develop` `5de5eba`, Thalamus `v2/develop` `758e3cf`.

## Warum

Wer Dr.Thimble installiert hat, soll in den Einstellungen sehen, was installiert ist. Der Nutzer
arbeitet meist nur an einem Teil gleichzeitig. Deshalb zählen Spine und Thalamus ihre
Release-Nummern getrennt, und das Paket bekommt nur eine Build-Nummer: Ein Paket ist effektiv
nur ein Build.

## Festlegungen

1. **Release-Nummern** folgen dem Schema Haupt.Feature.Bugfix (`2.1.3`). Vorabversionen werden in
   Pythons Schreibweise (PEP 440) notiert, als `rc`, `b` oder `a`, also etwa `2.0.0rc1`. Die
   Schreibweise `-pre` normalisiert Python stillschweigend und ist darum nicht zulässig. Spine
   und Thalamus starten beide bei **`2.0.0rc1`**. Jeder Teil erhöht seine Nummer selbst, in
   seiner eigenen `pyproject.toml`.
2. **Build-Nummer** in Ortszeit:
   - Zwei Ziffern für das Jahr.
   - Der Monat als Buchstabe, `a` für Januar bis `l` für Dezember.
   - Zwei Ziffern für den Tag.
   - Die Stunde als Buchstabe, `a` für 0 Uhr bis `x` für 23 Uhr.
   - Zwei Ziffern für die Minute.

   Ein Beispiel: 26.11.2026 um 15:07 ergibt `26k26p07`. Die Nummer hat immer acht Zeichen, zählt
   hoch und sortiert sich als Text richtig. Sie ist bis auf die Minute eindeutig; mehrere Builds
   in derselben Minute kommen nicht vor. Vorlage war das Snippet `custom_datetime_str.py` des
   Nutzers. Anders als dort zählt die Stunde ab 0 statt mit `hour-1`, es gibt keine Sekunden und
   keine Kurzform.
3. **Stempeln:** `build_zip.py` erzeugt die Build-Nummer einmal je Lauf. Jeden Teil baut es aus
   `git archive HEAD` seines Checkouts in einem temporären Ordner. Dort ergänzt es die
   `version` in `[project]` zu `<release>+<build>`, als lokale Version nach PEP 440. Das Wheel
   heißt dann etwa `spine-2.0.0rc1+26k26p07-py3-none-any.whl`. Am Checkout selbst ändert sich
   nichts.
4. **Unkommittete Änderungen:** `git archive` nimmt nur Committetes mit. Hat ein Checkout
   unkommittete Änderungen an versionierten Dateien, bricht `build_zip.py` deshalb mit rc 2 ab und
   sagt, dass erst committet werden muss. So fehlt nichts stillschweigend. Unversionierte Dateien
   wie `.idea/` stören nicht. Auch eine Release-Nummer, die schon eine lokale Version (`+`)
   trägt, führt zu rc 2.
5. **Paket:** Das Zip heißt `DrThimble-<build>.zip` und enthält den Ordner `DrThimble-<build>/`.
   - Die Platzhalter heißen `{build}`, `{spine_version}` und `{thalamus_version}`. Die
     Versionen der Teile stehen dort ohne Build.
   - Die Begrüßung lautet `… (Dr.Thimble build <build>)`.
   - In der Info.plist tragen `CFBundleShortVersionString` und `CFBundleVersion` die Build-Nummer.
   - drthimble selbst führt keine Version mehr. Der Eintrag in der eigenen `pyproject.toml`
     bleibt nur, wenn uv ihn verlangt, und dann als `0` mit einem Kommentar.
6. **Anzeige in Spine:** Die Karte **Instance** auf der Seite *Data & instance* bekommt die Zeile
   „Version“ mit „Spine 2.0.0rc1 · Build 26k26p07“. Den Wert liest Spine aus seinen installierten
   Metadaten (`importlib.metadata.version("spine")`) und teilt ihn am `+`. Ohne Build, etwa beim
   Start aus dem Quellcode mit `uv run`, steht dort nur die Release-Nummer. Die Texte gibt es auf
   Englisch und Deutsch, und sie sagen, was die beiden Nummern bedeuten.
7. **Anzeige in Thalamus:** Auf jeder Seite steht in der Seitenleiste Release und Build, wie bei
   Spine. `thalamus.__version__` liest künftig aus den Metadaten, statt die Version doppelt zu
   führen; so meldet auch der MCP-Server den Build.
8. **README von DrThimble:** Es beschreibt beide Schemata und sagt, wann man welche Nummer
   erhöht. Die Zeile „raise version before every zip“ entfällt.

## Verworfen

- **Eine gemeinsame Release-Nummer für alle Teile.** Sie passt nicht zur Arbeitsweise, bei der
  der Nutzer meist nur an einem Teil arbeitet.
- **Build-Nummer in einer Datei, die der Installer schreibt und Spine liest.** Das würde Spine
  wieder an DrThimble koppeln. Die lokale Version reist dagegen im Wheel mit.
- **Den Checkout direkt bauen.** Dafür müsste man die Version im Arbeitsbaum ändern, und
  unkommittete Änderungen würden stillschweigend mitgebaut.

## Rahmen

Merge und Push in knowledge-pipeline und knowledge-proxy laufen nur nach Rückfrage, ebenso Bau
und Installation des neuen Zips. Die Commits in drthimble gehen auf `main`. Thalamus wird in
einem eigenen Worktree auf `v2/develop` geändert. Auf dem Branch `v2/plan-19-ui-log` ändert eine
andere Session gerade die Oberfläche von Thalamus; die Änderung an der Seitenleiste bleibt
deshalb klein.
