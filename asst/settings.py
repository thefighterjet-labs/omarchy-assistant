"""The user's choices, in ~/.config/omarchy-assistant/settings.json. Anything left out keeps its default, so an old or empty file is fine.
The settings panel writes this file; the assistant reads it when it starts."""
import json, os, re

PATH = os.environ.get("ASST_SETTINGS") or os.path.expanduser("~/.config/omarchy-assistant/settings.json")  # ASST_SETTINGS: test runs
# Conversations, connections and keys. bin/demo points this at a folder of made-up data.
STATE = os.environ.get("ASST_STATE_DIR") or os.path.expanduser("~/.local/state/omarchy-assistant")
DEFAULTS = {
    "model": "gemma4-asst",            # the Ollama model that hears and answers; it must take audio and tools
    "embed_model": "nomic-embed-text", # searches the conversation history
    "voice": "am_michael",             # a Kokoro voice
    "pitch": 0.0,                      # semitones up or down from the voice's own (asst/speech.py)
    "speed": 1.0,                      # 0.7 to 1.5 times the voice's own
    "blend": "",                       # a second Kokoro voice mixed into the first, or none
    "blend_mix": 0.0,                  # how much of it: 0 to 0.9
    "telugu": True,                    # answer in Telugu when the user speaks it; spoken by the Telugu voice once bin/add-telugu-voice added it
    "language": "en-us",               # the language replies are in and read in; speech.LANGUAGES
    "brain": "local",                  # who words answers that need no tool: local, or claude/codex through the user's subscription (asst/brain.py)
    "brain_model": "haiku",            # which Claude model, when brain is claude
    "screen_cloud": True,              # the local model takes personal details out before anything goes to the cloud
    "research": "claude",              # claude, codex, local or off: who does web research in the background
    "speak_up": True,                  # may it speak on its own (reminders, finished research, agent news)? asst/attention.py
    "per_hour": 3,                     # agent news said aloud per hour at most; the rest wait for the summary
    "shape": "liquid",                 # how the answer panel is drawn: a built-in shape, or the name of one in SHAPE_DIR
    "motion": "fade",                  # how it comes and goes: MOTIONS (Liquid moves itself)
    "features": {},                    # {feature: false} switches one off; see asst/features.py. Missing means on
}
CHOICES = {"brain": ("local", "claude", "codex"), "brain_model": ("haiku", "sonnet", "opus"), "research": ("claude", "codex", "local", "off"), "language": ("en-us", "en-gb", "es", "fr-fr", "hi", "it", "pt-br", "cmn")}

# Shapes draw the answer panel (pill/shapes/); a motion brings it in and out. The user's own shapes are QML files in SHAPE_DIR:
# code that runs in the shell, so only this folder on their computer is ever loaded, and only a plain file name is taken.
SHAPES = {"liquid": "Liquid", "omarchy": "Omarchy", "card": "Card", "notch": "Notch", "glow": "Glow"}
MOTIONS = {"fade": "Fade", "slide": "Slide", "pop": "Pop"}
SHAPE_DIR = os.path.join(os.path.dirname(PATH), "shapes")
SHAPE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,40}")


def own_shapes():
    """The user's own shapes, by name: SHAPE_DIR/<name>.qml. A built-in name wins."""
    try:
        files = os.listdir(SHAPE_DIR)
    except OSError:
        return []
    return sorted((f[:-4] for f in files if f.endswith(".qml") and SHAPE_NAME.fullmatch(f[:-4]) and f[:-4].lower() not in SHAPES
                   and os.path.isfile(os.path.join(SHAPE_DIR, f))), key=str.lower)


def load():
    try:
        mine = json.load(open(PATH))
    except (OSError, ValueError):
        mine = {}
    out = {**DEFAULTS, **{k: v for k, v in mine.items() if k in DEFAULTS and isinstance(v, str) and v.strip() and isinstance(DEFAULTS[k], str)}}
    from asst.features import clean
    out["features"] = clean(mine.get("features"))
    from asst import speech   # numbers are checked by their own rule; a bad one keeps the default
    for k, check in (("pitch", speech.pitch), ("speed", speech.speed), ("blend_mix", speech.mix)):
        v = check(mine.get(k, DEFAULTS[k]))
        out[k] = DEFAULTS[k] if v is None else v
    out["speak_up"] = mine.get("speak_up", True) is not False
    out["telugu"] = mine.get("telugu", True) is not False
    out["screen_cloud"] = mine.get("screen_cloud", True) is not False
    n = mine.get("per_hour")
    out["per_hour"] = n if isinstance(n, int) and not isinstance(n, bool) and 0 <= n <= 20 else DEFAULTS["per_hour"]
    if out["shape"] not in SHAPES and out["shape"] not in own_shapes():
        out["shape"] = DEFAULTS["shape"]
    if out["motion"] not in MOTIONS:
        out["motion"] = DEFAULTS["motion"]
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
