# app.py — Web wrapper for Huginn Ember (multi-user version)
# This file does NOT contain any of Ember's personality logic.
# It only imports what already exists in main.py and gives each
# visitor their own private conversation, in a chat-style webpage.

import random
import uuid
from flask import Flask, render_template, request, jsonify, session

from main import (
    default_memory,
    ai_reply,
    maybe_autosave,
    update_light_summaries,
    suggestion_reply,
    save_conversation_moment,
    set_pending_route,
    vent_reply,
    solve_reply,
    bump_question_streak,
    remember_opener,
    reply_has_question,
    calm_message,
    make_id,
    now_date,
)

app = Flask(__name__)

# Needed so Flask can set a secure cookie that identifies each visitor.
# For a real public deploy, replace this with a proper secret (an
# environment variable), not a hardcoded string.
app.secret_key = "ember-demo-dev-key-change-before-real-deploy"

# One mem per visitor, kept in RAM, keyed by a private session id.
# NOTE: this resets if the server restarts — nothing is saved to disk
# per-user. That's fine for a demo; a "real" deploy would persist each
# user's mem to their own file or a database instead.
sessions = {}


def get_mem():
    """
    Returns this visitor's own private memory, creating one on their
    first visit. Flask's `session` is a signed cookie in their browser
    that just holds a random id — no personal info in it.
    """
    if "user_id" not in session:
        session["user_id"] = str(uuid.uuid4())

    user_id = session["user_id"]

    if user_id not in sessions:
        mem = default_memory()
        mem["state"]["calm_mode"] = False
        mem["state"]["current_focus"] = None
        sessions[user_id] = mem

    return sessions[user_id]


def handle_message(user_text: str, mem: dict) -> str:
    """
    Mirrors the body of the while-loop in main()'s CLI version,
    just returning a string instead of print()-ing it, and operating
    on whichever visitor's mem was passed in.
    """
    text = user_text.strip()

    if not text:
        return ""

    # --- slash commands (subset that makes sense in a web chat) ---
    if text == "/help":
        return (
            "Commands:\n"
            "/vent — instant vent mode\n"
            "/solve — instant solve mode\n"
            "/calm — toggle calm mode\n"
            "/park <text> — save a thought\n"
        )

    if text == "/calm":
        mem["state"]["calm_mode"] = not mem["state"].get("calm_mode", False)
        return calm_message()

    if text == "/vent":
        set_pending_route(mem, "vent", reason="user_choice")
        reply = vent_reply(mem, "", reason="user_choice")
        bump_question_streak(mem, reply_has_question(reply))
        remember_opener(mem, reply)
        return reply

    if text == "/solve":
        set_pending_route(mem, "solve", reason="user_choice")
        reply = solve_reply(mem, "", reason="user_choice")
        bump_question_streak(mem, reply_has_question(reply))
        remember_opener(mem, reply)
        return reply

    if text.startswith("/park "):
        raw = text[6:].strip()
        if not raw:
            return "Give me something to park."
        card = {
            "id": make_id(),
            "date": now_date(),
            "title": raw[:57] + "..." if len(raw) > 60 else raw,
            "summary": raw,
            "tag": "idea",
            "priority": "med",
            "next_step": ""
        }
        mem["tab_cards"].append(card)
        return f"✅ Parked: {card['title']}"

    # --- normal conversation path (same order as the CLI loop) ---
    maybe_autosave(mem, text)
    update_light_summaries(mem, text)

    reply = ai_reply(text, mem)

    suggestion = suggestion_reply(text)
    if suggestion and random.random() < 0.35:
        reply = reply + "\n\n" + suggestion

    if not text.startswith("/"):
        save_conversation_moment(mem, text, reply, tag="general")

    return reply


@app.route("/")
def home():
    get_mem()  # ensures a session/id exists as soon as they land on the page
    return render_template("index.html")


@app.route("/send", methods=["POST"])
def send():
    mem = get_mem()
    data = request.get_json(force=True)
    user_text = data.get("message", "")
    reply = handle_message(user_text, mem)
    return jsonify({"reply": reply})


if __name__ == "__main__":
    # host="0.0.0.0" lets other devices on your home wifi reach it too,
    # e.g. testing from your phone while it runs on your PC.
    app.run(host="0.0.0.0", port=5000, debug=True)
