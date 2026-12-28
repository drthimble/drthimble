# Korrekturen: Widersprüche im Wiki auflösen

Stand: 28.12.2026, freigegeben und gebaut auf `feature/korrekturen` in Spine und Colliculus. Betrifft Spine und Colliculus.

## Worum es geht

Themenseiten zeigen offene Widersprüche, Colliculus macht daraus Fragen, der Nutzer beantwortet sie im
Gespräch. Der Rückweg fehlt: Das Gespräch wird zwar ein Chat, landet aber oft bei einem anderen Thema.
Beim ersten Versuch wurde die Frage beantwortet, der Widerspruch blieb stehen.

**Ziel:** Eine Klärung erreicht genau die Seite, auf der der Widerspruch steht. Auch von Hand, ohne
Colliculus.

**Nicht Ziel:** Colliculus schreibt in kein Wiki. Seiten von Menschen ändert weiterhin nur der Mensch.
Andere Fragen als Widersprüche holt Spine nicht ab, deren Gespräche kommen als Chats.

## Teil 1: der Ordner `_corrections/` (Spine)

Eine Datei je Korrektur, Name frei, aufgebaut wie eine Chat-Datei, nur kürzer:

```
_corrections/2026-12-27-werkstatt.md
---
author: "sam"
title: "Werkstatt heizen"
chat_date: "2026-12-27"
topics: ["home/workshop"]
---

# Werkstatt heizen

Korrektur · 2026-12-27

## Entscheidungen

- Es wird nicht mehr geheizt. „Bleibt auf 15 Grad“ (2.3.2026) ist überholt.
```

Die Überschriften kommen wie bei den Chats aus dem Sprachpaket des Wikis. Spine legt die Dateien so an; von
Hand genügt auch einfacher Text ohne Abschnitte.

**Einen Widerspruch nur weglegen** (ohne zu sagen, was gilt) macht der Code, ohne Sprachmodell: Statt
„Entscheidungen“ steht der Abschnitt **Nicht weiter verfolgt** mit dem Betreff, und der Kopf nennt in
`conflict` die Quellen des Eintrags. Spine nimmt den passenden Eintrag aus den Seitendaten und schreibt die Seite neu, ohne Aufruf: höchstens einen
je Korrektur, erkannt an seinen Quellen und dazu am Betreff oder an mehr als der Hälfte seiner Wörter. Im
Zweifel bleibt er stehen; noch einmal gefragt zu werden ist besser, als einen anderen still zu verlieren. Nach jedem späteren Schreiben durch
das Modell läuft dieselbe Prüfung, so kommt er nicht zurück. Hat der Eintrag eine Quelle, die neuer ist als
die Korrektur, bleibt er: Das Thema ist wieder offen. Eine solche Datei geht nie an das Modell; Stand,
Entscheidungen und Verlauf bleiben, wie sie sind.

- **Pflicht sind `author`, `topics` und der Text.** Ohne `chat_date` gilt das Datum am Anfang des Dateinamens.
  Eine Datei ohne Datum oder Autor oder mit unbekanntem Thema steht in `_meta/review.md`; ohne Autor wird
  sie trotzdem benutzt.
- **Der Autor ist für Menschen da**: Er sagt, wer etwas geklärt hat. Für die Regel zählt nur das Datum.
  Dem Modell sagt die Anleitung nichts über ihn; er steht nur wie bei jedem Chat in der Kopfzeile.
- **Eine Korrektur zählt nach Datum, nicht nach Rang.** Sie schlägt, was älter ist; ein neuerer Chat löst
  sie ab. So veraltet sie von selbst. Gegen die Seite eines Menschen bleibt der Widerspruch sichtbar.
- **Das Modell bekommt sie als gewöhnlichen Chat**, ohne neue Regel in der Seitenanleitung (Probe unten). Sie
  läuft damit durch den vorhandenen Weg: einarbeiten, wenn sie neu ist; Seite neu aufbauen, wenn sie geändert oder gelöscht
  wird; zeitlich einsortiert zwischen den Chats.
- **Wird ein Thema geteilt**, zieht die Korrektur mit um wie ein Chat (Spine ändert dann ihr `topics`).
- **Sie zählt nicht als Chat:** nicht für die Entscheidung, ob ein Thema eine Seite bekommt, nicht in
  Jahreslisten, nicht für Hindsight.
- Auf der Themenseite ist sie als Quelle verlinkt.

**Warum mit Unterstrich:** Solche Ordner überspringen Spine und Thalamus heute schon bei der Suche nach
Seiten. Sonst gälte jede Datei als geprüfte Seite eines Menschen: Sie stünde immer über allen Chats, und
Agenten fänden auch überholte Korrekturen als gesicherte Fakten.

**Zu ändern:** `topics.py`/`state.py` (einlesen), `pagefile.py` (Quellenangabe, bisher nur
`<Jahr>/<Name>` oder `@Seite`), `plan.py` und `pages.py` (einplanen, teilen), `report.py`, `SCHEMA.md`, Doku.

## Teil 2: Spine holt Antworten bei Colliculus ab

| Der Nutzer | Colliculus meldet | Spine legt an |
|---|---|---|
| beantwortet | das Ergebnis | Korrektur mit dem Ergebnis |
| löscht, „Nicht noch mal“ | erledigt, ohne Text | Korrektur mit „Nicht weiter verfolgt“ und dem Betreff |
| später | nichts | nichts |
| (Modell sortiert aus) | nichts | nichts |

- **Abruf:** `colli corrections` schreibt JSON auf die Standardausgabe: Kennung, Wiki (Name der Senke),
  Thema, Betreff, Quellen des Eintrags, Datum, Text oder `null`. Nur lesend, auch während die App läuft. Kein Token und kein
  Port nötig, wie bei `colli app --url`.
- **Wann:** zu Beginn jedes Laufs, der Themenseiten schreibt, wenn `[app] colliculus` an ist. Fehlt
  Colliculus oder antwortet es nicht, läuft Spine weiter und nennt es im Bericht.
- **Einmal:** Kennung und Zeitpunkt sagen, ob Spine eine Antwort schon hat (`2026-12-27-colliculus-7f3k.md`).
  Eine spätere Antwort oder Löschung derselben Frage wird eine weitere Datei; vorhandene bleiben unberührt.
- **Gemerkt bis angekommen:** Colliculus hält jede Meldung, bis der Eintrag von der Themenseite
  24 Stunden lang verschwunden ist, dann vergisst es sie (während Spine eine Seite neu schreibt, fehlt er kurz). Von einer gelöschten Frage bleiben so lange Betreff, Thema und Quellen.
  Neue Tabelle, keine Änderung an vorhandenen.
- **Geteilte Wikis:** Antworten gelten als Aussage ihres Autors. Löschungen übernimmt Spine nur, wenn der
  Autor dieser Instanz der Maintainer ist, sonst verschwände der Widerspruch für alle.

**Folge fürs Löschen:** Bei einem Widerspruch heißt es künftig auch „nimm ihn aus dem Wiki“. Das steht dann
am Knopf. Bei Fragen aus Chats ändert sich nichts.

## Verworfen

- **Schlusssatz im Gespräch, der das Thema nennt:** Agent und Modell müssten beide mitspielen; für
  Löschungen gibt es kein Gespräch.
- **Eine Datei mit allen Korrekturen:** gehört zu vielen Themen, jede Zeile schriebe alle Seiten neu.
- **Durchstreichen in der Liste:** sie wächst ohne Ende; der Verlauf hält die Änderung schon fest.
- **Als Datei unter `chats/`:** Colliculus und Hindsight müssten sie überspringen.

## Offen, vor dem Bauen zu klären

- Eine ältere Spine-Fassung an demselben Wiki überspringt den Ordner und baut Seiten ohne Korrekturen
  auf. Alle Instanzen brauchen die neue Fassung.

## Die Probe (27.12.2026)

Mit dem Modell des Nutzers, an Kopien, je vier Läufe; „eigene Art“ heißt: als `correction` gekennzeichnet, mit
eigenen Regeln in der Anleitung.

| Fall | als Chat | eigene Art |
|---|---|---|
| Korrektur löst den Widerspruch auf | 4 von 4 | 4 von 4 |
| ein neuerer Chat löst die Korrektur ab | 4 von 4 | 4 von 4 |
| beides nach völligem Neuaufbau | 8 von 8 | 8 von 8 |
| zwei echte Seiten | 8 von 8 | 4 von 4 (nur eine) |
| Seite eines Menschen behält Recht, Widerspruch sichtbar | 5 von 8 | 3 von 8 |

- Als Chat ist es also einfacher und nicht schlechter.
- Dass ein neuerer Chat die Seite eines Menschen manchmal überstimmt, gibt es auch ohne Korrekturen (heute 1
  von 8 Läufen). Das ist ein eigenes Thema und nicht Teil dieses Entwurfs.
- **Weglegen durch das Modell war unzuverlässig:** je nach Wortlaut 3 von 3 oder 0 von 4. Deshalb macht es der
  Code.

## Reihenfolge

1. **Teil 1**, dann von Hand mit einem echten Widerspruch ausprobieren.
2. **Teil 2.** Bereits gegebene Antworten auf Widersprüche, deren Eintrag noch steht, werden beim ersten
   Abruf mit abgeholt.

## Das Format zwischen beiden

`colli corrections [--config PATH]` schreibt genau ein JSON-Objekt (UTF-8) auf die Standardausgabe, Exit 0:

```json
{"version": 1, "corrections": [
  {"id": "q-7f3k", "wiki": "spine_wiki_full", "topic": "home/workshop", "subject": "Werkstatt heizen",
   "sources": ["2026/claude-chat-1a2b3c4d", "@home/shed.md"], "date": "2026-12-27T22:36:18+01:00",
   "text": "Es wird nicht mehr geheizt."}
]}
```

- `text` ist `null` für eine gelöschte oder nie wieder zu fragende Frage. `wiki` ist der Name der Senke,
  `sources` sind Spines Quellenangaben des Eintrags. Nichts zu melden: leere Liste. Fehler: Exit 2, Grund auf
  der Fehlerausgabe. Unbekannte Schlüssel übergeht der Leser; bei einer höheren `version` holt er nichts ab.
- Quellenangabe einer Korrektur in Seitendaten und Markern: `corrections/<Name>` für
  `_corrections/<Name>.md`, Name aus `[A-Za-z0-9][A-Za-z0-9_.-]*`.
- Kopf einer weggelegten: `dismissed: true`, dazu `conflict: [<Quellen>]`; von Hand genügt `dismissed: true`
  und der Betreff als `title`.
