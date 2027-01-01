"""Marktbeobachter: meldet die Muster der letzten 24 h und die groessten Bewegungen.

    python3 data/scan.py             Live-Preise (ueberspringt Daten, die aelter als 10 Minuten sind)
    python3 data/scan.py --archive   Binance-Tagesarchiv (etwa 1 Tag verzoegert, geht auch in der Cloud)

Schreibt reports/observations.csv. Erfindet keine Ideen und loest keine Trades aus.
"""
import csv, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "backtest"), str(ROOT / "data")]
import backtest as bt, fetch, live


def archive(c):
    days = pd.date_range(end=pd.Timestamp.now("UTC").floor("D"), periods=12, freq="D").strftime("%Y-%m-%d")
    p = [fetch.zip_csv(f"data/futures/um/daily/klines/{c}/1h/{c}-1h-{d}.zip") for d in days]
    d = pd.concat([x.iloc[:, :8] for x in p if x is not None])
    d.columns = fetch.K
    return d[d.open_time.str.isdigit()].astype(float), None


def main():
    arch = "--archive" in sys.argv
    with ThreadPoolExecutor(9) as ex:
        got = list(ex.map(archive if arch else lambda c: (live.klines(c), live.funding(c)), live.COINS))
    rows, graves = [], (ROOT / "ideas/graveyard.md").read_text()
    for c, (k, f) in zip(live.COINS, got):
        if not arch and live.quote(c)["time"] < time.time() - 600:
            print(c, "Daten aelter als 10 Minuten, uebersprungen")
            continue
        df = bt.frame(k, f if f is not None else pd.DataFrame(dict(time=[], rate=[]), dtype=float))
        last = df.index[-1]
        print(f"{c:9} Stand {last + bt.H:%Y-%m-%d %H:%M} UTC  24h {df.close.iloc[-1] / df.close.iloc[-25] - 1:+.2%}"
              + ("" if f is not None else "  (Funding fehlt)"))
        for p in sorted((ROOT / "strategies").glob("*.py")):
            m = bt.load_strategy(p.stem)
            s = m.signals(df, **m.SETTINGS).iloc[-24:]
            for t, v in s[s != 0].items():
                rows.append([(t + bt.H).isoformat(), c, p.stem, int(v), "begraben" if f"## {p.stem}\n" in graves else "offen",
                             "archiv" if arch else "live"])
    out = ROOT / "reports/observations.csv"
    old = {tuple(r[:3]) for r in csv.reader(out.open())} if out.exists() else None
    with out.open("a", newline="") as fh:
        w = csv.writer(fh)
        if old is None:
            w.writerow(["time_utc", "coin", "pattern", "side", "status", "source"])
        new = [r for r in rows if tuple(r[:3]) not in (old or ())]
        w.writerows(new)
    print(len(new), "neue Beobachtungen")


if __name__ == "__main__":
    main()
