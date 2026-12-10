"""News about coding agents: made-up events, then Herdr's real ones from a pretend agent. No sound, no notification.   python bench/watcher_test.py"""
import os, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from asst import watcher as W  # noqa: E402
ok = bad = 0; T = 1_000_000.0


def check(name, got, want):
    global ok, bad
    good = got == want; ok += good; bad += not good; print("PASS" if good else "FAIL", name, "" if good else (got, want))


def play(steps, looking=False, seen=0, later=10, **extra):
    """steps: (seconds, state or None, kind). Returns the words that would be said."""
    a = W.Agents(); a.feed({"terminals": [{"address": "t1", "cwd": "/home/u/Projects/my-shop", "labels": {"herdr.seen": str(seen)}, "turn": 5, "status": {"state": "idle", "app": "claude-code"}, "status_ms": 0, "title": "x", **extra}]})
    n, out, end = 5, [], steps[-1][0] + later; was = "idle"; todo = list(steps)
    for s in range(int(end) + 1):
        while todo and todo[0][0] <= s:
            at, state, kind = (*todo.pop(0), None)[:3]
            if state == "exit":
                a.feed({"params": {"type": "status", "terminal": "t1", "data": {"status": None, "status_ms": (T + at) * 1000}}}); a.feed({"params": {"type": "finished", "terminal": "t1", "data": {}}}); continue
            a.feed({"params": {"type": "status", "terminal": "t1", "data": {"status": {"state": state, "app": "claude-code", "kind": kind}, "status_ms": (T + at) * 1000}}})
            if was == "working" and state != "working":
                n += 1; a.feed({"params": {"type": "turn", "terminal": "t1", "data": {"state": state, "turn": n}}})
            was = state
        out += [w for _, w, _ in a.due(T + s, lambda: looking)]
    return out


DONE = ["Claude in my shop is finished."]
check("long work finishes", play([(0, "working"), (60, "done")]), DONE)
check("told once, also when it turns idle", play([(0, "working"), (60, "done"), (70, "idle")]), DONE)
check("short work is no news", play([(0, "working"), (12, "done")]), [])
check("goes on by itself at once", play([(0, "working"), (60, "done"), (62, "working"), (64, "working")]), [])
check("needs permission, also early", play([(0, "working"), (5, "blocked", "permission")]), ["Claude in my shop needs your permission."])
check("a question", play([(0, "working"), (5, "blocked", "question")]), ["Claude in my shop has a question for you."])
check("answered quickly: silent", play([(0, "working"), (5, "blocked", "permission"), (7, "working")]), [])
check("permission, then finished", play([(0, "working"), (5, "blocked", "permission"), (15, "working"), (50, "done")]), ["Claude in my shop needs your permission.", *DONE])
check("an error", play([(0, "working"), (5, "error")]), ["Claude in my shop stopped with an error."])
check("crashes while working", play([(0, "working"), (5, "exit")]), ["Claude in my shop stopped in the middle of its work."])
check("finished and closed by the user", play([(0, "working"), (60, "done"), (62, "exit")]), [])
check("the user is looking at it", play([(0, "working"), (60, "done")], looking=True, seen=6), [])
check("Herdr is open, but on another agent", play([(0, "working"), (60, "done")], looking=True, seen=5), DONE)
check("its tab is open, but another window is in use", play([(0, "working"), (60, "done")], looking=False, seen=6), DONE)
check("a helper of another agent", play([(0, "working"), (60, "done")], parent="t9"), [])
check("odd names are only words", play([(0, "working"), (60, "done")], name="a;b <b>$(x)</b>"), ["Claude in a b b x b is finished."])
W.SETTING = os.path.join(tempfile.mkdtemp(), "n.json"); check("on at first, off, on again", (W.is_on(), W.switch(False), W.is_on(), W.switch(True), W.is_on()), (True, True, False, True, True))

sh = os.path.join(tempfile.mkdtemp(), "pretend.sh")
with open(sh, "w") as f:
    f.write('r() { printf \'\\033]7501;%s\\033\\\\\' "$1"; }\nsleep 1; r "state=working:app=codex"; sleep 2; r "state=blocked:app=codex:kind=permission"; sleep 3; r "state=working:app=codex"; sleep 3; r "state=done:app=codex"; sleep 5\n')
W.LONG, W.SETTLE, W.looking, said = 4, 1, lambda: False, []; feed = W.Agents.feed


def mine(self, d):  # it was started from here, so it counts as a helper; and the user's own agents are left out
    feed(self, d)
    for a in list(self.t):
        self.t[a]["parent"] = None if self.t[a].get("name") == "pretend-agent" else "x"


W.Agents.feed = mine; W.tell = lambda news, say: said.extend(w for _, w, _ in news); import threading  # noqa: E401, E402
threading.Thread(target=W.watch, args=(None,), daemon=True).start(); time.sleep(1.5)
subprocess.run([os.path.expanduser("~/.local/bin/hc"), "run", "--bg", "--no-notify", "--rm", "--name", "pretend-agent", "--", "sh", sh], stdout=subprocess.DEVNULL); time.sleep(14)
check("Herdr's real events", said, ["Codex in pretend agent needs your permission.", "Codex in pretend agent is finished."])
print(f"{ok}/{ok + bad}"); sys.stdout.flush(); os._exit(bool(bad))
