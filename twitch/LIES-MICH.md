# HIGHWAN Twitch-Layout

Alles in 1920 × 1080. Den ganzen Ordner `twitch` auf den Stream-PC legen, nicht einzelne Dateien.

## Szenen in OBS
Quelle hinzufügen → **Browser** → **Lokale Datei** anhaken → HTML-Datei wählen → Breite 1920, Höhe 1080.

| Datei | Szene | Dazu in OBS |
|---|---|---|
| `start.html` | Gleich geht's los, mit Countdown | „Browser aktualisieren, wenn Szene aktiv wird“ anhaken, dann startet der Countdown jedes Mal neu |
| `kamera.html` | Kamera im Vollbild, Dab-Zähler, Event | Kamera im Vollbild **darunter**, deine Figur unten links darüber, alten Zählertext entfernen |
| `just-chatting.html` | Kamera + Chat | Kamera **darunter**: Position 48/48, Größe 1344 × 756. Chat-Popout **darüber**: 1424/122, Größe 448 × 900 |
| `spiel.html` | Spiel mit Kamerarahmen | Spiel ganz unten, Kamera dazwischen: 400 × 225, Position 32/771 (unten links) |
| `pause.html`, `ende.html` | Pause, Ende | – |

Texte, Event, Countdown und Kameraposition stehen in `config.js`.

## Dab-Zähler
- **Per Chat:** In `config.js` bei `kanal` deinen Twitch-Namen eintragen. Nur du und deine Mods können zählen:
  `!dab` = einer vernichtet, `!dab +5` = fünf kommen dazu, `!dab -5` = fünf weg, `!dab reset` = Startwerte.
- **Per Maus:** Rechtsklick auf die Quelle → **Interagieren**. Klick auf eine Zeile = +1, Rechtsklick = −1.

Ein vernichteter Dab wird automatisch von „zu vernichten“ abgezogen. Der Stand bleibt nach einem Neustart erhalten.
Neue Startwerte in `config.js` setzen ihn zurück.

## Übergang
Szenenübergänge → + → **Stinger** → `stinger.webm`, Übergangspunkt **600 ms**.

## Kanalseite
- `png/profilbanner.png` (1200 × 480): Profilbanner
- `png/pause.png` oder `png/ende.png`: Offline-Banner
- `panels/`: Bilder für die Infofelder
- `png/` enthält alle Szenen auch als Standbild. Der Zähler in `kamera.png` zählt nicht.

Neu exportieren: `node quelle/export.js` (braucht Playwright und ffmpeg).
