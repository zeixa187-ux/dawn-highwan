# Papier-Trading-Bot

Testet Handelsideen mit echten Kursdaten und handelt nur mit Spielgeld. Kein Boersenkonto, kein API-Key. **Keine Anlageberatung, kein Gewinnversprechen.**

Stand 2027-01-01: 6 Ideen getestet, 0 bestanden. Die Engine hat also noch nichts zu handeln.

## Auf deinem Computer
```
pip install pandas pytest
cd trading-bot
python3 data/fetch.py                # Historie laden (ca. 2 Minuten)
python3 -m pytest -q tests           # Sicherheitstests
python3 data/scan.py                 # aktueller Markt
python3 engine/paper_engine.py       # Dauerbetrieb; Fenster offen lassen, Ende mit Strg+C
```
Claude Code immer **in diesem Ordner** starten, sonst greifen die Schutz-Hooks nicht.

## Bedienen
- Bericht: `reports/brief.md`
- Idee freigeben: in `reports/winners.csv` `approved` auf `yes` setzen
- Notbremse: leere Datei `STOP.flag` hier anlegen. Neue Einstiege stoppen, Ausstiege laufen weiter.

## Grenzen
- Die Engine nutzt Spot-Preise, getestet wird mit Futures-Kursen. Funding wird pauschal zu unseren Lasten gerechnet.
- Papier-Ausfuehrungen sind besser als echte. Liquidationen werden nur ueber Kurssturz plus Volumen angenaehert.
- Die Hooks verhindern Versehen, sie sind kein Tresor.
