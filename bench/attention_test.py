"""Speaking up on its own: the rules as a table, and waiting with a fake clock. No sound, model or desktop needed."""
import os, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from asst import attention as A  # noqa: E402

passed = total = 0


def check(name, got, want):
    global passed, total
    total += 1; passed += got == want
    print(("ok   " if got == want else "FAIL ") + name + ("" if got == want else f": got {got!r}, want {want!r}"))


CFG = {"speak_up": True, "quiet_from": 22, "quiet_to": 8, "per_hour": 3}
FREE = {"busy": False, "headphones": True, "call": False, "dnd": False, "fullscreen": False, "hour": 14}
NOW = 100000.0
rows = [
    ("free: agent news is said", "agent", {}, {}, [], "speak"),
    ("free: a reminder is said", "reminder", {}, {}, [], "speak"),
    ("switched off: nothing", "reminder", {}, {"speak_up": False}, [], "skip"),
    ("no headphones: nothing, not even a reminder", "reminder", {"headphones": False}, {}, [], "skip"),
    ("Do Not Disturb: nothing", "agent", {"dnd": True}, {}, [], "skip"),
    ("quiet hours, late: agent news not said", "agent", {"hour": 23}, {}, [], "skip"),
    ("quiet hours, early: research not said", "research", {"hour": 7}, {}, [], "skip"),
    ("quiet hours end at 8", "agent", {"hour": 8}, {}, [], "speak"),
    ("quiet hours: a reminder still is", "reminder", {"hour": 2}, {}, [], "speak"),
    ("quiet 9 to 17, same day: 12 is quiet", "agent", {"hour": 12}, {"quiet_from": 9, "quiet_to": 17}, [], "skip"),
    ("quiet 9 to 17: 18 is not", "agent", {"hour": 18}, {"quiet_from": 9, "quiet_to": 17}, [], "speak"),
    ("the same hour twice: no quiet hours", "agent", {"hour": 3}, {"quiet_from": 5, "quiet_to": 5}, [], "speak"),
    ("talking to it: wait", "reminder", {"busy": True}, {}, [], "wait"),
    ("in a call or dictating: wait", "agent", {"call": True}, {}, [], "wait"),
    ("full screen: agent news waits", "agent", {"fullscreen": True}, {}, [], "wait"),
    ("full screen: research waits", "research", {"fullscreen": True}, {}, [], "wait"),
    ("full screen: a reminder is said", "reminder", {"fullscreen": True}, {}, [], "speak"),
    ("3 agent news this hour: the 4th is not said", "agent", {}, {}, [NOW - 100, NOW - 200, NOW - 300], "skip"),
    ("3, one over an hour ago: said", "agent", {}, {}, [NOW - 100, NOW - 200, NOW - 4000], "speak"),
    ("3 this hour: research the user asked for is still said", "research", {}, {}, [NOW - 1, NOW - 2, NOW - 3], "speak"),
    ("per hour 0: agent news never said", "agent", {}, {"per_hour": 0}, [], "skip"),
]
for name, kind, ctx, cfg, spoken, want in rows:
    check(name, A.decide(kind, {**FREE, **ctx}, {**CFG, **cfg}, spoken, NOW)[0], want)
check("every decision has a reason", all(A.decide(k, {**FREE, **c}, {**CFG, **g}, s, NOW)[1] for _, k, c, g, s, _ in rows), True)
check("hour(): only 0 to 23 whole numbers", [A.hour(v) for v in (0, 23, 24, -1, 7.5, "7", True)], [0, 23, None, None, None, None, None])


class Clock:
    def __init__(self):
        self.t = NOW

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += s


def run(kind, contexts, cfg=None):
    """contexts: what the desktop looks like at each check, the last one repeating."""
    clock, said, seen = Clock(), [], [0]

    def look(busy):
        i = min(seen[0], len(contexts) - 1); seen[0] += 1
        return {**FREE, **contexts[i]}
    a = A.Attention(lambda: {**CFG, **(cfg or {})}, lambda: False, lambda k, t, tm: said.append((k, t)), look=look, sleep=clock.sleep, clock=clock)
    return a, said, clock


A.LOG = os.path.join(tempfile.mkdtemp(), "attention.jsonl")
a, said, clock = run("agent", [{"busy": True}, {"busy": True}, {}])
check("waits while busy, then says it", (a.announce("agent", "Claude finished.")[0], said, clock() - NOW), ("speak", [("agent", "Claude finished.")], 4))
a, said, clock = run("agent", [{"fullscreen": True}])
verdict, why = a.announce("agent", "Codex needs you.")
check("full screen for longer than 5 minutes: given up, not said", (verdict, said, why.startswith("too old")), ("skip", [], True))
a, said, clock = run("reminder", [{"call": True}] * 100 + [{}])
check("a reminder waits out a 3-minute call, then is said", (a.announce("reminder", "Stand up.")[0], len(said)), ("speak", 1))
a, said, clock = run("agent", [{}])
for i in range(5):
    a.announce("agent", f"news {i}")
check("5 agent news at once: 3 said", len(said), 3)
clock.t += 3601
check("an hour later: said again", a.announce("agent", "news 6")[0], "speak")
lines = open(A.LOG).read().splitlines()
check("every decision is logged with its reason", len(lines) >= 9 and all('"why"' in l for l in lines), True)

print(f"\n{passed}/{total} passed")
sys.exit(passed != total)
