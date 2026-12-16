"""The user's choices, in ~/.config/omarchy-assistant/settings.json. Anything left out keeps its default, so an old or empty file is fine.
The settings panel writes this file; the assistant reads it when it starts."""
import json, os

PATH = os.path.expanduser("~/.config/omarchy-assistant/settings.json")
# Conversations, connections and keys. bin/demo points this at a folder of made-up data.
STATE = os.environ.get("ASST_STATE_DIR") or os.path.expanduser("~/.local/state/omarchy-assistant")
DEFAULTS = {
    "model": "gemma4-asst",            # the Ollama model that hears and answers; it must take audio and tools
    "embed_model": "nomic-embed-text", # searches the conversation history
    "voice": "am_michael",             # a Kokoro voice
    "pitch": 0.0,                      # semitones up or down from the voice's own (asst/speech.py)
    "research": "claude",              # claude, codex, local or off: who does web research in the background
    "features": {},                    # {feature: false} switches one off; see asst/features.py. Missing means on
}
CHOICES = {"research": ("claude", "codex", "local", "off")}


def load():
    try:
        mine = json.load(open(PATH))
    except (OSError, ValueError):
        mine = {}
    out = {**DEFAULTS, **{k: v for k, v in mine.items() if k in DEFAULTS and isinstance(v, str) and v.strip() and isinstance(DEFAULTS[k], str)}}
    from asst.speech import pitch   # numbers are checked by their own rule; a bad one keeps the default
    from asst.features import clean
    out["features"] = clean(mine.get("features"))
    out["pitch"] = pitch(mine.get("pitch", DEFAULTS["pitch"]))
    if out["pitch"] is None:
        out["pitch"] = DEFAULTS["pitch"]
    for k, ok in CHOICES.items():
        if out[k] not in ok:
            out[k] = DEFAULTS[k]
    return out


def get(key):
    return load()[key]


# The Python environment and the voice live here, outside the code's folder: Omarchy refuses a plugin folder with links in it.
DATA = os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "omarchy-assistant")


def voice_file(name, root):
    """A voice file: where bin/setup puts it, else in an older checkout's models folder."""
    for d in (os.path.join(DATA, "voice"), os.path.join(root, "models")):
        if os.path.exists(os.path.join(d, name)):
            return os.path.join(d, name)
    return os.path.join(DATA, "voice", name)
