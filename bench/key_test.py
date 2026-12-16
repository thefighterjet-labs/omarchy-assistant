"""Holding, tapping and re-pressing the voice key. No real microphone, speaker or model: stand-ins that behave like them.   python bench/key_test.py"""
import json, os, random, subprocess, sys, tempfile, threading, time, wave
os.environ["XDG_RUNTIME_DIR"] = tempfile.mkdtemp(); os.environ["ASST_MEMORY_DIR"] = tempfile.mkdtemp(); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np  # noqa: E402
from asst import daemon as D, mic  # noqa: E402
os.makedirs(D.RUN, exist_ok=True); D.LOG = os.path.join(D.RUN, "turns.jsonl"); ok = bad = 0; recs, states, refused = [], [], []
REC = "import sys,time,wave\nw=wave.open(sys.argv[1],'wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000)\nimport signal\nsignal.signal(signal.SIGTERM,lambda *a:(w.close(),sys.exit()))\nwhile 1: w.writeframes(b'\\x00\\x20'*800);time.sleep(.05)"


def record(path):
    time.sleep(random.uniform(0.02, 0.12))  # finding the headphones takes a moment
    recs.append(subprocess.Popen([sys.executable, "-c", REC, path])); return recs[-1]


def check(name, good, more=""):
    global ok, bad
    ok += bool(good); bad += not good; print("PASS" if good else "FAIL", name, "" if good else more)


mic.record, mic.pick = record, lambda *a: "headset"
real = D.Assistant.set_state
D.Assistant.set_state = lambda self, s, *a: (real(self, s, *a), states.append(json.load(open(D.STATE))["state"] if os.path.exists(D.STATE) else None))[0]
pill = lambda: json.load(open(D.STATE))["state"]; alive = lambda: sum(r.poll() is None for r in recs)


class Voice:
    def create(self, text, **k):
        time.sleep(0.02); return np.zeros(24000), 24000


def new(think=0.2, long=False):
    a = D.Assistant.__new__(D.Assistant); a.wav = os.path.join(D.RUN, "ptt.wav"); a.speak_lock = threading.Lock(); a.jobs = []; a.tts = Voice(); a.voice = "am_michael"; a.said = []; a.key = threading.Lock(); a.mine = threading.local(); a.transcribe = lambda p: "x"; a.gate = type("Gate", (), {"refuse": lambda g: refused.append(1)})()

    def handle(audio, t0, timing, heard, th):
        n = a.mine.turn; time.sleep(think); a.set_state("thinking"); a.speak(f"Answer {n}. " * (40 if long else 3), t0, timing); a.said.append((n, not timing.get("interrupted"))); return timing
    a.handle = handle; a.set_state("idle"); return a


go = lambda f, *x: (t := threading.Thread(target=f, args=x, daemon=True), t.start())[0]
D.subprocess = type("S", (), {**{k: getattr(subprocess, k) for k in ("PIPE", "TimeoutExpired", "run", "DEVNULL")}, "Popen": staticmethod(lambda argv, **k: subprocess.Popen([sys.executable, "-c", "import sys,time\nwhile sys.stdin.buffer.read(96000): time.sleep(1)"], **k))})

a = new(); go(a.ptt_down); time.sleep(0.5); check("held: listening", pill() == "listening", pill()); time.sleep(0.5); t = go(a.ptt_up); time.sleep(0.2); check("let go: thinking, microphone off", (pill(), alive()) == ("thinking", 0), (pill(), alive()))
time.sleep(1); check("then speaking", pill() == "speaking", pill()); t.join(15); check("then idle, answered", (pill(), a.said) == ("idle", [(1, True)]), (pill(), a.said))
a = new(); go(a.ptt_down); time.sleep(0.9); go(a.ptt_up); time.sleep(0.9); was = pill(); t0 = time.time(); go(a.ptt_down); time.sleep(0.35)
check("pressed while it talks: it stops and listens", (was, pill(), a.saying) == ("speaking", "listening", None), (was, pill(), a.saying)); time.sleep(1.5); check("and keeps showing listening", pill() == "listening", pill()); t = go(a.ptt_up); t.join(15); check("the new request is answered", a.said == [(1, False), (2, True)] and pill() == "idle", (a.said, pill()))
a = new(1.0); go(a.ptt_down); time.sleep(0.9); go(a.ptt_up); time.sleep(0.4); go(a.ptt_down); time.sleep(1.5); check("pressed while it thinks: the old answer doesn't talk over you", pill() == "listening" and a.said == [(1, False)], (pill(), a.said)); go(a.ptt_up).join(15); check("only the new one is spoken", a.said[-1] == (2, True), a.said)
a = new(); ts = []
for _ in range(12):
    ts.append(go(a.ptt_down)); time.sleep(random.uniform(0.01, 0.08)); ts.append(go(a.ptt_up)); time.sleep(random.uniform(0.05, 0.3))
t0 = time.time(); [t.join(10) for t in ts]; check("12 quick taps: silent, microphone off, idle", (alive(), pill(), a.said) == (0, "idle", []) and time.time() - t0 < 2, (alive(), pill(), a.said, time.time() - t0))
go(a.ptt_down); time.sleep(0.9); check("and the next real press listens", pill() == "listening", pill()); go(a.ptt_up).join(15); check("and is answered", len(a.said) == 1 and a.said[0][1], a.said)
a = new(); a.ptt_up(); a.ptt_down(); check("release arriving before the press: microphone stays off", alive() == 0 and not a.rec)
a = new(); a.ptt_down(); a.ptt_down(); time.sleep(0.1); check("two presses without a release: one recording", alive() == 1, alive()); a.ptt_up(); check("and it ends", alive() == 0, alive())
D.MAX_REC_S = 1; a = new(); go(a.ptt_down); time.sleep(1.6); check("a release that never comes: the limit ends it", alive() == 0 and not a.rec, alive()); time.sleep(5)
D.MAX_REC_S = 120; a = new(); go(a.ptt_down); time.sleep(0.4); said = []; t = go(a.speak, "Reminder.", time.perf_counter(), timing := {"input": "reminder"}); time.sleep(0.6); check("a reminder waits while the key is held", pill() == "listening" and "total_ms" not in timing, (pill(), timing)); go(a.ptt_up).join(15); t.join(10); check("and is spoken afterwards", "total_ms" in timing and not timing.get("interrupted"), timing)
# Esc Esc: every Esc on the desktop reaches the assistant; only two close together, while it is busy, stop it
a = new(); check("one Esc: nothing", a.esc() == "once"); time.sleep(0.1); check("two Esc while idle: nothing", (a.esc(), pill()) == ("idle", "idle"))
a = new(long=True); go(a.ptt_down); time.sleep(0.9); t = go(a.ptt_up); time.sleep(1.1); was = pill(); a.esc(); time.sleep(0.8); a.esc(); time.sleep(0.2)
check("Esc, then Esc too late: it keeps talking", (was, pill()) == ("speaking", "speaking"), (was, pill())); refused.clear(); time.sleep(0.8)
r = (a.esc(), time.sleep(0.1), a.esc())[2]; t.join(10); time.sleep(0.2)
check("Esc Esc while it talks: silent and idle at once", (r, pill(), a.said, a.saying) == ("stopped", "idle", [(1, False)], None), (r, pill(), a.said))
check("and a question on the pill would be answered No", refused == [1], refused)
a = new(1.5); go(a.ptt_down); time.sleep(0.9); go(a.ptt_up); time.sleep(0.4); was = pill(); a.esc(); r = a.esc(); time.sleep(2.5)
check("Esc Esc while it thinks: the answer is never spoken", (was, r, pill(), a.said) == ("thinking", "stopped", "idle", [(1, False)]), (was, r, pill(), a.said))
a = new(); go(a.ptt_down); time.sleep(0.8); a.esc(); r = a.esc(); time.sleep(0.1)
check("Esc Esc while the key is held: microphone off, idle", (r, alive(), a.rec, pill()) == ("stopped", 0, None, "idle"), (r, alive(), a.rec, pill()))
go(a.ptt_up).join(5); time.sleep(0.3); check("and letting go afterwards sends nothing", (a.said, pill()) == ([], "idle"), (a.said, pill()))
check("a third Esc right after starts a new pair", (a.esc(), a.esc(), a.esc()) == ("once", "idle", "once"))
mic.pick = lambda *a: "bluez_input.x"; REC = REC.replace("while 1:", "t=time.time()\nwhile 1:").replace("b'\\x00\\x20'*800", "(b'\\x00\\x20' if time.time()-t>1.2 else b'\\0\\0')*800")
a = new(); go(a.ptt_down); time.sleep(0.8); early = pill(); time.sleep(1); check("Bluetooth: wait while there is only silence, then listening", (early, pill()) == ("starting", "listening"), (early, pill())); go(a.ptt_up).join(15)
a = new(); n = len(states); go(a.ptt_down); time.sleep(0.7); t = go(a.ptt_up); time.sleep(0.15); t.join(15); check("let go before it was on: never listening afterwards", "listening" not in states[n:] and pill() == "idle", states[n:])
time.sleep(0.3); check("nothing left recording", alive() == 0, alive()); print(f"{ok}/{ok + bad}"); [r.kill() for r in recs if r.poll() is None]; sys.stdout.flush(); os._exit(bool(bad))
