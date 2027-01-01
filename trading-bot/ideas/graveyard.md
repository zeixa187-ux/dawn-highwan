# Friedhof

Begrabene Ideen kommen nicht unter neuem Namen zurueck. Zahlen: reports/trials.csv und reports/napkin.md.
Alle hier: getestet am 2027-01-01, Daten 2022-02 bis 2025-09-15, Regeln vorher gesperrt.

## funding_short
- Familie funding, Ausloeser Funding >= +0,05 %, short 24 h. Gescheitert: Serviettentest, 11 von 20 richtig (12 noetig).

## funding_squeeze
- Familie funding, Ausloeser Funding <= -0,05 %, long 24 h. Gescheitert: Serviettentest, 11 von 20 richtig (12 noetig).

## ny_momentum
- Familie session, Kerze 14-15 Uhr UTC >= 1,5 %, mitlaufen 6 h. Gescheitert: Serviettentest, 11 von 20 richtig (12 noetig).

## round_sweep
- Familie round, Stich durch runde Zahl, dagegen 12 h. Gescheitert: Serviettentest, 6 von 20 richtig, Median -1,1 %.

## liq_rebound
- Familie liquidation, 1h <= -4 % mit 3-fachem Volumen, long 12 h. Serviettentest bestanden (12 von 20).
- Gescheitert: Zwillinge. 231 Trades im Schnitt -0,27 % nach Kosten; der 24 h fruehere Zwilling lag bei +0,41 %.

## weekend_fade
- Familie weekend, Bewegung Fr-So >= 4 %, dagegen 24 h. Serviettentest bestanden (12 von 20).
- Gescheitert: Zwillinge. 143 Trades im Schnitt -0,32 % nach Kosten; spaeter Zwilling (-0,24 %) und BTC (-0,17 %) waren besser.
