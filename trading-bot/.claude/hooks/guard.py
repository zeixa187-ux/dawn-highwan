"""PreToolUse-Bremse. Exit 2 = blockiert. Schuetzt vor Versehen, ist aber kein Tresor."""
import json, re, sys

d = json.load(sys.stdin)
tool, i = d.get("tool_name", ""), d.get("tool_input", {})
cmd, path = i.get("command", ""), i.get("file_path", "") or i.get("path", "") or ""
why = None
if tool == "Bash":
    change = r"(\brm\b|\bmv\b|\bcp\b|\btee\b|\bsed\b.*-i|\bunlink\b|\btruncate\b|\bdd\b|-delete|>|\bgit\s+(checkout|restore|clean|stash|reset)|write|remove|unlink|open\()"
    if "STOP.flag" in cmd and re.search(change, cmd) and not re.fullmatch(r"\s*touch\s+\S*STOP\.flag\s*", cmd):
        why = "STOP.flag darf nur der Mensch entfernen."
    elif re.search(r"\brisk(/|_wall)", cmd) and re.search(change, cmd):
        why = "risk/ ist gesperrt."
    elif re.search(r"data/holdout|load\(.all.\)", cmd):
        why = "Holdout nur ueber: python3 backtest/backtest.py holdout <id>"
    elif "LOCKS.json" in cmd and re.search(change, cmd):
        why = "Sperrliste wird nur ueber 'backtest.py lock' ergaenzt."
    elif "winners.csv" in cmd and re.search(change, cmd):
        why = "Freigaben macht nur der Mensch."
    elif re.search(r"(^|[\s/])\.env\b", cmd):
        why = ".env ist tabu."
else:
    edit = tool in ("Edit", "Write", "NotebookEdit")
    if re.search(r"(^|/)\.env", path) or "data/holdout" in path:
        why = "Diese Datei ist gesperrt."
    elif edit and re.search(r"(^|/)risk/|STOP\.flag$|LOCKS\.json$|winners\.csv$|trials\.csv$|\.claude/(hooks|settings)", path):
        why = "Diese Datei aendert nur der Mensch."
if why:
    print(why, file=sys.stderr)
    sys.exit(2)
