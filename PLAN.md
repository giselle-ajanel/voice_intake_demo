# Plan

## The idea

Voice intake agents lose callers. Today a hang-up is just a lost lead. Hang-up rescue turns every hang-up into two things:

1. **A saved lead.** The system works out why the caller hung up, pulls out what the caller already said, and drafts a callback note for a human intake specialist, in the caller's language. A person approves it before anyone calls. Nothing is ever sent or dialed automatically.
2. **A fix.** The same call becomes a new test case, so the agent is checked against that exact failure from then on.

On top of that, the system looks across firms. When the same hang-up cause shows up at several firms, it is a gap in the default setup, not one firm's problem, so it proposes one fix to the shared template ("fix it once for every firm").

## Hang-up causes it diagnoses

| Cause | What it looks like | Harm |
|---|---|---|
| urgent_not_escalated | Catastrophic injury, death, or a close deadline, and no transfer to a person | Dangerous |
| language_mismatch | Caller speaks Spanish, agent keeps going in English | Lost lead |
| wrong_path | Existing client asking about their case gets new-lead questions | Lost client trust |
| bot_distrust | Caller asks for a real person and isn't offered one | Lost lead |
| dead_air | Long silence, usually while a tool runs | Lost lead |
| talked_over | Agent keeps speaking over the caller | Lost lead |
| repeated_question | Agent asks for the same thing again | Lost lead |
| unclear | None of the above; a person should listen | Review |

## Build order

1. **Foundations (no keys needed).** Three fake firms, a seeded generator of fake calls in the same shape as Vapi's end-of-call report, a hidden answer key (`data/labels.csv`), a rules-based diagnoser, and an eval that scores it against the answer key, counting dangerous misses separately.
2. **Callback notes and approval.** Draft the callback note (Gemini, with a plain template fallback), and a Streamlit review queue where a person approves, edits, or rejects it.
3. **Calls become tests.** Turn each diagnosed hang-up into a test case (caller persona, goal, pass criteria). Add a cross-firm report that spots shared causes and proposes a default template fix.
4. **Real voice agent.** Build the Vapi agent from each firm's config, receive Vapi's end-of-call reports through a small webhook, and run real test calls through the pipeline.
5. **Prove it.** Run the generated tests against the agent before and after a fix, then a README with results and a 2-minute video.

## Rules

- All firms, callers, and cases are fake.
- A person approves every callback. The system only drafts.
- Callback notes never promise representation or give legal advice, and they say when the conflict check hasn't been done.
- The diagnoser never reads `data/labels.csv`; it is the eval answer key.
