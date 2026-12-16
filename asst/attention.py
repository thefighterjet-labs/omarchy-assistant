"""Whether something the assistant wants to say on its own is said now, later, or kept for a summary. Every such thing is also a
notification. The rules are here and nowhere else; decide() is pure, so it is tested by table.

Kinds: "reminder" (set by the user for a time), "research" (a job the user asked for), "agent" (news of a coding agent,
nobody asked: the only kind limited per hour), and "summary" (what was kept, said in one go).

Nothing that is worth saying is lost: without headphones, with Do Not Disturb on, over the hourly limit, or after waiting too
long for a good moment, it is kept, and said as one summary at the next moment it may speak."""
import json, os, subprocess, time

KINDS = {"reminder": 600, "research": 1800, "agent": 300, "summary": float("inf")}   # how long it waits for a good moment before it is kept for the summary
ASKED = ("reminder", "research", "summary")                                          # these don't use up the hourly allowance for agent news
STILL_S = 3          # the keyboard and mouse must have been still this long: it doesn't talk over someone working
LOG = None           # set by the daemon: every decision, with its reason, for "why did you say that?"
KEPT = None          # set by the daemon: what is kept for the summary, so a restart doesn't lose it
SHOWN = 6            # a summary says this many, then how many more there are


def decide(kind, ctx, cfg, spoken, now):
    """("speak" | "wait" | "keep" | "skip", reason).
    ctx: busy, active, headphones, call, dnd, fullscreen. spoken: times of earlier agent news said."""
    if not cfg["speak_up"]:
        return "skip", "speaking up is switched off"
    if not ctx["headphones"]:
        return "keep", "no headphones on"
    if ctx["dnd"]:
        return "keep", "Do Not Disturb is on"
    if ctx["busy"]:
        return "wait", "you are talking to me"
    if ctx["call"]:
        return "wait", "a microphone is in use (a call or dictation)"
    if ctx["fullscreen"] and kind != "reminder":
        return "wait", "something is full screen"
    if ctx["active"]:
        return "wait", "you are typing or using the mouse"
    if kind not in ASKED and sum(now - t < 3600 for t in spoken) >= cfg["per_hour"]:
        return "keep", f"already {cfg['per_hour']} this hour"
    return "speak", "nothing in the way"


def summary(kept):
    """One thing to say for everything kept, oldest first."""
    texts = [k["text"].strip() for k in kept]
    if len(texts) == 1:
        return "While you were away: " + texts[0]
    more = f" And {len(texts) - SHOWN} more, in your notifications." if len(texts) > SHOWN else ""
    return f"While you were away, {len(texts)} things. " + " ".join(t if t.endswith((".", "!", "?")) else t + "." for t in texts[:SHOWN]) + more


def context(busy, active):
    """What decide() needs, read now. Anything that can't be read counts as the cautious answer."""
    from asst import mic
    out = {"busy": busy, "active": active, "headphones": False, "call": True, "dnd": True, "fullscreen": False}
    try:
        out["headphones"] = mic.pick() is not None
    except Exception:
        pass
    try:
        real = {s["index"] for s in mic._list("sources") if not s.get("monitor_source") and s.get("properties", {}).get("device.class") != "monitor"}
        out["call"] = any(o.get("source") in real for o in mic._list("source-outputs"))
    except Exception:
        pass
    try:
        out["dnd"] = subprocess.run(["omarchy", "shell", "notifications", "isDnd"], capture_output=True, text=True, timeout=4).stdout.strip() == "on"
    except Exception:
        pass
    try:
        out["fullscreen"] = bool(json.loads(subprocess.run(["hyprctl", "activewindow", "-j"], capture_output=True, text=True, timeout=4).stdout or "{}").get("fullscreen"))
    except Exception:
        pass
    return out


def log(kind, text, verdict, reason):
    if LOG:
        with open(LOG, "a") as f:
            f.write(json.dumps({"t": time.time(), "kind": kind, "text": text[:200], "verdict": verdict, "why": reason}) + "\n")


class Attention:
    def __init__(self, cfg_load, busy, say, look=context, sleep=time.sleep, clock=time.time):
        """say(kind, text, timing) speaks; busy() is True while the user talks to the assistant. The pill tells still() about the keyboard and mouse."""
        self.cfg, self.busy, self.say, self.look, self.sleep, self.clock = cfg_load, busy, say, look, sleep, clock
        self.spoken, self.moved, self.reports = [], 0.0, 0
        self.kept = self.load()

    def input(self, active):
        """From the pill: the keyboard or mouse was used (True), or has been still for a while (False)."""
        self.moved = self.clock() if active else 0.0
        self.reports += 1

    def active(self):
        return self.moved > 0 and self.clock() - self.moved < 900   # a pill that stops reporting can't hold it quiet for ever

    def load(self):
        try:
            return [k for k in json.load(open(KEPT)) if isinstance(k, dict) and isinstance(k.get("text"), str)] if KEPT else []
        except (OSError, ValueError, TypeError):
            return []

    def keep(self, kind, text):
        self.kept.append({"kind": kind, "text": text, "t": self.clock()})
        if KEPT:
            with open(KEPT + ".tmp", "w") as f:
                json.dump(self.kept, f)
            os.replace(KEPT + ".tmp", KEPT)

    def announce(self, kind, text, timing=None):
        """Blocks until the thing is said, kept for the summary, or not wanted."""
        born = self.clock()
        while True:
            now = self.clock()
            verdict, why = decide(kind, self.look(self.busy(), self.active()), self.cfg(), self.spoken, now)
            if verdict == "wait" and now - born < KINDS[kind]:
                self.sleep(2); continue
            if verdict == "wait":
                verdict, why = "keep", f"no good moment for a while: {why}"
            log(kind, text, verdict, why)
            if verdict == "keep":
                self.keep(kind, text)
            if verdict == "speak":
                if kind == "agent":
                    self.spoken = [t for t in self.spoken if now - t < 3600] + [now]
                self.say(kind, text, timing or {})
            return verdict, why

    def summarise(self):
        """Run now and then: says what was kept, in one go, once it may speak. True if it did."""
        if not self.kept:
            return False
        kept = list(self.kept)
        verdict, why = decide("summary", self.look(self.busy(), self.active()), self.cfg(), self.spoken, self.clock())
        if verdict != "speak":
            return False
        log("summary", f"{len(kept)} kept", verdict, why)
        self.kept = self.kept[len(kept):]
        if KEPT:
            with open(KEPT + ".tmp", "w") as f:
                json.dump(self.kept, f)
            os.replace(KEPT + ".tmp", KEPT)
        self.say("summary", summary(kept), {})
        return True
