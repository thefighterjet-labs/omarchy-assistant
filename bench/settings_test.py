"""The settings command checks every value and writes only the settings file. No model and no running assistant needed."""
import json, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
home = tempfile.mkdtemp(); env = {**os.environ, "HOME": home, "ASST_NO_RESTART": "1",
                                  "XDG_DATA_HOME": os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")}
passed = total = 0


def run(*args):
    out = subprocess.run([sys.executable, "-m", "asst.settings_cli", *args], cwd=ROOT, env=env, capture_output=True, text=True).stdout
    return [json.loads(l) for l in out.splitlines() if l.strip()]


def check(name, got, want):
    global passed, total
    total += 1; passed += got == want
    print(("ok   " if got == want else "FAIL ") + name + ("" if got == want else f": got {got!r}, want {want!r}"))


def saved():
    try:
        return json.load(open(os.path.join(home, ".config/omarchy-assistant/settings.json")))
    except OSError:
        return {}


check("research: a choice is saved", run("set", "research", "local")[-1]["ok"], True)
check("research: written to the settings file", saved().get("research"), "local")
check("research: anything else is refused", run("set", "research", "rm -rf ~")[-1]["ok"], False)
check("research: the file is unchanged", saved().get("research"), "local")
check("news: off", run("set", "news", "off")[-1]["ok"], True)
check("news: the assistant's own switch file", json.load(open(os.path.join(home, ".local/state/omarchy-assistant/agent-news.json"))), {"on": False})
check("news: only on or off", run("set", "news", "maybe")[-1]["ok"], False)
check("voice: unknown is refused", run("set", "voice", "../../etc/passwd")[-1]["ok"], False)
check("pitch: a step is saved", (run("set", "pitch", "2")[-1]["ok"], saved().get("pitch")), (True, 2.0))
check("pitch: half steps are fine", run("set", "pitch", "-1.5")[-1]["ok"], True)
for bad in ("5", "-4.5", "1.3", "nan", "inf", "--help", "2; rm -rf ~"):
    check(f"pitch: {bad!r} is refused", run("set", "pitch", bad)[-1]["ok"], False)
check("pitch: refusals leave the file alone", saved().get("pitch"), -1.5)
check("use-voice: a bad pitch is refused", run("use-voice", "am_michael", "9")[-1]["ok"], False)
check("use-voice: an unknown voice is refused", run("use-voice", "../x", "0")[-1]["ok"], False)
check("hear: a bad pitch is refused", run("hear", "am_michael", "x")[-1]["ok"], False)
open(os.path.join(home, ".config/omarchy-assistant/settings.json"), "w").write('{"pitch": "loud"}')
env2 = {**env}
load = subprocess.run([sys.executable, "-c", "from asst import settings; print(settings.get('pitch'))"], cwd=ROOT, env=env2, capture_output=True, text=True).stdout.strip()
check("load: a bad pitch in the file falls back to normal", load, "0.0")
open(os.path.join(home, ".config/omarchy-assistant/settings.json"), "w").write('{}')
check("model: an option is not a name", run("set", "model", "--help")[-1]["ok"], False)
check("model: a path is not a name", run("set", "model", "/tmp/x")[-1]["ok"], False)
check("pull: an option is not a name", run("pull", "-x")[-1]["ok"], False)
check("unknown command", run("format", "disk")[-1]["ok"], False)
check("too many words", run("set", "research", "local", "extra")[-1]["ok"], False)
open(os.path.join(home, ".config/omarchy-assistant/settings.json"), "w").write('{"model": "mine", "extra": 1}')
run("set", "research", "off")
check("other settings are kept", saved(), {"model": "mine", "extra": 1, "research": "off"})
open(os.path.join(home, ".config/omarchy-assistant/settings.json"), "w").write('{"model": "mine"}')
check("feature: off is saved", (run("set", "feature", "gmail", "off")[-1]["ok"], saved().get("features")), (True, {"gmail": False}))
check("feature: a second one keeps the first", (run("set", "feature", "music", "off")[-1]["ok"], saved().get("features")), (True, {"gmail": False, "music": False}))
check("feature: on again leaves only what is off", (run("set", "feature", "gmail", "on")[-1]["ok"], saved().get("features")), (True, {"music": False}))
for bad in (("shell", "off"), ("gmail", "maybe"), ("--help", "on"), ("gmail", "on; rm -rf ~")):
    check(f"feature: {bad!r} is refused", run("set", "feature", *bad)[-1]["ok"], False)
check("feature: refusals leave the file alone", saved(), {"model": "mine", "features": {"music": False}})
shown = {f["id"]: f["on"] for f in run("show")[-1]["features"]}
check("show: every feature, with music off", (len(shown), shown["music"], shown["gmail"]), (20, False, True))
check("speed: saved", (run("set", "speed", "1.2")[-1]["ok"], saved().get("speed")), (True, 1.2))
check("language: saved", (run("set", "language", "es")[-1]["ok"], saved().get("language")), (True, "es"))
for what, bad in (("speed", "1.25"), ("speed", "3"), ("speed", "--x"), ("language", "ja"), ("language", "../en"), ("language", "en-us; rm")):
    check(f"{what}: {bad!r} is refused", run("set", what, bad)[-1]["ok"], False)
check("speed and language: refusals leave the file alone", (saved().get("speed"), saved().get("language")), (1.2, "es"))
check("use-voice: a blend amount over 0.9 is refused", run("use-voice", "am_michael", "0", "1", "bf_emma", "1")[-1]["ok"], False)
check("use-voice: a blend without an amount is refused", run("use-voice", "am_michael", "0", "1", "bf_emma")[-1]["ok"], False)
check("use-voice: an unknown language is refused", run("use-voice", "am_michael", "0", "1", "-", "0", "klingon")[-1]["ok"], False)
check("use-voice: too many words", run("use-voice", "am_michael", "0", "1", "-", "0", "es", "x")[-1]["ok"], False)
check("speak-up: off saved", (run("set", "speak-up", "off")[-1]["ok"], saved().get("speak_up")), (True, False))
check("per-hour: saved", (run("set", "per-hour", "5")[-1]["ok"], saved().get("per_hour")), (True, 5))
for bad in (("speak-up", "maybe"), ("quiet", "23", "7"), ("per-hour", "²"), ("per-hour", "21"), ("per-hour", "-3"), ("per-hour", "3; rm")):
    check(f"speaking up: {bad!r} is refused", run("set", *bad)[-1]["ok"], False)
check("speaking up: refusals leave the file alone", (saved().get("per_hour"), saved().get("speak_up"), "quiet_from" in saved()), (5, False, False))
shown = run("show")[-1]
check("show: the speaking-up settings, no quiet hours", (shown["speakUp"], shown["perHour"], "quietFrom" in shown), (False, 5, False))
open(os.path.join(home, ".config/omarchy-assistant/settings.json"), "w").write('{"speak_up": "no", "per_hour": true}')
load = subprocess.run([sys.executable, "-c", "from asst import settings; c = settings.load(); print(c['speak_up'], c['per_hour'])"], cwd=ROOT, env=env, capture_output=True, text=True).stdout.strip()
check("load: bad speaking-up values fall back", load, "True 3")
check("telugu: off saved", (run("set", "telugu", "off")[-1]["ok"], saved().get("telugu")), (True, False))
check("telugu: only on or off", run("set", "telugu", "yes")[-1]["ok"], False)
check("show: the Telugu setting and whether the voice is there", (run("show")[-1]["telugu"], type(run("show")[-1]["teluguVoice"])), (False, bool))
voices = os.path.join(env["XDG_DATA_HOME"], "omarchy-assistant/voice/voices-v1.0.bin")
if os.path.exists(voices) and not os.environ.get("ASST_CI"):
    check("voice: a real one is saved", (run("set", "voice", "bf_emma")[-1]["ok"], saved().get("voice")), (True, "bf_emma"))
    run("use-voice", "ef_dora", "1", "1.1", "bm_george", "0.3", "fr-fr")
    check("use-voice: voice, tuning, blend and language saved together", {k: saved().get(k) for k in ("voice", "pitch", "speed", "blend", "blend_mix", "language")},
          {"voice": "ef_dora", "pitch": 1.0, "speed": 1.1, "blend": "bm_george", "blend_mix": 0.3, "language": "fr-fr"})
    run("use-voice", "ef_dora", "0", "1", "-", "0")
    check("use-voice: no blend clears it", (saved().get("blend"), saved().get("blend_mix")), ("", 0.0))
    shown = run("show")[-1]
    check("show: all 54 voices, the language's own first", (len(shown["voices"]), shown["voices"][0]["lang"]), (54, "fr-fr"))
    check("use-voice: a blend with an unknown voice is refused", run("use-voice", "am_michael", "0", "1", "xx_nobody", "0.3")[-1]["ok"], False)
    check("use-voice: voice and pitch saved together", (run("use-voice", "af_heart", "-2")[-1]["ok"], saved().get("voice"), saved().get("pitch")), (True, "af_heart", -2.0))
    check("show: tells the panel the pitch and its range", {k: run("show")[-1][k] for k in ("pitch", "pitchMax")}, {"pitch": -2.0, "pitchMax": 4.0})

# Shapes and motions: built-in shapes, the user's own from their folder, nothing else
sk = os.path.join(home, ".config/omarchy-assistant/shapes")
check("shape: a built-in one is saved", (run("set", "shape", "notch")[-1]["ok"], saved().get("shape")), (True, "notch"))
for bad in ("nope", "../../x", "/etc/passwd", "--help", "Template"):
    check(f"shape: {bad!r} is refused", run("set", "shape", bad)[-1]["ok"], False)
check("shape: refusals leave the file alone", saved().get("shape"), "notch")
check("motion: a choice is saved", (run("set", "motion", "slide")[-1]["ok"], saved().get("motion")), (True, "slide"))
check("motion: anything else is refused", (run("set", "motion", "spin")[-1]["ok"], saved().get("motion")), (False, "slide"))
made = run("new-shape")[-1]
check("new-shape: makes a copy of the template and picks it", (made["ok"], saved().get("shape"), os.path.exists(os.path.join(sk, "My shape.qml"))), (True, "My shape", True))
check("new-shape: the copy is the template", open(os.path.join(sk, "My shape.qml")).read(), open(os.path.join(ROOT, "pill/shapes/Template.qml")).read())
open(os.path.join(sk, "My shape.qml"), "a").write("// mine\n")
run("new-shape")
check("new-shape: never overwrites, the next is numbered", (saved().get("shape"), open(os.path.join(sk, "My shape.qml")).read().endswith("// mine\n")), ("My shape 2", True))
open(os.path.join(sk, "bad name!.qml"), "w").write("x"); open(os.path.join(sk, "liquid.qml"), "w").write("x"); open(os.path.join(sk, "notes.txt"), "w").write("x")
shown = run("show")[-1]
check("show: built-in shapes, then the user's own", [(k["value"], k["own"]) for k in shown["shapes"]],
      [("liquid", False), ("omarchy", False), ("card", False), ("notch", False), ("glow", False), ("My shape", True), ("My shape 2", True)])
check("show: the motions", [m["value"] for m in shown["motions"]], ["fade", "slide", "pop"])
check("show: the shape and motion in use", (shown["shape"], shown["motion"]), ("My shape 2", "slide"))
check("shape: an own one is saved", (run("set", "shape", "My shape")[-1]["ok"], saved().get("shape")), (True, "My shape"))
os.rename(os.path.join(sk, "My shape.qml"), os.path.join(sk, "gone.qml.bak"))
check("load: a shape whose file is gone falls back to Liquid", run("show")[-1]["shape"], "liquid")
open(os.path.join(home, ".config/omarchy-assistant/settings.json"), "w").write('{"motion": "spin"}')
check("load: an unknown motion falls back to Fade", run("show")[-1]["motion"], "fade")
print(f"{passed}/{total}")
sys.exit(passed != total)
