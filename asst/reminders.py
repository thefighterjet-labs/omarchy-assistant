"""Reminders kept on disk, so they survive a restart, can be days away and can repeat. The model passes what the user said about
the time; the date sums are done here, because the model turned "at 9" into nine minutes and "in three days" into six hours."""
import datetime as dt, json, os, re, subprocess, threading, time

from asst.settings import STATE  # noqa: E402
PATH = os.path.join(STATE, "reminders.json")
REPEAT = {"daily": "every day", "weekdays": "every weekday", "weekly": "every week", "monthly": "every month"}
LOCK = threading.RLock()


def clock(t):
    return t.strftime("%-I:%M %p").lower()


def nice(at, now=None):
    now = now or dt.datetime.now(); days = (at.date() - now.date()).days
    day = {0: "today", 1: "tomorrow"}.get(days) or (at.strftime("on %A") if 1 < days < 7 else at.strftime("on %A %-d %B") + (f" {at.year}" if at.year != now.year else ""))
    return f"{day} at {clock(at)}"


def parse_time(s):
    """'6', '6 pm', '18:30', 'noon' -> (hour, minute, sure about am/pm)."""
    s = str(s).strip().lower().replace(".", "").replace("o'clock", "").strip()
    if s in ("noon", "midday"):
        return 12, 0, True
    if s == "midnight":
        return 0, 0, True
    m = re.fullmatch(r"(\d{1,2})(?::(\d\d))?(?::\d\d)?\s*(am|pm)?", s)
    if not m or int(m[1]) > 23 or int(m[2] or 0) > 59:
        raise ValueError("What time should I remind you?")
    h, mi = int(m[1]), int(m[2] or 0)
    if m[3]:
        return h % 12 + 12 * (m[3] == "pm"), mi, True
    return h, mi, h > 12 or h == 0 or (len(m[1]) == 2 and m[1][0] == "0")


def work_out(args, now=None):
    """Model arguments -> {"at", "repeat", "message", "_show"}. Raises ValueError with the question to ask the user."""
    from asst.notes import parse_due
    now = (now or dt.datetime.now()).replace(microsecond=0); msg = re.sub(r"\s+", " ", str(args.get("message") or "")).strip()[:120]
    msg = msg or ("timer" if args.get("seconds") or args.get("minutes") else "alarm" if args.get("time") else "")
    if not msg:
        raise ValueError("What should I remind you about?")
    repeat = args.get("repeat") if args.get("repeat") in REPEAT else ""; minutes = args.get("minutes"); day = str(args.get("day") or "").strip().lower()
    if day in ("daily", "every day", "everyday"):
        repeat, day = "daily", ""
    elif day in ("weekdays", "every weekday"):
        repeat, day = "weekdays", ""
    elif day.startswith("every "):
        repeat, day = repeat or "weekly", day.removeprefix("every ")
    if args.get("seconds") and not (minutes or repeat or args.get("time") or day):
        s = int(args["seconds"])
        if not 1 <= s <= 86400:
            raise ValueError("When should I remind you?")
        when = f"in {s} second{'s' * (s != 1)}"
        return {"at": now.timestamp() + s, "repeat": "", "message": msg, "_when": when, "_show": f"Remind you {when}: {msg}"}
    if repeat == "weekly" and not day:
        raise ValueError("Which day of the week, and what time?")
    if minutes and not repeat and not args.get("time"):
        if not 1 <= int(minutes) <= 60 * 24 * 366:
            raise ValueError("When should I remind you?")
        at = now + dt.timedelta(minutes=int(minutes))
    elif args.get("time"):
        h, mi, sure = parse_time(args["time"])
        date = dt.date.fromisoformat(parse_due(day, now.date())) if day else now.date()
        if day == "tonight" and not sure and h < 12:
            h, sure = h + 12, True
        at = dt.datetime.combine(date, dt.time(h, mi))
        if date == now.date():
            if not sure and at <= now and h < 12:
                at += dt.timedelta(hours=12)  # "at 6", said at 4 pm
            if at <= now:
                at = dt.datetime.combine(date, dt.time(h + 12 if not sure and 1 <= h <= 6 else h, mi)) + dt.timedelta(days=1)
        elif not sure and 1 <= h <= 6:
            at += dt.timedelta(hours=12)      # "Friday at 3" is the afternoon
        if repeat == "weekly" and now < at - dt.timedelta(days=7) < now + dt.timedelta(days=1):
            at -= dt.timedelta(days=7)  # "every Thursday at 9 pm", said on Thursday afternoon
        while repeat == "weekdays" and at.weekday() > 4:
            at += dt.timedelta(days=1)
    else:
        raise ValueError(f"What time {f'on {day.capitalize()}' if day.endswith('day') and day != 'today' else 'on the ' + day.removeprefix('the ') if day[-2:] in ('st', 'nd', 'rd', 'th') else day or ('' if repeat else 'and day')} should I remind you?".replace("  ", " "))
    if at <= now:
        raise ValueError("That time has already passed. When should I remind you?")
    if at > now + dt.timedelta(days=800):
        raise ValueError("That is too far away. What date should I use?")
    again = {"weekly": f"every {at:%A}", "monthly": f"every month on day {at.day}"}.get(repeat, REPEAT.get(repeat, ""))
    when = f"{again} at {clock(at)}, starting {nice(at, now).split(' at ')[0].removeprefix('on ')}" if repeat else nice(at, now)
    return {"at": at.timestamp(), "repeat": repeat, "message": msg, "_when": when, "_show": f"Remind you {when}: {msg}"}


def following(at, repeat):
    t = dt.datetime.fromtimestamp(at)
    if repeat == "monthly":
        y, m = t.year + t.month // 12, t.month % 12 + 1
        for d in range(t.day, 27, -1):
            try:
                return t.replace(year=y, month=m, day=d).timestamp()
            except ValueError:
                pass
        return t.replace(year=y, month=m).timestamp()
    t += dt.timedelta(days=7 if repeat == "weekly" else 1)
    while repeat == "weekdays" and t.weekday() > 4:
        t += dt.timedelta(days=1)
    return t.timestamp()


def load():
    with LOCK:
        return json.load(open(PATH)) if os.path.exists(PATH) else []


def save(rows):
    with LOCK:
        tmp = PATH + ".tmp"; json.dump(sorted(rows, key=lambda r: r["at"]), open(tmp, "w"), indent=1, ensure_ascii=False); os.replace(tmp, PATH)


def add(r):
    with LOCK:
        row = {"id": time.time_ns(), **{k: r[k] for k in ("at", "repeat", "message")}}; save(load() + [row])
        return any(x["id"] == row["id"] for x in load())


def listing():
    return [{"label": r["message"], "atTime": nice(dt.datetime.fromtimestamp(r["at"])) + (f", {REPEAT[r['repeat']]}" if r["repeat"] else ""), "id": r["id"]} for r in load()]


def find(which):
    """The one reminder the user means, by shared words."""
    rows = load(); w = set(re.findall(r"\w{3,}", str(which).lower())) - {"the", "reminder", "reminders", "about", "that", "one", "next"}
    if not rows:
        raise ValueError("You have no reminders to cancel.")
    score = [len(w & set(re.findall(r"\w{3,}", r["message"].lower()))) for r in rows]; best = max(score)
    if len(rows) > 1 and (not best or score.count(best) > 1):
        raise ValueError("Which reminder do you mean? You have " + ", ".join(r["message"] for r in rows[:5]) + ".")
    if w and not best:
        raise ValueError(f"I only have a reminder to {rows[0]['message']}.")
    return rows[score.index(best)]


def prepare(name, a):
    """Work out exactly what will happen before the user is asked, so the pill shows the real day and time."""
    if name == "set_reminder":
        return work_out(a)
    r = find(a.get("which") or "")
    return {"id": r["id"], "_show": f"Cancel the reminder {nice(dt.datetime.fromtimestamp(r['at']))}: {r['message']}"}


def cancel(rid):
    with LOCK:
        save([r for r in load() if r["id"] != rid]); return all(r["id"] != rid for r in load())


def due(now=None):
    return [r for r in load() if r["at"] <= (now or time.time())]


def shown(rid, now=None):
    """The user has been notified: drop it, or move a repeating one to its next time after now."""
    now = now or time.time()
    with LOCK:
        rows = load()
        for r in rows:
            while r["id"] == rid and r["repeat"] and r["at"] <= now:
                r["at"] = following(r["at"], r["repeat"])
        save([r for r in rows if r["id"] != rid or r["repeat"]])


def watch(say):
    while True:
        try:
            for r in due():
                late = time.time() - r["at"] > 300
                title = f"Missed reminder, {nice(dt.datetime.fromtimestamp(r['at']))}" if late else "Reminder"
                # cleared only after the notification went out, so one that fails is tried again
                subprocess.run(["notify-send", "-a", "Assistant", "-u", "critical", "--", title, r["message"]], timeout=10, check=True)
                shown(r["id"]); say(f"Missed reminder: {r['message']}." if late else f"Reminder: {r['message']}.")
        except Exception as e:
            print(f"reminders: {e}", flush=True)
        time.sleep(1)
