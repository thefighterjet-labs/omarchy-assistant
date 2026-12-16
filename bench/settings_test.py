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
voices = os.path.join(env["XDG_DATA_HOME"], "omarchy-assistant/voice/voices-v1.0.bin")
if os.path.exists(voices) and not os.environ.get("ASST_CI"):
    check("voice: a real one is saved", (run("set", "voice", "bf_emma")[-1]["ok"], saved().get("voice")), (True, "bf_emma"))
    check("use-voice: voice and pitch saved together", (run("use-voice", "af_heart", "-2")[-1]["ok"], saved().get("voice"), saved().get("pitch")), (True, "af_heart", -2.0))
    check("show: tells the panel the pitch and its range", {k: run("show")[-1][k] for k in ("pitch", "pitchMax")}, {"pitch": -2.0, "pitchMax": 4.0})
print(f"{passed}/{total}")
sys.exit(passed != total)
