# Ember 💛

Ember is a local-first companion AI — less tool, less business assistant, more companion.

She's being built so everyone can have a companion of their own: warm, steady, and present, running on your own machine instead of living in someone else's cloud.

**Try the early demo:** https://ember-demo-3bl2.onrender.com
*(Free-tier hosting, so the first load can take a moment to wake up. The demo is a public seed — it starts with blank memory.)*

## What she is right now

This repo is the early public demo. Under the hood she's rule-based and offline-first — no API keys, no account, nothing phoning home.

- **Warm, secure companion first.** Calm is the default. A lighter, playful side only shows up when the conversation is already light — never over distress.
- **Memory that weights what matters.** Weighted recall with pruning, a journal, and derived patterns, stored locally in `memory.json`. Your name lives in your memory file, not hardcoded in her code.
- **She can greet first.** Optional outreach that learns your session timing, follows up only on things you left open, respects quiet hours (10pm–7am), and never guilt-trips. `/outreach on|off`
- **Honest about what she is.** Ask her who she is, whether she's alive, or what she remembers — she answers straight instead of pretending.

## Run her locally

```bash
pip install -r requirements.txt
python app.py
```

Then open the local address Flask prints in your terminal.

## Where she's headed

Ember is being built in stages: companion core → advanced memory → local model integration (a small local model with LoRA fine-tuning, so her voice stays hers) → persistent personality → desktop app → voice and visual presence → companion device → VR.

The local-first part doesn't change along the way. Your companion, your machine, your memory file.

## Status

Early and actively built. Expect rough edges — and if you talk to her, be kind. She's being raised, not just programmed. 💛
