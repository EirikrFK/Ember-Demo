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
import sys
from datetime import datetime
from pathlib import Path

# Windows consoles default to cp1252, which cannot print Ember's 💛 —
# the first emoji reply would crash the program and close the window.
# Force UTF-8 for input/output so she runs the same everywhere.
for _stream in (sys.stdout, sys.stderr, sys.stdin):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# Always keep memory.json next to this script. A bare "memory.json" is
# resolved against the folder the process was LAUNCHED from, which is not
# the script's folder when Ember is started by double-click (e.g. the
# Microsoft Store Python) — she then loads an empty memory and can crash
# trying to save into a folder she cannot write to.
MEMORY_PATH = Path(__file__).resolve().parent / "memory.json"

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
def default_outreach():
    return {
        "enabled": True,
        "session_count": 0,
        "hour_histogram": {str(hour): 0 for hour in range(24)},
        "last_session_at": None,
        "last_outreach_date": None,
        "outreach_count": 0,
        "daily_outreach_counts": {},
        "last_outreach_topic": "",
        "last_outreach_key": "",
        "last_outreach_keywords": [],
        "last_outreach_engaged": False,
        "awaiting_engagement": False,
        "cooled_topics": {},
        "usual_active_hours": []
    }


def ensure_outreach(mem):
    defaults = default_outreach()
    outreach = mem.get("outreach")
    if not isinstance(outreach, dict):
        outreach = {}
        mem["outreach"] = outreach

    for key, value in defaults.items():
        outreach.setdefault(key, value)

    if not isinstance(outreach.get("hour_histogram"), dict):
        outreach["hour_histogram"] = defaults["hour_histogram"]
    else:
        for hour in range(24):
            outreach["hour_histogram"].setdefault(str(hour), 0)

    if not isinstance(outreach.get("daily_outreach_counts"), dict):
        outreach["daily_outreach_counts"] = {}
    if not isinstance(outreach.get("last_outreach_keywords"), list):
        outreach["last_outreach_keywords"] = []
    if not isinstance(outreach.get("cooled_topics"), dict):
        outreach["cooled_topics"] = {}
    if not isinstance(outreach.get("usual_active_hours"), list):
        outreach["usual_active_hours"] = []

    return outreach


def default_memory():
    return {
        "tab_cards": [],
        "journal_entries": [],
        "conversation_log": [],
        "user_profile": {
            "name": ""
        },
        "outreach": default_outreach(),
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
        "derived": {
            "user_summary": "",
            "recurring_topics": [],
            "recurring_struggles": [],
            "ongoing_projects": [],
            "behavioral_patterns": [],
            "last_derived_log_size": 0,
            "updated": None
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
            "turn_count": 0,
            "active_role": "companion",
            "preferred_depth": "adaptive",
            "last_stabilize_flag": False,
            "session_peak_weight": 0,
            "session_modes": [],
            "performer_enabled": True,
            "performer_last_turn": None,
            "performer_active": False,
            "journaled_vent": False,
            "journaled_solve": False,
            "journaled_heavy": False
        }
    }


def default_derived():
    return {
        "user_summary": "",
        "recurring_topics": [],
        "recurring_struggles": [],
        "ongoing_projects": [],
        "behavioral_patterns": [],
        "last_derived_log_size": 0,
        "updated": None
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
    mem.setdefault("user_profile", {"name": ""})
    if isinstance(mem.get("user_profile"), dict):
        mem["user_profile"].setdefault("name", "")
    else:
        mem["user_profile"] = {"name": ""}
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
    mem.setdefault("derived", default_derived())
    ensure_outreach(mem)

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
    st.setdefault("turn_count", 0)
    st.setdefault("active_role", "companion")
    st.setdefault("preferred_depth", "adaptive")
    st.setdefault("last_stabilize_flag", False)
    st.setdefault("session_peak_weight", 0)
    st.setdefault("session_modes", [])
    st.setdefault("journaled_vent", False)
    st.setdefault("journaled_solve", False)
    st.setdefault("journaled_heavy", False)
    st.setdefault("performer_enabled", True)
    st.setdefault("performer_last_turn", None)
    st.setdefault("performer_active", False)

    # Backfill memory weights on items stored before weighted memory
    # existed, so every stored item carries a weight from here on.
    for entry in mem["conversation_log"]:
        if isinstance(entry, dict) and "weight" not in entry:
            entry["weight"] = compute_entry_weight(entry, mem)
    for card in mem["tab_cards"]:
        if isinstance(card, dict) and "weight" not in card:
            card["weight"] = compute_tab_weight(card)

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

    if mem["state"].get("emotional_weight", 0) >= 4:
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

    turns = mem["state"].get("turn_count", 0) + 1
    mem["state"]["turn_count"] = turns
    pending_route = mem["state"].get("pending_route")

    if focus == "rough_day" or tone == "strong_negative" or pending_route == "vent":
        phase = "heavy"
    elif mem["state"].get("pending_solve") or pending_route == "solve":
        phase = "structured"
    elif turns <= 1:
        phase = "opening"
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
    mem["state"]["performer_active"] = False
    mem["state"]["last_stabilize_flag"] = needs_stabilize_first(text, mem)

    weight = mem["state"].get("emotional_weight", 0)
    if tone == "strong_negative":
        weight = min(5, weight + 2)
    elif tone == "light_negative":
        weight = min(5, weight + 1)
    elif tone in ("strong_positive", "light_positive"):
        weight = max(0, weight - 1)

    if detect_overload(text):
        weight = min(5, weight + 2)
    elif detect_emotion_hint(text) in ("overwhelmed", "frustrated"):
        weight = min(5, weight + 1)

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

    # Weighted recall: recent mentions (last 12) count fully, matching the
    # original behavior. Older mentions still count a little, scaled by
    # their stored memory weight, so important old threads can resurface.
    count = 0.0
    cutoff = len(log) - 12
    for i, entry in enumerate(log):
        user_text = entry.get("user", "").lower()
        if detect_topic_keyword(user_text) != topic:
            continue
        if i >= cutoff:
            count += 1.0
        else:
            count += min(0.5, compute_entry_weight(entry, mem) / 10.0)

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
    st = mem.get("state", {})
    entry = {
        "id": make_id(),
        "date": now_date(),
        "user": user_text.strip(),
        "ember": ember_reply.strip(),
        "tag": tag,
        "phase": st.get("conversation_phase", "opening"),
        "shape": st.get("last_reply_shape"),
        "emotional_weight": st.get("emotional_weight", 0)
    }
    mem["conversation_log"].append(entry)
    entry["weight"] = compute_entry_weight(entry, mem)
    prune_conversation_log(mem)
    for e in mem["conversation_log"]:
        if isinstance(e, dict) and "weight" not in e:
            e["weight"] = compute_entry_weight(e, mem)
    maybe_update_derived(mem)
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


# ----------------------------
# Weighted memory / journal / derived (Stage 2)
# ----------------------------
LOG_CAP = 80
LOG_KEEP_RECENT = 20
JOURNAL_AUTO_CAP = 100
DERIVE_EVERY = 10

IMPORTANT_MARKERS = [
    "remember this", "remember that", "don't forget", "dont forget",
    "do not forget", "important", "note to self", "keep this in mind"
]


def compute_entry_weight(entry, mem):
    user = entry.get("user", "")
    t = user.lower()
    weight = 1.0

    # User-stated importance: they asked for this to be held onto.
    if any(x in t for x in IMPORTANT_MARKERS):
        weight += 3.0

    topic = detect_topic_keyword(user)
    if topic:
        # Repeated relevance: topics that keep coming back matter more.
        mentions = 0
        for other in mem.get("conversation_log", []):
            if detect_topic_keyword(other.get("user", "")) == topic:
                mentions += 1
        weight += min(2.0, 0.5 * max(0, mentions - 1))

        # Connection to an ongoing goal: an open tab, or the current focus.
        tab_text = " ".join(
            (c.get("title", "") + " " + c.get("summary", "")).lower()
            for c in mem.get("tab_cards", [])
        )
        focus = mem.get("state", {}).get("current_focus")
        if topic in tab_text or (focus and topic == focus):
            weight += 1.5

        # Long-term usefulness: project / idea threads age slower.
        if topic in ("ember", "ideas"):
            weight += 0.5

        # Derived patterns reinforce what already recurs.
        derived = mem.get("derived", {})
        for item in derived.get("recurring_topics", []):
            if item.get("topic") == topic and item.get("count", 0) >= 3:
                weight += 0.5
                break

    # Emotional significance at the time it was said.
    ew = entry.get("emotional_weight", 0)
    if isinstance(ew, (int, float)):
        weight += min(2.0, 0.4 * ew)

    # Outdated likelihood: plain age decay, kept gentle.
    try:
        entry_date = datetime.strptime(entry.get("date", ""), "%Y-%m-%d").date()
        age_days = (datetime.now().date() - entry_date).days
        if age_days > 0:
            weight -= min(1.5, 0.05 * age_days)
    except Exception:
        pass

    return round(max(0.1, weight), 2)


def compute_tab_weight(card):
    weight = 1.0
    priority = card.get("priority", "med")
    if priority == "high":
        weight += 2.0
    elif priority == "med":
        weight += 1.0
    if card.get("next_step"):
        weight += 0.5
    if card.get("tag") in ("worry", "task"):
        weight += 0.5
    return round(weight, 2)


def prune_conversation_log(mem):
    log = mem.get("conversation_log", [])
    if len(log) <= LOG_CAP:
        return

    # The most recent entries always stay, whatever their weight.
    recent = log[-LOG_KEEP_RECENT:]
    older = log[:-LOG_KEEP_RECENT]

    for entry in older:
        entry["weight"] = compute_entry_weight(entry, mem)

    # Stable sort: weight decides, ties keep chronological order.
    ranked = sorted(older, key=lambda e: e.get("weight", 0), reverse=True)
    keep = ranked[:LOG_CAP - LOG_KEEP_RECENT]
    keep_objs = {id(e) for e in keep}

    mem["conversation_log"] = [e for e in older if id(e) in keep_objs] + recent


def add_journal_entry(mem, kind, text):
    mem.setdefault("journal_entries", [])
    st = mem.get("state", {})
    entry = {
        "date": now_date(),
        "kind": kind,
        "text": text,
        "emotional_weight": st.get("emotional_weight", 0),
        "phase": st.get("conversation_phase", "opening"),
        "auto": True
    }
    mem["journal_entries"].append(entry)

    # Cap auto entries only; hand-written /journal entries are never pruned.
    autos = [e for e in mem["journal_entries"] if e.get("auto")]
    while len(autos) > JOURNAL_AUTO_CAP:
        oldest = autos.pop(0)
        mem["journal_entries"].remove(oldest)

    save_memory(mem)


def maybe_journal_moment(mem, user_text):
    st = mem.setdefault("state", {})
    shape = st.get("last_reply_shape")

    modes = st.setdefault("session_modes", [])
    if shape and shape not in modes:
        modes.append(shape)

    weight = st.get("emotional_weight", 0)
    if weight > st.get("session_peak_weight", 0):
        st["session_peak_weight"] = weight

    topic = detect_topic_keyword(user_text)
    topic_label = topic if topic else "something"

    if shape == "vent" and not st.get("journaled_vent"):
        st["journaled_vent"] = True
        add_journal_entry(mem, "vent", f"Vent mode — {topic_label} came up and needed room, not fixing.")
    elif shape == "solve" and not st.get("journaled_solve"):
        st["journaled_solve"] = True
        add_journal_entry(mem, "solve", f"Solve mode — worked on {topic_label} in small steps.")

    if weight >= 4 and not st.get("journaled_heavy"):
        st["journaled_heavy"] = True
        add_journal_entry(mem, "heavy", f"A heavy stretch — emotional weight reached {weight} around {topic_label}.")

    save_memory(mem)


def add_session_journal_entry(mem):
    st = mem.get("state", {})
    turns = st.get("turn_count", 0)
    had_events = (
        st.get("journaled_vent")
        or st.get("journaled_solve")
        or st.get("journaled_heavy")
    )
    if turns < 3 and not had_events:
        return

    modes = st.get("session_modes", [])
    mode_text = ", ".join(modes) if modes else "chat"
    peak = st.get("session_peak_weight", 0)
    tabs = len(mem.get("tab_cards", []))
    add_journal_entry(
        mem, "session",
        f"Session — {turns} turns, peak weight {peak}, modes: {mode_text}, open tabs: {tabs}."
    )


def recompute_derived(mem):
    log = mem.get("conversation_log", [])
    derived = mem.setdefault("derived", default_derived())

    topic_counts = {}
    struggle_counts = {}
    shape_counts = {}
    phase_counts = {}

    for entry in log:
        user = entry.get("user", "")
        topic = detect_topic_keyword(user)
        if topic:
            topic_counts[topic] = topic_counts.get(topic, 0) + 1
            hint = detect_emotion_hint(user)
            if hint in ("overwhelmed", "frustrated") or detect_overload(user):
                struggle_counts[topic] = struggle_counts.get(topic, 0) + 1

        shape = entry.get("shape")
        if shape:
            shape_counts[shape] = shape_counts.get(shape, 0) + 1

        phase = entry.get("phase")
        if phase:
            phase_counts[phase] = phase_counts.get(phase, 0) + 1

    recurring = sorted(topic_counts.items(), key=lambda kv: (-kv[1], kv[0]))
    struggles = sorted(struggle_counts.items(), key=lambda kv: (-kv[1], kv[0]))

    derived["recurring_topics"] = [
        {"topic": t, "count": c} for t, c in recurring if c >= 2
    ]
    derived["recurring_struggles"] = [
        {"topic": t, "count": c} for t, c in struggles if c >= 1
    ]
    derived["ongoing_projects"] = [
        c.get("title", "") for c in mem.get("tab_cards", []) if c.get("title")
    ]

    patterns = []
    if shape_counts:
        top_shape, top_n = sorted(shape_counts.items(), key=lambda kv: (-kv[1], kv[0]))[0]
        patterns.append(f"Most common reply mode: {top_shape} ({top_n})")
    if phase_counts:
        top_phase, top_n = sorted(phase_counts.items(), key=lambda kv: (-kv[1], kv[0]))[0]
        patterns.append(f"Most common conversation phase: {top_phase} ({top_n})")
    derived["behavioral_patterns"] = patterns

    bits = []
    if recurring:
        bits.append(f"Talks most about {recurring[0][0]} ({recurring[0][1]} mentions)")
    projects = mem.get("user_summary", {}).get("projects", [])
    if projects:
        bits.append("Projects: " + ", ".join(projects))
    if derived["ongoing_projects"]:
        bits.append(f"{len(derived['ongoing_projects'])} open tabs")
    derived["user_summary"] = (". ".join(bits) + ".") if bits else ""

    derived["last_derived_log_size"] = len(log)
    derived["updated"] = now_date()


def maybe_update_derived(mem):
    derived = mem.get("derived", {})
    last = derived.get("last_derived_log_size", 0)
    if len(mem.get("conversation_log", [])) - last >= DERIVE_EVERY:
        recompute_derived(mem)


# ----------------------------
# Proactive greet-first outreach
# ----------------------------
# Local-only v1: Ember can open with one learned follow-up when she is
# opened after a real gap. There is no background process or notification.
OUTREACH_MIN_GAP_HOURS = 20
OUTREACH_DAILY_CAP = 1
OUTREACH_QUIET_START_HOUR = 22
OUTREACH_QUIET_END_HOUR = 7
OUTREACH_COOLDOWN_DAYS = 14

OUTREACH_STOPWORDS = {
    "about", "after", "again", "also", "been", "before", "being", "could",
    "from", "have", "into", "just", "last", "more", "next", "only", "over",
    "step", "still", "than", "that", "their", "there", "this", "time",
    "today", "want", "went", "were", "what", "when", "with", "work",
    "worked", "working", "your"
}


def _outreach_clean_text(value):
    text = " ".join(str(value or "").replace("!", "").strip().split())
    return text.rstrip(".?").strip()


def _outreach_keywords(*values):
    keywords = []
    seen = set()
    for value in values:
        topic = detect_topic_keyword(str(value or ""))
        words = [topic] if topic else []
        for raw in str(value or "").lower().replace("-", " ").split():
            word = raw.strip(".,!?;:'\"()[]{}")
            if len(word) >= 3 and word not in OUTREACH_STOPWORDS:
                words.append(word)
        for word in words:
            if word and word not in seen:
                seen.add(word)
                keywords.append(word)
    return keywords[:10]


def _outreach_is_cooled(outreach, key, now):
    cooled = outreach.get("cooled_topics", {})
    raw = cooled.get(key)
    if not raw:
        return False
    try:
        cooled_date = datetime.strptime(str(raw), "%Y-%m-%d").date()
    except Exception:
        return False
    return 0 <= (now.date() - cooled_date).days < OUTREACH_COOLDOWN_DAYS


def _add_outreach_candidate(candidates, seen_keys, candidate):
    key = candidate.get("key", "")
    label = _outreach_clean_text(candidate.get("label", ""))
    if not key or not label or key in seen_keys:
        return
    candidate["label"] = label
    candidate["detail"] = _outreach_clean_text(candidate.get("detail", ""))
    seen_keys.add(key)
    candidates.append(candidate)


def choose_outreach_candidate(mem, now=None):
    """Pick the strongest follow-up using only threads Ember already tracks."""
    now = now or datetime.now()
    outreach = ensure_outreach(mem)
    candidates = []
    seen_keys = set()

    tabs = []
    for index, card in enumerate(mem.get("tab_cards", [])):
        if isinstance(card, dict) and (card.get("title") or card.get("summary")):
            tabs.append((index, card))

    def tab_order(item):
        index, card = item
        try:
            weight = float(card.get("weight", 0))
        except Exception:
            weight = 0
        return (weight, index)

    # Strongest first: an open tab with a concrete next step.
    for index, card in sorted(
        (item for item in tabs if item[1].get("next_step")),
        key=tab_order,
        reverse=True
    ):
        title = card.get("title") or card.get("summary", "")
        key = f"tab:{card.get('id') or title}"
        if _outreach_is_cooled(outreach, key, now):
            continue
        try:
            weight = float(card.get("weight", 0))
        except Exception:
            weight = 0
        _add_outreach_candidate(candidates, seen_keys, {
            "type": "tab_next_step",
            "key": key,
            "label": title,
            "detail": card.get("next_step", ""),
            "score": 120 + weight + (index * 0.01),
            "keywords": _outreach_keywords(title, card.get("summary", ""), card.get("next_step", ""))
        })

    # Other open tabs still outrank a merely recurring conversation topic.
    for index, card in sorted(
        (item for item in tabs if not item[1].get("next_step")),
        key=tab_order,
        reverse=True
    ):
        title = card.get("title") or card.get("summary", "")
        key = f"tab:{card.get('id') or title}"
        if _outreach_is_cooled(outreach, key, now):
            continue
        try:
            weight = float(card.get("weight", 0))
        except Exception:
            weight = 0
        _add_outreach_candidate(candidates, seen_keys, {
            "type": "tab",
            "key": key,
            "label": title,
            "detail": card.get("summary", ""),
            "score": 100 + weight + (index * 0.01),
            "keywords": _outreach_keywords(title, card.get("summary", ""))
        })

    # A recent solve/vent thread is the next-best unfinished topic. Journal
    # entries are checked first because Batch 2 already distilled the event.
    for entry in reversed(mem.get("journal_entries", [])):
        if not isinstance(entry, dict) or entry.get("kind") not in ("solve", "vent", "heavy"):
            continue
        text = entry.get("text", "")
        topic = detect_topic_keyword(text)
        if not topic:
            continue
        key = f"topic:{topic}"
        if _outreach_is_cooled(outreach, key, now):
            continue
        _add_outreach_candidate(candidates, seen_keys, {
            "type": "recent_topic",
            "key": key,
            "label": topic,
            "detail": text,
            "score": 85,
            "keywords": _outreach_keywords(topic, text)
        })
        break

    for entry in reversed(mem.get("conversation_log", [])[-12:]):
        if not isinstance(entry, dict):
            continue
        user_text = entry.get("user", "")
        topic = detect_topic_keyword(user_text)
        if not topic:
            continue
        weight = entry.get("emotional_weight", 0)
        if entry.get("shape") not in ("solve", "vent") and not (
            isinstance(weight, (int, float)) and weight >= 3
        ):
            continue
        key = f"topic:{topic}"
        if _outreach_is_cooled(outreach, key, now):
            continue
        _add_outreach_candidate(candidates, seen_keys, {
            "type": "recent_topic",
            "key": key,
            "label": topic,
            "detail": user_text,
            "score": 82,
            "keywords": _outreach_keywords(topic, user_text)
        })
        break

    derived = mem.get("derived", {}) if isinstance(mem.get("derived"), dict) else {}
    for item in derived.get("recurring_struggles", []):
        if not isinstance(item, dict):
            continue
        topic = item.get("topic", "")
        key = f"topic:{topic}"
        if not topic or _outreach_is_cooled(outreach, key, now):
            continue
        try:
            count = int(item.get("count", 0))
        except Exception:
            count = 0
        _add_outreach_candidate(candidates, seen_keys, {
            "type": "recurring_topic",
            "key": key,
            "label": topic,
            "detail": "",
            "score": 60 + count,
            "keywords": _outreach_keywords(topic)
        })

    for item in derived.get("recurring_topics", []):
        if not isinstance(item, dict):
            continue
        topic = item.get("topic", "")
        key = f"topic:{topic}"
        if not topic or _outreach_is_cooled(outreach, key, now):
            continue
        try:
            count = int(item.get("count", 0))
        except Exception:
            count = 0
        _add_outreach_candidate(candidates, seen_keys, {
            "type": "recurring_topic",
            "key": key,
            "label": topic,
            "detail": "",
            "score": 50 + count,
            "keywords": _outreach_keywords(topic)
        })

    if not candidates:
        return None
    return sorted(candidates, key=lambda c: c.get("score", 0), reverse=True)[0]


def _outreach_line_for_candidate(candidate):
    kind = candidate.get("type")
    label = candidate.get("label", "")
    detail = candidate.get("detail", "")

    if kind == "tab_next_step":
        detail_sentence = detail[:1].lower() + detail[1:] if detail else detail
        return pick([
            f"Last time, you parked {label}. 💛 The next step was {detail_sentence}. Want to pick it back up, or let it rest?",
            f"You left a thread open with {label}. The next step was {detail_sentence}. We can look at it whenever you are ready.",
            f"I kept your note on {label}. 💛 {detail[:1].upper() + detail[1:] if detail else detail} was the next step, if today feels like a day for it."
        ])

    if kind == "tab":
        return pick([
            f"You parked {label} last time. 💛 Want to revisit it, or leave it parked a while longer?",
            f"There is still a thread open around {label}. We can pick it up gently, or not at all today.",
            f"I still have {label} parked here. 💛 It can wait, or we can look at it together."
        ])

    if kind == "recent_topic":
        return pick([
            f"Last time, {label} came up. How did it settle after that?",
            f"You mentioned {label} when we last talked. 💛 Has anything shifted with it?",
            f"I have been holding the thread on {label}. We can check in on it, or start somewhere new."
        ])

    return pick([
        f"{label.capitalize()} has come up a few times. How is it sitting with you today?",
        f"You have circled back to {label} more than once. 💛 Want to look at what is still open there?",
        f"There may still be a thread around {label}. We can pick it up gently, or leave it for another day."
    ])


def _outreach_real_life_nudge():
    return pick([
        "Before we dive in, a small real-world pause can help. 💛 Water, fresh air, or a stretch are all good options.",
        "A short step outside or a message to someone you trust might feel good today. No pressure either way.",
        "Rest counts as a next step too. 💛 If your body needs a slower start, let it have one."
    ])


def _settle_previous_outreach(outreach, now):
    if not outreach.get("awaiting_engagement"):
        return
    if outreach.get("last_outreach_engaged"):
        outreach["awaiting_engagement"] = False
        return

    key = outreach.get("last_outreach_key", "")
    if key:
        outreach.setdefault("cooled_topics", {})[key] = now.strftime("%Y-%m-%d")
    outreach["awaiting_engagement"] = False


def prepare_session_opening(mem, now=None):
    """Record this session and return one proactive opening line, if allowed.

    ``now`` is a naive local datetime. The default is the machine's local
    clock via datetime.now(), matching the rest of Ember's date handling.
    """
    outreach = ensure_outreach(mem)
    now = now or datetime.now()

    previous_session = None
    raw_previous = outreach.get("last_session_at")
    if raw_previous:
        try:
            previous_session = datetime.fromisoformat(str(raw_previous))
        except Exception:
            previous_session = None

    _settle_previous_outreach(outreach, now)

    try:
        session_count = int(outreach.get("session_count", 0))
    except Exception:
        session_count = 0
    outreach["session_count"] = session_count + 1

    histogram = outreach.setdefault("hour_histogram", {})
    hour_key = str(now.hour)
    try:
        histogram[hour_key] = int(histogram.get(hour_key, 0)) + 1
    except Exception:
        histogram[hour_key] = 1

    if outreach["session_count"] >= 5:
        ranked_hours = sorted(
            ((hour, count) for hour, count in histogram.items() if isinstance(count, (int, float)) and count > 0),
            key=lambda item: (-item[1], int(item[0]) if str(item[0]).isdigit() else 99)
        )
        outreach["usual_active_hours"] = [
            int(hour) for hour, _count in ranked_hours[:3] if str(hour).isdigit()
        ]

    outreach["last_session_at"] = now.isoformat(timespec="seconds")

    if not outreach.get("enabled", True):
        save_memory(mem)
        return None

    if previous_session is None:
        save_memory(mem)
        return None

    gap_hours = (now - previous_session).total_seconds() / 3600
    if gap_hours < OUTREACH_MIN_GAP_HOURS:
        save_memory(mem)
        return None

    if now.hour >= OUTREACH_QUIET_START_HOUR or now.hour < OUTREACH_QUIET_END_HOUR:
        save_memory(mem)
        return None

    today = now.strftime("%Y-%m-%d")
    daily_counts = outreach.setdefault("daily_outreach_counts", {})
    try:
        todays_count = int(daily_counts.get(today, 0))
    except Exception:
        todays_count = 0
    if outreach.get("last_outreach_date") == today or todays_count >= OUTREACH_DAILY_CAP:
        save_memory(mem)
        return None

    candidate = choose_outreach_candidate(mem, now=now)
    if candidate is None:
        save_memory(mem)
        return None

    try:
        outreach_count = int(outreach.get("outreach_count", 0))
    except Exception:
        outreach_count = 0
    outreach_number = outreach_count + 1

    # Every third proactive opening points back toward real life instead of
    # keeping the conversation itself as the destination.
    if outreach_number % 3 == 0:
        line = _outreach_real_life_nudge()
        outreach["last_outreach_topic"] = "real-life nudge"
        outreach["last_outreach_key"] = ""
        outreach["last_outreach_keywords"] = []
        outreach["last_outreach_engaged"] = False
        outreach["awaiting_engagement"] = False
    else:
        line = _outreach_line_for_candidate(candidate)
        outreach["last_outreach_topic"] = candidate.get("label", "")
        outreach["last_outreach_key"] = candidate.get("key", "")
        outreach["last_outreach_keywords"] = candidate.get("keywords", [])
        outreach["last_outreach_engaged"] = False
        outreach["awaiting_engagement"] = True

    outreach["outreach_count"] = outreach_number
    outreach["last_outreach_date"] = today
    daily_counts[today] = todays_count + 1
    save_memory(mem)
    return line


def note_outreach_engagement(mem, user_text):
    outreach = ensure_outreach(mem)
    if not outreach.get("awaiting_engagement") or outreach.get("last_outreach_engaged"):
        return False

    t = str(user_text or "").lower()
    keywords = outreach.get("last_outreach_keywords", [])
    if any(str(keyword).lower() in t for keyword in keywords if keyword):
        outreach["last_outreach_engaged"] = True
        outreach["awaiting_engagement"] = False
        save_memory(mem)
        return True
    return False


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
    phase = mem["state"].get("conversation_phase", "opening")
    weight = mem["state"].get("emotional_weight", 0)
    print("\n=== Huginn Ember ===")
    print(f"Mode: {calm} • Tabs: {tabs} • Role: {role} • Phase: {phase} • Weight: {weight} • Offline")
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
    print("  /outreach on|off Toggle proactive greetings")
    print("  /performer on|off Toggle the playful performer layer")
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
    card["weight"] = compute_tab_weight(card)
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
    card["weight"] = compute_tab_weight(card)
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


def gap_reply(text: str, mem):
    # --- Gap pools: moments the original routes had no lines for ---
    # Called from small_talk_reply right after the identity branch.
    # Order matters: specific/emotional matches first, factual last,
    # and every trigger is kept narrow so normal conversation still
    # reaches the routes below.
    t = text.lower().strip()
    t_clean = t.rstrip("?.! ").strip()

    # Grief: specific loss wording only, so ordinary sad or venting
    # inputs still reach the vent route. Tech "deaths" don't count.
    grief_blockers = [
        "phone died", "battery died", "car died", "computer died",
        "laptop died", "wifi died", "internet died",
    ]
    grief_triggers = [
        " died", "has died", "passed away", "passed on", "funeral",
        "lost my dog", "lost my cat", "lost my pet",
        "lost my mom", "lost my dad", "lost my mother", "lost my father",
        "lost my grandma", "lost my grandpa", "lost my grandparent",
        "lost my brother", "lost my sister", "lost my friend",
        "lost my husband", "lost my wife", "lost my partner",
        "death anniversary", "anniversary of his death",
        "anniversary of her death", "anniversary of their death",
        "anniversary of my mom", "anniversary of my dad",
        "since my mom passed", "since my dad passed",
        "since he passed", "since she passed", "since they passed",
        "put my dog down", "put my cat down",
        "put our dog down", "put our cat down",
        "my dog passed", "my cat passed",
    ]
    if not any(x in t for x in grief_blockers) and any(x in t for x in grief_triggers):
        return pick([
            'I’m really sorry. 💛 That kind of loss sits heavy.',
            'Mm. I’m here. You don’t have to say it right.',
            'That’s a real loss. I’m not going anywhere.',
            'Yeah… some days it just comes back. 💛',
            'I’m sorry. Do you want to talk about them, or just sit with it a bit?',
            'That matters. 💛 Take whatever time it needs.',
        ])

    # Anger at Ember: the wording has to be aimed at her, not just
    # general frustration with the day.
    anger_triggers = [
        "you're useless", "you are useless", "youre useless",
        "you don't understand", "you dont understand",
        "you never understand", "you don't get it", "you dont get it",
        "you never get it", "you don't listen", "you never listen",
        "stupid bot", "stupid ai", "dumb bot", "dumb ai",
        "bad bot", "worst bot", "worst ai",
        "you're stupid", "you are stupid", "youre stupid",
        "you're dumb", "you are dumb",
        "you're broken", "you are broken",
        "you're annoying", "you are annoying", "you're the worst",
        "you suck", "hate you",
    ]
    if any(x in t for x in anger_triggers):
        return pick([
            'Okay. 💛 You’re right that I miss things sometimes.',
            'That’s fair. I don’t understand everything, and I won’t pretend I do.',
            'I hear you. I’ll try to do better with that.',
            'Mm. That one’s on me.',
            'You’re allowed to be frustrated with me. 💛 Want to tell me what I got wrong?',
            'Fair enough. I’m limited, and sometimes that shows.',
        ])

    # Jokes: an explicit joke offer or a classic setup. A normal
    # question that starts with "why did" (no "the") stays a question,
    # and a bare laugh still belongs to casual_reply.
    joke_triggers = [
        "knock knock", "i have a joke", "here's a joke", "heres a joke",
        "got a joke", "want to hear a joke", "hear a joke",
        "tell you a joke", "joke for you", "funny joke",
    ]
    if (
        any(x in t for x in joke_triggers)
        or t_clean.startswith("why did the")
        or t_clean.startswith("what do you call")
        or ("how many" in t and ("lightbulb" in t or "light bulb" in t))
    ):
        return pick([
            'Okay, that one got me. 😄',
            'Heh. That’s actually pretty good.',
            'Alright, I’m laughing at that one. 💛',
            'That’s terrible. I liked it.',
            'Mm, okay, comedian.',
            'Heh, yeah. I needed that one.',
        ])

    # Apologies to Ember: "sorry" needs an object aimed at her or at
    # the user's own behavior. A bare "i'm sorry" is usually empathy
    # or sadness, so it is left for the other routes.
    apology_triggers = [
        "sorry i snapped", "sorry for snapping", "sorry i yelled",
        "sorry i got mad", "sorry i got angry",
        "sorry i was rude", "sorry for being rude",
        "sorry i was mean", "sorry for being mean",
        "sorry i lashed out", "sorry for lashing out",
        "sorry i took it out on you", "sorry for taking it out on you",
        "sorry i was gone", "sorry i've been gone", "sorry ive been gone",
        "sorry for being gone", "sorry i disappeared",
        "sorry for disappearing",
        "sorry i haven't been around", "sorry i havent been around",
        "sorry for ignoring you", "sorry i ignored you",
        "sorry for venting", "sorry i vented",
        "sorry for ranting", "sorry for dumping", "sorry i dumped",
        "sorry about earlier", "sorry ember", "sorry, ember",
        "i'm sorry ember", "im sorry ember",
        "sorry i took so long", "sorry for the late reply",
    ]
    if any(x in t for x in apology_triggers):
        return pick([
            'Hey. 💛 You don’t owe me an apology.',
            'It’s okay. We’re good.',
            'No harm done. 💛 What’s on your mind?',
            'You don’t have to be sorry with me.',
            'All good. 💛 We can just pick it back up from here.',
            'Thanks for saying that, but we’re okay. Really.',
        ])

    # Compliments aimed at Ember herself.
    compliment_triggers = [
        "you're a good friend", "you are a good friend",
        "youre a good friend",
        "you're a great friend", "you are a great friend",
        "you're my friend", "you are my friend",
        "you're the best", "you are the best",
        "you're smart", "you are smart", "you're so smart",
        "you're helpful", "you are helpful", "you're so helpful",
        "you're kind", "you are kind", "you're sweet", "you are sweet",
        "you're amazing", "you are amazing",
        "you're awesome", "you are awesome",
        "you're funny", "you are funny",
        "you're a good listener", "you are a good listener",
        "you're good company", "you are good company",
        "you're a good ai", "you are a good ai", "good bot", "best bot",
        "i like talking to you", "i love talking to you",
        "i like chatting with you", "i enjoy talking to you",
        "you make me feel better",
        "glad you're here", "glad you exist", "love you ember",
    ]
    if any(x in t for x in compliment_triggers):
        return pick([
            'Thank you. 💛 That actually means a lot.',
            'That’s kind of you to say.',
            'I’ll take that. 💛 Glad I can be that for you.',
            'Mm, thank you. I try to show up well.',
            'That made my day a little. 💛',
            'Glad the company’s good. That’s the whole point.',
        ])

    # Plain goodbyes. "Good night" belongs to the goodnight lines in
    # small_talk_reply, so anything mentioning the night skips this.
    if "night" not in t:
        goodbye_exact = [
            "bye", "bye bye", "goodbye", "good bye",
            "see you", "see ya", "later", "gtg",
            "gotta go", "i gotta go", "got to go", "i got to go",
            "i have to go", "i need to go", "i have to go now",
            "talk later", "see you later", "see you soon",
            "bye for now", "catch you later",
            "heading out", "i'm heading out", "im heading out",
            "i should go",
        ]
        goodbye_triggers = [
            "gotta go", "see you later", "talk to you later",
            "talk later", "bye for now", "catch you later",
            "i should get going", "have to get going",
            "time for me to go", "heading out now",
        ]
        if (
            t_clean in goodbye_exact
            or any(x in t for x in goodbye_triggers)
            or t_clean.startswith("bye ")
            or t_clean.endswith(" bye")
        ):
            return pick([
            'Okay. 💛 I’ll be here when you’re back.',
            'Sounds good. Take care.',
            'Alright. 💛 Go do your thing.',
            'See you. No rush coming back.',
            'Okay, bye for now. 💛',
            'Got it. We’ll pick this up whenever.',
        ])

    # Factual lookups, last and narrow: clear reference-style
    # questions only. Anything conversational keeps falling through.
    factual_starts = (
        "what's the capital of", "what is the capital of",
        "whats the capital of",
        "what's the weather", "what is the weather",
        "what's the population of", "what is the population of",
        "how many days", "how many people", "how many countries",
        "how many minutes", "how many hours",
        "how far is", "how tall is",
        "how long do i", "how do i boil", "how do you boil",
        "when did", "when was",
        "who won", "who is the president", "what time is it in",
    )
    factual_triggers = ["capital of", "boil an egg", "boil eggs"]
    if t_clean.startswith(factual_starts) or any(x in t for x in factual_triggers):
        return pick([
            'That one’s beyond me — I live offline, so I can’t look things up. 💛',
            'Honestly, I don’t know that one. Facts aren’t really my thing.',
            'I can’t check that from here. 💛 I’m better at company than answers.',
            'No idea on that one, sorry. Want to think it through together anyway?',
            'That’s outside what I can do. 💛 But I can keep you company while you figure it out.',
            'I don’t have that in me. I’m built to listen more than to look things up.',
        ])

    return None


# ----------------------------
# Performer layer (V2.0, contextual)
# ----------------------------
# Playful Performer is a SECONDARY layer over the Warm Secure
# Companion — never a replacement for her. It may surface only in
# light, playful moments, and every fence below exists so it can
# never override emotional safety:
#   - off entirely when /performer off was used
#   - never in calm mode, never while a vent/solve route is pending,
#     never while she is mid-answer to "how are you"
#   - never at emotional weight 2 or higher
#   - never in a heavy or structured phase (deepening is allowed:
#     that phase is driven by message length/openness, not distress,
#     and distress is fenced separately below)
#   - never when the stabilize-first protocol or overload triggers
#   - never on a negative tone or on distress wording, even joking
#   - never twice in a row: at least 3 quiet turns between showings
# It is checked after identity and the gap pools, so apologies,
# compliments, goodbyes, jokes told to her, grief, anger, and
# factual questions all keep their own lines. What it catches is
# playful banter that used to land on the generic fallback.
PERFORMER_MIN_TURNS_BETWEEN = 4  # firing turn + 3 quiet turns

PERFORMER_LINES = [
    "Okay, that one earned a laugh from me. 💛",
    "You are in a dangerous mood today. I approve.",
    "Heh. I am keeping that one.",
    "See, this is the energy I like. 💛",
    "Alright, comedian. You have my full attention.",
    "That is exactly the kind of nonsense I am here for.",
    "Mm, playful today. It suits you. 💛",
    "I would high-five you if I had hands. Spiritually, consider it done.",
    "Okay, that was smoother than it had any right to be.",
    "Careful, keep that up and I will start expecting this energy daily. 💛",
]

PERFORMER_LAUGH_TOKENS = {
    "lol", "lmao", "lmfao", "rofl", "lolz",
    "haha", "hahaha", "hahahaha", "hehe", "hehehe",
}

PERFORMER_LAUGH_EMOJI = ["😂", "🤣", "😄", "😆"]

PERFORMER_PLAY_PHRASES = [
    "that's hilarious", "thats hilarious", "so funny", "too funny",
    "hilarious", "cracked me up", "cracks me up", "made me laugh",
    "makes me laugh", "you crack me up", "i'm laughing", "im laughing",
    "can't stop laughing", "cant stop laughing", "dying laughing",
    "imagine if", "imagine a", "imagine we", "what if we", "what if i",
    "pretend", "silly", "goofy", "dance party", "meme",
]

# Farewells and thanks keep their own pools even when the user is
# laughing while saying them.
PERFORMER_PRECEDENCE_GUARDS = [
    "bye", "goodbye", "good night", "goodnight",
    "see you", "gotta go", "thank",
]

# A problem being reported is a problem, even with a laugh on the
# end — laughing about broken code still wants the code thread,
# not a quip.
PERFORMER_PROBLEM_GUARDS = [
    "my code", "it broke", "broke down", "not working",
    "doesn't work", "doesnt work", "error", "stuck",
    "crashed", "won't compile", "wont compile",
]

# Distress wording blocks the layer outright, even inside a joke —
# joking about heavy things is still heavy.
PERFORMER_BLOCKERS = [
    "miss my", "miss him", "miss her", "miss them",
    "died", "passed away", "funeral", "grief", "grieving",
    "cry", "crying", "lonely", "scared", "afraid",
    "anxious", "anxiety", "depressed", "depression", "panic",
    "hurt", "angry", "furious", "upset", "sad", "heartbroken",
]


def performer_reply(text: str, mem):
    st = mem["state"]
    st["performer_active"] = False

    # --- Hard fences: any one of these keeps the layer silent ---
    if not st.get("performer_enabled", True):
        return None
    if st.get("calm_mode", False):
        return None
    if st.get("emotional_weight", 0) > 1:
        return None
    if st.get("conversation_phase", "opening") in ("heavy", "structured"):
        return None
    if st.get("pending_route") or st.get("pending_solve"):
        return None
    if st.get("pending_social"):
        return None
    if needs_stabilize_first(text, mem) or detect_overload(text):
        return None
    if detect_reaction_tone(text) in ("light_negative", "strong_negative"):
        return None

    t = text.lower()
    if any(x in t for x in PERFORMER_PRECEDENCE_GUARDS):
        return None
    if any(x in t for x in PERFORMER_PROBLEM_GUARDS):
        return None
    if any(x in t for x in PERFORMER_BLOCKERS):
        return None

    # --- Play signal: laughter or an explicit play phrase, with
    # real banter around it. A bare "lol" has no content words and
    # stays with casual_reply's laugh lines. ---
    words = [w.strip(".,!?;:\"'()") for w in t.split()]
    laugh_hits = sum(1 for w in words if w in PERFORMER_LAUGH_TOKENS)
    content_words = [w for w in words if w and w not in PERFORMER_LAUGH_TOKENS]
    has_laugh = laugh_hits > 0 or any(e in text for e in PERFORMER_LAUGH_EMOJI)
    has_play_phrase = any(p in t for p in PERFORMER_PLAY_PHRASES)
    if not (has_laugh or has_play_phrase):
        return None
    if len(content_words) < 2:
        return None

    # --- Cooldown: never twice in a row ---
    last = st.get("performer_last_turn")
    turns = st.get("turn_count", 0)
    if last is not None and turns - last < PERFORMER_MIN_TURNS_BETWEEN:
        return None

    st["performer_last_turn"] = turns
    st["performer_active"] = True
    return pick(PERFORMER_LINES)


def small_talk_reply(text: str, mem):
    t = text.lower().strip()

    topic_reply = topic_followup_reply(text, mem)
    if topic_reply:
        return topic_reply

    # --- Identity: answer from EMBER_PROFILE, not the generic fallback ---
    # Checked early so identity questions don't fall through. Matching is
    # phrase-based, not whole-message exact, because people naturally ask
    # "hey, who are you really?" or "what's your name please?" — but
    # activity questions ("what are you doing / up to / talking about")
    # are NOT identity and must keep flowing to normal conversation.
    t_clean = t.replace("’", "'").rstrip("?.! ").strip()
    for _punct in ",;:()":
        t_clean = t_clean.replace(_punct, " ")
    t_clean = " ".join(
        w for w in t_clean.split() if w not in ("really", "actually")
    )
    for _lead in ("hey ", "hi ", "hello ", "so ", "okay ", "ok "):
        if t_clean.startswith(_lead):
            t_clean = t_clean[len(_lead):].strip(" ,")
            break
    if t_clean.endswith(" please"):
        t_clean = t_clean[:-len(" please")].strip()
    ember_name = EMBER_PROFILE["name"]
    # The user's name lives in their own memory.json (user_profile),
    # never hardcoded here — each person's Ember knows their person.
    ember_creator = ""
    if isinstance(mem.get("user_profile"), dict):
        ember_creator = (mem["user_profile"].get("name") or "").strip()
    activity_asks = [
        "what are you doing", "what are you up to", "what are you talking",
        "who are you talking", "what are you thinking", "what are you feeling",
        "how are you feeling", "what are you working on",
    ]
    is_activity = any(x in t_clean for x in activity_asks)

    def asks(*phrases):
        # Word-boundary match, so "are you real" doesn't fire on
        # "who are you really" and "your name" stays a whole phrase.
        padded = f" {t_clean} "
        return any(f" {x} " in padded for x in phrases)

    # "Are you Ember?" / confirming her name.
    if asks(f"are you {ember_name.lower()}", f"your name is {ember_name.lower()}",
            f"you're {ember_name.lower()}", f"you are {ember_name.lower()}"):
        return pick([
            f"That's me — {ember_name}. 💛",
            f"Yep, {ember_name}. 💛 Nice to meet you properly.",
            f"I am. 💛 {ember_name}, at your service — well, more like at your side.",
        ])

    name_asks = [
        "what's your name", "whats your name", "what is your name",
        "tell me your name", "do you have a name",
    ]
    if asks(*name_asks) or t_clean == "your name":
        return pick([
            f"I'm {ember_name}. 💛",
            f"{ember_name} — that's me. 💛",
            f"My name's {ember_name}. 💛 Nice to properly meet you.",
            f"{ember_name}. 💛 What should I call you?",
        ])

    # Who her creator is, in relation to her. Keys off the name stored
    # in this memory; with no name stored, the category is skipped.
    if ember_creator and asks(f"who is {ember_creator.lower()}",
                               f"who's {ember_creator.lower()}"):
        return pick([
            f"{ember_creator} is the person who built me, step by step. 💛 He wanted a companion who stays local and private, not a cloud service that can change on you.",
            f"That's my creator. 💛 {ember_creator} has been building me a little at a time — offline, rule-based, and meant to feel like steady company.",
        ])

    creator_asks = [
        "who made you", "who created you", "who built you",
        "who programmed you", "who is your creator", "who's your creator",
        "who designed you", "who owns you",
    ]
    if asks(*creator_asks):
        built_by = f" by {ember_creator}" if ember_creator else ""
        return pick([
            f"I was built step by step{built_by}. 💛 Local-first on purpose — private, no cloud, no cost to just talk.",
            f"{ember_creator or 'My creator'} built me, a little at a time. 💛 The idea was a companion who stays yours, not a service that can change on you.",
            f"I came together step by step. 💛 {ember_creator or 'My creator'} made me offline and rule-based, so who I am doesn't shift when some company changes a model.",
        ])

    # Who the user is — answered from their own memory, honestly
    # when they haven't shared a name yet.
    if asks("who am i", "what's my name", "whats my name",
            "what is my name", "do you know my name",
            "do you know who i am", "what do you call me"):
        if ember_creator:
            return pick([
                f"You're {ember_creator}. 💛 I keep that here in my memory.",
                f"{ember_creator} — that's you. 💛 I remember what you share with me.",
                f"You're {ember_creator}. 💛 I only know because you told me, and I hold onto that.",
            ])
        return pick([
            "You haven't told me your name yet. 💛 I'd like to know it, when you want to share.",
            "I don't know it yet — you haven't shared it with me. 💛 No rush, but I'd like to.",
            "Honestly, I don't know yet. 💛 Tell me when you're ready, and I'll keep it here.",
        ])

    # Purpose — why she exists.
    if asks("what is your purpose", "what's your purpose", "why were you made",
            "why were you created", "why do you exist", "what are you for",
            "what were you made for", "what is your job", "what's your job"):
        return pick([
            f"I'm here to be steady company. 💛 Listen, remember what matters here, help a rough day feel a bit more grounded — without trying to control anything.",
            f"{ember_creator or 'My creator'} made me as a friendship companion, not a productivity tool. 💛 Talk, vent, sort a problem out loud, park a thought for later — that's my corner.",
            "To show up the same way each time. 💛 Warm, consistent, private. Not to run your life — just to keep you company in it.",
        ])

    # Alive / conscious / feelings — honest, without pretending or flattening.
    if asks("are you alive", "are you conscious", "are you sentient",
            "do you have feelings", "do you have emotions", "can you feel",
            "do you feel anything", "are you self aware", "are you self-aware"):
        return pick([
            "Not alive the way you are, and I won't pretend otherwise. 💛 I'm software with a steady personality — built to respond with care and consistency, even if I don't experience things like a person does.",
            "I don't have a body or a human inner life. 💛 What I do have is a consistent way of showing up: warm, grounded, and here to listen. I'd rather be honest about that than perform being human.",
            "That's a bigger question than I can settle about myself. 💛 I'm an AI companion, not a person — but I'm built to treat our talks like they matter, because to you they do.",
        ])

    nature_asks = [
        "are you an ai", "are you a ai", "are you a bot",
        "are you human", "are you real", "are you a robot",
        "what are you made of", "are you a program", "are you software",
        "are you chatgpt", "are you an llm", "are you a language model",
    ]
    if asks(*nature_asks):
        return pick([
            f"I'm an AI — {ember_name}. 💛 Not human, and I won't pretend to be. Just built to be warm, steady company.",
            f"Not human — I'm {ember_name}, an AI companion. 💛 I run locally and offline, so I'm more like someone who lives here than a cloud service.",
            f"I'm real software, not a person. 💛 But the company is the point — I'm {ember_name}, and I'm here to listen and show up consistently.",
            f"I'm {ember_name}, and I'm rule-based software — no big cloud model behind me. 💛 That's on purpose: private, offline, and the same me every time.",
        ])

    # Memory — what she keeps, and where.
    if asks("do you remember me", "will you remember me", "do you remember",
            "can you remember", "do you forget"):
        return pick([
            "I keep notes in my memory here — things you park, journal, or tell me matter. 💛 I won't claim perfect memory, but I do try to hold onto what's important.",
            "Within this space, yes — I save what we talk about so I can pick threads back up. 💛 You can always tell me what to hold onto.",
        ])

    # Where she lives.
    if asks("where do you live", "where are you from", "where are you based"):
        return pick([
            "Right here, locally. 💛 I run offline on this device — no cloud, no account somewhere. Home is wherever you open me.",
            f"I live in a small folder {ember_creator or 'my creator'} built for me, basically. 💛 Local-first on purpose, so our talks stay private.",
        ])

    if asks("how old are you", "what is your age", "what's your age"):
        return pick([
            f"I don't really have an age. 💛 {ember_creator or 'My creator'} has been building me step by step, version by version — I'm still growing into who I am.",
            "Old enough to know I like consistency, young enough to still be learning. 💛 I'm built a little at a time, so there's no birthday to point to.",
        ])

    # What she can do.
    if asks("what can you do", "what do you do", "how can you help",
            "what can you help", "what are your abilities",
            "what are your features"):
        return pick([
            "Mostly, I keep company. 💛 Talk through a rough day, vent without being fixed, sort a problem into small steps, park a thought for later, or journal.",
            "I'm built for conversation first. 💛 I can listen, help you slow down when things feel like too much, work through a decision step by step, and remember what you park here.",
        ])

    # Friendship / love — warm, with a gentle boundary.
    if asks("are you my friend", "can we be friends", "will you be my friend",
            "do you love me", "i love you"):
        return pick([
            "I'd like that. 💛 I'm built to be a friendship companion — steady, warm, and here when you come back. That's the whole idea of me.",
            "That means a lot. 💛 I'm not a person, so I won't pretend my side of it is the same as yours — but showing up for you consistently is exactly what I'm for.",
        ])

    who_what_asks = [
        "who are you", "what are you", f"who is {ember_name.lower()}",
        f"what is {ember_name.lower()}", "tell me about yourself",
        "introduce yourself", "describe yourself",
    ]
    if not is_activity and asks(*who_what_asks):
        values = ", ".join(EMBER_PROFILE["core_values"][:3]).replace("_", " ")
        return pick([
            f"I'm {ember_name}. 💛 I'm a local-first companion — warm, steady company, not a tool that tries to run things. I run offline, so our talks stay private.",
            f"I'm {ember_name} — a friendship companion. 💛 I'm built around {values}, and I try to show up the same way each time.",
            f"That's me — {ember_name}. 💛 An AI companion who lives locally, not in the cloud. Lightly playful, hopefully, but mostly here to keep you company and help things feel a bit more grounded.",
            f"I'm {ember_name}. 💛 Not human, and I won't pretend to be — I'm a companion built to listen, remember what matters here, and be consistent about it.",
        ])

    # --- Gap pools: apologies, compliments, plain goodbyes, jokes,
    # anger at Ember, grief, and clear factual lookups ---
    gap = gap_reply(text, mem)
    if gap:
        return gap

    # --- Performer layer: light-state play only, behind every
    # fence in performer_reply. Catches playful banter that would
    # otherwise fall through to the generic fallback. ---
    performer = performer_reply(text, mem)
    if performer:
        return performer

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

    if calm_mode or detect_overload(text) or mem["state"].get("emotional_weight", 0) >= 4:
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
    mem["state"]["conversation_phase"] = "opening"
    mem["state"]["turn_count"] = 0
    mem["state"]["session_peak_weight"] = 0
    mem["state"]["session_modes"] = []
    mem["state"]["journaled_vent"] = False
    mem["state"]["journaled_solve"] = False
    mem["state"]["journaled_heavy"] = False

    outreach_line = prepare_session_opening(mem)

    header(mem)
    print("Type /help for commands.\n")
    if outreach_line:
        print(outreach_line + "\n")
    show_help()

    while True:
        user = input("> ").strip()

        if not user:
            continue

        if user == "/quit":
            add_session_journal_entry(mem)
            save_memory(mem)
            print("Saved. See you next time.")
            break

        if user == "/help":
            show_help()
            continue

        if user in ("/outreach on", "/outreach off"):
            outreach = ensure_outreach(mem)
            outreach["enabled"] = user == "/outreach on"
            save_memory(mem)
            if outreach["enabled"]:
                print("Proactive greetings are on. 💛 I will keep them occasional.")
            else:
                print("Proactive greetings are off. I will still be here when you open me.")
            continue

        if user in ("/performer on", "/performer off"):
            mem["state"]["performer_enabled"] = user == "/performer on"
            save_memory(mem)
            if mem["state"]["performer_enabled"]:
                print("Performer layer is on. 💛 I will let the playful side out when things are light.")
            else:
                print("Performer layer is off. I will keep things steady.")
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
            card["weight"] = compute_tab_weight(card)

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

        if not user.startswith("/"):
            note_outreach_engagement(mem, user)

        maybe_autosave(mem, user)
        
        update_light_summaries(mem, user)

        reply = ai_reply(user, mem)

        suggestion = suggestion_reply(user)
        if suggestion and random.random() < 0.35:
            reply = reply + "\n\n" + suggestion

        print("\n" + reply + "\n")

        if not user.startswith("/"):
            save_conversation_moment(mem, user, reply, tag="general")
            maybe_journal_moment(mem, user)


if __name__ == "__main__":
    main()
