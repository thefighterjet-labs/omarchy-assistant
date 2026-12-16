"""Feature switches: every tool belongs to one feature, and a switched-off feature is neither offered to the model nor run."""
import json, os, re, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from asst import features  # noqa: E402
from asst.tools import SCHEMAS, TIER  # noqa: E402

passed = total = 0


def check(name, got, want):
    global passed, total
    total += 1; passed += got == want
    print(("ok   " if got == want else "FAIL ") + name + ("" if got == want else f": got {got!r}, want {want!r}"))


offered = {s["function"]["name"] for s in SCHEMAS}
check("every tool the model is offered has a feature", sorted(offered - set(features.OWNER)), [])
check("every tool that can run has a feature", sorted(set(TIER) - set(features.OWNER)), [])
check("no feature names a tool that doesn't exist", sorted(set(features.OWNER) - offered - set(TIER)), [])
check("feature ids are unique", len(features.IDS), len(set(features.IDS)))
check("every feature is in a group the panel shows", sorted({f[1] for f in features.FEATURES} - set(features.GROUPS)), [])
qml_groups = re.search(r"groups: \[(.*?)\]", open(os.path.join(ROOT, "pill/SettingsCard.qml")).read())[1]
check("the panel shows the same groups, in order", re.findall(r'"(\w+)"', qml_groups), list(features.GROUPS))
words = json.load(open(os.path.join(ROOT, "pill/i18n/en.json")))
check("every group has a heading in the words", [g for g in features.GROUPS if "group" + g[0].upper() + g[1:] not in words], [])

check("all on by default", len(features.schemas(SCHEMAS, {})), len(SCHEMAS))
off = {"gmail": False, "music": False}
names = {s["function"]["name"] for s in features.schemas(SCHEMAS, off)}
check("off: Gmail's tool is not offered", "read_email" in names, False)
check("off: both music tools are not offered", names & {"play_song", "media_control"}, set())
check("off: the rest are still offered", len(names), len(SCHEMAS) - 3)
check("allowed: an off tool", features.allowed("read_email", off), False)
check("allowed: an on tool", features.allowed("weather", off), True)
check("allowed: a made-up tool", features.allowed("run_shell", {}), False)
check("why_off names the feature", features.why_off("play_song"), "Music is switched off in the assistant's settings.")
check("clean: keeps only known features with true or false", features.clean({"gmail": False, "music": "no", "shell": False, "weather": True}), {"gmail": False, "weather": True})
check("clean: anything but an object is nothing", (features.clean([1]), features.clean("off"), features.clean(None)), ({}, {}, {}))

# settings.load reads them from the file; a bad file leaves everything on
home = tempfile.mkdtemp(); env = {**os.environ, "HOME": home}
os.makedirs(os.path.join(home, ".config/omarchy-assistant"))
cfg = os.path.join(home, ".config/omarchy-assistant/settings.json")
load = lambda: subprocess.run([sys.executable, "-c", "import json; from asst import settings; print(json.dumps(settings.get('features')))"], cwd=ROOT, env=env, capture_output=True, text=True).stdout.strip()
open(cfg, "w").write('{"features": {"gmail": false, "screen": "off", "x": false}}')
check("load: only true or false for a known feature is kept", load(), '{"gmail": false}')
open(cfg, "w").write('{"features": "none"}')
check("load: a broken value means all on", load(), "{}")

# the daemon: what is off is left out of the tools and refused if called anyway. Needs its Python packages (not in CI).
open(cfg, "w").write('{"features": {"gmail": false, "notes": false}}')
probe = ("import json; from asst import daemon as d\n"
         "names = {s['function']['name'] for s in d.OFFERED}\n"
         "class A: pass\n"
         "said, result = d.Assistant._act(A(), 'read_email', {'how': 'tell'}, 'any mail?', {})\n"
         "said2, _ = d.Assistant._act(A(), 'add_todo', {'text': 'x'}, 'add x', {})\n"
         "print(json.dumps({'offered': sorted(names & {'read_email', 'add_todo', 'weather'}), 'said': said, 'said2': said2, 'result': result, 'off': d.OFF}))")
p = subprocess.run([sys.executable, "-c", probe], cwd=ROOT, env={**env, "ASST_TEST": "1"}, capture_output=True, text=True)
if p.returncode == 0:
    r = json.loads(p.stdout.strip().splitlines()[-1])
    check("daemon: off tools are not offered", r["offered"], ["weather"])
    check("daemon: a call anyway is refused, in words", (r["said"], r["result"]), ("Gmail is switched off in the assistant's settings.", {}))
    check("daemon: the same for to-dos", r["said2"], "Notes and to-dos is switched off in the assistant's settings.")
    check("daemon: the model is told what is off", r["off"], ["Notes and to-dos", "Gmail"])
else:
    print("skip daemon checks: " + (p.stderr.strip().splitlines() or ["?"])[-1][:120])

print(f"\n{passed}/{total} passed")
sys.exit(passed != total)
