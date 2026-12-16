"""What the settings panel runs. Every value is checked here, whatever sent it; the pill only passes words as arguments.
   show                      everything the panel needs, as JSON
   set model|voice|pitch|research|news VALUE
   set feature FEATURE on|off   switch one thing the assistant can do (asst/features.py)
   use-voice VOICE PITCH     save the voice and its pitch together (one restart)
   pull MODEL                download a model, then use it (prints progress lines)
   hear VOICE [PITCH]        say a sentence in that voice, at that pitch
Every change prints JSON lines: {"say": ...} while it works, then {"ok": true|false, "say": ...}."""
import json, os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from asst import features, models, settings, speech  # noqa: E402

STATE = settings.STATE
NEWS = os.path.join(STATE, "agent-news.json")   # the same file the assistant switches when you say "stop telling me about my agents"
AGENTS = {"claude": "Claude", "codex": "Codex", "local": "Local model", "off": "Off"}
SAMPLE = "Hi, this is how I sound. Hold Super and Z, and ask me anything."


def emit(**d):
    print(json.dumps(d), flush=True)


def voices():
    try:
        import numpy as np
        names = np.load(settings.voice_file("voices-v1.0.bin", ROOT)).files
    except (OSError, ValueError, ImportError):
        return [settings.get("voice")]
    return sorted(n for n in names if n[:3] in ("af_", "am_", "bf_", "bm_"))   # the English voices; the assistant speaks English


KIND = {"af": "American woman", "am": "American man", "bf": "British woman", "bm": "British man"}


def voice_label(v):
    return f"{v[3:].capitalize()}, {KIND.get(v[:2], 'voice')}"


def pitch_words(p):
    return "normal pitch" if p == 0 else f"{abs(p):g} semitone{'' if abs(p) == 1 else 's'} {'higher' if p > 0 else 'lower'}"


def news_on():
    try:
        return bool(json.load(open(NEWS))["on"])
    except (OSError, ValueError, KeyError, TypeError):
        return True


def model_list(cfg):
    try:
        here = models.installed()
    except OSError:
        return [], "Ollama isn't running"
    out, seen = [], set()
    for s in models.SUGGESTED:
        out.append({**s, "installed": s["base"] in here, "ok": True}); seen.add(s["base"])
    for name in sorted(here):   # anything else already downloaded that can hear and use tools
        if name in seen or name.startswith("assistant-") or name == cfg["model"] or name == cfg["embed_model"]:
            continue
        if models.can_assist(name):
            out.append({"base": name, "name": name, "size_gb": 0, "note": "Downloaded. Untested with the assistant", "installed": True, "ok": True})
    for m in out:
        m["inUse"] = models.alias(m["base"]) == cfg["model"] or m["base"] == cfg["model"]
    return out, ""


def show():
    cfg = settings.load()
    ms, why = model_list(cfg)
    if not any(m["inUse"] for m in ms):   # set by hand, or an older install
        ms.insert(0, {"base": cfg["model"], "name": cfg["model"], "size_gb": 0, "note": "Set by hand", "installed": True, "ok": True, "inUse": True})
    emit(model=cfg["model"], models=ms, modelsProblem=why, voice=cfg["voice"], pitch=cfg["pitch"], pitchMax=speech.PITCH_MAX, voices=[{"value": v, "label": voice_label(v)} for v in voices()], research=cfg["research"],
         agents=[{"value": k, "label": v, "found": k in ("local", "off") or bool(shutil.which(k))} for k, v in AGENTS.items()],
         news=news_on(), calendar=os.path.exists(os.path.join(STATE, "calendar-links.json")),
         gmail=os.path.exists(os.path.join(STATE, "gmail-keys.json")),
         features=[{"id": f, "group": g, "label": label, "on": features.on(f, cfg["features"])} for f, g, label, _ in features.FEATURES])


def write(**changes):
    try:
        mine = json.load(open(settings.PATH))
        mine = mine if isinstance(mine, dict) else {}
    except (OSError, ValueError):
        mine = {}
    mine.update(changes)
    os.makedirs(os.path.dirname(settings.PATH), exist_ok=True)
    with open(settings.PATH + ".tmp", "w") as f:
        f.write(json.dumps(mine, indent=1) + "\n")
    os.replace(settings.PATH + ".tmp", settings.PATH)


def restart():
    """The assistant reads its settings when it starts. try-restart leaves a stopped assistant stopped."""
    if os.environ.get("ASST_NO_RESTART"):   # tests
        return True
    return subprocess.run(["systemctl", "--user", "try-restart", "omarchy-assistant"], capture_output=True).returncode == 0


def use_model(base):
    if not models.can_assist(base):
        return emit(ok=False, say=f"{base} can't both hear audio and use tools, so the assistant can't use it.")
    emit(say="Preparing the model…")
    try:
        name = models.make_alias(base)
    except OSError as e:
        return emit(ok=False, say=f"Ollama couldn't prepare it: {e}")
    write(model=name); restart()
    emit(ok=True, say=f"Now using {base}. The assistant is restarting.")


def main(argv):
    cmd, args = (argv[0] if argv else ""), argv[1:]
    if cmd == "show" and not args:
        return show()
    if cmd == "set" and len(args) == 2:
        what, value = args
        if what == "model":
            if not models.NAME.match(value):
                return emit(ok=False, say="That isn't a model name.")
            try:
                if value not in models.installed():
                    return emit(ok=False, say=f"{value} isn't downloaded yet.")
            except OSError:
                return emit(ok=False, say="Ollama isn't running.")
            return use_model(value)
        if what == "voice":
            if value not in voices():
                return emit(ok=False, say="There's no such voice.")
            write(voice=value); restart(); return emit(ok=True, say=f"The voice is now {value}.")
        if what == "pitch":
            if speech.pitch(value) is None:
                return emit(ok=False, say=f"Pitch is a number of semitones from -{speech.PITCH_MAX:g} to {speech.PITCH_MAX:g}.")
            write(pitch=speech.pitch(value)); restart(); return emit(ok=True, say=f"The pitch is now {pitch_words(speech.pitch(value))}.")
        if what == "research":
            if value not in settings.CHOICES["research"]:
                return emit(ok=False, say="That isn't one of the choices.")
            write(research=value); restart(); return emit(ok=True, say=f"Web research: {AGENTS[value]}.")
        if what == "news" and value in ("on", "off"):
            os.makedirs(STATE, exist_ok=True)
            with open(NEWS + ".tmp", "w") as f:
                json.dump({"on": value == "on"}, f)
            os.replace(NEWS + ".tmp", NEWS)
            return emit(ok=True, say="Agent news is on." if value == "on" else "Agent news is off.")
    if cmd == "set" and len(args) == 3 and args[0] == "feature":
        f, value = args[1], args[2]
        if f not in features.IDS or value not in ("on", "off"):
            return emit(ok=False, say="That isn't a feature, or on or off.")
        chosen = settings.load()["features"]
        chosen[f] = value == "on"
        write(features={k: v for k, v in chosen.items() if v is False}); restart()   # only what is off is kept: a new feature starts on
        return emit(ok=True, say=f"{features.LABEL[f]}: {value}.")
    if cmd == "use-voice" and len(args) == 2:
        voice, p = args[0], speech.pitch(args[1])
        if voice not in voices():
            return emit(ok=False, say="There's no such voice.")
        if p is None:
            return emit(ok=False, say=f"Pitch is a number of semitones from -{speech.PITCH_MAX:g} to {speech.PITCH_MAX:g}.")
        write(voice=voice, pitch=p); restart()
        return emit(ok=True, say=f"The voice is now {voice_label(voice)}, {pitch_words(p)}.")
    if cmd == "pull" and len(args) == 1:
        base = args[0]
        if not models.NAME.match(base):
            return emit(ok=False, say="That isn't a model name.")
        last = [-1]

        def progress(pct):
            if pct != last[0]:
                last[0] = pct; emit(say=f"Downloading {base}: {pct}%", pct=pct)
        try:
            models.pull(base, progress)
        except (OSError, ValueError) as e:
            return emit(ok=False, say=f"The download failed: {e}")
        return use_model(base)
    if cmd == "hear" and len(args) in (1, 2):
        if args[0] not in voices():
            return emit(ok=False, say="There's no such voice.")
        p = speech.pitch(args[1]) if len(args) == 2 else settings.get("pitch")
        if p is None:
            return emit(ok=False, say=f"Pitch is a number of semitones from -{speech.PITCH_MAX:g} to {speech.PITCH_MAX:g}.")
        from kokoro_onnx import Kokoro
        audio, rate = speech.make(Kokoro(settings.voice_file("kokoro-v1.0.int8.onnx", ROOT), settings.voice_file("voices-v1.0.bin", ROOT)), SAMPLE, args[0], semitones=p)
        subprocess.run(["pw-play", "--raw", "--rate", str(rate), "--channels", "1", "--format", "f32", "-"], input=audio.astype("float32").tobytes())
        return emit(ok=True, say="")
    emit(ok=False, say="Unknown settings command."); return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)
