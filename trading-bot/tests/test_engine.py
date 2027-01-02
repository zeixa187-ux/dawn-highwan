import csv, json, subprocess, sys
from pathlib import Path
from types import SimpleNamespace
import numpy as np, pandas as pd, pytest
ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / x) for x in ("risk", "engine", "backtest")]
import risk_wall as rw, paper_engine as pe, backtest as bt

T0 = 1_750_000_000 // 3600 * 3600


@pytest.fixture(autouse=True)
def stop(tmp_path, monkeypatch):
    (tmp_path / "engine").mkdir(); (tmp_path / "reports").mkdir()
    monkeypatch.setattr(pe, "START_EQUITY", 10_000.0)
    monkeypatch.setattr(rw, "STOP", tmp_path / "STOP.flag")
    return tmp_path


def order(**k): return dict(dict(family="a", stop=.05, cost=.002, spread=1, spread_median=1, spread_n=99), **k)
def acct(**k): return dict(dict(equity=10000, peak=10000, day_start=10000, week_start=10000, positions=[]), **k)
def pos(f, r=50, n=900): return dict(family=f, risk=r, notional=n)


def test_risk_size():
    size, why = rw.check(order(), acct())
    assert why is None and size * .052 == pytest.approx(50)


@pytest.mark.parametrize("o,a,text", [
    (order(stop=0), acct(), "kein Stop"),
    (order(), acct(equity=9900), "Tagesverlust"),
    (order(), acct(equity=9750, day_start=9750), "Wochenverlust"),
    (order(), acct(positions=[pos(x, 1) for x in "bcde"]), "4 offene"),
    (order(spread=3.1), acct(), "Spread"),
    (order(spread_n=3), acct(), "Historie"),
    (order(), acct(positions=[pos("a")]), "Verhaltensfamilie"),      # zwei Strategien, gleiches Verhalten
    (order(), acct(positions=[pos(x) for x in "bcd"]), "Gesamtrisiko"),
    (order(), acct(positions=[pos("b", 50, 9995)]), "Hebel"),
])
def test_risk_blocks(o, a, text):
    size, why = rw.check(o, a)
    assert size == 0 and text in why


@pytest.mark.parametrize("stop_,ok", [(.02, True), (.024, True), (.03, False), (.05, False)])
def test_50_euro_account(stop_, ok):
    size, why = rw.check(order(stop=stop_, cost=bt.COST), acct(equity=52.67, peak=52.67, day_start=52.67, week_start=52.67))
    assert bool(size) is ok and size <= 52.67
    assert size * (stop_ + bt.COST) <= 52.67 * .005 + 1e-9


def test_drawdown_creates_stop_and_blocks():
    assert "STOP" in rw.check(order(), acct(equity=9500, day_start=9500, week_start=9500))[1]
    assert rw.STOP.exists() and "STOP" in rw.check(order(), acct())[1]


class Feed:
    COINS = ["BTCUSDT"]
    def __init__(s): s.now, s.px, s.age = T0 + 5, lambda t: 100., 1
    def klines(s, c, tf="1h", limit=1000, start=None):
        step = 60 if tf == "1m" else 3600
        a = start / 1000 if start else s.now // step * step - 300 * step
        t = np.arange(a, s.now - step + 1e-6, step)[:limit]
        p = np.array([s.px(x) for x in t])
        return pd.DataFrame(dict(open_time=t * 1000, open=p, high=p, low=p, close=p, volume=1., close_time=(t + step) * 1000 - 1, quote_volume=1.))
    def funding(s, c): return None
    def quote(s, c): p = s.px(s.now); return dict(price=p, time=s.now - s.age, bid=p, ask=p, spread=.0001)


def strat(hours=(T0 - 3600,), fam="x"):
    return SimpleNamespace(FAMILY=fam, SETTINGS=dict(threshold=0, stop=.05, hold=4),
                           signals=lambda df, **_: pd.Series([int(t.timestamp() in hours) for t in df.index], df.index))


def eng(root, f, **st):
    e = pe.Engine(f, root, st or {"s": strat()})
    e.s["spreads"] = {"BTCUSDT": [[f.now, .0001]] * 30}
    return e


def rows(root, n): return list(csv.DictReader((root / "reports" / n).open()))


def test_entry_time_exit_and_restart_without_duplicates(stop):
    f = Feed(); e = eng(stop, f); e.cycle(f.now)
    assert len(e.s["positions"]) == 1
    e = pe.Engine(f, stop, {"s": strat()}); f.now += 60; e.cycle(f.now)       # Neustart
    assert len(rows(stop, "paper_trades.csv")) == 1
    f.now += 4 * 3600 + 180; r = e.cycle(f.now)
    assert r["open"] == 0 and [x["event"] for x in rows(stop, "paper_trades.csv")] == ["entry", "exit"]
    assert 9990 < e.s["cash"] < 10000


def test_crash_before_csv_is_repaired(stop, monkeypatch):
    f = Feed(); e = eng(stop, f)
    monkeypatch.setattr(e, "commit", e.save); e.cycle(f.now)                     # Absturz nach dem Sichern
    e = pe.Engine(f, stop, {"s": strat()}); f.now += 60; e.cycle(f.now)
    assert len(rows(stop, "paper_trades.csv")) == 1 and len(e.s["positions"]) == 1


def test_stop_during_downtime_and_stop_flag_keeps_exits(stop):
    f = Feed(); e = eng(stop, f); e.cycle(f.now); rw.STOP.write_text("x")
    t = f.now; f.px = lambda x: 90. if x >= t + 1800 else 100.
    f.now += 3 * 3600; e = pe.Engine(f, stop, {"s": strat()}); e.cycle(f.now)
    x = rows(stop, "paper_trades.csv")[-1]
    assert x["event"] == "exit" and x["reason"] == "Stop" and float(x["price"]) == 90


@pytest.mark.parametrize("age,late,flag,why", [(61, 0, 0, "60 s"), (1, 3600, 0, "abgelaufen"), (1, 0, 1, "STOP")])
def test_skips_are_recorded_and_followed(stop, age, late, flag, why):
    f = Feed(); f.age = age; f.now += late; e = eng(stop, f)
    e.s["since"] = {"s": T0 - 10}
    if flag: rw.STOP.write_text("x")
    e.cycle(f.now)
    assert not e.s["positions"] and why in rows(stop, "skipped.csv")[0]["reason"]
    f.now += 5 * 3600; f.age = 1; e.cycle(f.now)
    assert rows(stop, "skipped.csv")[-1]["event"] == "exit" and e.s["cash"] == 10000


def test_same_family_blocked_end_to_end(stop):
    f = Feed(); e = eng(stop, f, a=strat(), b=strat()); e.cycle(f.now)
    assert len(e.s["positions"]) == 1 and "Verhaltensfamilie" in rows(stop, "skipped.csv")[0]["reason"]


def test_pause_after_20_bad(stop):
    f = Feed(); e = eng(stop, f); e.s["closed"] = {"s": [[False, -.01]] * 19}
    e.cycle(f.now); f.px = lambda t: 99.; f.now += 5 * 3600
    assert e.cycle(f.now)["paused"] == ["s"]


@pytest.mark.parametrize("tool,inp,blocked", [
    ("Bash", {"command": "rm STOP.flag"}, 1), ("Bash", {"command": "touch STOP.flag"}, 0),
    ("Bash", {"command": "sed -i s/0.005/0.05/ risk/risk_wall.py"}, 1), ("Bash", {"command": "cat risk/risk_wall.py"}, 0),
    ("Bash", {"command": "zcat data/holdout/BTCUSDT_1h.csv.gz"}, 1), ("Bash", {"command": "python3 backtest/backtest.py holdout x"}, 0),
    ("Edit", {"file_path": "/x/risk/risk_wall.py"}, 1), ("Edit", {"file_path": "/x/ideas/inbox.md"}, 0),
    ("Write", {"file_path": "/x/reports/winners.csv"}, 1), ("Read", {"file_path": "/x/.env"}, 1)])
def test_guard(tool, inp, blocked):
    r = subprocess.run([sys.executable, ROOT / ".claude/hooks/guard.py"], input=json.dumps(dict(tool_name=tool, tool_input=inp)), text=True, capture_output=True)
    assert r.returncode == (2 if blocked else 0), r.stderr


@pytest.mark.parametrize("edge,expect", [(.03, True), (0., False)])
def test_pipeline_finds_planted_edge(edge, expect):
    """Gegenprobe: ein eingebauter echter Vorteil muss bestehen, reiner Zufall nicht."""
    r, n = np.random.default_rng(3), 24 * 900
    ret = r.normal(0, .004, n); hits = np.arange(200, n - 100, 97)
    for i in hits: ret[i + 2:i + 12] += edge / 10
    c = 100 * np.exp(np.cumsum(ret)); o = np.r_[100, c[:-1]]
    ix = pd.date_range("2022-02-01", periods=n, freq="h", tz="UTC")
    q = np.ones(n); q[hits] = 50
    d = pd.DataFrame(dict(open=o, high=np.maximum(o, c), low=np.minimum(o, c), close=c, quote_volume=q, rate_new=np.nan), ix)
    b = d.copy(); b[["open", "high", "low", "close", "quote_volume"]] = 1.
    m = SimpleNamespace(FAMILY="t", SETTINGS=dict(threshold=10, stop=.05, hold=12),
                        signals=lambda df, threshold, **_: (df.quote_volume > threshold).astype(int))
    data = {"X": d, "BTCUSDT": b}
    res = [fn(m, data) for fn in (bt.napkin, bt.twins, bt.gates)]
    assert all(x[0] for x in res) is expect, res
