"""Hohe Funding-Rate: zu viele gehebelte Long-Positionen zahlen teuer und bauen ab.

Ausloeser: Funding-Abrechnung >= +0,05 %
"""
import numpy as np
import pandas as pd

FAMILY = "funding"
SETTINGS = dict(threshold=0.0005, stop=0.05, hold=24)  # maximal 3


def signals(df, threshold, **_):
    """+1 = long, -1 = short, 0 = nichts. Nutzt nur die geschlossene Kerze und aeltere."""
    hit = df.rate_new.notna() & (df.rate_new >= threshold)
    return pd.Series(np.where(hit, -1, 0), df.index)
