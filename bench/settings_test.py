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
check("model: an option is not a name", run("set", "model", "--help")[-1]["ok"], False)
check("model: a path is not a name", run("set", "model", "/tmp/x")[-1]["ok"], False)
check("pull: an option is not a name", run("pull", "-x")[-1]["ok"], False)
check("unknown command", run("format", "disk")[-1]["ok"], False)
check("too many words", run("set", "research", "local", "extra")[-1]["ok"], False)
open(os.path.join(home, ".config/omarchy-assistant/settings.json"), "w").write('{"model": "mine", "extra": 1}')
run("set", "research", "off")
check("other settings are kept", saved(), {"model": "mine", "extra": 1, "research": "off"})
voices = os.path.join(env["XDG_DATA_HOME"], "omarchy-assistant/voice/voices-v1.0.bin")
if os.path.exists(voices) and not os.environ.get("ASST_CI"):
    check("voice: a real one is saved", (run("set", "voice", "bf_emma")[-1]["ok"], saved().get("voice")), (True, "bf_emma"))
print(f"{passed}/{total}")
sys.exit(passed != total)
