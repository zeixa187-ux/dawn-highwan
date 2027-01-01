"""Risk Wall: reiner Python-Code, keine KI. Jeder Papier-Einstieg muss hier durch.
Ausstiege laufen NIE durch diese Sperre, sie bleiben immer erlaubt."""
from pathlib import Path

STOP = Path(__file__).resolve().parent.parent / "STOP.flag"
PER_TRADE, PER_FAMILY, ALL_OPEN, MAX_OPEN = 0.005, 0.005, 0.015, 4
DAY_LOSS, WEEK_LOSS, MAX_DD = 0.01, 0.025, 0.05
SPREAD_X, MIN_SPREADS = 3, 24
EPS = 1e-9


def drawdown_stop(equity, peak):
    """Ab 5 % unter dem Hoechststand wird STOP.flag angelegt. Entfernen kann es nur der Mensch."""
    if equity <= peak * (1 - MAX_DD) + EPS and not STOP.exists():
        STOP.write_text("Automatisch: Papierkonto 5 % unter Hoechststand.\n")
    return STOP.exists()


def check(order, acct):
    """order: family, stop (Abstand, z. B. 0.05), cost, spread, spread_median, spread_n
    acct:  equity, peak, day_start, week_start, positions=[{family, risk, notional}]
    -> (Notional in USDT, Ablehnungsgrund). Genau eines von beiden ist gesetzt."""
    eq, pos = acct["equity"], acct["positions"]
    if drawdown_stop(eq, acct["peak"]):
        return 0, "STOP.flag gesetzt"
    if not order.get("stop") or order["stop"] <= 0:
        return 0, "kein Stop"
    if eq <= acct["day_start"] * (1 - DAY_LOSS) + EPS:
        return 0, "Tagesverlust 1 % erreicht"
    if eq <= acct["week_start"] * (1 - WEEK_LOSS) + EPS:
        return 0, "Wochenverlust 2,5 % erreicht"
    if len(pos) >= MAX_OPEN:
        return 0, "schon 4 offene Trades"
    if order["spread_n"] < MIN_SPREADS:
        return 0, "zu wenig Spread-Historie"
    if order["spread"] > SPREAD_X * order["spread_median"]:
        return 0, "Spread ueber 3x Median"
    risk = PER_TRADE * eq
    if sum(p["risk"] for p in pos if p["family"] == order["family"]) + risk > PER_FAMILY * eq * 1.02:
        return 0, "Risiko dieser Verhaltensfamilie ausgeschoepft"
    if sum(p["risk"] for p in pos) + risk > ALL_OPEN * eq * 1.02:
        return 0, "Gesamtrisiko 1,5 % ausgeschoepft"
    free = eq - sum(p["notional"] for p in pos)          # ohne Hebel
    size = min(risk / (order["stop"] + order["cost"]), free)
    return (size, None) if size >= 10 else (0, "kein freies Kapital ohne Hebel")
