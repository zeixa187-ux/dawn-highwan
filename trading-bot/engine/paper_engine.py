"""Papier-Engine: Spielgeld, keine KI, kein API-Key, keine echte Order moeglich.

    python3 engine/paper_engine.py          Dauerbetrieb (jede Minute)
    python3 engine/paper_engine.py --once   ein Durchlauf

Handelt nur Strategien, die in reports/winners.csv auf approved=yes stehen und deren
Regeln seit der Pruefung unveraendert sind.
"""
import csv, json, os, socket, statistics, sys, time
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "backtest"), str(ROOT / "risk"), str(ROOT / "data")]
import backtest as bt
import risk_wall

HOUR, STALE, VALID = 3600, 60, 3600
FUND_GUESS = 0.0001            # 0,01 % je 8 h immer zu unseren Lasten
START_EQUITY = 52.67          # 50 EUR, Kurs 1,0534 vom 2027-01-02
COLS = ["id", "event", "time_utc", "idea", "coin", "side", "price", "notional", "reason", "predicted", "return", "pnl"]


def iso(t):
    return pd.Timestamp(t, unit="s", tz="UTC").isoformat(timespec="seconds")


class Engine:
    def __init__(self, feed, root=ROOT, strategies=None):
        self.feed, self.root, self.fixed = feed, Path(root), strategies
        self.path = self.root / "engine/state.json"
        self.s = json.loads(self.path.read_text()) if self.path.exists() else dict(
            cash=START_EQUITY, peak=START_EQUITY, day=None, week=None, positions={}, shadows={},
            seen={}, since={}, spreads={}, closed={}, paused=[], outbox=[])

    # ---- Speicher: state.json ist die Wahrheit, CSV-Zeilen werden nach dem Sichern genau einmal geschrieben
    def save(self):
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(self.s))
        os.replace(tmp, self.path)

    def commit(self):
        self.save()
        for file in {r["file"] for r in self.s["outbox"]}:
            p = self.root / "reports" / file
            have = {(r["id"], r["event"]) for r in csv.DictReader(p.open())} if p.exists() else None
            with p.open("a", newline="") as f:
                w = csv.DictWriter(f, COLS, extrasaction="ignore")
                if have is None:
                    w.writeheader()
                for r in self.s["outbox"]:
                    if r["file"] == file and (r["id"], r["event"]) not in (have or ()):
                        w.writerow(r)
        self.s["outbox"] = []
        self.save()

    def log(self, file, **r):
        self.s["outbox"].append(dict(file=file, **r))

    def strategies(self):
        if self.fixed is not None:
            return self.fixed
        out = {}
        if bt.WINNERS.exists():
            for r in csv.DictReader(bt.WINNERS.open()):
                if r["approved"].strip().lower() == "yes" and r["rules"] == bt.digest(r["idea"]):
                    out[r["idea"]] = bt.load_strategy(r["idea"])
        return out

    # ---- Ausstiege: laufen immer, auch mit STOP.flag
    def exits(self, book, now):
        for oid, p in list(self.s[book].items()):
            px = t = None
            while px is None:
                m = self.feed.klines(p["coin"], "1m", 1000, int(p["checked"] * 1000))
                if not len(m):
                    break
                for k in m.itertuples():
                    o = k.open_time / 1000
                    if o >= p["due"]:
                        px, t = k.open, o
                    elif o >= p["opened"] and (k.low <= p["stop"] if p["side"] > 0 else k.high >= p["stop"]):
                        px, t = (min if p["side"] > 0 else max)(k.open, p["stop"]), o + 60
                    if px is not None:
                        break
                    p["checked"] = o + 60
                if len(m) < 1000:
                    break
            if px is None:
                continue
            gross = p["side"] * (px / p["entry"] - 1)
            net = gross - 2 * bt.FEE - bt.SLIP - FUND_GUESS * max(0, t - p["opened"]) / (8 * HOUR)
            row = dict(id=oid, event="exit", time_utc=iso(t), idea=p["idea"], coin=p["coin"], side=p["side"],
                       price=px, notional=round(p["notional"], 2), predicted=p["side"], reason="Stop" if t < p["due"] else "Zeit")
            row["return"] = round(net, 6)
            if book == "positions":
                row["pnl"] = round(net * p["notional"], 2)
                self.s["cash"] += net * p["notional"]
                c = self.s["closed"].setdefault(p["idea"], [])
                c.append([gross > 0, net])
                last = c[-20:]
                if len(c) % 20 == 0 and sum(x[0] for x in last) < 10 and sum(x[1] for x in last) < 0 \
                        and p["idea"] not in self.s["paused"]:
                    self.s["paused"].append(p["idea"])
            self.log("paper_trades.csv" if book == "positions" else "skipped.csv", **row)
            del self.s[book][oid]

    def account(self, quotes, now):
        s = self.s
        # ohne aktuellen Preis zaehlt die Position vorsichtig zum Stop
        mtm = sum(p["notional"] * p["side"] * ((quotes[p["coin"]]["price"] if p["coin"] in quotes else p["stop"])
                                               / p["entry"] - 1) for p in s["positions"].values())
        eq = s["cash"] + mtm
        d = pd.Timestamp(now, unit="s", tz="UTC")
        for key, tag in (("day", d.strftime("%Y-%m-%d")), ("week", d.strftime("%G-%V"))):
            if not s[key] or s[key][0] != tag:
                s[key] = [tag, eq]
        s["peak"] = max(s["peak"], eq)
        return dict(equity=eq, peak=s["peak"], day_start=s["day"][1], week_start=s["week"][1],
                    positions=list(s["positions"].values()))

    def cycle(self, now=None):
        now, s, errors = now or time.time(), self.s, []
        for book in ("positions", "shadows"):
            try:
                self.exits(book, now)
            except Exception as e:
                errors.append(f"Ausstieg: {e}")
        quotes, hour = {}, int(now // HOUR)
        for c in self.feed.COINS:
            try:
                quotes[c] = self.feed.quote(c)
                h = s["spreads"].setdefault(c, [])
                h.append([now, quotes[c]["spread"]])
                s["spreads"][c] = [x for x in h if x[0] > now - 7 * 86400]
            except Exception as e:
                errors.append(f"{c}: {e}")
        risk_wall.drawdown_stop(self.account(quotes, now)["equity"], s["peak"])
        strats = self.strategies()
        for c in quotes if strats else ():
            try:
                k, f = self.feed.klines(c, "1h"), self.feed.funding(c)
            except Exception as e:
                errors.append(f"{c}: {e}")
                continue
            df = bt.frame(k, f if f is not None else pd.DataFrame(dict(time=[], rate=[]), dtype=float))
            for sid, m in strats.items():
                since = s["since"].setdefault(sid, now)
                if m.FAMILY == "funding" and f is None:
                    errors.append(f"{sid}/{c}: Funding-Daten fehlen")
                    continue
                sig = m.signals(df, **m.SETTINGS).iloc[-48:]
                for ts, side in sig[sig != 0].items():
                    closed, oid = ts.timestamp() + HOUR, f"{sid}:{c}:{ts:%Y%m%d%H}"
                    if closed > since - HOUR and oid not in s["seen"]:
                        s["seen"][oid] = now
                        self.enter(oid, sid, m, c, int(side), closed, quotes, now)
        s["seen"] = {k: v for k, v in s["seen"].items() if v > now - 7 * 86400}
        self.commit()
        eq = self.account(quotes, now)["equity"]
        return dict(time=iso(now), equity=round(eq, 2), open=len(s["positions"]), approved=list(strats),
                    paused=s["paused"], stop=risk_wall.STOP.exists(), errors=errors)

    def enter(self, oid, sid, m, c, side, closed, quotes, now):
        s, q, st = self.s, quotes[c], m.SETTINGS
        why, size = None, 0
        if now > closed + VALID:
            why = "Zeitfenster abgelaufen"
        elif now - q["time"] > STALE:
            why = "Preis aelter als 60 s"
        elif sid in s["paused"]:
            why = "Idee pausiert"
        else:
            h = [x[1] for x in s["spreads"][c]]
            size, why = risk_wall.check(dict(family=m.FAMILY, stop=st["stop"], cost=bt.COST, spread=q["spread"],
                                             spread_median=statistics.median(h), spread_n=len(h)), self.account(quotes, now))
            if why:
                with (self.root / "reports/risk.log").open("a") as f:
                    f.write(f"{iso(now)} {oid} ABGELEHNT: {why}\n")
        entry = (q["ask"] if side > 0 else q["bid"]) * (1 + side * bt.SLIP)
        n = size or 1000.0
        p = dict(idea=sid, family=m.FAMILY, coin=c, side=side, entry=entry, stop=entry * (1 - side * st["stop"]),
                 notional=n, risk=n * (st["stop"] + bt.COST), opened=now, checked=now // 60 * 60,
                 due=now + st["hold"] * HOUR)
        s["shadows" if why else "positions"][oid] = p
        self.log("skipped.csv" if why else "paper_trades.csv", id=oid, event="skip" if why else "entry",
                 time_utc=iso(now), idea=sid, coin=c, side=side, price=entry, notional=round(n, 2),
                 reason=why or "alle Limits ok", predicted=side)


def main():
    import live
    guard = socket.socket()                       # verhindert zwei Engines gleichzeitig
    try:
        guard.bind(("127.0.0.1", 47811))
    except OSError:
        raise SystemExit("Die Engine laeuft schon.")
    e = Engine(live)
    while True:
        try:
            print(json.dumps(e.cycle(), ensure_ascii=False), flush=True)
        except Exception as x:
            print("Fehler, naechster Versuch in 60 s:", x, flush=True)
        if "--once" in sys.argv:
            return
        time.sleep(60 - time.time() % 60 + 2)


if __name__ == "__main__":
    main()
