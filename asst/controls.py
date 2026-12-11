"""Sound, screen, media keys and settings. Volume, brightness and media run without a Yes, so their limits live here, not in the prompt.

The service's sandbox has no system bus and no devices. The few commands that need them run outside it through the user's systemd,
with a fixed program and separate arguments: no shell, and nothing the model wrote is ever the program."""
import difflib, json, re, subprocess, time

MAX = {"volume": 80, "brightness": 80}   # percent: the assistant never turns these up past here
MIN = {"volume": 0, "brightness": 10}    # a black screen can't be turned back up by looking at it
STEP = 10
OUTSIDE = {"omarchy", "nvidia-smi", "xdg-open", "cliamp"}


def run(argv, timeout=10):
    p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
    if p.returncode != 0:
        raise RuntimeError(f"{argv[0]} failed: {(p.stderr or p.stdout).strip()[-160:]}")
    return p.stdout.strip()


def outside(argv, timeout=25):
    if argv[0] not in OUTSIDE:
        raise PermissionError(f"{argv[0]} may not run outside the sandbox")
    return run(["systemd-run", "--user", "--pipe", "--wait", "--collect", "--quiet", "--", *argv], timeout)


def launch(*argv):
    """Start something that stays open, outside the sandbox, as its own service; its arguments never pass through a shell."""
    if argv[0] not in OUTSIDE:
        raise PermissionError(f"{argv[0]} may not run outside the sandbox")
    run(["systemd-run", "--user", "--collect", "--quiet", "-p", "KillMode=process", "--", *argv])


def closest(want, names):
    """The name the user most likely said, or None. Speech turns "WH-1000XM5" into "wh 1000 xm 5"."""
    flat = lambda s: re.sub(r"[^a-z0-9]", "", str(s).lower()); w = flat(want)
    if not w:
        return None
    for test in (lambda n: n == w, lambda n: w in n, lambda n: len(n) > 2 and n in w):
        if hit := [x for x in names if test(flat(x))]:
            return hit[0]
    near = difflib.get_close_matches(w, [flat(n) for n in names], 1, 0.7)
    return next((n for n in names if near and flat(n) == near[0]), None)


# ---- volume and brightness -------------------------------------------------
def target(what, now, change, percent=None):
    """The level to go to. Up never ends above MAX; a level the user set higher by hand is left alone; down always works."""
    n = None if percent is None else abs(int(percent))
    want = now + (n or STEP) if change == "up" else now - (n or STEP) if change == "down" else n
    if want is None:
        raise ValueError(f"What should I set the {what} to?")
    return max(now, min(want, MAX[what])) if want > now else min(now, max(want, MIN[what]))


def volume():
    sink = run(["omarchy", "audio", "output", "sink"])
    level = max(map(int, re.findall(r"(\d+)%", run(["pactl", "get-sink-volume", sink]))))
    return sink, level, run(["env", "LC_ALL=C", "pactl", "get-sink-mute", sink]).endswith("yes")


def brightness():
    return int(outside(["omarchy", "brightness", "display"]))


def adjust(a):
    what, change = a.get("what"), a.get("change")
    if change in ("half", "full"):
        a = {**a, "percent": {"half": 50, "full": 100}[change]}; change = "set"
    if what not in MAX or change not in ("up", "down", "set", "mute", "unmute"):
        raise ValueError("Should I change the volume or the brightness?")
    if change in ("mute", "unmute"):
        sink, level, _ = volume(); run(["pactl", "set-sink-mute", sink, str(int(change == "mute"))])
        return {"what": "volume", "muted": volume()[2], "now": level}
    now = volume()[1] if what == "volume" else brightness(); to = target(what, now, change, a.get("percent"))
    if to != now:
        if what == "volume":
            run(["omarchy", "audio", "output", "volume", f"{to - now:+d}"])  # keeps left/right balance and shows the level on screen
        else:
            outside(["omarchy", "brightness", "display", f"{to}%"])
    asked = now + abs(int(a.get("percent") or STEP)) if change == "up" else int(a.get("percent") or 0) if change == "set" else 0
    return {"what": what, "before": now, "now": volume()[1] if what == "volume" else brightness(), "capped": asked > MAX[what] and to < asked}


def said_adjust(r, a):
    what, now = r["what"], r["now"]
    if "muted" in r:
        return "Muted." if r["muted"] else f"Sound is back on, at {now} percent."
    if r["capped"] and now == r["before"]:
        return f"The {what} is already at {now} percent. I can't go above {MAX[what]}."
    return f"{what.capitalize()} is at {now} percent" + (", the highest I'm allowed to go." if r["capped"] else ".")


# ---- whatever is playing (MPRIS) -------------------------------------------
MP = "org.mpris.MediaPlayer2"


def _prop(player, name):
    return json.loads(run(["busctl", "--user", "--json=short", "--timeout=2", "get-property", player, "/org/mpris/MediaPlayer2", f"{MP}.Player", name]))["data"]


def players():
    """[(bus name, status)], playing ones first."""
    out = []
    for b in json.loads(run(["busctl", "--user", "--json=short", "list"])):
        if b["name"].startswith(MP + "."):
            try:
                out.append((b["name"], _prop(b["name"], "PlaybackStatus")))
            except Exception:
                pass
    return sorted(out, key=lambda p: ("Playing", "Paused").index(p[1]) if p[1] in ("Playing", "Paused") else 2)


def now():
    """One line for the model, so that "stop" or "who sings this" make sense. Never the title: that is text from another app."""
    try:
        status = (players() or [("", "")])[0][1]
    except Exception:
        return ""
    return {"Playing": " Music or a video is playing on this computer right now, so a bare 'stop', 'next' or 'who is this' is about that: media_control.",
            "Paused": " Music or a video is paused on this computer; 'keep playing' or 'continue' is about that: media_control."}.get(status, "")


def playing(player):
    m = _prop(player, "Metadata"); get = lambda k: (m.get(k) or {}).get("data") or ""
    by = get("xesam:artist"); by = ", ".join(by) if isinstance(by, list) else by
    return str(get("xesam:title"))[:100], str(by)[:80]


def press(player, method):
    run(["busctl", "--user", "--timeout=3", "call", player, "/org/mpris/MediaPlayer2", f"{MP}.Player", method])


def media(a):
    do = a.get("action"); ps = players()
    if do not in ("play", "pause", "next", "previous", "what"):
        raise ValueError("Should I play, pause or skip?")
    if not ps:
        raise ValueError("Nothing is open that plays music or video. Tell me a song and I'll play it")
    if do != "what":
        method = {"play": "Play", "pause": "Pause", "next": "Next", "previous": "Previous"}[do]
        for p, _ in [p for p in ps if p[1] == "Playing"] if do == "pause" else ps[:1]:
            press(p, method)
        from asst.keep import KEEP
        KEEP.want(None if do == "pause" else ps[0][0])   # a Bluetooth headset pauses everything once more in a few seconds
        time.sleep(0.6 if do in ("next", "previous") else 0.25)
    now = players(); title, by = playing(now[0][0]) if now else ("", "")
    return {"action": do, "status": now[0][1] if now else "Stopped", "title": title, "by": by}


def notifications(a):
    """Omarchy's notification centre. Only the number is read: what notifications say comes from other apps."""
    count = lambda: int(run(["omarchy", "shell", "notifications", "count"]) or 0)
    do, n = a.get("do") if a.get("do") in ("show", "count", "clear") else "show", count()
    if do == "show":
        run(["omarchy", "shell", "notifications", "showHistory"])
    if do == "clear":
        run(["omarchy", "shell", "notifications", "dismissAll"])
        return {"do": do, "count": n, "left": count()}
    return {"do": do, "count": n}


def said_notifications(r, a):
    n = r["count"]; many = f"{n} notification{'' if n == 1 else 's'}"
    if r["do"] == "clear":
        return "There were no notifications to clear." if not n else f"Cleared {many}." if not r["left"] else f"{r['left']} of {many} are still there."
    if r["do"] == "count":
        return "You have no notifications." if not n else f"You have {many}."
    return "Here are your notifications." if n else "Here's the notification list. It's empty."


def said_media(r, a):
    what = r["title"] and r["title"] + (f" by {r['by']}" if r["by"] else ""); on = r["status"] == "Playing"
    if r["action"] == "pause":
        return "Paused." if not on else "I couldn't pause it."
    if r["action"] == "what":
        return (f"This is {what}." if on else f"{what} is paused.") if what else "Something is playing, but it doesn't say what." if on else "Nothing is playing."
    return (f"Playing {what}." if what else "Playing.") if on else "I pressed it, but nothing is playing."


# ---- settings: each one asks first, and the pill shows the exact device, network or theme ----------
ONOFF = {"agent_news": "telling you about your coding agents", "wifi": "Wi-Fi", "bluetooth": "Bluetooth", "night_light": "night light", "do_not_disturb": "do not disturb", "stay_awake": "stay awake", "screen_recording": "screen recording"}
NAMED = ("wifi_network", "connect_device", "disconnect_device", "sound_output", "theme")


def sinks():
    return {s["description"]: (s["properties"]["object.id"], s["name"]) for s in json.loads(run(["pactl", "-f", "json", "list", "sinks"]))}


def prepare(name, a):
    s, v = a.get("setting"), str(a.get("value") or "").strip()
    if s in ONOFF:
        if v.lower() not in ("on", "off"):
            raise ValueError(f"Should I turn {ONOFF[s]} on or off?")
        warn = " (you'll be offline)" if s == "wifi" and v.lower() == "off" else " (headphones, mouse and keyboard on Bluetooth stop)" if s == "bluetooth" and v.lower() == "off" else ""
        if s == "screen_recording":
            if recording() is (v.lower() == "on"):
                raise ValueError("The screen is already being recorded" if v.lower() == "on" else "Nothing is being recorded")
            return {"setting": s, "value": v.lower(), "_show": "Record the whole screen, with the computer's sound but not the microphone" if v.lower() == "on" else "Stop recording the screen"}
        return {"setting": s, "value": v.lower(), "_show": f"Turn {ONOFF[s]} {v.lower()}{warn}"}
    if s == "wifi_network":
        known = {n["ssid"]: n["ssid"] for n in json.loads(outside(["omarchy", "network", "wifi", "list", "--known", "--json"]))}
        none = "I only know the Wi-Fi networks saved on this computer, and that isn't one. Join it once from the Wi-Fi menu"
    elif s in ("connect_device", "disconnect_device"):
        known = {d["label"]: d["address"] for d in json.loads(outside(["omarchy", "bluetooth", "list", "--paired", "--json"]))}
        if len(known) == 1 and not closest(v, known):
            v = next(iter(known))  # "my headphones" with one paired device; the pill names it
        none = "I can't find that among your paired Bluetooth devices. Pair it once from the Bluetooth menu"
    elif s == "sound_output":
        if v.lower() in ("", "on", "off", "mute", "unmute"):
            raise ValueError("Should I mute the sound or turn it back on?")
        known = sinks(); none = "I can't find that sound output. There is " + " and ".join(known)
        if not closest(v, known) and len(known) == 2:
            current = run(["omarchy", "audio", "output", "sink"]); v = next(k for k, x in known.items() if x[1] != current)
    elif s == "theme":
        known = {t: t for t in run(["omarchy", "theme", "list"]).splitlines() if t}; none = "I can't find that theme. Some you have are " + ", ".join(list(known)[:4])
    else:
        raise ValueError("I can't change that setting")
    hit = closest(v, known)
    if not hit:
        raise ValueError(none)
    verb = {"wifi_network": "Connect to Wi-Fi", "connect_device": "Connect", "disconnect_device": "Disconnect", "sound_output": "Play sound through", "theme": "Change the theme to"}[s]
    return {"setting": s, "value": hit, "id": known[hit], "_show": f"{verb} {hit}"}


def recording():
    """Asked outside the sandbox, which hides the recorder from us."""
    return subprocess.run(["systemd-run", "--user", "--pipe", "--wait", "--collect", "--quiet", "--", "omarchy", "capture", "screenrecording", "--status"], capture_output=True, timeout=8).returncode == 0


def change(a):
    """Runs what prepare() worked out, then looks whether it really happened."""
    s, v, x = a["setting"], a["value"], a.get("id"); on = v == "on"
    if s == "wifi":
        outside(["omarchy", "network", "wifi", v]); ok = json.loads(outside(["omarchy", "network", "wifi", "status", "--json"]))["radio"] == v
    elif s == "bluetooth":
        outside(["omarchy", "bluetooth", v]); ok = json.loads(outside(["omarchy", "bluetooth", "status", "--json"]))["powered"] is on
    elif s == "night_light":
        run(["omarchy", "shell", "nightlight", "enable" if on else "disable"]); time.sleep(1.5)
        ok = json.loads(run(["omarchy", "toggle", "nightlight", "--status"]))["enabled"] is on
    elif s == "do_not_disturb":
        run(["omarchy", "shell", "notifications", "setDnd", "true" if on else "false"]); ok = run(["omarchy", "shell", "notifications", "isDnd"]) == v
    elif s == "agent_news":
        from asst import watcher
        ok = watcher.switch(on)
    elif s == "stay_awake":
        outside(["omarchy", "toggle", "idle", "stay-awake" if on else "allow-idle"]); ok = json.loads(outside(["omarchy", "toggle", "idle", "status"]))["enabled"] is on
    elif s == "screen_recording":
        time.sleep(0.6 * on)  # the question on the pill closes first
        launch("omarchy", "capture", "screenrecording", *(["--fullscreen", "--with-desktop-audio"] if on else ["--stop-recording"])); end = time.time() + 12
        while recording() is not on and time.time() < end:
            time.sleep(0.3)
        ok = recording() is on
    elif s == "wifi_network":
        outside(["omarchy", "network", "wifi", "connect", x], 45); ok = json.loads(outside(["omarchy", "network", "wifi", "status", "--json"])).get("ssid") == x
    elif s in ("connect_device", "disconnect_device"):
        outside(["omarchy", "bluetooth", s.removesuffix("_device"), x], 40)
        ok = any(d["address"] == x for d in json.loads(outside(["omarchy", "bluetooth", "list", "--connected", "--json"]))) is (s == "connect_device")
    elif s == "sound_output":
        run(["omarchy", "audio", "output", "set", "default", *x]); time.sleep(0.3); _, level, _ = volume()
        if level > MAX["volume"]:  # never a sudden full-volume surprise on another speaker
            run(["omarchy", "audio", "output", "volume", f"{MAX['volume'] - level:+d}"])
        ok = run(["pactl", "get-default-sink"]) == x[1]
    elif s == "theme":
        outside(["omarchy", "theme", "set", x], 60); ok = run(["omarchy", "theme", "current"]) == x
    return {"verified": ok}


def said_change(r, a):
    s, v = a.get("setting"), a.get("value")
    if not r.get("verified"):
        return "I tried, but it doesn't look changed."
    if s == "screen_recording":
        return "Recording. Say stop recording when you're done." if v == "on" else "Stopped. The video is in your Videos folder."
    return f"{ONOFF[s][0].upper() + ONOFF[s][1:]} is {str(v).lower()}." if s in ONOFF else "Disconnected." if s == "disconnect_device" else "Connected." if s in ("wifi_network", "connect_device") else "Done."
