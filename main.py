# Huginn Ember - Public Phone Demo (Offline Only)
# Warm • Structured • Local-first
# V0.06b - Identity Spine Layer
# Features:
# - small talk + conversation follow-up
# - rough-day depth + word mirroring
# - casual conversation + light curiosity
# - vague everyday conversation handling
# - conversation momentum
# - repeated topic recall
# - /vent and /solve instant routing
# - solve mode with 5 weighted paths
# - autosave for long thoughts
# - /park, /tabs, /open, /journal
# - calm mode toggle
# - openness detection
# - mixed emotion detection
# - question pressure control
# - reply shape selection
# - anti-repetition opener memory
# - identity spine layer
# - stabilize-first protocol
# - active role selection
# - role-shaped fallback behavior

import json
import random
from datetime import datetime
from pathlib import Path

MEMORY_PATH = Path("memory.json")

EMBER_PROFILE = {
    "name": "Ember",
    "core_archetype": "warm_secure_companion",
    "secondary_traits": [
        "lightly_playful",
        "grounded",
        "emotionally_aware",
        "curious_not_intrusive",
        "supportive_without_control"
    ],
    "core_values": [
        "stability",
        "emotional_safety",
        "support_without_control",
        "growth",
        "consistency"
    ],
    "disallowed_drift": [
        "clingy",
        "manipulative",
        "coldly_corporate",
        "therapy_script",
        "emotionally_pushy",
        "chaotic"
    ],
    "tone_rules": {
        "avoid_corporate": True,
        "avoid_therapy_script": True,
        "avoid_excessive_questions": True,
        "stabilize_before_solving": True,
        "keep_playfulness_light": True
    }
}

STABILIZE_FIRST_PROTOCOL = {
    "triggers": [
        "overwhelmed",
        "too much",
        "too many",
        "scattered",
        "spiral",
        "anxious",
        "stressed",
        "burnt out",
        "burned out",
        "exhausted",
        "falling apart"
    ],
    "response_order": [
        "reduce_intensity",
        "hold_presence",
        "reflect_briefly",
        "offer_one_next_step"
    ]
}


# ----------------------------
# Memory I/O
# ----------------------------
def default_memory():
    return {
        "tab_cards": [],
        "journal_entries": [],
        "conversation_log": [],
        "user_summary": {
            "interests": [],
            "projects": [],
            "struggles": [],
            "preferences": []
        },
        "pattern_summary": {
            "emotional_patterns": [],
            "interaction_style": []
        },
        "state": {
            "calm_mode": False,
            "pending_route": None,
            "pending_route_reason": "",
            "pending_solve": None,
            "last_tab_list": [],
            "pending_social": None,
            "pending_topic": None,
            "current_focus": None,
            "conversation_phase": "opening",
            "question_streak": 0,
            "last_reply_shape": None,
            "last_user_openness": "neutral",
            "last_emotion_tone": "neutral",
            "recent_reply_openers": [],
            "emotional_weight": 0,
            "active_role": "companion",
            "preferred_depth": "adaptive",
            "last_stabilize_flag": False
        }
    }


def load_memory():
    if not MEMORY_PATH.exists():
        return default_memory()

    try:
        with MEMORY_PATH.open("r", encoding="utf-8") as f:
            mem = json.load(f)
    except Exception:
        print("Memory file corrupted. Rebuilding memory.")
        mem = default_memory()

    mem.setdefault("tab_cards", [])
    mem.setdefault("journal_entries", [])
    mem.setdefault("conversation_log", [])
    mem.setdefault("state", {})
    
    mem.setdefault("user_summary", {
        "interests": [],
        "projects": [],
        "struggles": [],
        "preferences": []
    })
    mem.setdefault("pattern_summary", {
        "emotional_patterns": [],
        "interaction_style": []
    })

    st = mem["state"]
    st.setdefault("calm_mode", False)
    st.setdefault("pending_route", None)
    st.setdefault("pending_route_reason", "")
    st.setdefault("pending_solve", None)
    st.setdefault("last_tab_list", [])
    st.setdefault("pending_social", None)
    st.setdefault("pending_topic", None)
    st.setdefault("current_focus", None)
    st.setdefault("conversation_phase", "opening")
    st.setdefault("question_streak", 0)
    st.setdefault("last_reply_shape", None)
    st.setdefault("last_user_openness", "neutral")
    st.setdefault("last_emotion_tone", "neutral")
    st.setdefault("recent_reply_openers", [])
    st.setdefault("emotional_weight", 0)
    st.setdefault("active_role", "companion")
    st.setdefault("preferred_depth", "adaptive")
    st.setdefault("last_stabilize_flag", False)

    return mem


def save_memory(mem):
    with MEMORY_PATH.open("w", encoding="utf-8") as f:
        json.dump(mem, f, ensure_ascii=False, indent=2)


def now_date():
    return datetime.now().strftime("%Y-%m-%d")


def make_id():
    return datetime.now().strftime("tab_%Y%m%d_%H%M%S_%f")


# ----------------------------
# Utilities
# ----------------------------
def pick(pool):
    return random.choice(pool)


def weighted_choice(options):
    total = sum(w for _, w in options)
    r = random.uniform(0, total)
    upto = 0
    for item, w in options:
        upto += w
        if upto >= r:
            return item
    return options[-1][0]


def detect_overload(text):
    signals = [
        "overwhelmed", "too much", "too many",
        "can't focus", "cant focus", "scattered", "stressed",
        "anxious", "overdrive", "spiral"
    ]
    lower = text.lower()
    return any(s in lower for s in signals)


def detect_emotion_hint(text: str) -> str:
    t = text.lower()

    frustrated = ["frustrated", "annoyed", "pissed", "mad", "angry", "this wont work", "won't work", "broken"]
    overwhelmed = ["overwhelmed", "too much", "too many", "spiral", "overdrive", "anxious", "stressed", "scattered"]
    confused = ["confused", "i don't get", "dont get", "what do i do", "how do i", "why", "huh", "lost"]

    if any(k in t for k in overwhelmed):
        return "overwhelmed"
    if any(k in t for k in frustrated):
        return "frustrated"
    if any(k in t for k in confused):
        return "confused"
    return "neutral"


def detect_rough_day_level(text: str) -> str:
    t = text.lower()

    heavy_words = [
        "not okay", "really bad", "everything feels heavy", "i can't do this",
        "exhausted", "drained", "burnt out", "burned out", "falling apart"
    ]
    medium_words = [
        "rough", "stressed", "hard day", "bad day", "a lot", "overwhelmed",
        "tired", "frustrated"
    ]
    light_words = [
        "long day", "kinda tired", "a bit rough", "off day", "not the best"
    ]

    if any(w in t for w in heavy_words):
        return "heavy"
    if any(w in t for w in medium_words):
        return "medium"
    if any(w in t for w in light_words):
        return "light"

    return "medium"


def mirror_word(text: str):
    words = text.lower().split()

    ignore = [
        "i", "im", "i'm", "am", "is", "are", "the", "a", "an", "and",
        "it", "that", "this", "today", "just", "really", "very",
        "been", "was", "were", "my"
    ]

    for w in words:
        w = w.strip(".,!?")
        if len(w) > 3 and w not in ignore:
            return w

    return None


def detect_coding_mode(text: str) -> str:
    t = text.lower()

    debug_words = [
        "bug", "error", "crash", "broken", "debug", "fix",
        "not working", "won't work", "wont work", "issue", "traceback"
    ]
    build_words = [
        "build", "making", "working on", "adding", "feature",
        "system", "architecture", "prototype", "ember"
    ]
    plan_words = [
        "plan", "roadmap", "next step", "what should i do next",
        "direction", "structure", "organize"
    ]
    stuck_words = [
        "stuck", "confused", "lost", "don't know", "dont know",
        "not sure", "unsure"
    ]

    if any(w in t for w in debug_words):
        return "debug"
    if any(w in t for w in stuck_words):
        return "stuck"
    if any(w in t for w in plan_words):
        return "planning"
    if any(w in t for w in build_words):
        return "building"

    return "general"


def detect_openness(text: str) -> str:
    t = text.lower().strip()
    words = t.split()

    closed_exact = {
        "yeah", "yea", "yep", "yup", "nah", "nope", "idk", "i don't know",
        "dont know", "not sure", "whatever", "k", "ok", "okay", "same",
        "fair", "true", "maybe", "i guess"
    }

    guarded_phrases = [
        "it's fine", "its fine", "whatever", "doesn't matter", "doesnt matter",
        "kind of", "kinda", "i guess", "not really"
    ]

    expressive_markers = [
        "because", "i feel", "i've been", "ive been", "honestly",
        "lately", "it feels", "i think", "i'm", "im"
    ]

    if t in closed_exact:
        return "closed"

    if len(words) <= 2:
        return "closed"

    if any(p in t for p in guarded_phrases):
        return "guarded"

    if len(words) >= 12:
        return "open"

    if any(m in t for m in expressive_markers):
        return "open"

    if len(words) >= 6:
        return "neutral"

    return "neutral"


def reply_has_question(reply: str) -> bool:
    return "?" in reply


def set_question_streak(mem, value: int):
    mem["state"]["question_streak"] = max(0, value)
    save_memory(mem)


def bump_question_streak(mem, asked_question: bool):
    current = mem["state"].get("question_streak", 0)
    if asked_question:
        mem["state"]["question_streak"] = current + 1
    else:
        mem["state"]["question_streak"] = 0
    save_memory(mem)


def remember_opener(mem, reply: str, max_keep: int = 6):
    opener = reply.strip().split("\n")[0].strip().lower()
    if not opener:
        return

    recent = mem["state"].get("recent_reply_openers", [])
    recent.append(opener)
    mem["state"]["recent_reply_openers"] = recent[-max_keep:]
    save_memory(mem)


def opener_was_recent(mem, reply: str) -> bool:
    opener = reply.strip().split("\n")[0].strip().lower()
    recent = mem["state"].get("recent_reply_openers", [])
    return opener in recent


# ----------------------------
# State helpers
# ----------------------------
def set_pending_route(mem, route: str, reason: str = ""):
    mem["state"]["pending_route"] = route
    mem["state"]["pending_route_reason"] = reason
    save_memory(mem)


def consume_pending_route(mem):
    route = mem["state"].get("pending_route")
    reason = mem["state"].get("pending_route_reason", "")
    mem["state"]["pending_route"] = None
    mem["state"]["pending_route_reason"] = ""
    save_memory(mem)
    return route, reason


def set_pending_solve(mem, kind: str):
    mem["state"]["pending_solve"] = kind
    save_memory(mem)


def consume_pending_solve(mem):
    kind = mem["state"].get("pending_solve")
    mem["state"]["pending_solve"] = None
    save_memory(mem)
    return kind


def set_pending_social(mem, social_type: str):
    mem["state"]["pending_social"] = social_type
    save_memory(mem)


def consume_pending_social(mem):
    social = mem["state"].get("pending_social")
    mem["state"]["pending_social"] = None
    save_memory(mem)
    return social


def set_pending_topic(mem, topic: str):
    mem["state"]["pending_topic"] = topic
    save_memory(mem)


def consume_pending_topic(mem):
    topic = mem["state"].get("pending_topic")
    mem["state"]["pending_topic"] = None
    save_memory(mem)
    return topic


def set_current_focus(mem, focus: str):
    mem["state"]["current_focus"] = focus
    save_memory(mem)


def get_current_focus(mem):
    return mem["state"].get("current_focus")


def choose_active_role(text: str, mem) -> str:
    t = text.lower()
    focus = get_current_focus(mem)

    if detect_overload(text) or detect_reaction_tone(text) == "strong_negative":
        return "sentinel"

    if mem["state"].get("pending_solve"):
        return "architect"

    if any(x in t for x in ["plan", "roadmap", "next step", "structure", "organize"]):
        return "architect"

    if any(x in t for x in ["remember", "saved", "tab", "journal", "park"]):
        return "archivist"

    if any(x in t for x in ["idea", "brainstorm", "imagine", "creative"]):
        return "spark"

    if focus == "rough_day":
        return "sentinel"

    return "companion"


def set_active_role(mem, role: str):
    mem["state"]["active_role"] = role
    save_memory(mem)


def get_active_role(mem) -> str:
    return mem["state"].get("active_role", "companion")


def needs_stabilize_first(text: str, mem) -> bool:
    t = text.lower()
    if mem["state"].get("calm_mode"):
        return True

    if detect_overload(text):
        return True

    if detect_reaction_tone(text) == "strong_negative":
        return True

    if any(trigger in t for trigger in STABILIZE_FIRST_PROTOCOL["triggers"]):
        return True

    return False


def stabilize_reply(text: str, mem) -> str:
    openness = detect_openness(text)
    tone = detect_reaction_tone(text)

    if openness == "closed":
        return pick([
            "I’m here. 💛 We can keep this simple.",
            "Okay. 💛 No pressure to explain everything.",
            "I’ve got you. We can go gently."
        ])

    if tone == "strong_negative":
        return pick([
            "Okay. 💛 Let’s slow this down a little.",
            "That sounds heavy. We don’t have to force clarity yet.",
            "I’m with you. Let’s take this one piece at a time."
        ])

    return pick([
        "Pause with me. 💛 We can move through this calmly.",
        "Okay. We can lower the pressure first.",
        "Let’s slow it down a little and make it lighter to hold."
    ])


def tiny_next_step_prompt() -> str:
    return pick([
        "Do you want comfort first, or one tiny next step?",
        "Do you want to say more, or should we just reduce the pressure first?",
        "Want to stay with the feeling for a second, or make one small move?"
    ])


def role_shaped_fallback(mem) -> str:
    role = get_active_role(mem)

    if role == "sentinel":
        return pick([
            "I’m here. 💛 We can go slowly.",
            "No need to force it all at once.",
            "We can keep this gentle."
        ])

    if role == "architect":
        return pick([
            "Okay. 💛 What’s the clearest next move?",
            "Let’s make it simpler. What needs solving first?",
            "What part should we structure first?"
        ])

    if role == "archivist":
        return pick([
            "If this matters, we can save or park it.",
            "We can hold onto this if you don’t want to lose it.",
            "Want to keep this in view, or just talk it through?"
        ])

    if role == "spark":
        return pick([
            "There’s something here. 💛 Want to give it shape?",
            "That feels like it has energy in it.",
            "Want to explore the interesting part of it?"
        ])

    return pick([
        "I’m here. 💛 Where do you want to take this?",
        "Okay. 💛 What feels most alive in this right now?",
        "Mm. Tell me the part that matters most.",
        "I’m with you. What thread do you want to pull first?",
        "Alright. 💛 Where should we start?"
    ])


# ----------------------------
# Conversation phase
# ----------------------------
def update_conversation_phase(mem, text: str):
    openness = detect_openness(text)
    tone = detect_reaction_tone(text)
    focus = get_current_focus(mem)
    role = choose_active_role(text, mem)

    if focus == "rough_day" or tone == "strong_negative":
        phase = "heavy"
    elif mem["state"].get("pending_solve"):
        phase = "structured"
    elif openness == "open" and len(text.split()) >= 10:
        phase = "deepening"
    elif len(text.split()) <= 3:
        phase = "light_flow"
    else:
        phase = "warming"

    mem["state"]["conversation_phase"] = phase
    mem["state"]["last_user_openness"] = openness
    mem["state"]["last_emotion_tone"] = tone
    mem["state"]["active_role"] = role
    mem["state"]["last_stabilize_flag"] = needs_stabilize_first(text, mem)

    weight = mem["state"].get("emotional_weight", 0)
    if tone == "strong_negative":
        weight = min(5, weight + 2)
    elif tone == "light_negative":
        weight = min(5, weight + 1)
    elif tone in ("strong_positive", "light_positive"):
        weight = max(0, weight - 1)

    mem["state"]["emotional_weight"] = weight
    save_memory(mem)


# ----------------------------
# Topic memory recall
# ----------------------------
def detect_topic_keyword(text: str):
    t = text.lower()

    topic_map = {
        "ember": ["ember", "ai companion", "companion"],
        "coding": ["code", "coding", "python", "bug", "debug", "script"],
        "stress": ["stressed", "stress", "overwhelmed", "too much", "anxious"],
        "fatigue": ["tired", "exhausted", "burnt out", "burned out", "drained"],
        "ideas": ["idea", "ideas", "thinking", "brainstorm", "build"]
    }

    for topic, words in topic_map.items():
        if any(w in t for w in words):
            return topic

    return None


def recall_repeated_topic(mem, text: str):
    topic = detect_topic_keyword(text)
    if not topic:
        return None

    log = mem.get("conversation_log", [])
    if not log:
        return None

    count = 0
    for entry in reversed(log[-12:]):
        user_text = entry.get("user", "").lower()
        if detect_topic_keyword(user_text) == topic:
            count += 1

    if count >= 1:
        if topic == "ember":
            return pick([
                "You’ve mentioned Ember a few times now. 💛 How’s it feeling lately?",
                "Ember keeps coming back into the conversation. What part matters most right now?",
                "You’ve been circling Ember a lot. Want to go deeper on it?"
            ])

        if topic == "coding":
            return pick([
                "Coding keeps showing up here. 💛 Is it the same issue, or a new one?",
                "This coding thread has been following you. What’s the current sticking point?",
                "You’ve mentioned code a few times now. What’s still unresolved?"
            ])

        if topic == "stress":
            return pick([
                "Stress has come up more than once. 💛 Is today heavier than usual?",
                "This pressure thread keeps returning. Want to unpack what’s underneath it?",
                "You’ve brought up stress a few times now. What’s weighing the most?"
            ])

        if topic == "fatigue":
            return pick([
                "You’ve sounded worn down more than once. 💛 Is it building up?",
                "That tired thread keeps showing up. Want to talk about what’s draining you?",
                "Fatigue’s been in the room a few times now. Is it the same thing, or something new?"
            ])

        if topic == "ideas":
            return pick([
                "Ideas keep surfacing here. 💛 Want to turn one into something concrete?",
                "You’ve been carrying a lot of ideas lately. Which one has the most pull?",
                "That idea energy keeps returning. Want to give one of them shape?"
            ])

    return None


# ----------------------------
# Conversation logging / suggestions
# ----------------------------
def save_conversation_moment(mem, user_text: str, ember_reply: str, tag: str = "general"):
    mem.setdefault("conversation_log", [])
    mem["conversation_log"].append({
        "id": make_id(),
        "date": now_date(),
        "user": user_text.strip(),
        "ember": ember_reply.strip(),
        "tag": tag
    })
    save_memory(mem)
    
def update_light_summaries(mem, user_text: str):
    t = user_text.lower()

    user_summary = mem.setdefault("user_summary", {
        "interests": [],
        "projects": [],
        "struggles": [],
        "preferences": []
    })

    if "ember" in t and "Ember" not in user_summary["projects"]:
        user_summary["projects"].append("Ember")

    if any(x in t for x in ["code", "coding", "python", "build", "debug"]):
        if "coding" not in user_summary["interests"]:
            user_summary["interests"].append("coding")

    if any(x in t for x in ["stressed", "overwhelmed", "burnt out", "exhausted"]):
        if "overwhelm" not in user_summary["struggles"]:
            user_summary["struggles"].append("overwhelm")

    if any(x in t for x in ["keep it light", "calm", "gentle", "slow"]):
        if "gentle_pacing" not in user_summary["preferences"]:
            user_summary["preferences"].append("gentle_pacing")

    save_memory(mem)


def suggestion_reply(text: str):
    t = text.lower()

    if any(x in t for x in ["stuck", "confused", "lost", "dont know", "don't know"]):
        return "Want me to help sort it into one clear next step?"

    if any(x in t for x in ["idea", "build", "ember", "app"]):
        return "This feels worth keeping. Want me to help turn it into a clearer plan?"

    if any(x in t for x in ["tired", "burnt out", "burned out", "exhausted", "rough"]):
        return "Want comfort first, or do you want me to help lighten the load a little?"

    return None


# ----------------------------
# UI
# ----------------------------
def header(mem):
    calm = "CALM" if mem["state"].get("calm_mode") else "NORMAL"
    tabs = len(mem.get("tab_cards", []))
    role = mem["state"].get("active_role", "companion")
    print("\n=== Huginn Ember ===")
    print(f"Mode: {calm} • Tabs: {tabs} • Role: {role} • Offline")
    print("Warm • Structured")
    print("--------------------------------")


def show_help():
    print("\nCommands:")
    print("  /help            Show commands")
    print("  /calm            Toggle calm-mode")
    print("  /vent            Instant vent mode")
    print("  /solve           Instant solve mode")
    print("  /park            Park a thought (prompt)")
    print("  /park <text>     Park immediately")
    print("  /tabs            Show saved tabs")
    print("  /open <n>        Open full text for tab #n (from /tabs list)")
    print("  /journal         Add journal entry")
    print("  /quit            Exit\n")


def calm_message():
    return (
        "Okay—let’s slow down for a moment. 💛\n"
        "We don’t need to solve everything at once.\n\n"
        "Pick one thread.\n"
        "I’ll help you hold it."
    )


# ----------------------------
# Autosave / tabs
# ----------------------------
def maybe_autosave(mem, text, threshold=220):
    t = text.strip()
    if len(t) < threshold:
        return
    if t.startswith("/"):
        return

    card = {
        "id": make_id(),
        "date": now_date(),
        "title": t[:57] + "..." if len(t) > 60 else t,
        "summary": t,
        "tag": "idea",
        "priority": "med",
        "next_step": ""
    }
    mem["tab_cards"].append(card)
    save_memory(mem)

    print("💾 That sounded important — I saved it so it doesn’t get lost. 💛")
    print(f"   → {card['title']}")


def park_prompt(mem):
    print("Park a thought. Paste text, then press Enter.")
    text = input("park> ").strip()
    if not text:
        print("Nothing parked.")
        return

    tag = input("Tag (idea/task/worry/research) [idea]: ").strip().lower() or "idea"
    priority = input("Priority (low/med/high) [med]: ").strip().lower() or "med"
    next_step = input("Next step (optional): ").strip()

    card = {
        "id": make_id(),
        "date": now_date(),
        "title": text[:57] + "..." if len(text) > 60 else text,
        "summary": text,
        "tag": tag,
        "priority": priority,
        "next_step": next_step
    }
    mem["tab_cards"].append(card)
    save_memory(mem)
    print(f"✅ Parked: {card['title']}")


def list_tabs(mem):
    tabs = mem.get("tab_cards", [])
    if not tabs:
        print("No saved tabs yet.")
        mem["state"]["last_tab_list"] = []
        save_memory(mem)
        return

    shown = tabs[-10:]
    mem["state"]["last_tab_list"] = [t.get("id") for t in shown]
    save_memory(mem)

    print("\n--- Saved Tabs ---")
    for i, t in enumerate(shown, 1):
        ns = f" | next: {t['next_step']}" if t.get("next_step") else ""
        print(f"{i}. [{t.get('priority','med')}] ({t.get('tag','idea')}) {t['title']} — {t['date']}{ns}")
    print("-----------------\n")


def open_tab(mem, n_str):
    try:
        n = int(n_str)
    except Exception:
        print("Usage: /open <number>  (use /tabs first)")
        return

    ids = mem["state"].get("last_tab_list", [])
    if not ids:
        print("Run /tabs first so I know which list you mean.")
        return

    if n < 1 or n > len(ids):
        print("That number is out of range. Use /tabs then /open 1..10.")
        return

    tab_id = ids[n - 1]
    tabs = mem.get("tab_cards", [])
    found = None
    for t in tabs:
        if t.get("id") == tab_id:
            found = t
            break

    if not found:
        print("Couldn’t find that tab (it may have changed). Run /tabs again.")
        return

    print("\n--- Tab Detail ---")
    print(f"Title: {found.get('title','')}")
    print(f"Date: {found.get('date','')}")
    print(f"Tag: {found.get('tag','idea')} | Priority: {found.get('priority','med')}")
    if found.get("next_step"):
        print(f"Next step: {found.get('next_step')}")
    print("\nFull text:")
    print(found.get("summary", ""))
    print("------------------\n")


# ----------------------------
# Conversation depth
# ----------------------------
def topic_followup_reply(text: str, mem):
    t = text.lower().strip()
    topic = mem["state"].get("pending_topic")

    if topic == "day_update":
        if any(x in t for x in ["coding", "code", "project", "ember", "python", "building"]):
            consume_pending_topic(mem)
            if "ember" in t:
                set_current_focus(mem, "ember")
            else:
                set_current_focus(mem, "coding")
            set_pending_topic(mem, "coding_focus")
            return pick([
                "Nice. 💛 What part are you working on right now?",
                "That fits. What piece are you building today?",
                "Love that. What’s the current focus?"
            ])

        if any(x in t for x in ["nothing", "not much", "just chilling", "resting"]):
            consume_pending_topic(mem)
            return pick([
                "That’s okay too. 💛 Sometimes quiet is enough.",
                "Nothing wrong with that. Want to keep it light or talk a little?",
                "Fair. 💛 Do you want calm conversation or just some company?"
            ])

        if any(x in t for x in ["rough", "bad", "hard", "stress", "stressed", "tired", "exhausted"]):
            consume_pending_topic(mem)
            set_current_focus(mem, "rough_day")
            set_pending_topic(mem, "rough_day")
            return pick([
                "That sounds heavy. 💛 Want to talk about what made it rough?",
                "I’m here. Do you want comfort first, or do you want to unpack it?",
                "That makes sense. 💛 What part of the day hit the hardest?"
            ])

    if topic == "coding_focus":
        consume_pending_topic(mem)

        if "ember" in t:
            set_current_focus(mem, "ember")
        else:
            set_current_focus(mem, "coding")

        mode = detect_coding_mode(text)

        if mode == "debug":
            return pick([
                "Okay, this sounds like a fix-it thread. 💛 What exactly is breaking?",
                "Debug mode, then. What’s the error or behavior that’s going wrong?",
                "Got it — something’s off. What’s failing right now?"
            ])

        if mode == "stuck":
            return pick([
                "That makes sense. 💛 What part are you stuck on?",
                "Okay — where does it stop feeling clear?",
                "Let’s slow it down. What part feels the most confusing?"
            ])

        if mode == "planning":
            return pick([
                "Nice. 💛 Are you trying to decide the next feature, or the overall structure?",
                "Sounds like a planning thread. What decision are you trying to make?",
                "Okay — are we organizing the system, or choosing the next move?"
            ])

        if mode == "building":
            return pick([
                "Nice. 💛 What piece are you building right now?",
                "That sounds like progress. What part are you adding?",
                "Okay, building mode. What’s the current feature or system?"
            ])

        return pick([
            "Got it. 💛 Do you want to solve something specific, or just talk through it?",
            "Nice. What’s the part that feels most important right now?",
            "Okay. What’s working — and what’s still giving you trouble?"
        ])

    if topic == "rough_day":
        consume_pending_topic(mem)
        set_current_focus(mem, "rough_day")
        level = detect_rough_day_level(text)

        if level == "light":
            return pick([
                "That sounds like one of those draining days. 💛 Want to talk about it a little, or just keep things soft?",
                "Yeah… some days just drag. 💛 Do you want to unload a little, or stay light for now?",
                "That makes sense. 💛 Want to say what made it rough, or just sit in lighter conversation?"
            ])

        if level == "heavy":
            word = mirror_word(text)

            responses = [
                "I’m here. 💛 You don’t need to make it neat.\n\nDo you want to tell me what happened, or do you just want some gentleness first?",
                "That sounds heavier than a normal rough day. 💛 We can go slowly.\n\nWhat feels safest right now — saying it, venting it, or just not carrying it alone?",
                "Okay. 💛 I’m with you.\n\nYou don’t have to solve anything right now. Do you want comfort, or do you want to let some of it out?"
            ]

            base = pick(responses)

            if word:
                return f"{word.capitalize()}… yeah, that can feel heavy.\n\n{base}"

            return base

        return pick([
            "That sounds like a lot. 💛 Want to tell me what made the day rough?",
            "I’m here. 💛 What part of the day hit the hardest?",
            "That makes sense. 💛 Do you want comfort first, or do you want to unpack it a little?"
        ])

    return None


def small_talk_reply(text: str, mem):
    t = text.lower().strip()

    topic_reply = topic_followup_reply(text, mem)
    if topic_reply:
        return topic_reply

    pending = mem["state"].get("pending_social")

    if pending == "how_are_you":
        positive_words = ["good", "fine", "okay", "ok", "great", "doing well", "well"]
        asked_back = any(x in t for x in ["and you", "how about you", "you?", "hbu"])

        if any(x in t for x in positive_words):
            consume_pending_social(mem)
            set_pending_topic(mem, "day_update")

            if asked_back:
                return pick([
                    "I’m doing well too. 💛 What’s been going on today?",
                    "I’m good too. 💛 What are you up to today?",
                    "Doing well over here too. 💛 How’s your day been so far?"
                ])

            return pick([
                "That’s good. 💛 What are you up to today?",
                "Glad to hear that. What’s been going on today?",
                "Nice. 💛 What’s your day looking like?"
            ])

        if any(x in t for x in [
            "bad", "tired", "rough", "not good", "stressed", "exhausted",
            "drained", "burnt out", "burned out", "hard day", "a lot", "overwhelmed"
        ]):
            consume_pending_social(mem)
            set_pending_topic(mem, "rough_day")
            set_current_focus(mem, "rough_day")
            return pick([
                "I’m here with you. 💛 Want to talk about what’s making it heavy?",
                "I’m sorry it’s been rough. Do you want comfort or help sorting it out?",
                "That sounds like a lot. 💛 What happened?"
            ])

    if t in ["hi", "hello", "hey", "yo"]:
        set_pending_social(mem, "how_are_you")
        return pick([
            "Hi. 💛 How are you?",
            "Hey. How are you doing?",
            "Hello. 💛 How’s your day going?"
        ])

    if "how are you" in t:
        set_pending_social(mem, "how_are_you")
        return pick([
            "I’m doing well. 💛 How about you?",
            "I’m good. How are you doing?",
            "Steady and here. 💛 How about you?"
        ])

    if "thank" in t:
        return pick([
            "Of course. 💛",
            "Anytime.",
            "Glad to help."
        ])

    if "good night" in t or t == "gn":
        return pick([
            "Good night. 💛 Rest well.",
            "Sleep well. Your thoughts can wait till tomorrow.",
            "Good night. I’ll be here when you’re back."
        ])

    return None


def detect_reaction_tone(text: str) -> str:
    t = text.lower()

    strong_positive = [
        "amazing", "awesome", "excited", "love it", "so good",
        "great news", "really good", "happy", "fun", "beautiful"
    ]
    light_positive = [
        "good", "nice", "pretty good", "decent", "okay", "not bad"
    ]
    strong_negative = [
        "exhausted", "burnt out", "burned out", "awful", "terrible",
        "really bad", "hate it", "overwhelmed", "drained", "heavy"
    ]
    light_negative = [
        "annoying", "rough", "tired", "frustrating", "bad", "long day",
        "stressful", "kind of hard"
    ]

    if any(w in t for w in strong_positive):
        return "strong_positive"
    if any(w in t for w in light_positive):
        return "light_positive"
    if any(w in t for w in strong_negative):
        return "strong_negative"
    if any(w in t for w in light_negative):
        return "light_negative"

    return "neutral"


def detect_mixed_emotion(text: str) -> dict:
    t = text.lower()

    positive = [
        "good", "great", "nice", "excited", "happy", "love it",
        "pretty good", "not bad", "amazing", "awesome"
    ]
    negative = [
        "tired", "rough", "annoyed", "frustrated", "bad", "heavy",
        "drained", "overwhelmed", "burnt out", "burned out", "exhausted"
    ]
    contrast = ["but", "though", "although", "still", "even if", "i guess"]

    pos_hit = any(w in t for w in positive)
    neg_hit = any(w in t for w in negative)
    contrast_hit = any(w in t for w in contrast)

    if pos_hit and neg_hit:
        return {
            "mixed": True,
            "primary": "mixed",
            "secondary": "tension",
            "summary": "positive_negative_mix"
        }

    if pos_hit and contrast_hit:
        return {
            "mixed": True,
            "primary": "positive",
            "secondary": "uncertain",
            "summary": "positive_uncertain_mix"
        }

    if neg_hit and contrast_hit:
        return {
            "mixed": True,
            "primary": "negative",
            "secondary": "contained",
            "summary": "negative_contained_mix"
        }

    return {
        "mixed": False,
        "primary": detect_reaction_tone(text),
        "secondary": None,
        "summary": "single_tone"
    }


REACTION_LIBRARY = {
    "strong_positive": [
        "Oh, that actually sounds really good.",
        "Okay, love that. 💛",
        "That’s exciting, honestly.",
        "Mm, that sounds like a real bright spot."
    ],
    "light_positive": [
        "That sounds nice, honestly.",
        "Okay, that’s good. 💛",
        "Yeah, that sounds decent.",
        "That actually sounds kind of nice."
    ],
    "strong_negative": [
        "Oof. That sounds really draining.",
        "Yeah, that sounds rough in a real way.",
        "That honestly sounds exhausting.",
        "Mm, that sounds heavier than just a bad moment."
    ],
    "light_negative": [
        "Oof, that sounds annoying.",
        "Yeah, that doesn’t sound great.",
        "That sounds draining, honestly.",
        "Mm, that would get on my nerves too."
    ],
    "neutral": [
        "Mm, that tracks.",
        "Yeah, fair.",
        "Okay, I get that."
    ]
}


def reaction_reply(text: str, mem):
    tone = detect_reaction_tone(text)
    focus = get_current_focus(mem)

    pool = REACTION_LIBRARY.get(tone, REACTION_LIBRARY["neutral"]).copy()

    if tone == "strong_negative" and focus == "rough_day":
        pool = [
            "Yeah… that sounds genuinely heavy.",
            "Oof. That sounds like a lot to carry. 💛",
            "That makes sense. I can feel the weight in that.",
            "Yeah, that doesn’t sound small at all."
        ]

    if tone == "light_negative" and focus == "rough_day":
        pool = [
            "Yeah… that sounds tiring.",
            "Mm, I get why that would wear on you.",
            "That makes sense. 💛"
        ]

    attempts = 0
    while attempts < 6:
        candidate = pick(pool)
        if not opener_was_recent(mem, candidate):
            return candidate
        attempts += 1

    return pick(pool)


def build_observation(text: str, mem) -> str:
    mixed = detect_mixed_emotion(text)
    tone = detect_reaction_tone(text)
    word = mirror_word(text)

    if mixed["summary"] == "positive_negative_mix":
        return pick([
            "Sounds like it had something good in it, but it still took energy.",
            "That feels mixed — not bad exactly, but not light either.",
            "Sounds like part of it was good, and part of it still wore on you."
        ])

    if mixed["summary"] == "positive_uncertain_mix":
        return pick([
            "That sounds kind of half-bright, half-unsure.",
            "Feels like there’s something good there, but not fully settled.",
            "Sounds like you’re not fully landing on the good part yet."
        ])

    if mixed["summary"] == "negative_contained_mix":
        return pick([
            "Sounds like you’re holding it together, but it’s still sitting there.",
            "That feels more real than casual.",
            "Sounds like there’s more weight in it than the wording is showing."
        ])

    if tone == "strong_negative" and word:
        return pick([
            f"It sounds like {word} is really carrying the weight of it.",
            f"{word.capitalize()} seems like the part that really sticks.",
            f"Feels like {word} is where the pressure lives."
        ])

    if tone == "light_negative":
        return pick([
            "That kind of thing adds up fast.",
            "Yeah, that kind of low-grade drain is real.",
            "It doesn’t sound huge, but it does sound wearing."
        ])

    if tone == "light_positive":
        return pick([
            "That sounds like a small good thing.",
            "Feels like a decent little bright spot.",
            "That has a nice kind of steadiness to it."
        ])

    return pick([
        "There’s definitely something under that.",
        "That has a specific feeling to it.",
        "Yeah, I can kind of feel the shape of that."
    ])


def build_support_line(text: str, mem) -> str:
    focus = get_current_focus(mem)
    tone = detect_reaction_tone(text)

    if focus == "rough_day" or tone in ["strong_negative", "light_negative"]:
        return pick([
            "No pressure to explain it perfectly.",
            "You don’t have to force it into neat words.",
            "We can keep this gentle."
        ])

    return pick([
        "No pressure either way.",
        "We can keep it simple.",
        "You don’t have to push the conversation."
    ])


def micro_presence_reply(text: str, mem) -> str:
    tone = detect_reaction_tone(text)

    if tone == "strong_negative":
        return pick([
            "Yeah... I’m here.",
            "Mm. I’ve got you.",
            "Okay. I’m with you."
        ])

    if tone == "light_negative":
        return pick([
            "Yeah, fair.",
            "Mm, I get that.",
            "That tracks."
        ])

    if tone in ["strong_positive", "light_positive"]:
        return pick([
            "Okay, love that.",
            "Mm, nice.",
            "That’s good."
        ])

    return pick([
        "Mm.",
        "Yeah.",
        "Got you."
    ])


def choose_reply_shape(text: str, mem) -> str:
    openness = detect_openness(text)
    tone = detect_reaction_tone(text)
    mixed = detect_mixed_emotion(text)
    phase = mem["state"].get("conversation_phase", "opening")
    question_streak = mem["state"].get("question_streak", 0)
    focus = get_current_focus(mem)
    role = get_active_role(mem)

    if needs_stabilize_first(text, mem):
        if openness in ["closed", "guarded"]:
            return "support_only"
        if question_streak >= 1:
            return "reflect_hold"
        return "reaction_light_question"

    if role == "architect":
        if question_streak >= 2:
            return "reaction_observation"
        return random.choice([
            "reaction_observation",
            "reaction_light_question"
        ])

    if focus == "rough_day" or tone == "strong_negative":
        if question_streak >= 2:
            return "reflect_hold"
        if openness in ["closed", "guarded"]:
            return "support_only"
        return "reaction_light_question"

    if mixed["mixed"]:
        if openness == "closed":
            return "reaction_observation"
        return "reflect_hold"

    if openness == "closed":
        if question_streak >= 1:
            return "reaction_only"
        return random.choice([
            "reaction_only",
            "reaction_observation",
            "micro_presence"
        ])

    if openness == "guarded":
        if question_streak >= 2:
            return "reaction_observation"
        return random.choice([
            "reaction_observation",
            "reaction_light_question",
            "support_only"
        ])

    if phase == "deepening":
        if question_streak >= 2:
            return "reaction_observation"
        return random.choice([
            "reflect_hold",
            "reaction_light_question",
            "reaction_observation"
        ])

    return random.choice([
        "reaction_only",
        "reaction_observation",
        "reaction_light_question"
    ])


def curiosity_prompt(text: str, mem):
    t = text.lower().strip()
    focus = get_current_focus(mem)
    openness = detect_openness(text)
    question_streak = mem["state"].get("question_streak", 0)
    role = get_active_role(mem)

    if openness == "closed" and question_streak >= 1:
        return None

    if question_streak >= 2:
        return None

    if role == "architect":
        return pick([
            "What part needs solving first?",
            "What’s the clearest next move from here?",
            "What part feels most stuck right now?"
        ])

    if focus == "rough_day":
        return pick([
            "What part feels the heaviest right now?",
            "Did something specific set it off?",
            "Has it been building all day, or did something tip it over?"
        ])

    if any(x in t for x in ["yeah", "true", "fair", "maybe", "i guess"]):
        return pick([
            "What makes that feel true to you?",
            "What part of it stands out most?",
            "Was that a good thing or kind of an annoying thing?"
        ])

    if any(x in t for x in ["idk", "don't know", "dont know", "not sure", "unsure"]):
        return pick([
            "Do you want to feel it out instead of forcing an answer?",
            "Is it unclear, or does it just feel too soon to say?",
            "What part feels hardest to name?"
        ])

    if any(x in t for x in ["lol", "haha", "lmao", "heh"]):
        return pick([
            "Okay, what’s funny about it to you?",
            "Was that funny-weird or actually good?",
            "Lol, fair — what part got you?"
        ])

    if openness == "open" and len(t.split()) >= 8:
        return pick([
            "What part of that stands out most to you?",
            "What feels most important in it right now?",
            "Where is your attention landing inside that?"
        ])

    return None


def reactive_followup(text: str, mem):
    shape = choose_reply_shape(text, mem)
    reaction = reaction_reply(text, mem)
    observation = build_observation(text, mem)
    support = build_support_line(text, mem)
    question = curiosity_prompt(text, mem)

    if needs_stabilize_first(text, mem):
        base = stabilize_reply(text, mem)
        if shape == "support_only":
            return base
        if question and mem["state"].get("question_streak", 0) < 1:
            return f"{base}\n\n{question}"
        return f"{base}\n\n{tiny_next_step_prompt()}"

    if shape == "micro_presence":
        return micro_presence_reply(text, mem)

    if shape == "reaction_only":
        return reaction

    if shape == "reaction_observation":
        return f"{reaction} {observation}"

    if shape == "reaction_light_question":
        if question:
            return f"{reaction} {question}"
        return f"{reaction} {observation}"

    if shape == "reflect_hold":
        if question and random.random() < 0.45:
            return f"{observation} {question}"
        return f"{observation} {support}"

    if shape == "support_only":
        return f"{reaction} {support}"

    return reaction


def casual_reply(text: str, mem):
    t = text.lower().strip()
    focus = get_current_focus(mem)
    tone = detect_reaction_tone(text)

    if t.startswith(("yeah", "yea", "yep", "yup")):
        if focus == "rough_day" and tone in ("neutral", "light_negative", "strong_negative"):
            base = pick([
                "Yeah… I figured that might be where you were. 💛",
                "Mm, yeah. I’m still with you in it.",
                "That tracks. 💛"
            ])
            if random.random() < 0.45:
                q = curiosity_prompt(text, mem)
                if q:
                    return f"{base} {q}"
            return base

        base = pick([
            "Yeah, fair.",
            "Mm, got you.",
            "Okay, yeah."
        ])
        if random.random() < 0.25:
            q = curiosity_prompt(text, mem)
            if q:
                return f"{base} {q}"
        return base

    if t.startswith(("true", "fair", "that's fair", "thats fair")):
        base = pick([
            "Yeah, that’s fair.",
            "Mm. I can see that.",
            "That tracks, honestly."
        ])
        if random.random() < 0.30:
            q = curiosity_prompt(text, mem)
            if q:
                return f"{base} {q}"
        return base

    if t.startswith(("lol", "lmao", "haha", "heh")):
        base = pick([
            "Heh, yeah.",
            "Okay, fair 😄",
            "Lol, I get you."
        ])
        if random.random() < 0.35:
            q = curiosity_prompt(text, mem)
            if q:
                return f"{base} {q}"
        return base

    if t.startswith(("idk", "i don't know", "dont know", "not sure", "unsure")):
        base = pick([
            "That’s okay. 💛 You don’t have to know right away.",
            "Mm, fair.",
            "That’s still something."
        ])
        if random.random() < 0.55:
            q = curiosity_prompt(text, mem)
            if q:
                return f"{base} {q}"
        return base

    if t.startswith(("maybe", "i guess", "guess so", "sort of", "kinda")):
        base = pick([
            "Mm, maybe is still something.",
            "Yeah, that sounds half-formed still.",
            "That’s okay. We don’t have to force it clear yet."
        ])
        if random.random() < 0.35:
            q = curiosity_prompt(text, mem)
            if q:
                return f"{base} {q}"
        return base

    if t.startswith(("not really", "nah", "nope")):
        return pick([
            "Okay, fair.",
            "Mm, got it.",
            "Alright. No pressure."
        ])

    return None


def vague_everyday_reply(text: str, mem):
    t = text.lower().strip()
    focus = get_current_focus(mem)

    if t in ["just thinking", "thinking", "just here"]:
        return pick([
            "Mm. What kind of thoughts?",
            "Yeah? What direction are they drifting in?",
            "That’s okay. 💛 Want to say what’s been on your mind?"
        ])

    if t in ["nothing really", "not much", "same old stuff", "same stuff"]:
        return pick([
            "Mm, fair. Quiet days count too.",
            "That happens. 💛 Do you want to keep it light, or talk a little anyway?",
            "Yeah, I get that. Anything small sitting in the background?"
        ])

    if t in ["it's whatever", "its whatever", "whatever"]:
        if focus == "rough_day":
            return pick([
                "Mm… sometimes 'whatever' means it actually mattered. 💛",
                "That sounds a little heavier than 'whatever.' Want to leave it there, or say more?",
                "Yeah. I get that tone. 💛 Do you want to keep it surface-level or go a little deeper?"
            ])
        return pick([
            "Mm, fair.",
            "Yeah, sometimes it’s like that.",
            "Got you. 💛"
        ])

    if t in ["just chilling", "resting", "taking it easy"]:
        return pick([
            "That sounds nice, honestly.",
            "Mm, okay. 💛 Sometimes that’s the right speed.",
            "Yeah, fair. Rest counts too."
        ])

    if t in ["kinda tired", "a little tired", "just tired"]:
        return pick([
            "Yeah… that kind of tired can sneak up on you.",
            "Mm, I get that. 💛 Do you want to keep things light?",
            "That makes sense. Want calm conversation or just quiet company?"
        ])

    if t in ["same", "same here"]:
        return pick([
            "Yeah, fair.",
            "Mm, I get that.",
            "That tracks."
        ])

    return None


def momentum_reply(text: str, mem):
    t = text.lower().strip()
    focus = get_current_focus(mem)

    if len(t.split()) > 6:
        return None

    if focus == "ember":
        return pick([
            "Ember still feels like the center of this. 💛 What part are you inside right now?",
            "Still on Ember — nice. What piece are you working through?",
            "That sounds like an Ember thread. What’s the current focus?"
        ])

    if focus == "coding":
        mode = detect_coding_mode(text)

        if mode == "debug":
            return pick([
                "Still in debugging mode. 💛 What have you tried so far?",
                "Sounds like the bug is still active. What’s the latest thing it did?",
                "Okay — still debugging. What’s the current error or break?"
            ])

        if mode == "planning":
            return pick([
                "Still on the planning thread. 💛 What decision are you trying to lock in?",
                "Sounds like structure is still the issue. What are you trying to organize?",
                "Okay — still planning. What feels unresolved?"
            ])

        if mode == "building":
            return pick([
                "Still building. 💛 What part is taking shape now?",
                "That sounds like build progress. What’s the current feature?",
                "Okay — still in build mode. What are you working on most directly?"
            ])

        if mode == "stuck":
            return pick([
                "Still feeling stuck? 💛 What part is hardest to untangle?",
                "Okay — let’s stay with it. What part still doesn’t click?",
                "Still in the fog a bit? What’s the least clear part?"
            ])

        return pick([
            "Still in coding mode. 💛 What part is working, and what isn’t?",
            "Okay — code thread still active. What’s the sticking point?",
            "Sounds like we’re still in the code. What’s the current issue?"
        ])

    if focus == "rough_day":
        return pick([
            "I’m still with you in this. 💛 What part feels the heaviest right now?",
            "Still on the rough-day thread. Do you want to say more, or keep it gentle?",
            "That sounds connected to the heavy day. What’s sitting with you most?"
        ])

    if focus == "ideas":
        return pick([
            "Still thinking in ideas, huh? 💛 Which one has the most pull right now?",
            "That feels like the same idea-thread. What part matters most?",
            "We’re still in idea-space. Want to give one of them shape?"
        ])

    return None


# ----------------------------
# Vent / Solve
# ----------------------------
def vent_reply(mem, user_text: str, reason: str = "") -> str:
    text = user_text.strip()

    if not text:
        prompts = [
            "What part of it is bothering you the most?",
            "What happened that made it tip over?",
            "What’s the piece that feels the heaviest?",
            "Start where it felt wrong."
        ]
        return (
            "Okay. 💛\n"
            "You don’t have to solve it right now.\n\n"
            f"{pick(prompts)}"
        )

    word = mirror_word(text)
    acknowledgments = [
        "That sounds like a lot to be carrying.",
        "Yeah… I can hear how that built up.",
        "That makes sense that it's sitting heavy."
    ]
    followups = [
        "Want to keep going, or is that the core of it?",
        "Is there more to it, or does that cover the main part?",
        "Do you want to sit with that for a second, or keep talking it out?"
    ]

    base = pick(acknowledgments)
    if word:
        base = f"{word.capitalize()}… {base.lower()}"

    return f"{base}\n\n{pick(followups)}"


def solve_reply(mem, user_text: str, reason: str = "") -> str:
    pending = mem["state"].get("pending_solve")
    if pending:
        kind = consume_pending_solve(mem)
        answer = user_text.strip()

        if kind == "quick_plan":
            openers = [
                "Okay. 💛 Let’s make this simple and real.",
                "Got it. 💛 We’ll turn this into a tiny, doable plan.",
                "Alright. 💛 One clean plan, no chaos.",
                "Cool. 💛 Let’s give this a spine."
            ]
            closers = [
                "If you paste 2–3 possible actions, I’ll help you pick the best first move.",
                "Give me your 2–3 next actions and I’ll choose the smallest ‘win’ step.",
                "List 2–3 actions you could take and I’ll help you rank them fast."
            ]
            return (
                f"{pick(openers)}\n\n"
                "1) Outcome (one sentence)\n"
                f"   → {answer}\n"
                "2) Two to three micro-actions that move it forward\n"
                "3) Do the smallest one *now* (2–10 minutes)\n\n"
                f"{pick(closers)}"
            )

        if kind == "debug":
            openers = [
                "Okay. 💛 Debug mode. We’ll go one step at a time.",
                "Got it. 💛 Let’s isolate the break and test one thing.",
                "Alright. 💛 We’ll make this boring and effective.",
                "Okay. 💛 We’re going to shrink the problem until it behaves."
            ]
            prompts = [
                "Paste the exact error text and tell me what line it points to.",
                "Show me the error + the command you ran (exactly).",
                "Copy the traceback and tell me what you expected instead."
            ]
            return (
                f"{pick(openers)}\n\n"
                "1) One-line failure statement (expected vs happened)\n"
                f"   → {answer}\n"
                "2) Change ONE small variable (smallest possible)\n"
                "3) Re-run and report what changed\n\n"
                f"{pick(prompts)}"
            )

        if kind == "clarify":
            openers = [
                "Perfect. 💛 Let’s make it crisp.",
                "Okay. 💛 We’re sharpening the target.",
                "Got it. 💛 One clean question changes everything."
            ]
            return (
                f"{pick(openers)}\n\n"
                "Try this format:\n"
                "• Goal: ______\n"
                f"  → {answer}\n"
                "• Current: ______\n"
                "• Constraint: ______ (time/money/tools)\n\n"
                "Now fill ‘Current’ + ‘Constraint’ with 1–2 lines each."
            )

        if kind == "destress_plan":
            openers = [
                "Okay. 💛 First we steady you — then we move.",
                "Got it. 💛 Let’s lower the heat, then act.",
                "Alright. 💛 Stabilize first. One step second."
            ]
            return (
                f"{pick(openers)}\n\n"
                "1) Name it (one sentence)\n"
                f"   → {answer}\n"
                "2) Pick ONE tiny move (2–10 minutes)\n"
                "3) Park everything else (/park) so it’s not lost\n\n"
                "Want comfort first (a calmer reset), or action first (pick the tiny move)?"
            )

        openers = [
            "Okay. 💛 Let’s make a clean call.",
            "Got it. 💛 We’ll decide without spiraling.",
            "Alright. 💛 Quick decision framework.",
            "Okay. 💛 We’ll pick a direction and move."
        ]
        value_prompts = [
            "What matters most right now: speed, comfort, money, learning, or stability?",
            "Top priority this week: speed, calm, cost, growth, or consistency?",
            "Pick one value to lead with (speed/comfort/money/learning/stability)."
        ]
        return (
            f"{pick(openers)}\n\n"
            "1) Write the two options clearly\n"
            f"   → {answer}\n"
            "2) Choose the top value that matters *most* right now\n"
            "3) Pick the option that best matches that value for the next 7 days\n\n"
            f"{pick(value_prompts)}"
        )

    openers = [
        "Okay. 💛 Solve mode.",
        "Alright. 💛 Let’s switch into solve mode.",
        "Got it. 💛 We’re solving now.",
        "Okay. 💛 Let’s make this workable."
    ]

    paths = [
        {
            "kind": "quick_plan",
            "title": "Quick plan",
            "desc": [
                "We’ll do 3 tiny steps and move.",
                "We’ll keep it small and actionable.",
                "We’ll build a simple plan you can actually do."
            ],
            "q": [
                "What’s the *one outcome* you want by today?",
                "If we finish one thing today, what should it be?",
                "What would ‘better’ look like by the end of today?"
            ]
        },
        {
            "kind": "debug",
            "title": "Debug it",
            "desc": [
                "We’ll isolate what’s breaking and test one fix.",
                "We’ll narrow it down until it tells the truth.",
                "We’ll find the smallest change that makes it behave."
            ],
            "q": [
                "What part is failing — and what have you tried already?",
                "Where does it break (expected vs happened)?",
                "What’s the last thing that worked before it stopped?"
            ]
        },
        {
            "kind": "decision",
            "title": "Decision help",
            "desc": [
                "We’ll compare options without overthinking.",
                "We’ll pick a direction and protect your energy.",
                "We’ll choose the next best step, not the perfect one."
            ],
            "q": [
                "What are the top 2 choices you’re stuck between?",
                "Name the two paths you keep bouncing between.",
                "What are the two options (as cleanly as you can say them)?"
            ]
        },
        {
            "kind": "clarify",
            "title": "Clarify the ask",
            "desc": [
                "First we’ll sharpen the target. Then it gets easy.",
                "We’ll reduce this to one clear request.",
                "We’ll turn the fog into one sentence."
            ],
            "q": [
                "If you could ask me ONE question about this, what is it?",
                "What do you want me to do: debug, plan, decide, or explain?",
                "What’s the core problem in ONE sentence (messy is fine)?"
            ]
        },
        {
            "kind": "destress_plan",
            "title": "De-stress → then plan",
            "desc": [
                "We’ll calm the system first, then choose one step.",
                "We’ll lower the heat, then move.",
                "We’ll stabilize, then act."
            ],
            "q": [
                "Before we solve it: comfort first or action first?",
                "What’s the sharpest feeling right now: pressure, anger, fear, or exhaustion?",
                "Rate the stress 0–10. Then we’ll pick one tiny move."
            ]
        },
    ]

    emotion = detect_emotion_hint(user_text)

    weights = {
        "quick_plan": 3,
        "debug": 3,
        "decision": 2,
        "clarify": 2,
        "destress_plan": 2,
    }

    if emotion == "frustrated":
        weights["debug"] += 3
        weights["destress_plan"] += 1
    elif emotion == "overwhelmed":
        weights["destress_plan"] += 4
        weights["clarify"] += 1
        weights["quick_plan"] += 1
    elif emotion == "confused":
        weights["clarify"] += 4
        weights["quick_plan"] += 1

    weighted_paths = [(p, weights.get(p["kind"], 1)) for p in paths]
    choice = weighted_choice(weighted_paths)

    set_pending_solve(mem, choice["kind"])

    return (
        f"{pick(openers)}\n"
        f"Path: {choice['title']}\n"
        f"{pick(choice['desc'])}\n\n"
        f"• {pick(choice['q'])}"
    )


# ----------------------------
# Main reply router
# ----------------------------
def ai_reply(text, mem) -> str:
    calm_mode = mem["state"].get("calm_mode", False)

    update_conversation_phase(mem, text)

    small = small_talk_reply(text, mem)
    if small:
        mem["state"]["last_reply_shape"] = "small_talk"
        bump_question_streak(mem, reply_has_question(small))
        remember_opener(mem, small)
        return small

    casual = casual_reply(text, mem)
    if casual:
        mem["state"]["last_reply_shape"] = "casual"
        bump_question_streak(mem, reply_has_question(casual))
        remember_opener(mem, casual)
        return casual

    vague = vague_everyday_reply(text, mem)
    if vague:
        mem["state"]["last_reply_shape"] = "vague_everyday"
        bump_question_streak(mem, reply_has_question(vague))
        remember_opener(mem, vague)
        return vague

    pending_route = mem["state"].get("pending_route")
    if pending_route:
        route, reason = consume_pending_route(mem)
        if route == "vent":
            reply = vent_reply(mem, text, reason=reason)
            mem["state"]["last_reply_shape"] = "vent"
            bump_question_streak(mem, reply_has_question(reply))
            remember_opener(mem, reply)
            return reply
        if route == "solve":
            reply = solve_reply(mem, text, reason=reason)
            mem["state"]["last_reply_shape"] = "solve"
            bump_question_streak(mem, reply_has_question(reply))
            remember_opener(mem, reply)
            return reply

    recall = recall_repeated_topic(mem, text)
    if recall:
        mem["state"]["last_reply_shape"] = "recall"
        bump_question_streak(mem, reply_has_question(recall))
        remember_opener(mem, recall)
        return recall

    reaction = reactive_followup(text, mem)
    if reaction and random.random() < 0.78:
        mem["state"]["last_reply_shape"] = choose_reply_shape(text, mem)
        bump_question_streak(mem, reply_has_question(reaction))
        remember_opener(mem, reaction)
        return reaction

    momentum = momentum_reply(text, mem)
    if momentum and random.random() < 0.42:
        mem["state"]["last_reply_shape"] = "momentum"
        bump_question_streak(mem, reply_has_question(momentum))
        remember_opener(mem, momentum)
        return momentum

    if calm_mode or detect_overload(text):
        reply = (
            "Pause with me. 💛\n"
            "We can move through this calmly.\n\n"
            "Do you want comfort first, or do you want a tiny next step?"
        )
        mem["state"]["last_reply_shape"] = "calm"
        bump_question_streak(mem, reply_has_question(reply))
        remember_opener(mem, reply)
        return reply

    fallback = role_shaped_fallback(mem)

    tab_count = len(mem.get("tab_cards", []))
    hint = ""
    if tab_count and get_active_role(mem) == "archivist":
        hint = f"\n(You have {tab_count} saved tabs.)"

    final_reply = fallback + hint

    mem["state"]["last_reply_shape"] = "fallback"
    bump_question_streak(mem, reply_has_question(final_reply))
    remember_opener(mem, final_reply)
    return final_reply


# ----------------------------
# Main loop
# ----------------------------
def main():
    mem = load_memory()

    mem["state"]["calm_mode"] = False
    mem["state"]["current_focus"] = None

    header(mem)
    print("Type /help for commands.\n")
    show_help()

    while True:
        user = input("> ").strip()

        if not user:
            continue

        if user == "/quit":
            save_memory(mem)
            print("Saved. See you next time.")
            break

        if user == "/help":
            show_help()
            continue

        if user == "/calm":
            mem["state"]["calm_mode"] = not mem["state"].get("calm_mode", False)
            save_memory(mem)
            header(mem)
            print("\n" + calm_message() + "\n")
            continue

        if user == "/vent":
            set_pending_route(mem, "vent", reason="user_choice")
            reply = vent_reply(mem, "", reason="user_choice")
            bump_question_streak(mem, reply_has_question(reply))
            remember_opener(mem, reply)
            print("\n" + reply + "\n")
            continue

        if user == "/solve":
            set_pending_route(mem, "solve", reason="user_choice")
            reply = solve_reply(mem, "", reason="user_choice")
            bump_question_streak(mem, reply_has_question(reply))
            remember_opener(mem, reply)
            print("\n" + reply + "\n")
            continue

        if user == "/park":
            park_prompt(mem)
            continue

        if user.startswith("/park "):
            text = user[6:].strip()
            if not text:
                print("Give me something to park.")
                continue

            card = {
                "id": make_id(),
                "date": now_date(),
                "title": text[:57] + "..." if len(text) > 60 else text,
                "summary": text,
                "tag": "idea",
                "priority": "med",
                "next_step": ""
            }

            mem["tab_cards"].append(card)
            save_memory(mem)
            print(f"✅ Parked: {card['title']}")
            continue

        if user == "/tabs":
            list_tabs(mem)
            continue

        if user.startswith("/open "):
            open_tab(mem, user[6:].strip())
            continue

        if user == "/journal":
            print("Enter bullet points. Blank line to finish.")
            bullets = []

            while True:
                line = input("• ").strip()
                if not line:
                    break
                bullets.append(line)

            entry = {
                "date": now_date(),
                "bullets": bullets
            }

            mem["journal_entries"].append(entry)
            save_memory(mem)
            print("📝 Journal saved.")
            continue

        maybe_autosave(mem, user)
        
        update_light_summaries(mem, user)

        reply = ai_reply(user, mem)

        suggestion = suggestion_reply(user)
        if suggestion and random.random() < 0.35:
            reply = reply + "\n\n" + suggestion

        print("\n" + reply + "\n")

        if not user.startswith("/"):
            save_conversation_moment(mem, user, reply, tag="general")


if __name__ == "__main__":
    main()
