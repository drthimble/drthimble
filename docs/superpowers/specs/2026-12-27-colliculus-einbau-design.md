# Colliculus gehört zu Dr.Thimble

Status: **freigegeben (2026-12-27).** Führt „Teil 3: Das Paket“ aus dem
[Entwurf von Colliculus](2026-12-26-colliculus-design.md) aus.

## Wozu

Die drei Apps sollen sich als eine Familie anfühlen, in der Oberfläche wie im Aufbau. Man benutzt
Colliculus ohne Terminal und ohne Pfadeingabe: Es wird mitinstalliert, Spine startet es, und beide
verlinken einander.

**Nicht-Ziele:** ein direkter Link zwischen Thalamus und Colliculus (Thalamus bleibt unverändert),
Veröffentlichung, CI, `release.yml`.

## Bauweisen

| Frage | Gewählt | Verworfen |
|---|---|---|
| Spines Zeile in Colliculus | **Eine Übersicht als Startseite**, wie bei den Geschwistern | In den Einstellungen oder auf „Fragen“: anderer Ort als in den anderen Apps |
| Code in Spine | **Ein Teil für beide Begleit-Apps**; sie unterscheiden sich nur in Name und Programm | Kopie von `spine_app/thalamus.py`: 250 Zeilen doppelt gepflegt |
| Code in Colliculus | **Angepasste Kopie** aus Thalamus mit gleichen Dateinamen und Adressen | Gemeinsame Bibliothek: eine vierte Abhängigkeit für drei Apps |

## Spine

- `[app] colliculus` (Standard aus) neben `[app] thalamus`; auf **Daten & Instanz** eine eigene Karte
  mit dem Schalter **Colliculus mit Spine starten**.
- Ist er an: Zeile in der Karte **Begleit-Apps** (Öffnen, Starten, Stoppen) und **Colliculus ↗** in
  der Seitenleiste, unter Thalamus. Spine ruft `colli app --include <spine.toml> --no-browser`,
  `colli app --url` und `colli app --quit`. Ausgaben in `logs/colliculus.log`.
- Beenden von Spine beendet Colliculus nicht.

## Colliculus

- **Übersicht** ist die Startseite. Oben **Jetzt suchen**, darunter drei Kacheln und zwei Karten:
  - **Nächste Frage**: ihr Text, Link zu **Fragen**.
  - **Neue Fragen**: wann zuletzt welche entstanden und wie viele; klein darunter die letzte Suche,
    auch eine, die nichts fand oder scheiterte.
  - **Beantwortet**: das Datum der letzten Antwort, ohne „vor 5 Wochen“ und ohne Warnfarbe; Link zu
    **Erledigt**.
  - **Server**: Adresse, wer sie erreicht, „Neustart nötig“, Link zu **Verbinden**.
  - **Begleit-Apps**: Spines Zeile wie bei Thalamus: Öffnen und Starten, kein Stoppen.
- **Keine Zahl offener Fragen.** Colliculus soll keine Pflichtliste sein.
- Die Suche und ihr Ergebnis ziehen von **Fragen** auf die Übersicht.
- **Spine ↗** in der Seitenleiste, solange die `colliculus.toml` eine `spine.toml` nennt.
- **Der Pfad** kommt vom Start (`--include`, von Hand oder durch Spine). Die Einstellungen zeigen ihn
  nur; fehlt er, nennt der Hinweis den Schalter in Spine und den Befehl.
- Colliculus kennt ein Spine, der letzte Start gewinnt. Zeigt der Pfad auf ein anderes, verschwinden
  beim nächsten Lauf die unbeantworteten Fragen, die nur aus Chats des alten stammen. Das steht in der Doku.
- Von gelöschten Fragen bleibt nichts; **Neue Fragen** nennt dann das Datum davor.

## Dr.Thimble

- `build_zip.py --colliculus PATH`, Pflicht wie die beiden anderen: gleiche Prüfungen für Checkout,
  Python, Commit, `uv.lock` und Wheel (Kommando `colli`).
- Gemeinsame Dateien: `base.css`, `htmx.min.js`, `locked.html`, `bye.html` und `spine-favicon.svg` in
  allen dreien gleich, `thalamus-favicon.svg` in Spine und Thalamus, `colliculus-favicon.svg` in
  Spine und Colliculus.
- Die Installer behandeln Colliculus wie Thalamus: beenden, installieren, nicht starten,
  deinstallieren; der Instanzordner bleibt.
- `contract.md` nennt Colliculus überall, wo es Thalamus nennt, dazu, was Colliculus von Spine liest.

## Reihenfolge

Spine, dann Dr.Thimble. Colliculus zuletzt, sobald die laufende Prüfung dort abgeschlossen ist; erst
danach entsteht ein Zip mit allen dreien.
