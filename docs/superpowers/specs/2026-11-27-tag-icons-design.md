# Tag-Icons für Spine, Thalamus, Dr.Thimble und Colliculus

Status: **Gestaltung freigegeben (2026-11-27).** Noch nicht eingebaut: weder als App-Icon noch in
den Oberflächen.

## Warum

Die Apps bekommen einen Tag- und einen Nachtmodus. Die gemalten Icons im Vanilla-WoW-Stil
bleiben für die Nacht. Für den Tag gibt es einen zweiten Satz als genaues Gegenteil: modern,
steril, minimal. Das helle Icon ist zugleich das **App-Icon**, weil eine `.icns` (macOS) oder
`.ico` (Windows) nicht mit dem Modus wechselt. macOS 26 könnte das zwar, aber nur für Icons aus
Apples Icon Composer, die Xcode in die App einbaut.

Der Tag-Satz darf ein Zeichen sein, das man nicht sofort deutet. Was es zeigt, erklärt der
Nachtmodus.

## Regeln

- Weiße Kachel mit runden Ecken in macOS-Proportionen (52 von 64 Einheiten, Ecke 11,6), mit
  leichtem Schatten.
- Ein Grau (`#9aa1a9`) und eine Linienstärke (2,4 Einheiten), runde Enden, kaum Flächen.
- Genau eine farbige Stelle, und zwar dort, wo das Nacht-Icon leuchtet. Die Farbe ist Minze
  (`#12a883`, Standard) oder Violett (405 nm, `#7b2ff0`), wie nachts, aber satter, damit sie auf
  Weiß trägt.

## Die vier Zeichen

- **Spine:** vier Wirbelkörper als schräge Säule, eine Bandscheibe farbig.
- **Thalamus:** ein offener, flacher Bogen als Schädeldecke, ein Strich darunter als Rückenmark,
  der Thalamus als farbiger Punkt.
- **Dr.Thimble:** Fingerhut und Zylinder als ein gerader Umriss (Trapez). Ein Querstrich ist die
  Krempe, einer der Rand, das Monokel ist ein farbiger Ring.
- **Colliculus:** der Augapfel blickt nach oben rechts, die Iris hat einen Glanzpunkt. Der Nerv
  hängt in einem Bogen nach unten zum Knoten, den vier farbigen Hügeln.

## Verworfen

- **Flächen statt Umrisse:** zu viel drauf, vor allem beim Gehirn.
- **Gehirn als Hirnform mit Furchen, als Kreisbogen oder als Oval mit Stamm in einem Strich:**
  zu lebendig, bzw. als Ausschalter oder Sprechblase gelesen. Der flache Bogen ist der beste
  Kompromiss; ein wenig Ausschalter bleibt.
- **Thimble mit Knick zwischen Hut und Fingerhut, mit Bart, mit Dellen:** zu viel.
- **Auge:** mit S-Kurve (Blume), mit geradem Nerv (Lupe, die dem späteren suchenden Auge
  vorbehalten bleibt), mit Pupille im Ring, Hornhautbogen oder Blicklinie (zu komplex oder zu
  zart), mit Funken (unnötig, die Iris zeigt die Blickrichtung).
- **Anatomische Tafel** (Grafitstich auf gebrochenem Weiß) und **nur zwei Grautöne ohne Farbe:**
  als Richtungen erwogen; die eine farbige Stelle verbindet Tag und Nacht.

## Dateien

`icon/day/day_icons.py` erzeugt die acht SVGs daneben: `<teil>-day.svg` (Minze) und
`<teil>-day-violet.svg` für `spine`, `thalamus`, `drthimble`, `colliculus`.

## Was noch folgt

- **App-Icon:** `icon/build_icons.py` von `drthimble-logo.svg` auf `icon/day/drthimble-day.svg`
  umstellen und `drthimble.icns`/`drthimble.ico` neu bauen.
- **Oberflächen:** Spine und Thalamus zeigen ihr Icon je nach Modus (`prefers-color-scheme`).
  Das gehört in deren Repos; dorthin ziehen dann auch die Tag-Icons um, das von Colliculus ins
  Radar-Repo.
- **Dr.Thimble** hat noch keine eigene Oberfläche. Sein gemaltes Icon bleibt im Repo, bis es eine
  gibt.
