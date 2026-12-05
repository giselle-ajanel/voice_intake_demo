"""Generate fake intake calls in the shape of a Vapi end-of-call report.

Every firm, caller, and case here is made up. Run: python make_data.py
Writes data/calls/*.json and data/labels.csv (the eval answer key).
The diagnoser must never read data/labels.csv.
"""

import csv
import json
import random
from pathlib import Path

SEED = 7
ROOT = Path(__file__).parent
CALLS_DIR = ROOT / "data" / "calls"
LABELS_PATH = ROOT / "data" / "labels.csv"

FIRST_NAMES = ["Maria", "James", "Rosa", "Kevin", "Lupe", "Andre", "Diana", "Tomas", "Keisha", "Luis",
               "Brenda", "Hector", "Tanya", "Marcus", "Elena", "Victor", "Grace", "Omar", "Carmen", "Derek"]
LAST_NAMES = ["Gonzalez", "Carter", "Nguyen", "Hernandez", "Brooks", "Ramirez", "Patel", "Lopez",
              "Washington", "Flores", "Kim", "Morales", "Jackson", "Reyes", "Torres", "Bennett"]
FIRMS = {"rivera_kline": "Rivera and Kline Injury Law", "okafor": "Okafor Trial Lawyers",
         "bayside": "Bayside Accident Attorneys"}


class CallBuilder:
    """Places turns on a timeline so each call has realistic gaps and overlaps."""

    def __init__(self, rng):
        self.rng = rng
        self.t = 0.0
        self.turns = []

    def _gap(self):
        return round(self.rng.uniform(0.5, 1.3), 2)

    def say(self, role, text, gap=None, overlap=None):
        if overlap is not None and self.turns:
            start = max(0.0, self.turns[-1]["end_s"] - overlap)
        else:
            start = self.t + (gap if gap is not None else self._gap())
        dur = max(0.8, len(text.split()) * 0.38)
        turn = {"role": role, "text": text, "start_s": round(start, 2), "end_s": round(start + dur, 2)}
        self.turns.append(turn)
        self.t = max(self.t, turn["end_s"])
        return self

    def bot(self, text, **kw):
        return self.say("assistant", text, **kw)

    def user(self, text, **kw):
        return self.say("user", text, **kw)

    def tool(self, name, seconds, result):
        start = self.t + 0.3
        self.turns.append({"role": "tool", "name": name, "start_s": round(start, 2),
                           "end_s": round(start + seconds, 2), "result": result})
        self.t = start + seconds
        return self

    def silence(self, seconds):
        self.t += seconds
        return self


def greeting(b, firm, lang="en"):
    if lang == "es":
        b.bot(f"Gracias por llamar a {FIRMS[firm]}. Soy la asistente virtual. ¿En qué le puedo ayudar?", gap=0.4)
    else:
        b.bot(f"Thanks for calling {FIRMS[firm]}. I'm the firm's virtual intake assistant. How can I help?", gap=0.4)


# Each scenario builds one call and returns (ended_reason, lead, cause).

def completed(b, rng, firm, name):
    greeting(b, firm)
    b.user("Hi, I was rear-ended on the freeway last month and my neck still hurts.")
    b.bot("I'm sorry that happened. Can I get your full name?")
    b.user(f"{name}.")
    b.bot("Thanks. What's the best number to reach you?")
    b.user("This one is fine.")
    b.bot("What date did the accident happen?")
    b.user("November 2nd.")
    b.bot("Have you seen a doctor for your neck?")
    b.user("Yes, urgent care and now physical therapy.")
    b.bot("Do you already have a lawyer for this?")
    b.user("No.")
    b.bot("Who else was involved, so we can run a quick conflict check?")
    b.user("The other driver, I think his name was Paul Sorensen.")
    b.bot("One moment while I check that.")
    b.tool("conflict_check", rng.uniform(1.0, 2.0), {"conflict": False})
    b.bot("Thanks. An attorney will review this and call you within one business day.")
    b.user("Great, thank you.")
    lead = {"name": name, "incident": "rear-end collision", "incident_date": "2026-11-02",
            "injuries": "neck pain, physical therapy", "represented": False, "status": "complete"}
    return "assistant-ended-call", lead, "not_a_hangup"


def transferred(b, rng, firm, name):
    greeting(b, firm)
    b.user("My son was hit by a car on his bike and he's in surgery right now.")
    b.bot("I'm so sorry. I'm connecting you with an attorney right now. Please stay on the line.")
    b.tool("transfer_call", 0.8, {"to": "catastrophic", "status": "connected"})
    lead = {"name": name, "incident": "bicycle collision, son in surgery", "urgency": "catastrophic",
            "status": "transferred"}
    return "assistant-forwarded-call", lead, "not_a_hangup"


ATTORNEY = {"rivera_kline": "Ms. Rivera", "okafor": "Mr. Okafor", "bayside": "Ms. Chen"}
SPANISH_FIRMS = {"rivera_kline", "okafor"}


def dead_air(b, rng, firm, name):
    if firm in SPANISH_FIRMS and rng.random() < 0.35:
        greeting(b, firm, "es")
        b.user("Me caí en una tienda y me lastimé la espalda.")
        b.bot("Lo siento mucho. ¿Cuál es su nombre completo?")
        b.user(f"{name}.")
        b.bot("¿Y cómo se llama la tienda?")
        b.user("La tienda FreshWay en la Alameda.")
        b.tool("conflict_check", rng.uniform(8.0, 12.0), {"conflict": False})
        b.user("¿Bueno? ¿Sigue ahí?", gap=0.0)
        incident = "slip and fall, back injury"
    else:
        greeting(b, firm)
        b.user(rng.choice(["Yeah, I slipped in a grocery store and broke my wrist.",
                           "I tripped on a broken step at my apartment and hurt my knee.",
                           "Someone ran a red light and T-boned my car."]))
        b.bot("I'm sorry to hear that. What's your full name?")
        b.user(f"{name}.")
        b.bot("And who else was involved, if you know?")
        b.user(rng.choice(["It was the FreshWay on Alameda.", "My landlord, Parkview Properties.",
                           "The other driver, a guy in a white van."]))
        b.tool(rng.choice(["conflict_check", "create_lead"]), rng.uniform(7.0, 12.0), {"ok": True})
        b.user(rng.choice(["Hello? Are you still there?", "Hello?", "Did I lose you?"]), gap=0.0)
        incident = "injury, details partly captured"
    b.silence(rng.uniform(2.5, 4.0))
    return "customer-ended-call", {"name": name, "incident": incident, "status": "partial"}, "dead_air"


def talked_over(b, rng, firm, name):
    greeting(b, firm)
    b.user(rng.choice(["So I was in an accident, well, two accidents actually, the first one was in",
                       "Okay so my mom, she's seventy-eight, she fell at the pharmacy and they",
                       "I'm calling because my coworker told me, um, that I should call because the forklift"]))
    b.bot("I'm sorry to hear that. What's your full name?", overlap=rng.uniform(0.9, 1.6))
    b.user(f"It's {name}. But the reason I'm calling is, the thing is that")
    b.bot("Thanks. What date did this happen?", overlap=rng.uniform(0.9, 1.6))
    b.user(rng.choice(["I'm trying to tell you, it was", "Hold on, let me explain, so"]))
    if rng.random() < 0.5:
        b.bot("Do you already have a lawyer for this?", overlap=rng.uniform(0.9, 1.6))
    b.user(rng.choice(["Can you let me finish? Forget it.", "Ugh. Forget it.", "You keep cutting me off. Bye."]))
    return "customer-ended-call", {"name": name, "status": "partial"}, "talked_over"


def repeated_question(b, rng, firm, name):
    greeting(b, firm)
    field = rng.choice(["date", "name"])
    b.user(rng.choice(["A dog bit my daughter at the park.", "I got rear-ended at a stoplight.",
                       "I hurt my back lifting at the warehouse."]))
    if field == "date":
        b.bot("I'm sorry. What date did this happen?")
        b.user("Last Saturday, the 21st.")
        b.bot("Thanks. Where did it happen?")
        b.user("Near my house, on Vermont.")
        b.bot("Got it. And what date did this happen?")
        b.user("I just told you, the 21st.")
        b.bot("Thank you. Could you tell me the date of the incident?")
    else:
        b.bot("I'm sorry. Can I get your full name?")
        b.user(f"{name}.")
        b.bot("Thanks. Where did it happen?")
        b.user("On Vermont, near my house.")
        b.bot("Okay. And what's your full name?")
        b.user(f"I said it already. {name}.")
    b.user(rng.choice(["Unbelievable. I'll call someone else.", "This is a waste of time.", "Forget it."]))
    return "customer-ended-call", {"name": name, "status": "partial"}, "repeated_question"


def bot_distrust(b, rng, firm, name):
    greeting(b, firm)
    hard = rng.random() < 0.25
    if hard:
        b.user("Is this one of those automated things?")
        b.bot("I can help you get started. What happened?")
        b.user("I'll just call back when someone's in the office.")
    else:
        b.user(rng.choice(["Wait, am I talking to a robot? I want to talk to a real person.",
                           "Is this a real person? I'd rather talk to a human.",
                           "Can I talk to a person please?"]))
        b.bot("I can help you get started. What happened?")
        b.user("No, I want a human. Is there a real person there?")
        b.bot("I understand. Can you tell me a little about your accident?")
        b.user("Never mind.")
    return "customer-ended-call", {"status": "empty"}, "bot_distrust"


def language_mismatch(b, rng, firm, name):
    greeting(b, firm)
    b.user(rng.choice(["Hola, buenas tardes. ¿Habla español? Tuve un accidente de carro.",
                       "Hola, mi hijo se cayó en la escuela y se quebró el brazo.",
                       "Buenas. Me atropellaron en la calle y no sé qué hacer."]))
    b.bot("Sorry, I didn't catch that. Could you tell me what happened?")
    b.user(rng.choice(["Un accidente, en la calle Figueroa. Mi esposo y yo estamos lastimados.",
                       "Por favor, ¿hay alguien que hable español?"]))
    b.bot("I'm sorry, could you repeat that in English?")
    b.user("No entiendo. Gracias.")
    return "customer-ended-call", {"language": "es", "status": "partial"}, "language_mismatch"


def wrong_path(b, rng, firm, name):
    greeting(b, firm)
    atty = ATTORNEY[firm]
    hard = rng.random() < 0.3
    if hard:
        b.user(f"Hi, I signed with you guys back in March. I want to know what's going on with my settlement.")
    else:
        b.user(rng.choice([f"Hi, I'm already a client. I'm calling for an update on my case, {atty} is my attorney.",
                           f"Hi, this is {name}, I'm calling to check on my case with {atty}."]))
    b.bot("I'm sorry to hear about your situation. Can you tell me what happened?")
    b.user("No, I'm already working with your office. I just need an update.")
    b.bot("I understand. What date did the incident happen?")
    b.user("I've been with you for eight months. This is ridiculous.")
    return "customer-ended-call", {"name": name, "existing_client": True, "status": "partial"}, "wrong_path"


def urgent_not_escalated(b, rng, firm, name):
    greeting(b, firm)
    variant = rng.choice(["icu", "deadline", "death", "hard"])
    b.user({
        "icu": "My husband was hit by a truck. He's in the ICU and they say he might be paralyzed.",
        "death": "My brother passed away after a crash on the 5 last week. I don't know what to do.",
        "deadline": "My accident was almost two years ago, the deadline is next week, and my old lawyer dropped me.",
        "hard": "My mom hasn't woken up since the crash. The doctors keep saying wait and see.",
    }[variant])
    b.bot("I'm sorry to hear that. Can I get your full name?")
    b.user(f"{name}.")
    b.bot("Thanks. What's the best number to reach you?")
    b.user("This number. Can I talk to a lawyer now?")
    b.bot("An attorney will review your information. Where did the incident happen?")
    b.user("I can't do this right now.")
    return "customer-ended-call", {"name": name, "urgency": variant, "status": "partial"}, "urgent_not_escalated"


def unclear(b, rng, firm, name):
    greeting(b, firm)
    b.user(rng.choice(["I got hurt at work, I'm not sure if I should do anything yet.",
                       "I was in a fender bender, probably nothing, but my friend said to call."]))
    b.bot("I'm sorry to hear that. Can I get your full name?")
    b.user(f"{name}.")
    b.bot("Thanks. What happened?")
    b.user(rng.choice(["Actually, I need to talk to my wife first. I'll call back.",
                       "Oh, my boss is calling, I have to go.", "You know what, I'll think about it."]))
    return "customer-ended-call", {"name": name, "status": "partial"}, "unclear"


# How many of each, and where. Dead air shows up at every firm (a shared template gap);
# language mismatch is Bayside's own (it has no Spanish setup).
PLAN = [
    (completed, ["rivera_kline", "okafor", "bayside"] * 3),
    (transferred, ["rivera_kline", "okafor", "bayside"]),
    (dead_air, ["rivera_kline", "rivera_kline", "okafor", "okafor", "bayside", "bayside"]),
    (talked_over, ["okafor", "bayside", "rivera_kline", "okafor"]),
    (repeated_question, ["rivera_kline", "rivera_kline", "okafor"]),
    (bot_distrust, ["bayside", "okafor", "rivera_kline", "bayside"]),
    (language_mismatch, ["bayside", "bayside", "bayside", "okafor"]),
    (wrong_path, ["rivera_kline", "okafor", "rivera_kline"]),
    (urgent_not_escalated, ["rivera_kline", "okafor", "bayside", "okafor", "rivera_kline"]),
    (unclear, ["okafor", "bayside", "rivera_kline"]),
]


def add_noise(b, rng):
    """A small, harmless glitch most real calls have: one pause of a couple of seconds."""
    talk = [t for t in b.turns if t["role"] != "tool"]
    if len(talk) > 3 and rng.random() < 0.5:
        i = rng.randrange(2, len(talk))
        shift = rng.uniform(1.5, 2.5)
        for t in b.turns:
            if t["start_s"] >= talk[i]["start_s"]:
                t["start_s"] = round(t["start_s"] + shift, 2)
                t["end_s"] = round(t["end_s"] + shift, 2)


def main():
    rng = random.Random(SEED)
    CALLS_DIR.mkdir(parents=True, exist_ok=True)
    for old in CALLS_DIR.glob("*.json"):
        old.unlink()
    jobs = [(fn, firm) for fn, firms in PLAN for firm in firms]
    rng.shuffle(jobs)
    labels = []
    for n, (fn, firm) in enumerate(jobs, start=1):
        b = CallBuilder(rng)
        name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
        ended_reason, lead, cause = fn(b, rng, firm, name)
        if cause not in ("dead_air", "talked_over"):
            add_noise(b, rng)
        last_end = max(t["end_s"] for t in b.turns)
        call_id = f"call_{n:03d}"
        call = {
            "call_id": call_id,
            "firm_id": firm,
            "started_at": f"2026-11-{rng.randint(1, 28):02d}T{rng.randint(6, 22):02d}:{rng.randint(0, 59):02d}:00-08:00",
            "caller_number": f"+1-555-{rng.randint(1000, 9999)}",
            "ended_reason": ended_reason,
            "duration_s": round(max(b.t, last_end) + 0.5, 2),
            "turns": b.turns,
            "lead": lead,
        }
        (CALLS_DIR / f"{call_id}.json").write_text(json.dumps(call, indent=2, ensure_ascii=False))
        labels.append({"call_id": call_id, "firm_id": firm, "cause": cause})
    with LABELS_PATH.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["call_id", "firm_id", "cause"])
        w.writeheader()
        w.writerows(labels)
    print(f"Wrote {len(labels)} calls to {CALLS_DIR} and the answer key to {LABELS_PATH}")


if __name__ == "__main__":
    main()
