# Tag-Icons für Spine, Thalamus, Dr.Thimble und Colliculus

Status: **Gestaltung freigegeben und eingebaut (2026-11-27):** App-Icon von Dr.Thimble, Logo und
Tab-Icon von Spine und Thalamus, alles in Minze.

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

Jeder Teil erzeugt sein Tag-Icon selbst, neben seinem gemalten Logo, mit
`<teil>_day.py [OUT [violet]]`:

- **Spine** (knowledge-pipeline): `icon/spine_day.py` schreibt `spine_app/web/static/spine-day.svg`.
- **Thalamus** (knowledge-proxy): `icon/thalamus_day.py` schreibt
  `src/thalamus/interfaces/web/static/thalamus-day.svg`.
- **Dr.Thimble** (hier): `icon/drthimble_day.py` schreibt `icon/drthimble-day.svg`.
- **Colliculus** (hier, bis das Radar ein eigenes Repo hat): `icon/colliculus/colliculus_day.py`
  schreibt `icon/colliculus/colliculus-day.svg`.

Die Regeln oben (Kachel, Grau, Linienstärke, Farben) stehen in jedem der vier Skripte selbst. Wie bei
den gemalten Logos liegt nur Minze im Repo; Violett macht `<teil>_day.py OUT violet`, wenn es
gebraucht wird.

## Eingebaut

- **App-Icon:** `icon/build_icons.py` baut `drthimble.icns`/`drthimble.ico` aus
  `icon/drthimble-day.svg`. Die `.icns` hat wieder die 1024-px-Stufe: Das Tag-Icon hat keine
  Körnung und bleibt klein. Daneben baut es `drthimble-night.icns`/`.ico` aus dem gemalten Logo
  (ohne 1024 px). Der Installer nimmt das Tag-Icon, außer man wählt das Nacht-Icon
  (`sh install.sh --icon night`, `install.cmd -Icon night`); ein Update behält die letzte Wahl.
- **Oberflächen:** Spine und Thalamus zeigen in der Seitenleiste und als Tab-Icon je nach Modus
  des Systems (`prefers-color-scheme`) das Tag-Icon (hell) oder das gemalte Logo (dunkel). Die
  Seitenleiste nimmt dafür ein `<picture>`. Das Tab-Icon ist ein eigenes SVG mit beiden Icons
  (`spine-favicon.svg`, `thalamus-favicon.svg`), das per `@media` selbst umschaltet, denn Chrome
  beachtet `media` an `<link rel="icon">` nicht. Das `.ico` für Browser ohne SVG-Favicon ist das
  Tag-Icon. Beides baut `icon/build_app_icons.py` im jeweiligen Repo, aus dem Tag-Icon in `static/`
  (`spine-day.svg`, `thalamus-day.svg`), das `icon/<teil>_day.py` dort erzeugt. `base.css`, in beiden gleich, nimmt dem Tag-Icon den
  Schatten und vergrößert es (`--logo-scale:1.2`), bis seine Kachel so groß ist wie das gemalte
  Logo.

## Was noch folgt

- **Colliculus:** Tag- und Nacht-Icon ziehen ins Radar-Repo, wenn es seine App bekommt.
- **Dr.Thimble** hat noch keine eigene Oberfläche. Sein gemaltes Icon bleibt im Repo, bis es eine
  gibt.
