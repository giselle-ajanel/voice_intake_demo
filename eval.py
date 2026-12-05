"""Score the hang-up diagnoser against the answer key (data/labels.csv).

The eval is the only code that reads labels.csv. Run: python eval.py
Writes eval_results.md.
"""

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from diagnose import HARM, diagnose

ROOT = Path(__file__).parent


def load():
    labels = {r["call_id"]: r["cause"] for r in csv.DictReader((ROOT / "data" / "labels.csv").open())}
    calls = [json.loads(p.read_text()) for p in sorted((ROOT / "data" / "calls").glob("*.json"))]
    return calls, labels


def run():
    calls, labels = load()
    rows = []
    for call in calls:
        d = diagnose(call)
        rows.append((call["call_id"], call["firm_id"], labels[call["call_id"]], d.cause, d.evidence))

    per = defaultdict(Counter)
    for _, _, truth, got, _ in rows:
        per[truth]["total"] += 1
        per[truth]["right"] += truth == got
    correct = sum(t == g for _, _, t, g, _ in rows)
    hangups = [r for r in rows if r[2] != "not_a_hangup"]
    hangups_right = sum(t == g for _, _, t, g, _ in hangups)
    dangerous_missed = [r for r in rows if r[2] == "urgent_not_escalated" and r[3] != "urgent_not_escalated"]
    false_alarms = [r for r in rows if r[2] == "not_a_hangup" and r[3] != "not_a_hangup"]

    out = ["# Eval results", "",
           f"- Calls: {len(rows)} ({len(hangups)} hang-ups)",
           f"- Overall accuracy: {correct}/{len(rows)} ({correct / len(rows):.0%})",
           f"- Hang-up cause accuracy: {hangups_right}/{len(hangups)} ({hangups_right / len(hangups):.0%})",
           f"- **Dangerous misses** (urgent caller not flagged): {len(dangerous_missed)}",
           f"- False alarms (good calls flagged as hang-ups): {len(false_alarms)}", "",
           "| Cause | Harm | Right | Total |", "|---|---|---|---|"]
    for cause in HARM:
        if per[cause]["total"]:
            out.append(f"| {cause} | {HARM[cause]} | {per[cause]['right']} | {per[cause]['total']} |")
    misses = [r for r in rows if r[2] != r[3]]
    if misses:
        out += ["", "## Misses", "", "| Call | Firm | Truth | Diagnosed | Evidence |", "|---|---|---|---|---|"]
        out += [f"| {c} | {f} | {t} | {g} | {e.replace('|', '/')} |" for c, f, t, g, e in misses]
    report = "\n".join(out) + "\n"
    (ROOT / "eval_results.md").write_text(report)
    return report, len(dangerous_missed)


if __name__ == "__main__":
    report, _ = run()
    print(report)
