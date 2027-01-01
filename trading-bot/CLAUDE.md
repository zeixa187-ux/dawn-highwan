# Papier-Trading-Bot

Nur Papierhandel. Nie API-Keys fuer Boersen, nie echte Orders, nie Gewinne versprechen. Antworte auf Deutsch, ohne Fachsprache.

## Annahmen (vom Nutzer noch nicht bestaetigt)
Krypto, 10.000 USDT Spielgeld, Zeitzone Europe/Berlin, kein Hebel, neun Coins live (data/live.py).

## Ablauf, Reihenfolge ist Pflicht
1. ideas/graveyard.md lesen. Umbenannte Kopien ablehnen.
2. Karte in ideas/inbox.md, Regeln in strategies/<id>.py (maximal 3 Einstellungen).
3. Punkte 0-3 fuer Ursache, Timing, Historie, Platz fuer Kosten. Redteam punktet blind, der niedrigere Wert zaehlt. Unter 9 begraben.
4. `python3 backtest/backtest.py lock`, dann napkin, twins, gates, holdout. Regeln nach dem Sperren nie aendern.
5. Gescheitert: Grund und Zahlen in ideas/graveyard.md. Bestanden: nur der Mensch setzt approved=yes.

Je mehr Ideen getestet werden, desto eher besteht eine durch Zufall. Nenne bei jedem Gewinner die Zahl aller Versuche aus reports/trials.csv.

## Verboten
risk/ aendern, STOP.flag loeschen, data/holdout/ ansehen, reports/winners.csv oder trials.csv bearbeiten, Daten erfinden.
Fehlen Daten, schreibe "FEHLENDE DATEN".

## Nachtlauf
- taeglich: fetch.py falls data/research fehlt, scan.py --archive, engine/brief.py
- sonntags zusaetzlich: genau 3 neue Ideen aus Luecken in Friedhof und Protokollen, dann Schritte 1 bis 5
