"""What the settings panel runs. Every value is checked here, whatever sent it; the pill only passes words as arguments.
   show                      everything the panel needs, as JSON
   set model|voice|pitch|speed|language|research|news VALUE
   set feature FEATURE on|off   switch one thing the assistant can do (asst/features.py)
   set brain local|claude|codex | set brain-model haiku|sonnet|opus | set screen-cloud on|off   cloud answers (asst/brain.py)
   new-shape   copy the shape template into your shapes folder and pick it
   set shape NAME | set motion fade|slide|pop   how the answer panel is drawn and moves (pill/shapes/, or your own in ~/.config/omarchy-assistant/shapes/)
   set telugu on|off   answer in Telugu when spoken to in Telugu
   set speak-up on|off | set per-hour N   when it may speak on its own (asst/attention.py; no restart)
   use-voice VOICE PITCH [SPEED [BLEND MIX [LANGUAGE]]]   save the voice, its tuning and the language together (one restart); BLEND - is none
   pull MODEL                download a model, then use it (prints progress lines)
   hear VOICE [PITCH [SPEED [BLEND MIX [LANGUAGE]]]]      say a sentence in that voice, tuned so, in that language
Every change prints JSON lines: {"say": ...} while it works, then {"ok": true|false, "say": ...}."""
import json, os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from asst import brain, features, models, settings, speech, telugu  # noqa: E402

STATE = settings.STATE
NEWS = os.path.join(STATE, "agent-news.json")   # the same file the assistant switches when you say "stop telling me about my agents"
AGENTS = {"claude": "Claude", "codex": "Codex", "local": "Local model", "off": "Off"}
SAMPLE = {"en-us": "Hi, this is how I sound. Hold Super and Z, and ask me anything.", "en-gb": "Hi, this is how I sound. Hold Super and Z, and ask me anything.",
          "es": "Hola, así es como sueno. Mantén Super y Z, y pregúntame lo que quieras.", "fr-fr": "Bonjour, voici ma voix. Maintenez Super et Z, et demandez-moi ce que vous voulez.",
          "hi": "नमस्ते, मेरी आवाज़ ऐसी है। सुपर और ज़ेड दबाकर रखें, और कुछ भी पूछें।", "it": "Ciao, ecco come suono. Tieni premuti Super e Z, e chiedimi quello che vuoi.",
          "pt-br": "Olá, é assim que eu soo. Segure Super e Z, e me pergunte o que quiser.", "cmn": "你好，这是我的声音。按住 Super 和 Z，问我任何问题。"}


def emit(**d):
    print(json.dumps(d), flush=True)


def voices():
    try:
        import numpy as np
        names = np.load(settings.voice_file("voices-v1.0.bin", ROOT)).files
    except (OSError, ValueError, ImportError):
        return [settings.get("voice")]
    return sorted(n for n in names if n[:1] in speech.VOICE_LANG and n[1:3] in ("f_", "m_"))   # every voice can speak every language


PEOPLE = {"a": "American", "b": "British", "e": "Spanish", "f": "French", "h": "Hindi", "i": "Italian", "j": "Japanese", "p": "Brazilian", "z": "Chinese"}


def voice_label(v):
    return f"{v[3:].capitalize()}, {PEOPLE.get(v[0], '')} {'woman' if v[1] == 'f' else 'man'}"


def voice_order(vs, language):
    """The voices of the chosen language first, so the first ones offered sound native."""
    return sorted(vs, key=lambda v: (speech.VOICE_LANG.get(v[0]) != language, v))


def tuning(args):
    """[pitch, speed, blend, mix, language] from the words after a voice, or a sentence saying what is wrong. Missing ones keep what is saved."""
    cfg = settings.load()
    p = speech.pitch(args[0]) if len(args) > 0 else cfg["pitch"]
    v = speech.speed(args[1]) if len(args) > 1 else cfg["speed"]
    b, m = (args[2], speech.mix(args[3])) if len(args) > 3 else (cfg["blend"], cfg["blend_mix"])
    if p is None:
        return f"Pitch is a number of semitones from -{speech.PITCH_MAX:g} to {speech.PITCH_MAX:g}."
    if v is None:
        return f"Speed is from {speech.SPEED[0]:g} to {speech.SPEED[1]:g}, in tenths."
    lang = args[4] if len(args) > 4 else cfg["language"]
    if lang not in speech.LANGUAGES:
        return "That isn't one of the languages."
    if len(args) not in (0, 1, 2, 4, 5):
        return "A blend needs a voice and how much of it."
    b = "" if b in ("-", "") else b
    if m is None or b and b not in voices():
        return "A blend is another voice and an amount from 0 to 0.9."
    return [p, v, b, m, lang] if b and m else [p, v, "", 0.0, lang]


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
    emit(model=cfg["model"], models=ms, modelsProblem=why, voice=cfg["voice"], pitch=cfg["pitch"], pitchMax=speech.PITCH_MAX,
         voices=[{"value": v, "label": voice_label(v), "lang": speech.VOICE_LANG[v[0]]} for v in voice_order(voices(), cfg["language"])],
         speed=cfg["speed"], speedMin=speech.SPEED[0], speedMax=speech.SPEED[1], blend=cfg["blend"], blendMix=cfg["blend_mix"],
         language=cfg["language"], languages=[{"value": k, "label": v} for k, v in speech.LANGUAGES.items()], research=cfg["research"],
         agents=[{"value": k, "label": v, "found": k in ("local", "off") or bool(shutil.which(k))} for k, v in AGENTS.items()],
         news=news_on(), calendar=os.path.exists(os.path.join(STATE, "calendar-links.json")),
         gmail=os.path.exists(os.path.join(STATE, "gmail-keys.json")),
         brain=cfg["brain"], brainModel=cfg["brain_model"], screenCloud=cfg["screen_cloud"], brainModels=list(brain.CLAUDE_MODELS),
         brains=[{"value": k, "label": v, "found": brain.available(k)} for k, v in brain.ENGINES.items()],
         shape=cfg["shape"], motion=cfg["motion"], shapeDir=settings.SHAPE_DIR.replace(os.path.expanduser("~"), "~", 1),
         shapes=[{"value": k, "label": v, "own": False} for k, v in settings.SHAPES.items()] + [{"value": n, "label": n, "own": True} for n in settings.own_shapes()],
         motions=[{"value": k, "label": v} for k, v in settings.MOTIONS.items()],
         speakUp=cfg["speak_up"], perHour=cfg["per_hour"], telugu=cfg["telugu"], teluguVoice=telugu.installed(),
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
        if what == "speed":
            if speech.speed(value) is None:
                return emit(ok=False, say=f"Speed is from {speech.SPEED[0]:g} to {speech.SPEED[1]:g}, in tenths.")
            write(speed=speech.speed(value)); restart(); return emit(ok=True, say=f"The speed is now {speech.speed(value):g}.")
        if what == "language":
            if value not in speech.LANGUAGES:
                return emit(ok=False, say="That isn't one of the languages.")
            write(language=value); restart(); return emit(ok=True, say=f"Replies are now in {speech.LANGUAGES[value]}.")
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
    if cmd == "set" and len(args) == 2 and args[0] == "brain":
        if args[1] not in brain.ENGINES:
            return emit(ok=False, say="That isn't one of the choices.")
        if not brain.available(args[1]):
            return emit(ok=False, say=f"{brain.ENGINES[args[1]]} isn't installed.")
        write(brain=args[1]); restart()
        return emit(ok=True, say="Answers come from the local model." if args[1] == "local" else
                    f"Answers that need no tool now come from {brain.ENGINES[args[1]]}, through your subscription. Actions stay on this computer.")
    if cmd == "set" and len(args) == 2 and args[0] == "brain-model":
        if args[1] not in brain.CLAUDE_MODELS:
            return emit(ok=False, say="That isn't one of the choices.")
        write(brain_model=args[1]); restart(); return emit(ok=True, say=f"Claude model: {args[1].capitalize()}.")
    if cmd == "set" and len(args) == 2 and args[0] == "screen-cloud" and args[1] in ("on", "off"):
        write(screen_cloud=args[1] == "on"); restart()
        return emit(ok=True, say="Personal details are taken out before anything goes to the cloud." if args[1] == "on" else
                    "Questions go to the cloud as they are. Passwords, keys and card numbers are still taken out.")
    if cmd == "new-shape" and not args:   # a copy of the template in the user's shapes folder, picked, and opened to edit; nothing is overwritten
        os.makedirs(settings.SHAPE_DIR, exist_ok=True)
        name = next(n for n in (f"My shape {i}" if i > 1 else "My shape" for i in range(1, 1000)) if not os.path.exists(os.path.join(settings.SHAPE_DIR, n + ".qml")))
        target = os.path.join(settings.SHAPE_DIR, name + ".qml")
        shutil.copyfile(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pill", "shapes", "Template.qml"), target)
        write(shape=name)
        if not os.environ.get("ASST_NO_RESTART"):
            subprocess.Popen(["xdg-open", target], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        return emit(ok=True, say=f"Made {name}.qml in your shapes folder and picked it. Change the drawing at the bottom of the file; the panel follows when you save.")
    if cmd == "set" and len(args) == 2 and args[0] == "shape":   # the pill watches the file: no restart
        if args[1] not in settings.SHAPES and args[1] not in settings.own_shapes():
            return emit(ok=False, say="There is no shape by that name.")
        write(shape=args[1]); return emit(ok=True, say=f"Answers are drawn as {settings.SHAPES.get(args[1], args[1])}.")
    if cmd == "set" and len(args) == 2 and args[0] == "motion":
        if args[1] not in settings.MOTIONS:
            return emit(ok=False, say="That isn't one of the choices.")
        write(motion=args[1]); return emit(ok=True, say=f"Answers come and go with {settings.MOTIONS[args[1]]}.")
    if cmd == "set" and len(args) == 2 and args[0] == "telugu" and args[1] in ("on", "off"):
        write(telugu=args[1] == "on"); restart()
        return emit(ok=True, say="It answers in Telugu when you speak Telugu." if args[1] == "on" else "It answers in English, also when you speak Telugu.")
    if cmd == "set" and len(args) == 2 and args[0] == "speak-up" and args[1] in ("on", "off"):
        write(speak_up=args[1] == "on")   # read for each thing it might say, so no restart
        return emit(ok=True, say="It may speak up on its own." if args[1] == "on" else "It won't speak up on its own; you'll still get notifications.")
    if cmd == "set" and len(args) == 2 and args[0] == "per-hour":
        if not (re.fullmatch(r"[0-9]{1,2}", args[1]) and int(args[1]) <= 20):
            return emit(ok=False, say="That is a number from 0 to 20.")
        write(per_hour=int(args[1]))
        return emit(ok=True, say=f"At most {int(args[1])} agent news an hour said aloud; the rest go in the summary.")
    if cmd == "set" and len(args) == 3 and args[0] == "feature":
        f, value = args[1], args[2]
        if f not in features.IDS or value not in ("on", "off"):
            return emit(ok=False, say="That isn't a feature, or on or off.")
        chosen = settings.load()["features"]
        chosen[f] = value == "on"
        write(features={k: v for k, v in chosen.items() if v is False}); restart()   # only what is off is kept: a new feature starts on
        return emit(ok=True, say=f"{features.LABEL[f]}: {value}.")
    if cmd == "use-voice" and 2 <= len(args) <= 6:
        voice, t = args[0], tuning(args[1:])
        if voice not in voices():
            return emit(ok=False, say="There's no such voice.")
        if isinstance(t, str):
            return emit(ok=False, say=t)
        p, v, b, m, lang = t
        write(voice=voice, pitch=p, speed=v, blend=b, blend_mix=m, language=lang); restart()
        return emit(ok=True, say=f"The voice is now {voice_label(voice)}" + (f" with {round(m * 100)}% {voice_label(b)}" if b else "") + f", {pitch_words(p)}, speed {v:g}, in {speech.LANGUAGES[lang]}.")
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
    if cmd == "hear" and 1 <= len(args) <= 6:
        if args[0] not in voices():
            return emit(ok=False, say="There's no such voice.")
        if isinstance(t := tuning(args[1:]), str):
            return emit(ok=False, say=t)
        p, v, b, m, lang = t
        from kokoro_onnx import Kokoro
        tts = Kokoro(settings.voice_file("kokoro-v1.0.int8.onnx", ROOT), settings.voice_file("voices-v1.0.bin", ROOT))
        audio, rate = speech.make(tts, SAMPLE[lang], speech.style(tts, args[0], b, m), lang, semitones=p, speed=v)
        subprocess.run(["pw-play", "--raw", "--rate", str(rate), "--channels", "1", "--format", "f32", "-"], input=audio.astype("float32").tobytes())
        return emit(ok=True, say="")
    emit(ok=False, say="Unknown settings command."); return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]) or 0)
