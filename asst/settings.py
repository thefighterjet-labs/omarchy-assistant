"""The user's choices, in ~/.config/omarchy-assistant/settings.json. Anything left out keeps its default, so an old or empty file is fine.
The settings panel writes this file; the assistant reads it when it starts."""
import json, os

PATH = os.path.expanduser("~/.config/omarchy-assistant/settings.json")
DEFAULTS = {
    "model": "gemma4-asst",            # the Ollama model that hears and answers; it must take audio and tools
    "embed_model": "nomic-embed-text", # searches the conversation history
    "voice": "am_michael",             # a Kokoro voice
    "research": "claude",              # claude, codex, local or off: who does web research in the background
}
CHOICES = {"research": ("claude", "codex", "local", "off")}


def load():
    try:
        mine = json.load(open(PATH))
    except (OSError, ValueError):
        mine = {}
    out = {**DEFAULTS, **{k: v for k, v in mine.items() if k in DEFAULTS and isinstance(v, str) and v.strip()}}
    for k, ok in CHOICES.items():
        if out[k] not in ok:
            out[k] = DEFAULTS[k]
    return out


def get(key):
    return load()[key]
