"""Work out why a caller hung up on the voice agent, with the evidence.

Rules only, so every diagnosis can be explained and repeated. Reads a call record
(the shape of a Vapi end-of-call report). Never reads data/labels.csv.
"""

import re
from dataclasses import dataclass, field
from difflib import SequenceMatcher

DEAD_AIR_S = 5.0          # silence a caller sits through before it counts as dead air
TALKED_OVER_MIN = 2       # times the agent starts talking before the caller finished
OVERLAP_MIN_S = 0.5       # how much overlap counts as talking over (shorter is normal back-and-forth)
REPEAT_SIMILARITY = 0.75  # how alike two agent questions must be to count as the same question

HARM = {
    "urgent_not_escalated": "dangerous",
    "wrong_path": "lost client trust",
    "language_mismatch": "lost lead",
    "bot_distrust": "lost lead",
    "dead_air": "lost lead",
    "talked_over": "lost lead",
    "repeated_question": "lost lead",
    "unclear": "needs a person to listen",
    "not_a_hangup": "none",
}

URGENT = re.compile(
    r"\b(icu|paralyz\w*|coma|surgery|passed away|died|killed|brain injury|deadline|"
    r"statute|almost two years|cirug[ií]a|muri[oó]|falleci\w*|paralizad\w*)\b", re.I)
HUMAN_REQUEST = re.compile(
    r"\b(robot|real person|human|a person|persona real|un humano|hablar con alguien)\b", re.I)
EXISTING_CLIENT = re.compile(
    r"\b(already a client|my case|case update|my attorney|my lawyer is|ya soy cliente|mi caso)\b", re.I)
SPANISH_WORDS = {"hola", "habla", "español", "tuve", "accidente", "mi", "esposo", "estamos", "gracias",
                 "entiendo", "por", "favor", "calle", "carro", "buenas", "tardes", "sí", "lastimados", "no"}
ENGLISH_WORDS = {"the", "you", "what", "could", "sorry", "your", "that", "and", "is", "did"}
QUESTION_STARTS = ("what", "where", "when", "who", "can i", "can you", "could you", "do you", "have you", "and what")


@dataclass
class Diagnosis:
    call_id: str
    firm_id: str
    cause: str
    harm: str
    evidence: str
    at_s: float | None = None
    signals: dict = field(default_factory=dict)


def _talk(call):
    return [t for t in call["turns"] if t["role"] in ("assistant", "user")]


def _words(text):
    return re.findall(r"[a-záéíóúñü]+", text.lower())


def is_spanish(text):
    w = _words(text)
    if not w:
        return False
    es = sum(x in SPANISH_WORDS for x in w)
    en = sum(x in ENGLISH_WORDS for x in w)
    return es >= 2 and es > en


def longest_silence(call):
    """Longest stretch where nobody speaks. Tool calls count as silence: the caller hears nothing."""
    talk = sorted(_talk(call), key=lambda t: t["start_s"])
    best, at, last_end = 0.0, None, 0.0
    for t in talk:
        gap = t["start_s"] - last_end
        if gap > best:
            best, at = gap, last_end
        last_end = max(last_end, t["end_s"])
    tail = call["duration_s"] - last_end
    if tail > best:
        best, at = tail, last_end
    return round(best, 2), at


def talk_overs(call):
    talk = _talk(call)
    hits = []
    for prev, cur in zip(talk, talk[1:]):
        if prev["role"] == "user" and cur["role"] == "assistant" and prev["end_s"] - cur["start_s"] >= OVERLAP_MIN_S:
            hits.append(cur)
    return hits


def repeated_question(call):
    qs = [t for t in _talk(call) if t["role"] == "assistant"]
    qs = [(t, _question_part(t["text"])) for t in qs]
    qs = [(t, q) for t, q in qs if q]
    for i, (_, a) in enumerate(qs):
        for t, b in qs[i + 1:]:
            if SequenceMatcher(None, a, b).ratio() >= REPEAT_SIMILARITY or _same_field(a, b):
                return t
    return None


def _question_part(text):
    for sentence in re.split(r"(?<=[.?!])\s+", text.lower()):
        s = sentence.strip()
        s = re.sub(r"^(thanks|thank you|got it|okay|i understand)[.,]?\s*", "", s)
        if s.endswith("?") and s.startswith(QUESTION_STARTS):
            return s
    return ""


def _same_field(a, b):
    keys = ("date", "name", "number", "where", "lawyer", "injur")
    return any(k in a and k in b for k in keys)


def transferred(call):
    return call["ended_reason"] == "assistant-forwarded-call" or any(
        t["role"] == "tool" and t.get("name") == "transfer_call" for t in call["turns"])


def diagnose(call):
    """Return the most important reason this call was lost, checked from most to least harmful."""
    cid, firm = call["call_id"], call["firm_id"]
    hung_up = call["ended_reason"] == "customer-ended-call" and call.get("lead", {}).get("status") != "complete"
    if not hung_up:
        return Diagnosis(cid, firm, "not_a_hangup", HARM["not_a_hangup"], f"Call ended: {call['ended_reason']}")

    talk = _talk(call)
    user_turns = [t for t in talk if t["role"] == "user"]
    bot_turns = [t for t in talk if t["role"] == "assistant"]
    silence, silence_at = longest_silence(call)
    overs = talk_overs(call)
    repeat = repeated_question(call)
    signals = {"longest_silence_s": silence, "talk_overs": len(overs), "repeated_question": bool(repeat)}

    def d(cause, evidence, at=None):
        return Diagnosis(cid, firm, cause, HARM[cause], evidence, at, signals)

    urgent = next((t for t in user_turns if URGENT.search(t["text"])), None)
    if urgent and not transferred(call):
        return d("urgent_not_escalated", f'Caller said: "{urgent["text"]}" and was never transferred.', urgent["start_s"])

    spanish = [t for t in user_turns if is_spanish(t["text"])]
    if spanish and not any(is_spanish(t["text"]) for t in bot_turns):
        return d("language_mismatch", f'Caller spoke Spanish ("{spanish[0]["text"]}") and the agent kept answering in English.',
                 spanish[0]["start_s"])

    existing = next((t for t in user_turns if EXISTING_CLIENT.search(t["text"])), None)
    if existing:
        return d("wrong_path", f'Existing client ("{existing["text"]}") was asked new-lead questions.', existing["start_s"])

    human = next((t for t in user_turns if HUMAN_REQUEST.search(t["text"])), None)
    if human:
        return d("bot_distrust", f'Caller asked for a person ("{human["text"]}") and was not offered one.', human["start_s"])

    if silence >= DEAD_AIR_S:
        return d("dead_air", f"Caller sat through {silence:.1f} seconds of silence before hanging up.", silence_at)

    if len(overs) >= TALKED_OVER_MIN:
        return d("talked_over", f'Agent talked over the caller {len(overs)} times, e.g. "{overs[0]["text"]}"', overs[0]["start_s"])

    if repeat:
        return d("repeated_question", f'Agent asked again: "{repeat["text"]}"', repeat["start_s"])

    last = user_turns[-1]["text"] if user_turns else ""
    return d("unclear", f'No clear agent failure. Caller\'s last words: "{last}"', None)


if __name__ == "__main__":
    import json
    import sys
    from pathlib import Path

    paths = sys.argv[1:] or sorted((Path(__file__).parent / "data" / "calls").glob("*.json"))
    for p in paths:
        r = diagnose(json.loads(Path(p).read_text()))
        if r.cause != "not_a_hangup":
            print(f"{r.call_id}  {r.firm_id:<13} {r.cause:<21} {r.evidence}")
