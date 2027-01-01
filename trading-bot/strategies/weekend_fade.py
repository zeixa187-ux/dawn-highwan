"""Duenner Wochenendhandel uebertreibt Bewegungen, am Montag kommt Liquiditaet zurueck.

Ausloeser: Bewegung Fr 21 Uhr bis So 24 Uhr UTC >= 4 %
"""
import numpy as np
import pandas as pd

FAMILY = "weekend"
SETTINGS = dict(threshold=0.04, stop=0.04, hold=24)  # maximal 3


def signals(df, threshold, **_):
    """+1 = long, -1 = short, 0 = nichts. Nutzt nur die geschlossene Kerze und aeltere."""
    # Sonntag 23-24 Uhr UTC gegen Freitag 21 Uhr UTC (51 Stunden frueher)
    move = df.close / df.close.shift(51) - 1
    hit = (df.index.dayofweek == 6) & (df.index.hour == 23) & (move.abs() >= threshold)
    return pd.Series(np.where(hit, -np.sign(move), 0), df.index).astype(int)
