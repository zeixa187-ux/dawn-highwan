"""Pruefstrecke ohne KI. Reihenfolge ist erzwungen:

    python3 backtest/backtest.py lock             Regeln sperren (Pruefsumme)
    python3 backtest/backtest.py napkin  <id>     letzte 20 Faelle gegen 20 normale Zeiten
    python3 backtest/backtest.py twins   <id>     gegen +-24h verschobene Ereignisse und BTC
    python3 backtest/backtest.py gates   <id>     3 Perioden in den ersten 75 %
    python3 backtest/backtest.py holdout <id>     EINMALIG auf den versteckten 25 %

Jeder Lauf landet in reports/trials.csv, auch gescheiterte.
"""
import csv, hashlib, importlib.util, json, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
LOCKS, TRIALS = ROOT / "strategies/LOCKS.json", ROOT / "reports/trials.csv"
WINNERS = ROOT / "reports/winners.csv"
FEE, SLIP = 0.0005, 0.0002          # je Seite: Taker-Gebuehr, normaler Slippage
COST = 2 * (FEE + 3 * SLIP)         # Hin und zurueck mit 3-fachem Slippage = 0,22 %
RISK = 0.005
H = pd.Timedelta(hours=1)


def digest(sid):
    return hashlib.sha256((ROOT / f"strategies/{sid}.py").read_bytes()).hexdigest()[:16]


def load_strategy(sid):
    if json.loads(LOCKS.read_text()).get(sid) != digest(sid):
        raise SystemExit(f"{sid}: Regeln sind nicht gesperrt oder wurden nachtraeglich geaendert.")
    spec = importlib.util.spec_from_file_location(sid, ROOT / f"strategies/{sid}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert len(m.SETTINGS) <= 3, "maximal 3 Einstellungen"
    return m


def frame(k, f):
    """Kerzen mit Oeffnungszeit als Index. rate_new = Funding, das innerhalb dieser Kerze
    abgerechnet wurde, also bei ihrem Schluss sicher bekannt ist."""
    k = k[k.quote_volume > 0].copy()      # Kerzen ohne Handel (Delisting) sind nicht handelbar
    k.index = pd.to_datetime(k.open_time, unit="ms", utc=True)
    f = f.copy()
    f.index = pd.to_datetime(f.time, unit="ms", utc=True).dt.floor("h")
    k["rate_new"] = f.rate.groupby(level=0).last().reindex(k.index)
    return k[["open", "high", "low", "close", "quote_volume", "rate_new"]]


def load(part="research"):
    c = json.loads((ROOT / "data/split.json").read_text())
    out = {}
    for s in c["coins"]:
        k, f = ([pd.read_csv(ROOT / f"data/{p}/{s}_{x}.csv.gz") for p in
                 (["research"] if part == "research" else ["research", "holdout"])] for x in ("1h", "funding"))
        out[s] = frame(pd.concat([x for x in k if len(x)]), pd.concat([x for x in f if len(x)]))
    return out


def one_trade(df, sig_time, side, stop, hold, delay=0):
    """Signal beim Schluss der Kerze sig_time -> Einstieg zur naechsten Eroeffnung (+delay)."""
    i = df.index.searchsorted(sig_time + H * (1 + delay))
    if i >= len(df) or df.index[i] > sig_time + H * (2 + delay):
        return None                                       # Coin nicht mehr handelbar
    t0, entry = df.index[i], df.open.iloc[i]
    j = df.index.searchsorted(t0 + H * hold)              # Ausstieg zur Eroeffnung von j
    w = df.iloc[i:j]
    level = entry * (1 - side * stop)
    hit = np.flatnonzero((w.low <= level) if side > 0 else (w.high >= level))
    if len(hit):
        n = hit[0]
        o = w.open.iloc[n]
        px, t1, stopped = (min(o, level) if side > 0 else max(o, level)), w.index[n] + H, True
    elif j < len(df):
        px, t1, stopped = df.open.iloc[j], df.index[j], False
    else:
        px, t1, stopped = w.close.iloc[-1], w.index[-1] + H, False
    gross = side * (px / entry - 1)
    fund = -side * w.rate_new[(w.index > t0) & (w.index < t1)].sum()
    return dict(entry_time=t0, exit_time=t1, side=side, gross=gross, net=gross + fund - COST, stopped=stopped)


def events(m, data):
    ev = []
    for c, df in data.items():
        s = m.signals(df, **m.SETTINGS)
        ev += [(t, c, int(v)) for t, v in s[s != 0].items()]
    return sorted(ev)


def simulate(ev, data, stop, hold, delay=0, lo=None, hi=None):
    """Immer nur EINE offene Position je Strategie (Risk Wall: 0,5 % je Verhaltensfamilie)."""
    out, free = [], pd.Timestamp(0, tz="UTC")
    for t, c, side in ev:
        if (lo is not None and t < lo) or t + H * (hold + 2 + delay) > (hi or pd.Timestamp.max.tz_localize("UTC")):
            continue
        if t + H * (1 + delay) < free:
            continue
        r = one_trade(data[c], t, side, stop, hold, delay)
        if r:
            out.append(dict(signal=t, coin=c, **r))
            free = r["exit_time"]
    return pd.DataFrame(out, columns=["signal", "coin", "entry_time", "exit_time", "side", "gross", "net", "stopped"])


def stats(t, stop):
    if not len(t):
        return dict(n=0, avg=0.0, total=0.0, pf=0.0, dd=0.0)
    acct = t.net * min(1.0, RISK / stop)
    eq = np.r_[1.0, (1 + acct).cumprod()]
    loss = -t.net[t.net < 0].sum()
    return dict(n=len(t), avg=t.net.mean(), total=eq[-1] - 1,
                pf=t.net[t.net > 0].sum() / loss if loss else float("inf"),
                dd=(1 - eq / np.maximum.accumulate(eq)).max())


def span(data):
    return min(d.index[0] for d in data.values()), max(d.index[-1] for d in data.values()) + H


def napkin(m, data):
    st, hold = m.SETTINGS["stop"], m.SETTINGS["hold"]
    ev, (_, end) = events(m, data), span(data)
    t = simulate(ev, data, st, hold, hi=end).tail(20)
    real = {(c, d) for d, c, _ in ev}
    ctrl = []
    for r in t.itertuples():           # gleiche Uhrzeit, gleicher Wochentag, gleicher Coin, ohne Ereignis
        for wk in (1, 2, 3, 4, 5, 6, 7, 8):
            x = r.signal - pd.Timedelta(weeks=wk)
            if (r.coin, x) not in real and (o := one_trade(data[r.coin], x, r.side, st, hold)):
                ctrl.append(o)
                break
    res = dict(n=len(t), right=int((t.gross > 0).sum()), median_net=t.net.median(), controls=len(ctrl),
               control_right=sum(x["gross"] > 0 for x in ctrl), control_median=float(np.median([x["net"] for x in ctrl])) if ctrl else 0.0)
    return len(t) == 20 and res["right"] >= 12 and res["median_net"] > max(0, res["control_median"]), res


def twins(m, data):
    st, hold = m.SETTINGS["stop"], m.SETTINGS["hold"]
    ev, (_, end) = events(m, data), span(data)
    t = simulate(ev, data, st, hold, hi=end)
    by = {c: pd.DatetimeIndex([d for d, x, _ in ev if x == c]) for c in data}
    res = dict(n=len(t), real=t.net.mean())
    for name, sh in (("early", -24), ("late", 24)):
        fake = []
        for d, c, s in ev:
            x = d + H * sh
            if not ((by[c] > x - H * hold) & (by[c] < x + H * hold)).any():
                fake.append((x, c, s))
        f = simulate(sorted(fake), data, st, hold, hi=end)
        res[name], res[name + "_n"] = f.net.mean() if len(f) else float("nan"), len(f)
    b = [one_trade(data["BTCUSDT"], r.signal, r.side, st, hold) for r in t.itertuples()]
    res["btc"] = float(np.mean([x["net"] for x in b if x]))
    return res["real"] > 0 and all(res["real"] > res[k] for k in ("early", "late", "btc")), res


def gates(m, data):
    st, hold = m.SETTINGS["stop"], m.SETTINGS["hold"]
    ev, (a, b) = events(m, data), span(data)
    cut = [a + (b - a) * i / 3 for i in range(4)]
    per = [stats(simulate(ev, data, st, hold, lo=cut[i], hi=cut[i + 1]), st)["total"] for i in range(3)]
    s = stats(simulate(ev, data, st, hold, hi=b), st)
    s.update(p1=per[0], p2=per[1], p3=per[2])
    return sum(x > 0 for x in per) >= 2 and s["total"] > 0 and s["pf"] >= 1.2 and s["dd"] <= 0.08 and s["n"] >= 90, s


def holdout(m, research_n):
    st, hold = m.SETTINGS["stop"], m.SETTINGS["hold"]
    data = load("all")
    lo = pd.Timestamp(json.loads((ROOT / "data/split.json").read_text())["holdout_from"])
    ev, (_, b) = events(m, data), span(data)
    t = simulate(ev, data, st, hold, lo=lo, hi=b)
    s = stats(t, st)
    late = simulate(ev, data, st, hold, delay=1, lo=lo, hi=b)
    s["late_avg"] = late.net.mean() if len(late) else 0.0
    s["without_top3"] = t.net.sort_values().iloc[:-3].sum() if len(t) > 3 else 0.0
    ok = (s["n"] >= 30 and s["n"] + research_n >= 120 and s["total"] > 0 and s["pf"] >= 1.2
          and s["dd"] <= 0.08 and s["late_avg"] > 0 and s["without_top3"] > 0)
    return ok, s


def trials():
    return list(csv.DictReader(TRIALS.open())) if TRIALS.exists() else []


def record(sid, step, ok, res):
    new = not TRIALS.exists()
    with TRIALS.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["time_utc", "idea", "rules", "step", "passed", "details"])
        w.writerow([datetime.now(timezone.utc).isoformat(timespec="seconds"), sid, digest(sid), step,
                    "yes" if ok else "no", json.dumps({k: round(float(v), 5) for k, v in res.items()})])


def main(step, sid=None):
    if step == "lock":                 # bereits gesperrte Regeln werden nie neu gesperrt
        locks = json.loads(LOCKS.read_text()) if LOCKS.exists() else {}
        for p in sorted((ROOT / "strategies").glob("*.py")):
            locks.setdefault(p.stem, digest(p.stem))
        LOCKS.write_text(json.dumps(locks, indent=1) + "\n")
        return print(json.dumps(locks, indent=1))
    if (ROOT / "STOP.flag").exists():
        raise SystemExit("STOP.flag ist gesetzt.")
    m = load_strategy(sid)
    done = {r["step"]: r for r in trials() if r["idea"] == sid and r["rules"] == digest(sid)}
    order = ["napkin", "twins", "gates", "holdout"]
    for prev in order[:order.index(step)]:
        if done.get(prev, {}).get("passed") != "yes":
            raise SystemExit(f"{sid}: '{prev}' ist nicht bestanden, '{step}' bleibt gesperrt.")
    if step == "holdout":
        if "holdout" in done:
            raise SystemExit(f"{sid}: Holdout wurde schon einmal geoeffnet. Kein zweiter Blick.")
        ok, res = holdout(m, json.loads(done["gates"]["details"])["n"])
    else:
        ok, res = {"napkin": napkin, "twins": twins, "gates": gates}[step](m, load())
    record(sid, step, ok, res)
    if step == "holdout" and ok:
        new = not WINNERS.exists()
        with WINNERS.open("a", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["idea", "rules", "family", "approved"])
            w.writerow([sid, digest(sid), m.FAMILY, "no"])
    print(f"{sid:16} {step:8} {'BESTANDEN' if ok else 'GESCHEITERT':12}",
          "  ".join(f"{k}={float(v):.5g}" for k, v in res.items()))


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("lock", "napkin", "twins", "gates", "holdout") or (sys.argv[1] != "lock" and len(sys.argv) != 3):
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
