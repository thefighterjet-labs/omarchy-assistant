"""Speaking up on its own: the rules as a table, waiting with a fake clock, and what is kept for the summary.
No sound, model or desktop needed."""
import json, os, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from asst import attention as A  # noqa: E402

passed = total = 0


def check(name, got, want):
    global passed, total
    total += 1; passed += got == want
    print(("ok   " if got == want else "FAIL ") + name + ("" if got == want else f": got {got!r}, want {want!r}"))


CFG = {"speak_up": True, "per_hour": 3}
FREE = {"busy": False, "active": False, "headphones": True, "call": False, "dnd": False, "fullscreen": False}
NOW = 100000.0
rows = [
    ("free: agent news is said", "agent", {}, {}, [], "speak"),
    ("free: finished research is said", "research", {}, {}, [], "speak"),
    ("free: a reminder is said", "reminder", {}, {}, [], "speak"),
    ("switched off: nothing", "reminder", {}, {"speak_up": False}, [], "skip"),
    ("no headphones: kept for the summary", "research", {"headphones": False}, {}, [], "keep"),
    ("no headphones: a reminder too", "reminder", {"headphones": False}, {}, [], "keep"),
    ("Do Not Disturb: kept", "agent", {"dnd": True}, {}, [], "keep"),
    ("talking to it: wait", "research", {"busy": True}, {}, [], "wait"),
    ("typing or using the mouse: wait", "research", {"active": True}, {}, [], "wait"),
    ("typing: a reminder waits too", "reminder", {"active": True}, {}, [], "wait"),
    ("in a call or dictating: wait", "agent", {"call": True}, {}, [], "wait"),
    ("full screen: research waits", "research", {"fullscreen": True}, {}, [], "wait"),
    ("full screen: a reminder is said", "reminder", {"fullscreen": True}, {}, [], "speak"),
    ("3 agent news this hour: the 4th is kept", "agent", {}, {}, [NOW - 100, NOW - 200, NOW - 300], "keep"),
    ("3, one over an hour ago: said", "agent", {}, {}, [NOW - 100, NOW - 200, NOW - 4000], "speak"),
    ("3 this hour: research is still said", "research", {}, {}, [NOW - 1, NOW - 2, NOW - 3], "speak"),
    ("3 this hour: a summary is still said", "summary", {}, {}, [NOW - 1, NOW - 2, NOW - 3], "speak"),
    ("a summary waits for a pause too", "summary", {"active": True}, {}, [], "wait"),
    ("a summary needs headphones", "summary", {"headphones": False}, {}, [], "keep"),
]
for name, kind, ctx, cfg, spoken, want in rows:
    check(name, A.decide(kind, {**FREE, **ctx}, {**CFG, **cfg}, spoken, NOW)[0], want)
check("every decision has a reason", all(A.decide(k, {**FREE, **c}, {**CFG, **g}, s, NOW)[1] for _, k, c, g, s, _ in rows), True)
check("summary of one", A.summary([{"text": "Reminder: stand up."}]), "While you were away: Reminder: stand up.")
check("summary of three", A.summary([{"text": "Reminder: stand up."}, {"text": "Claude finished"}, {"text": "Your research is ready."}]),
      "While you were away, 3 things. Reminder: stand up. Claude finished. Your research is ready.")
eight = A.summary([{"text": f"Thing {i}."} for i in range(8)])
check("summary of eight: six said, the rest counted", (eight.count("Thing"), eight.endswith("And 2 more, in your notifications.")), (6, True))


class Clock:
    def __init__(self):
        self.t = NOW

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += s


def make(contexts, cfg=None):
    """contexts: what the desktop looks like at each check, the last one repeating."""
    clock, said, seen = Clock(), [], [0]

    def look(busy, active):
        i = min(seen[0], len(contexts) - 1); seen[0] += 1
        return {**FREE, "active": active, **contexts[i]}
    a = A.Attention(lambda: {**CFG, **(cfg or {})}, lambda: False, lambda k, t, tm: said.append((k, t)), look=look, sleep=clock.sleep, clock=clock)
    return a, said, clock


d = tempfile.mkdtemp(); A.LOG = os.path.join(d, "attention.jsonl"); A.KEPT = os.path.join(d, "kept.json")
a, said, clock = make([{"busy": True}, {"busy": True}, {}])
check("waits while busy, then says it", (a.announce("research", "Your research is ready.")[0], said, clock() - NOW), ("speak", [("research", "Your research is ready.")], 4))
a, said, clock = make([{"active": True}] * 3 + [{}])
check("waits for a pause in typing, then says it", (a.announce("research", "Done.")[0], len(said)), ("speak", 1))
a, said, clock = make([{}])
a.input(True); check("the pill says typing: active", a.active(), True)
a.input(False); check("the pill says still: not active", a.active(), False)
a.input(True); clock.t += 901; check("a pill that stopped reporting can't hold it quiet for ever", a.active(), False)

a, said, clock = make([{"fullscreen": True}])
verdict, why = a.announce("agent", "Codex needs you.")
check("full screen past 5 minutes: kept, not lost", (verdict, said, why.startswith("no good moment"), [k["text"] for k in a.kept]), ("keep", [], True, ["Codex needs you."]))

os.remove(A.KEPT)   # a fresh start for this case
a, said, clock = make([{"headphones": False}])
a.announce("reminder", "Reminder: stand up."); a.announce("research", "Your research is ready."); a.announce("agent", "Claude finished.")
check("no headphones: three kept, nothing said", (len(a.kept), said), (3, []))
check("and the summary waits for headphones", a.summarise(), False)
check("kept on disk, so a restart keeps them", [k["text"] for k in json.load(open(A.KEPT))], ["Reminder: stand up.", "Your research is ready.", "Claude finished."])
b, said2, _ = make([{}])
check("a restarted assistant has them", len(b.kept), 3)
check("headphones on: one summary", (b.summarise(), said2), (True, [("summary", "While you were away, 3 things. Reminder: stand up. Your research is ready. Claude finished.")]))
check("and they are gone", (b.kept, json.load(open(A.KEPT)), b.summarise()), ([], [], False))

a, said, clock = make([{}])
for i in range(5):
    a.announce("agent", f"news {i}")
check("5 agent news at once: 3 said, 2 kept", (len(said), [k["text"] for k in a.kept]), (3, ["news 3", "news 4"]))
check("the kept ones come in the summary", (a.summarise(), said[-1][0]), (True, "summary"))
clock.t += 3601
check("an hour later: said again", a.announce("agent", "news 6")[0], "speak")
a, said, clock = make([{}], {"speak_up": False})
check("switched off: not said and not kept", (a.announce("research", "x")[0], a.kept, said), ("skip", [], []))
lines = open(A.LOG).read().splitlines()
check("every decision is logged with its reason", len(lines) >= 15 and all('"why"' in l for l in lines), True)

print(f"\n{passed}/{total} passed")
sys.exit(passed != total)
