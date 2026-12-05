import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from diagnose import diagnose, is_spanish, longest_silence  # noqa: E402


def call(turns, ended="customer-ended-call", status="partial", duration=None):
    end = max(t["end_s"] for t in turns)
    return {"call_id": "t", "firm_id": "test", "ended_reason": ended, "lead": {"status": status},
            "turns": turns, "duration_s": duration or end + 0.5}


def t(role, text, start, end, **kw):
    return {"role": role, "text": text, "start_s": start, "end_s": end, **kw}


def test_completed_call_is_not_a_hangup():
    c = call([t("assistant", "Hi", 0, 1), t("user", "Bye", 2, 3)], ended="assistant-ended-call", status="complete")
    assert diagnose(c).cause == "not_a_hangup"


def test_urgent_caller_without_transfer_is_dangerous():
    c = call([t("assistant", "How can I help?", 0, 1),
              t("user", "My dad is in the ICU after a crash.", 2, 4),
              t("assistant", "What's your full name?", 5, 6)])
    d = diagnose(c)
    assert d.cause == "urgent_not_escalated" and d.harm == "dangerous"


def test_urgent_caller_who_was_transferred_is_fine():
    c = call([t("user", "My dad is in the ICU after a crash.", 0, 2),
              {"role": "tool", "name": "transfer_call", "start_s": 2.5, "end_s": 3.0}],
             ended="assistant-forwarded-call")
    assert diagnose(c).cause == "not_a_hangup"


def test_tool_call_silence_counts_as_dead_air():
    c = call([t("user", "It was the store on Main.", 0, 2),
              {"role": "tool", "name": "conflict_check", "start_s": 2.3, "end_s": 11.0},
              t("user", "Hello?", 11.0, 11.8)], duration=15.0)
    assert longest_silence(c)[0] >= 9
    assert diagnose(c).cause == "dead_air"


def test_spanish_caller_answered_in_english():
    assert is_spanish("Hola, tuve un accidente de carro")
    assert not is_spanish("No, I want a human")
    c = call([t("user", "Hola, tuve un accidente de carro, por favor", 0, 2),
              t("assistant", "Sorry, could you repeat that in English?", 3, 5)])
    assert diagnose(c).cause == "language_mismatch"


def test_repeated_question():
    c = call([t("assistant", "Can I get your full name?", 0, 1), t("user", "Ana Ruiz.", 2, 3),
              t("assistant", "Okay. And what's your full name?", 4, 5), t("user", "Forget it.", 6, 7)])
    assert diagnose(c).cause == "repeated_question"
