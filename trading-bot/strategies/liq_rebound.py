"""Zwangsverkaeufe druecken den Preis in einer Stunde zu weit, danach Erholung.

Ausloeser: 1h-Kerze <= -4 % bei mindestens 3-fachem 7-Tage-Volumen
"""
import numpy as np
import pandas as pd

FAMILY = "liquidation"
SETTINGS = dict(threshold=-0.04, stop=0.05, hold=12)  # maximal 3


def signals(df, threshold, **_):
    """+1 = long, -1 = short, 0 = nichts. Nutzt nur die geschlossene Kerze und aeltere."""
    ret = df.close / df.open - 1
    vol = df.quote_volume / df.quote_volume.rolling(168).mean().shift(1)
    return pd.Series(np.where((ret <= threshold) & (vol >= 3), 1, 0), df.index)
