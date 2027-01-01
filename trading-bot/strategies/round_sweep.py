"""Stops liegen knapp hinter runden Zahlen; sind sie ausgeloest, fehlt der Nachschub.

Ausloeser: Kerze sticht >= 0,3 % durch eine runde Zahl und schliesst wieder davor
"""
import numpy as np
import pandas as pd

FAMILY = "round"
SETTINGS = dict(threshold=0.003, stop=0.03, hold=12)  # maximal 3


def signals(df, threshold, **_):
    """+1 = long, -1 = short, 0 = nichts. Nutzt nur die geschlossene Kerze und aeltere."""
    step = 10.0 ** (np.round(np.log10(df.open)) - 1)
    up = (np.floor(df.open / step) + 1) * step      # naechste runde Zahl darueber
    dn = (np.ceil(df.open / step) - 1) * step       # naechste runde Zahl darunter
    short = (df.high >= up * (1 + threshold)) & (df.close < up)
    long = (df.low <= dn * (1 - threshold)) & (df.close > dn)
    return pd.Series(np.where(short & ~long, -1, np.where(long & ~short, 1, 0)), df.index)
