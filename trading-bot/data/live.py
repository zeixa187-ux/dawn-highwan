"""Oeffentliche Live-Preise (Binance Spot, kein Konto, kein API-Key, keine Order-Funktion)."""
import json, time, urllib.request
import pandas as pd

BASE = "https://data-api.binance.vision/api/v3"
COINS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "ADAUSDT", "LINKUSDT", "DOGEUSDT", "ATOMUSDT", "NEARUSDT", "SANDUSDT"]


def _get(url):
    with urllib.request.urlopen(url, timeout=15) as r:
        return json.load(r)


def klines(sym, tf="1h", limit=1000, start=None):
    u = f"{BASE}/klines?symbol={sym}&interval={tf}&limit={limit}" + (f"&startTime={start}" if start else "")
    d = pd.DataFrame([x[:8] for x in _get(u)], columns=["open_time", "open", "high", "low", "close", "volume",
                                                       "close_time", "quote_volume"]).astype(float)
    return d[d.close_time < time.time() * 1000]           # nur geschlossene Kerzen


def funding(sym):
    """Funding gibt es nur auf der Futures-Adresse, sie ist je nach Land gesperrt -> None = fehlt."""
    try:
        d = pd.DataFrame(_get(f"https://fapi.binance.com/fapi/v1/fundingRate?symbol={sym}&limit=200"))
        return pd.DataFrame(dict(time=d.fundingTime.astype(float), rate=d.fundingRate.astype(float)))
    except Exception:
        return None


def quote(sym):
    """Letzter echter Handel (Preis, Alter wird am Zeitstempel gemessen) und Geld/Brief."""
    t, b = _get(f"{BASE}/aggTrades?symbol={sym}&limit=1")[0], _get(f"{BASE}/ticker/bookTicker?symbol={sym}")
    bid, ask = float(b["bidPrice"]), float(b["askPrice"])
    return dict(price=float(t["p"]), time=t["T"] / 1000, bid=bid, ask=ask, spread=(ask - bid) / ((ask + bid) / 2))
