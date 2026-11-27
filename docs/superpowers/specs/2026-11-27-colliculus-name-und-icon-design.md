# Name und Icon des News-Radars: Colliculus

Status: **Name und Icon gewählt (2026-11-27): Colliculus, Variante B.** Gebraucht wird beides erst, wenn das
News-Radar (Repo `radar`, V3) eine App bekommt und ins Paket Dr.Thimble kommt.

## Warum dieser Name

Die Teile von Dr.Thimble heißen nach Anatomie, lateinisch und eher Fachbuch als Alltag: Spine,
Thalamus. Das News-Radar beobachtet und schlägt vor. Sein Weg durch das Paket:

- **Spine → Radar:** Spine füttert es mit den Interessen der letzten Woche.
- **Radar → Thalamus → Agenten:** Was es findet, geht über den Proxy an die Agenten, nie direkt
  an Spine.
- **Agenten → Spine:** Was im Agenten dazu geschrieben wird, landet wieder in Spine.

Der **Colliculus superior** im Mittelhirn macht genau das. Er bekommt vom Auge, was neu ist, und
von der Hirnrinde, was gerade zählt, und richtet das Auge darauf aus. Was er bemerkt, schickt er
über den **Pulvinar, einen Teil des Thalamus**, an die Rinde. Und er löst die **Saccade** aus,
den Blicksprung.

Im CLI heißt er `colli`. Thalamus bleibt `thalamus`, weil man das CLI neben den Apps selten
braucht.

## Verworfene Namen

- **Retina:** zu geläufig.
- **Iris:** gibt es zu oft.
- **Argus:** nett, passt aber nicht in die anatomische Reihe. Der Bezug zu Hermes (Hermes
  erschlägt Argus) ist nur ein Witz am Rande.
- **Opticus, Ocellus:** im Rennen gewesen. Colliculus trifft den Datenfluss genauer.
- **Tapetum:** neben Colliculus der zweite Favorit. Es ist kurz, und das Augenleuchten der Katze
  ist von Natur aus grünlich wie das Minz-Leuchten der Familie. Anatomisch hängt es aber nicht am
  Thalamus.

## Das zweite Auge

Die abgesicherte Websuche (`knowledge-radar`) bekommt später ein eigenes, suchendes Auge.
Vorschlag: **Saccade** (oder **Fovea**), als Icon das Auge von vorn hinter einer Messing-Lupe,
ohne Nervenschweif. So unterscheidet es sich klar von Colliculus. Noch nicht entschieden.

## Icon (Entwurf)

Ein schwebender Augapfel, schräg von der Seite gesehen. Die Iris leuchtet in Minze oder Violett,
der Blick geht nach oben rechts zu einem Funken: dem Neuen, auf das der Colliculus das Auge
ausrichtet. Der Sehnerv weht wie ein Kometenschweif nach unten links und endet in einem
leuchtenden Knoten, dem Colliculus selbst. Rote Äderchen sitzen auf der Lederhaut.

Stil wie die Geschwister (`icon/drthimble_logo.py`, Spines `spine_logo.py`, Thalamus'
`thalamus_logo.py`): 64er-Raster, Fase, Körnung, Vignette, gemalt statt exakt (Filter `lumpy`
und `brush`), Leuchten in Minze (Standard) oder Violett (405 nm).

- **Variante A:** kleineres Auge, Nerv in einem Bogen, ein runder Knoten.
- **Variante B, gewählt (vom Nutzer):** größeres Auge, Nerv in einer S-Kurve, der Knoten als die
  vier kleinen Hügel (Corpora quadrigemina). Das große Auge liest sich klein besser. Die Hügel
  sieht man nur in der großen Fassung, als Detail bleiben sie trotzdem.

Dateien in `icon/colliculus/`: der Generator `colliculus_logo.py` (nur noch Variante B) und
seine beiden SVGs, `colliculus-logo.svg` (Minze) und `colliculus-logo-violet.svg`. Variante A
steht im Commit `9271a54`. Die Dateien liegen vorläufig hier; wenn das Radar seine App bekommt,
ziehen sie in dessen Repo um.
