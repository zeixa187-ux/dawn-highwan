"""Zur New-York-Eroeffnung handeln grosse Haeuser ihre Auftraege ueber Stunden verteilt.

Ausloeser: Mo-Fr, Kerze 14-15 Uhr UTC bewegt sich >= 1,5 %
"""
import numpy as np
import pandas as pd

FAMILY = "session"
SETTINGS = dict(threshold=0.015, stop=0.02, hold=6)  # maximal 3


def signals(df, threshold, **_):
    """+1 = long, -1 = short, 0 = nichts. Nutzt nur die geschlossene Kerze und aeltere."""
    ret = df.close / df.open - 1
    hit = (df.index.dayofweek < 5) & (df.index.hour == 14) & (ret.abs() >= threshold)
    return pd.Series(np.where(hit, np.sign(ret), 0), df.index).astype(int)
