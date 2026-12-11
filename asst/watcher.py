"""Tells the user when a coding agent in Herdr finishes, needs them or fails. Herdr's own events, no model and no polling: it costs nothing.
Only words made here are spoken: the agent's name, its folder and what happened, never what it wrote."""
import json, os, re, shutil, subprocess, threading, time
from asst import mic

LONG = 30      # seconds: a shorter piece of work finishing is no news
SETTLE = 4     # it may go on by itself
from asst.settings import STATE  # noqa: E402
SETTING = os.path.join(STATE, "agent-news.json")
NAMES = {"claude-code": "Claude", "codex": "Codex", "pi": "Pi", "agy": "Antigravity", "antigravity": "Antigravity"}
NEEDS = {"permission": "needs your permission", "question": "has a question for you", "auth": "needs you to sign in"}
LAST = {}      # the agent last told about, for "what does it say?"


def is_on():
    try:
        return json.load(open(SETTING))["on"]
    except (OSError, ValueError, KeyError):
        return True


def switch(on):
    with open(SETTING + ".tmp", "w") as f:
        json.dump({"on": on}, f)
    os.replace(SETTING + ".tmp", SETTING); return is_on() is on


def calm():
    """May it speak? Not into a call or a dictation, and not with Do Not Disturb on."""
    try:
        real = {s["index"] for s in mic._list("sources") if not s.get("monitor_source") and s.get("properties", {}).get("device.class") != "monitor"}
        if any(o.get("source") in real for o in mic._list("source-outputs")):
            return False
        return subprocess.run(["omarchy", "shell", "notifications", "isDnd"], capture_output=True, text=True, timeout=4).stdout.strip() != "on"
    except Exception:
        return False


class Agents:
    """What every terminal is doing, from Herdr's events."""
    def __init__(self):
        self.t = {}

    def feed(self, d):
        if rows := d.get("terminals") or (d.get("params") or {}).get("terminals"):   # how things are now: no news in it
            old, self.t = self.t, {}
            for r in rows:
                s = (r.get("status") or {}).get("state")
                self.t[r["address"]] = {**r, "began": (r.get("status_ms") or 0) / 1000 if s == "working" else None, "news": old.get(r["address"], {}).get("news")}
            return
        p = d.get("params") or {}; kind, data, a = p.get("type"), p.get("data") or {}, p.get("terminal")
        if kind == "created":
            self.t[data["address"]] = {**data, "began": None, "news": None}
        elif kind == "removed":
            self.t.pop(a, None)
        elif a in self.t:
            t = self.t[a]
            if kind == "status":
                self.status(t, data.get("status"), (data.get("status_ms") or time.time() * 1000) / 1000)
            elif kind == "finished":
                t["state"] = "finished"
                if t["news"] and t["news"][0] != "stopped":   # closed by the user
                    t["news"] = None
            elif kind in ("labels", "turn"):
                t.update(data if kind == "labels" else {"turn": data.get("turn", t.get("turn"))})

    def status(self, t, s, at):
        before, word = (t.get("status") or {}).get("state"), (s or {}).get("state")
        if s:
            t["app"] = s.get("app") or t.get("app")
        t["status"] = s
        if word == "working":
            t["began"], t["news"] = t["began"] or at, None
        elif word == "blocked":
            if before != "blocked":
                t["news"] = ("blocked", s.get("kind"), at)
        elif word == "error":
            t["began"], t["news"] = None, ("error", None, at)
        elif word in ("done", "idle"):
            if t["began"] and before in ("working", "blocked"):
                t["news"] = ("finished", None, at) if before == "working" and at - t["began"] >= LONG else None
            t["began"] = None
        elif before == "working":   # gone in the middle of its work
            t["began"], t["news"] = None, ("stopped", None, at)

    def due(self, now):
        """[(address, words, title)] that can be told now. Also if the user is at that agent: they want to hear it every time."""
        out = []
        for a, t in self.t.items():
            if not t["news"] or now - t["news"][2] < SETTLE:
                continue
            (what, kind, _), t["news"] = t["news"], None
            if t.get("parent") or not t.get("app") and not (t.get("status") or {}).get("app"):
                continue
            app = t.get("app") or t["status"]["app"]; where = t.get("name") or os.path.basename(str(t.get("cwd") or "").rstrip("/"))
            clean = lambda s: " ".join(re.sub(r"[\W_]+", " ", str(s)).split())[:40]
            who = NAMES.get(app, clean(app)) + (f" in {clean(where)}" if clean(where) else "")
            out.append((a, f"{who} " + {"finished": "is finished", "error": "stopped with an error", "stopped": "stopped in the middle of its work", "blocked": NEEDS.get(kind, "is waiting for you")}[what] + ".",
                        re.sub(r"[\x00-\x1f<>&]", " ", str(t.get("title") or ""))[:100]))
        return out


def recent(minutes=5):
    return LAST.get("address") if time.time() - LAST.get("t", 0) < minutes * 60 else None


def tell(news, say):
    if not news or not is_on():
        return
    LAST.update(address=news[-1][0], t=time.time())
    for _, words, title in news:
        subprocess.run(["notify-send", "-a", "Assistant", "--", words.rstrip("."), title], timeout=10)
    say(" ".join(w for _, w, _ in news[:3]) + (f" And {len(news) - 3} more." if len(news) > 3 else ""))
    print(f"agent news: {len(news)}", flush=True)


def watch(say):
    agents, lock = Agents(), threading.Lock()

    def teller():
        while True:
            time.sleep(1)
            try:
                with lock:
                    news = agents.due(time.time())
                tell(news, say)
            except Exception as e:
                print(f"agent news failed: {type(e).__name__}", flush=True)
    threading.Thread(target=teller, daemon=True).start()
    while True:
        try:
            p = subprocess.Popen([shutil.which("hc") or os.path.expanduser("~/.local/bin/hc"), "events", "--json"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, text=True)
            for l in p.stdout:
                with lock:
                    agents.feed(json.loads(l))
            p.wait()
        except Exception as e:
            print(f"watching agents failed: {type(e).__name__}", flush=True)
        time.sleep(10)   # Herdr isn't running, or was updated
