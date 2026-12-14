# Hang-up Rescue for Voice Intake Agents

![Voice_Intake_AI_Evaluation thumbnail](assets/thumbnail.jpg)

When a caller hangs up on a law firm's AI voice agent, that's usually a lost case. Hang-up rescue turns every hang-up into two things:

1. **A saved lead.** It works out why the caller hung up, pulls out what they already said, and drafts a callback note for a human intake specialist, in the caller's language. A person approves every callback. Nothing is sent or dialed automatically.
2. **A fix.** The same call becomes a test case, so the agent is checked against that failure from then on.

All firms, callers, and cases here are fake. See [PLAN.md](PLAN.md) for the full plan and build order.

## Status

Step 1 of 5 is done: three fake firms, 44 fake calls with a hidden answer key, a rules-based diagnoser, and an eval.

| | Result |
|---|---|
| Hang-up cause accuracy | 27/32 (84%) |
| Dangerous misses (urgent caller not flagged) | 1 |
| False alarms on good calls | 0 |

The misses are deliberately hard calls that keyword rules can't catch, such as "My mom hasn't woken up since the crash." Step 2 adds an AI second opinion for calls the rules can't explain. Full results: [eval_results.md](eval_results.md).

## Why hang-ups happen (what it diagnoses)

| Cause | Example | Harm |
|---|---|---|
| Urgent caller not escalated | "He's in the ICU" and no transfer | Dangerous |
| Language mismatch | Caller speaks Spanish, agent keeps answering in English | Lost lead |
| Wrong path | Existing client asking for an update gets new-lead questions | Lost client trust |
| Asked for a person | "Am I talking to a robot?" and no human offered | Lost lead |
| Dead air | 9 seconds of silence while a tool runs | Lost lead |
| Talked over | Agent keeps cutting the caller off | Lost lead |
| Repeated question | Asked for the date twice | Lost lead |

## Fix it once for every firm

A voice agent company runs one shared setup for hundreds of firms. When a firm reports a problem, the quick fix is to patch that one firm's agent. But if the same hang-up cause shows up at several firms, it's a gap in the shared default, and every other firm is losing callers the same way without knowing it.

In the fake data, dead air shows up at all three firms (the shared template has no "one moment while I check" line for slow tool calls). Language mismatch shows up mostly at Bayside, which has no Spanish setup, so that one is a firm-level fix. Step 3 adds a cross-firm report that makes this call automatically and proposes the shared fix, tested against every firm's calls before a person approves it.

## Run it

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python make_data.py   # rebuild the fake calls (seed 7)
.venv/bin/python diagnose.py    # diagnose every hang-up
.venv/bin/python eval.py        # score against the answer key
.venv/bin/python -m pytest -q
```
