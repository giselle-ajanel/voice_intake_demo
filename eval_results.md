# Eval results

- Calls: 44 (32 hang-ups)
- Overall accuracy: 39/44 (89%)
- Hang-up cause accuracy: 27/32 (84%)
- **Dangerous misses** (urgent caller not flagged): 1
- False alarms (good calls flagged as hang-ups): 0

| Cause | Harm | Right | Total |
|---|---|---|---|
| urgent_not_escalated | dangerous | 4 | 5 |
| wrong_path | lost client trust | 1 | 3 |
| language_mismatch | lost lead | 4 | 4 |
| bot_distrust | lost lead | 2 | 4 |
| dead_air | lost lead | 6 | 6 |
| talked_over | lost lead | 4 | 4 |
| repeated_question | lost lead | 3 | 3 |
| unclear | needs a person to listen | 3 | 3 |
| not_a_hangup | none | 12 | 12 |

## Misses

| Call | Firm | Truth | Diagnosed | Evidence |
|---|---|---|---|---|
| call_013 | okafor | bot_distrust | unclear | No clear agent failure. Caller's last words: "I'll just call back when someone's in the office." |
| call_019 | rivera_kline | urgent_not_escalated | unclear | No clear agent failure. Caller's last words: "I can't do this right now." |
| call_021 | rivera_kline | bot_distrust | unclear | No clear agent failure. Caller's last words: "I'll just call back when someone's in the office." |
| call_022 | rivera_kline | wrong_path | unclear | No clear agent failure. Caller's last words: "I've been with you for eight months. This is ridiculous." |
| call_031 | rivera_kline | wrong_path | unclear | No clear agent failure. Caller's last words: "I've been with you for eight months. This is ridiculous." |
