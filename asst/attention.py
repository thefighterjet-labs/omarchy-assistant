"""Whether something the assistant wants to say on its own is said now, later or not at all. Every such thing is also a
notification, so not saying it loses nothing. The rules are here and nowhere else; decide() is pure, so it is tested by table.

Kinds: "reminder" (set by the user for a time), "research" (a job the user asked for), "agent" (news of a coding agent,
nobody asked: the only kind limited per hour)."""
import json, os, subprocess, time

KINDS = {"reminder": 600, "research": 1800, "agent": 300}   # seconds it may wait before it is no longer worth saying
ASKED = ("reminder", "research")                            # the user asked for these, so they don't use up the hourly allowance
LOG = None   # set by the daemon: every decision, with its reason, for "why did you say that?"


def hour(value):
    """An hour of the day, 0 to 23, or None."""
    return value if isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 23 else None


def quiet(cfg, now_hour):
    start, end = cfg["quiet_from"], cfg["quiet_to"]
    if start == end:   # the same hour twice: no quiet hours
        return False
    return start <= now_hour < end if start < end else now_hour >= start or now_hour < end


def decide(kind, ctx, cfg, spoken, now):
    """("speak" | "wait" | "skip", reason). ctx: busy, headphones, call, dnd, fullscreen, hour. spoken: times of earlier agent news said."""
    if not cfg["speak_up"]:
        return "skip", "speaking up is switched off"
    if not ctx["headphones"]:
        return "skip", "no headphones on"
    if ctx["dnd"]:
        return "skip", "Do Not Disturb is on"
    if quiet(cfg, ctx["hour"]) and kind != "reminder":
        return "skip", "quiet hours"
    if ctx["busy"]:
        return "wait", "you are talking to me"
    if ctx["call"]:
        return "wait", "a microphone is in use (a call or dictation)"
    if ctx["fullscreen"] and kind != "reminder":
        return "wait", "something is full screen"
    if kind not in ASKED and sum(now - t < 3600 for t in spoken) >= cfg["per_hour"]:
        return "skip", f"already {cfg['per_hour']} this hour"
    return "speak", "nothing in the way"


def context(busy):
    """What decide() needs, read now. Anything that can't be read counts as the cautious answer."""
    from asst import mic
    out = {"busy": busy, "hour": time.localtime().tm_hour, "headphones": False, "call": True, "dnd": True, "fullscreen": False}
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
    """Holds the hourly count; announce() blocks until the thing is said, given up, or too old."""
    def __init__(self, cfg_load, busy, say, look=context, sleep=time.sleep, clock=time.time):
        """say(kind, text, timing) speaks; busy() is True while the user talks to the assistant."""
        self.cfg, self.busy, self.say, self.look, self.sleep, self.clock = cfg_load, busy, say, look, sleep, clock
        self.spoken = []

    def announce(self, kind, text, timing=None):
        born = self.clock()
        while True:
            now = self.clock()
            verdict, why = decide(kind, self.look(self.busy()), self.cfg(), self.spoken, now)
            if verdict == "wait" and now - born < KINDS[kind]:
                self.sleep(2); continue
            if verdict == "wait":
                verdict, why = "skip", f"too old: waited because {why}"
            log(kind, text, verdict, why)
            if verdict == "speak":
                if kind not in ASKED:
                    self.spoken = [t for t in self.spoken if now - t < 3600] + [now]
                self.say(kind, text, timing or {})
            return verdict, why
