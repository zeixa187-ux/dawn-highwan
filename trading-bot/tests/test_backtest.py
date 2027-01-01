import sys
from pathlib import Path
import numpy as np, pandas as pd, pytest
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backtest"))
import backtest as b


def mk(n=400, seed=0):
    r = np.random.default_rng(seed)
    c = 100 * np.exp(np.cumsum(r.normal(0, .02, n)))
    o = np.r_[100, c[:-1]]
    ix = pd.date_range("2024-01-01", periods=n, freq="h", tz="UTC")
    d = pd.DataFrame(dict(open=o, high=np.maximum(o, c) * 1.01, low=np.minimum(o, c) * .99, close=c,
                          quote_volume=r.lognormal(0, 1.5, n)), ix)
    d["rate_new"] = np.where(ix.hour % 8 == 0, r.normal(0, .001, n), np.nan)
    return d


def flat(n=60):
    ix = pd.date_range("2024-01-01", periods=n, freq="h", tz="UTC")
    return pd.DataFrame(dict(open=100., high=100., low=100., close=100., quote_volume=1., rate_new=np.nan), ix)


@pytest.mark.parametrize("sid", [p.stem for p in (ROOT / "strategies").glob("*.py")])
def test_no_lookahead(sid):
    m, d = b.load_strategy(sid), mk()
    full = m.signals(d, **m.SETTINGS)
    for cut in (200, 263, 311, 350):
        part = m.signals(d.iloc[:cut], **m.SETTINGS)
        assert (part == full.iloc[:cut]).all()


def test_entry_next_open_and_cost():
    d = flat()
    d.iloc[11:, d.columns.get_loc("open")] = 100.
    d.iloc[15, d.columns.get_loc("open")] = 110.
    t = b.one_trade(d, d.index[10], 1, .05, 4)
    assert t["entry_time"] == d.index[11] and t["exit_time"] == d.index[15]
    assert t["gross"] == pytest.approx(.10) and t["net"] == pytest.approx(.10 - b.COST)


def test_gap_through_stop_fills_at_open():
    d = flat()
    d.iloc[13, :4] = [80, 80, 80, 80]
    assert b.one_trade(d, d.index[10], 1, .05, 10)["gross"] == pytest.approx(-.20)


def test_funding_sign():
    d = flat()
    d.iloc[13, d.columns.get_loc("rate_new")] = .001
    assert b.one_trade(d, d.index[10], -1, .05, 10)["net"] == pytest.approx(.001 - b.COST)
    assert b.one_trade(d, d.index[10], 1, .05, 10)["net"] == pytest.approx(-.001 - b.COST)


def test_one_position_at_a_time():
    d = flat()
    t = b.simulate([(d.index[i], "X", 1) for i in (5, 6, 7, 20)], {"X": d}, .05, 10)
    assert list(t.signal) == [d.index[5], d.index[20]]
