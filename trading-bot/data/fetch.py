"""Laedt echte Kurshistorie (1h-Kerzen + Funding, Binance USDT-Futures) aus dem
oeffentlichen Binance-Archiv und trennt die neuesten 25 % als Holdout ab.

    python3 data/fetch.py            # laedt alles, was noch fehlt

Universum: die 12 Coins mit dem groessten Volumen im Januar 2022, also VOR dem
Testzeitraum gewaehlt. Spaeter gestorbene Coins (z. B. LUNA) bleiben enthalten.
Die Grenze zum Holdout wird einmal in data/split.json festgelegt und nie verschoben.
"""
import io, json, re, sys, urllib.error, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
START, MONTH0 = "2022-02", "2022-01"
K = ["open_time", "open", "high", "low", "close", "volume", "close_time", "quote_volume"]


def get(url):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if attempt == 3:
                raise
        except OSError:
            if attempt == 3:
                raise


def zip_csv(path):
    raw = get(f"{S3}/{path}")
    if raw is None:
        return None
    z = zipfile.ZipFile(io.BytesIO(raw))
    return pd.read_csv(z.open(z.namelist()[0]), header=None, dtype=str)


def klines(sym, tf, month):
    d = zip_csv(f"data/futures/um/monthly/klines/{sym}/{tf}/{sym}-{tf}-{month}.zip")
    if d is None:
        return None
    d = d.iloc[:, :8]
    d.columns = K
    return d[d.open_time.str.isdigit()].astype(float)


def funding(sym, month):
    d = zip_csv(f"data/futures/um/monthly/fundingRate/{sym}/{sym}-fundingRate-{month}.zip")
    if d is None:
        return None
    d = d.iloc[:, [0, 2]]
    d.columns = ["time", "rate"]
    return d[d.time.str.isdigit()].astype(float)


def all_symbols():
    out, marker = [], ""
    while True:
        x = get(f"{S3}?prefix=data/futures/um/monthly/klines/&delimiter=/&marker={marker}").decode()
        out += re.findall(r"<Prefix>data/futures/um/monthly/klines/([A-Z0-9]+USDT)/</Prefix>", x)
        m = re.search(r"<NextMarker>(.*?)</NextMarker>", x)
        if not m:
            return out
        marker = m.group(1)


def main():
    cfg = HERE / "split.json"
    with ThreadPoolExecutor(16) as ex:
        if cfg.exists():
            c = json.loads(cfg.read_text())
        else:
            syms = all_symbols()
            vols = ex.map(lambda s: (s, klines(s, "1d", MONTH0)), syms)
            v = {s: d.quote_volume.sum() for s, d in vols if d is not None}
            top = sorted(v, key=v.get, reverse=True)[:12]
            last = pd.Period(pd.Timestamp.now("UTC").strftime("%Y-%m"), "M") - 1
            while klines("BTCUSDT", "1h", str(last)) is None:
                last -= 1
            a, b = pd.Timestamp(START + "-01", tz="UTC"), pd.Timestamp(str(last + 1) + "-01", tz="UTC")
            c = {"coins": top, "start": START, "end": str(last),
                 "holdout_from": (a + (b - a) * 0.75).floor("D").isoformat()}
            cfg.write_text(json.dumps(c, indent=1))
        months = [str(p) for p in pd.period_range(c["start"], c["end"], freq="M")]
        cut = pd.Timestamp(c["holdout_from"]).value // 10**6
        for kind, fn, t in (("1h", lambda s, m: klines(s, "1h", m), "open_time"), ("funding", funding, "time")):
            for s in c["coins"]:
                if (HERE / "research" / f"{s}_{kind}.csv.gz").exists():
                    continue
                parts = list(ex.map(lambda m: fn(s, m), months))
                missing = [m for m, p in zip(months, parts) if p is None]
                d = pd.concat([p for p in parts if p is not None]).drop_duplicates(t).sort_values(t)
                for name, part in (("holdout", d[d[t] >= cut]), ("research", d[d[t] < cut])):
                    (HERE / name).mkdir(exist_ok=True)
                    part.to_csv(HERE / name / f"{s}_{kind}.csv.gz", index=False)
                print(s, kind, len(d), "Zeilen; fehlende Monate:", f"{missing[0]}..{missing[-1]}" if missing else "keine")


if __name__ == "__main__":
    sys.exit(main())
