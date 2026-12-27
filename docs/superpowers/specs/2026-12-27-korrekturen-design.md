# Korrekturen: Widersprüche im Wiki auflösen

Stand: 27.12.2026, Entwurf, noch nicht freigegeben. Betrifft Spine und Colliculus.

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

Wird ein Widerspruch nur weggelegt, steht statt „Entscheidungen“ der Abschnitt **Nicht weiter verfolgt** mit
dem Betreff. Die Überschriften kommen wie bei den Chats aus dem Sprachpaket des Wikis. Spine legt die Dateien
so an; von Hand genügt auch einfacher Text ohne Abschnitte.

- **Pflicht sind `author`, `topics` und der Text.** Ohne `chat_date` gilt das Datum am Anfang des Dateinamens.
  Eine Datei ohne Datum oder Autor oder mit unbekanntem Thema steht in `_meta/review.md`; ohne Autor wird
  sie trotzdem benutzt.
- **Der Autor ist für Menschen da**: Er sagt, wer etwas geklärt hat. Das Modell bekommt ihn nicht, für die
  Regel zählt nur das Datum.
- **Eine Korrektur zählt nach Datum, nicht nach Rang.** Sie schlägt, was älter ist; ein neuerer Chat löst
  sie ab. So veraltet sie von selbst. Gegen die Seite eines Menschen bleibt der Widerspruch sichtbar.
- **Für Spine ist sie eine Quelle wie ein Chat**, mit eigener Art (`correction`). Sie läuft damit durch
  den vorhandenen Weg: einarbeiten, wenn sie neu ist; Seite neu aufbauen, wenn sie geändert oder gelöscht
  wird; zeitlich einsortiert zwischen den Chats.
- **Wird ein Thema geteilt**, zieht die Korrektur mit um wie ein Chat (Spine ändert dann ihr `topics`).
- **Sie zählt nicht als Chat:** nicht für die Entscheidung, ob ein Thema eine Seite bekommt, nicht in
  Jahreslisten, nicht für Hindsight.
- Auf der Themenseite ist sie als Quelle verlinkt.

**Warum mit Unterstrich:** Solche Ordner überspringen Spine und Thalamus heute schon bei der Suche nach
Seiten. Sonst gälte jede Datei als geprüfte Seite eines Menschen: Sie stünde immer über allen Chats, und
Agenten fänden auch überholte Korrekturen als gesicherte Fakten.

**Zu ändern:** `topics.py`/`state.py` (einlesen), `pagefile.py` (Quellenangabe, bisher nur
`<Jahr>/<Name>` oder `@Seite`), `plan.py` und `pages.py` (einplanen, teilen), `synth.py` und
`prompts/page.md` (die Art und ihre Regel), `report.py`, `SCHEMA.md`, Doku.

## Teil 2: Spine holt Antworten bei Colliculus ab

| Der Nutzer | Colliculus meldet | Spine legt an |
|---|---|---|
| beantwortet | das Ergebnis | Korrektur mit dem Ergebnis |
| löscht, „Nicht noch mal“ | erledigt, ohne Text | Korrektur mit „Nicht weiter verfolgt“ und dem Betreff |
| später | nichts | nichts |
| (Modell sortiert aus) | nichts | nichts |

- **Abruf:** `colli corrections` schreibt JSON auf die Standardausgabe: Kennung, Wiki (Name der Senke),
  Thema, Betreff, Datum, Text oder `null`. Nur lesend, auch während die App läuft. Kein Token und kein
  Port nötig, wie bei `colli app --url`.
- **Wann:** zu Beginn jedes Laufs, der Themenseiten schreibt, wenn `[app] colliculus` an ist. Fehlt
  Colliculus oder antwortet es nicht, läuft Spine weiter und nennt es im Bericht.
- **Einmal:** Der Dateiname enthält die Kennung (`2026-12-27-colliculus-7f3k.md`). Gibt es ihn schon,
  passiert nichts; von Hand geänderte Dateien bleiben unberührt.
- **Gemerkt bis angekommen:** Colliculus hält jede Meldung, bis der Eintrag von der Themenseite
  verschwunden ist, dann vergisst es sie. Von einer gelöschten Frage bleiben so lange Betreff und Thema.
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

- Hält sich das Modell daran? Probe mit Kopien: Korrektur löst auf; neuerer Chat löst Korrektur ab; reine
  Löschung nimmt nur den Widerspruch weg; nach völligem Neuaufbau bleibt es dabei.
- Eine ältere Spine-Fassung an demselben Wiki überspringt den Ordner und baut Seiten ohne Korrekturen
  auf. Alle Instanzen brauchen die neue Fassung.

## Reihenfolge

1. **Probe** der Regel mit dem echten Modell.
2. **Teil 1**, dann von Hand mit einem echten Widerspruch ausprobieren.
3. **Teil 2.** Bereits gegebene Antworten auf Widersprüche, deren Eintrag noch steht, werden beim ersten
   Abruf mit abgeholt.
