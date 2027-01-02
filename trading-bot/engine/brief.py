"""Morgenbericht aus den Protokollen -> reports/brief.md (ohne KI)."""
import csv, json, time
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent


def rows(n):
    p = ROOT / "reports" / n
    return list(csv.DictReader(p.open())) if p.exists() else []


def main():
    day = (pd.Timestamp.now("UTC") - pd.Timedelta(days=1)).isoformat()
    tr, sk, win, tri, obs = (rows(n) for n in ("paper_trades.csv", "skipped.csv", "winners.csv", "trials.csv", "observations.csv"))
    sp = ROOT / "engine/state.json"
    st = json.loads(sp.read_text()) if sp.exists() else {}
    ex = [r for r in tr if r["event"] == "exit" and r["time_utc"] >= day]
    wait = [r["idea"] for r in win if r["approved"] != "yes"]
    todo = [f"`{i}` hat alle Tests bestanden. Freigeben? In reports/winners.csv approved auf yes setzen." for i in wait]
    todo += [f"`{i}` ist nach 20 schwachen Trades pausiert. Begraben?" for i in st.get("paused", [])]
    if (ROOT / "STOP.flag").exists():
        todo.insert(0, "STOP.flag ist gesetzt. Erst Ursache ansehen, dann selbst loeschen.")
    txt = f"""# Morgenbericht {time.strftime('%Y-%m-%d %H:%M', time.gmtime())} UTC

Nur Papierhandel. Kein echtes Geld.

- Papierkonto: {f"{st['cash']:.2f} USDT (Start 52.67 = 50 EUR, nur geschlossene Trades)" if st else "Engine lief noch nicht"}
- Letzte 24 h: {len(ex)} Trades geschlossen, Ergebnis {sum(float(r['pnl']) for r in ex):+.2f} USDT
- Uebersprungen: {sum(r['event'] == 'skip' and r['time_utc'] >= day for r in sk)} Signale
- Beobachtete Muster in den letzten 48 h: {sum(r['time_utc'] >= (pd.Timestamp.now('UTC') - pd.Timedelta(days=2)).isoformat() for r in obs)}
- Ideen bisher: {len({r['idea'] for r in tri})} getestet, {len(win)} bestanden, {sum(r['approved'] == 'yes' for r in win)} freigegeben

## Entscheidungen fuer dich
""" + ("\n".join(f"{i}. {t}" for i, t in enumerate(todo[:3], 1)) or "Keine.") + "\n"
    (ROOT / "reports/brief.md").write_text(txt)
    print(txt)


if __name__ == "__main__":
    main()
