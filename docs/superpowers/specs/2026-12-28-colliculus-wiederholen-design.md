# Colliculus: Fragen wiederholen und selbst eintragen

Stand 28.12.2026. Kurzer Entwurf, nur für das Repo `colliculus`, aufgesetzt auf `feature/widersprueche`.

## Warum

Die meisten Fragen sind mit einer Antwort geklärt. Einige wenige bleiben über Jahre offen, etwa „Gibt es inzwischen
ein besseres lokales KI-Modell?“. Heute entscheidet Colliculus das allein: Was an drei verschiedenen Tagen gefragt
wurde, kommt nach der Antwort immer wieder, alles andere nie. Künftig entscheidet der Nutzer. Außerdem soll er eigene
Fragen eintragen können.

## Wiederholen

Jede Frage hat eine Zahl: **Wiederholen alle … Tage**, 0 bis 365.

- **0** ist der Standard, für alle Fragen, auch für die heute als wiederkehrend erkannten. Beantwortet heißt erledigt.
- **Größer als 0:** Die Frage bleibt nach einer Antwort bestehen und kommt so viele Tage nach der Antwort wieder. Der
  Agent bekommt die früheren Antworten mit, wie heute.
- **Geschützt:** Solange die Zahl über 0 steht, lässt sich die Frage nicht löschen: nicht über MCP, nicht im Browser
  („Löschen“ und „Nie wieder“ fehlen dort) und nicht beim Aufräumen, wenn ihre Chats aus Spine verschwinden. „Später“
  geht weiterhin.
- **Zahl ändern:** Der Termin rechnet sich neu ab der letzten Antwort. Liegt er schon zurück, kommt die Frage sofort.
- **Unter „Erledigt“** macht eine Zahl über 0 die Frage wieder aktiv.
- **Zurück auf 0:** Eine schon beantwortete Frage wandert zu „Erledigt“, eine unbeantwortete bleibt offen.
- **Widersprüche** werden nur einmal gefragt. Ihre Zahl ist immer 0, der Browser zeigt das Feld nicht, und MCP lehnt
  eine andere Zahl ab. Das gilt für die ganze Liste eines Wikis, auch für Folgefragen aus einem Widerspruch.

Der Rhythmus nach Häufigkeit (`rhythm`, `SHORTEST_RHYTHM`) entfällt. Die Suche nach Wiederkehrendem bleibt: Sie findet
gute Fragen, und „an 19 Tagen gefragt“ bestimmt weiter die Reihenfolge.

Weil auch oft gestellte Fragen nun erledigt sein können, muss diese Suche die erledigten kennen. Sonst legt sie sie
aus alten Chats neu an. Sie legt eine erledigte Frage nie neu an. Fragt der Nutzer später in einem neuen Chat wieder
danach, kann die Suche in neuen Chats sie wie bisher nach ihrer Frist erneut aufnehmen.

### Im Browser

```
Gibt es inzwischen ein besseres lokales KI-Modell …?
An 19 Tagen gefragt · ↻ alle 90 Tage
[Darüber reden] [Später]        Wiederholen alle [ 90 ] Tage
```

Das Zeichen ↻ mit der Zahl steht auch bei den zurückgestellten Fragen. So sind alle wiederkehrenden zu erkennen.

### Über MCP

Neues Werkzeug `repeat_question(id, days)`, 1 bis 365, für offene und erledigte Fragen. 0 lehnt es ab und verweist auf
den Browser. `next_questions` liefert die Zahl mit. `mark_question` lehnt `delete` und `never` bei geschützten Fragen ab
und sagt, warum.

Anleitung für den Agenten: Bei einer Frage, die an mindestens drei Tagen gestellt wurde und auf 0 steht, fragt er nach
der Antwort einmal, ob sie wiederkommen soll, und schlägt eine Zahl vor. Er setzt sie nur nach einem Ja.

## Eigene Fragen

- **Browser:** ein Eingabefeld oben auf der Seite „Fragen“, daneben die Zahl (Standard 0). Nur in der Liste der
  eigenen Chats, nicht bei den Widersprüchen.
- **MCP:** neues Werkzeug `add_question(question, about, days)`, wenn der Nutzer sagt, dass er sich eine Frage merken
  will. `about` und `days` sind freiwillig.
- Der Text bleibt wörtlich, ohne Sprachmodell. Gibt es dieselbe Frage schon offen, entsteht keine zweite; die
  vorhandene gilt dann als seine eigene.
- Eigene Fragen stehen in der Reihenfolge so weit oben wie die oft gestellten.
- Das Aufräumen lässt sie stehen, obwohl kein Chat zu ihnen gehört. Bei Zahl 0 sind sie normal löschbar.
- Die Suche in neuen Chats bekommt sie zu sehen, obwohl sie kein Thema haben, damit sie nicht doppelt entstehen.

## Speichern

Eine neue Tabelle in `colliculus.db`, je Frage höchstens eine Zeile: die Zahl der Tage und ob der Nutzer sie selbst
eingetragen hat. Keine Zeile heißt 0 und nicht selbst eingetragen. Bestehende Tabellen bleiben, wie sie sind, also ist
keine Migration nötig. Wird die Frage gelöscht, geht die Zeile mit.

## Erwogene Wege

1. **Zahl je Frage** (gewählt, Idee des Nutzers): sichtbar, jederzeit änderbar, ein Begriff für alles.
2. **Zeitangabe bei jeder Antwort:** Vergisst der Agent sie, ist die Frage weg, und im Browser sieht man nicht, was
   wiederkommt.
3. **Nur ein Haken:** ohne eigenen Abstand; ein Modellvergleich und eine Jahresfrage kämen gleich oft.

## Nicht dabei

- Der Blick alle fünf Minuten bleibt vorerst, wie er ist. Im Hinterkopf: Suche nur auf Klick, dann ohne die große Suche
  bei jedem Klick.
- Antworten im Browser. Fragen werden weiter nur im Gespräch mit dem Agenten beantwortet.
- Den Text einer Frage bearbeiten.

## Fertig, wenn

- Tests decken ab: 0 und größer 0 nach der Antwort, Ändern und Zurücksetzen, den Schutz auf allen drei Wegen, Widersprüche,
  eigene Fragen beim Aufräumen und keine Neuanlage erledigter Fragen.
- Beide Sprachen, `docs/how-it-works.md`, `docs/architecture.md` und `CHANGELOG.md` passen dazu.
