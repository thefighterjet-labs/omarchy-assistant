"""The user's Google Calendar, read only, through Google's "secret address in iCal format". That link can't change anything, and no other
company is in between. Whoever has the link can read the calendar, so it is never printed, spoken, logged or put in an error."""
import calendar, datetime as dt, hashlib, json, os, re, threading, time, urllib.error, urllib.parse, urllib.request
from zoneinfo import ZoneInfo
from asst.notes import parse_due

BOX = os.path.expanduser("~/.local/state/omarchy-assistant")
LINKS = os.path.join(BOX, "calendar-links.json")
LINK = re.compile(r"https://calendar\.google\.com/calendar/ical/([^/\s?#]+)/private-[0-9a-zA-Z]+/basic\.ics")
FRESH, BIGGEST = 300, 30_000_000
DAYS = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]
DAY, LOCK = dt.timedelta(1), threading.Lock()


# ---- the link and the copy ---------------------------------------------------
def private_write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(os.open(path + ".new", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb") as f:
        os.fchmod(f.fileno(), 0o600); f.write(data)
    os.replace(path + ".new", path)


def links():
    try:
        return [l for l in json.load(open(LINKS)) if LINK.fullmatch(l)]
    except (OSError, ValueError):
        return []


class Stay(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        return None  # the link goes to Google and nowhere else


def download(link):
    """The calendar as bytes. `from None` everywhere: the original errors can carry the link."""
    try:
        with urllib.request.build_opener(Stay).open(urllib.request.Request(link, headers={"User-Agent": "curl/8"}), timeout=10) as r:
            data = r.read(BIGGEST + 1)
    except urllib.error.HTTPError as e:
        gone = e.code in (401, 403, 404, 410)
        raise (PermissionError if gone else ConnectionError)("Google no longer accepts the calendar link" if gone else "Google Calendar isn't answering") from None
    except Exception:
        raise ConnectionError("I can't reach Google Calendar") from None
    if len(data) > BIGGEST or not data.lstrip().startswith(b"BEGIN:VCALENDAR"):
        raise ConnectionError("Google sent something that isn't a calendar") from None
    return data


def load(link):
    """(calendar text, when it was fetched). Asks Google at most every five minutes; without internet the last copy is used."""
    path = os.path.join(BOX, f"calendar-{hashlib.sha256(link.encode()).hexdigest()[:12]}.ics")
    age = time.time() - os.path.getmtime(path) if os.path.exists(path) else None
    if age is None or not 0 <= age < FRESH:
        try:
            private_write(path, download(link))
        except PermissionError:
            raise ValueError("Google no longer accepts the calendar link, so it has to be connected again") from None
        except ConnectionError as e:
            if age is None:
                raise ValueError(str(e)) from None
    return open(path, encoding="utf-8", errors="replace").read(), os.path.getmtime(path)


# ---- reading the format --------------------------------------------------------
def plain(v):
    return re.sub(r"\\(.)", lambda m: "\n" if m[1] in "nN" else m[1], v)


def parse(text):
    """(calendar properties, [event]); an event is {NAME: [(params, value)]}. Alarms inside events are skipped."""
    top, events, stack = {}, [], []
    for line in re.sub(r"\r?\n[ \t]", "", text).splitlines():
        m = re.match(r'([\w-]+)((?:;[\w-]+=(?:"[^"]*"|[^;:"]*)(?:,(?:"[^"]*"|[^;:"]*))*)*):(.*)', line)
        if not m:
            continue
        name, value = m[1].upper(), m[3]
        if name == "BEGIN":
            stack.append(value.upper())
            if stack == ["VCALENDAR", "VEVENT"]:
                events.append({})
        elif name == "END":
            stack and stack.pop()
        elif stack in (["VCALENDAR"], ["VCALENDAR", "VEVENT"]):
            params = {k.upper(): v.strip('"') for k, v in re.findall(r';([\w-]+)=("[^"]*"|[^;]*)', m[2])}
            (events[-1] if len(stack) == 2 else top).setdefault(name, []).append((params, value))
    return top, events


def zone(name, other):
    try:
        return ZoneInfo(name) if name else other
    except Exception:
        return other


def moment(params, value, tz):
    """A date for all-day events, else a time with its zone."""
    if re.fullmatch(r"\d{8}", value):
        return dt.datetime.strptime(value, "%Y%m%d").date()
    t = dt.datetime.strptime(value.rstrip("Z"), "%Y%m%dT%H%M%S")
    return t.replace(tzinfo=dt.timezone.utc if value.endswith("Z") else zone(params.get("TZID"), tz))


def moments(event, name, tz):
    return [moment(p, v, tz) for p, vs in event.get(name, []) for v in vs.split(",") if not (p.get("VALUE") == "PERIOD")]


def length(value):
    m = re.fullmatch(r"\+?P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", value)
    w, d, h, mi, s = (int(x or 0) for x in m.groups())
    return dt.timedelta(weeks=w, days=d, hours=h, minutes=mi, seconds=s)


timed = lambda t: isinstance(t, dt.datetime)
key = lambda t: t.timestamp() if timed(t) else t.isoformat()


class Unknown(ValueError):
    """A kind of repeat this can't work out."""


def repeats(start, rule, last):
    """Every start of a repeating event up to the day `last`, in the event's own zone, so 9 am stays 9 am when the clocks change."""
    r = dict(x.split("=", 1) for x in rule.upper().split(";") if "=" in x)
    freq = r.get("FREQ")
    if freq not in ("DAILY", "WEEKLY", "MONTHLY", "YEARLY") or set(r) - {"FREQ", "INTERVAL", "COUNT", "UNTIL", "BYDAY", "BYMONTHDAY", "BYMONTH", "BYSETPOS", "WKST"}:
        raise Unknown(rule)
    nums = lambda k: [int(x) for x in r[k].split(",")] if k in r else []
    step, months, mdays, setpos = max(1, int(r.get("INTERVAL", 1))), nums("BYMONTH"), nums("BYMONTHDAY"), nums("BYSETPOS")
    byday = [(int(n or 0), DAYS.index(d)) for n, d in re.findall(r"([+-]?\d+)?(MO|TU|WE|TH|FR|SA|SU)", r.get("BYDAY", ""))]
    first = start.date() if timed(start) else start; left = int(r["COUNT"]) if "COUNT" in r else None
    until = moment({}, r["UNTIL"], start.tzinfo if timed(start) else None) if "UNTIL" in r else None
    over = lambda t: until is not None and (t > until if timed(t) and timed(until) else (t.date() if timed(t) else t) > (until.date() if timed(until) else until))

    def within(days):
        """The days of one month or year that the rule names."""
        days = [d for d in days if not mdays or d.day in mdays or d.day - calendar.monthrange(d.year, d.month)[1] - 1 in mdays]
        if not byday:
            return days if mdays else [d for d in days if d.day == first.day]
        return [d for d in days if any(d.weekday() == w and (not n or (same := [x for x in span if x.weekday() == w]) and -len(same) <= (n if n < 0 else n - 1) < len(same) and same[n if n < 0 else n - 1] == d) for n, w in byday)]

    month = lambda y, m: [dt.date(y, m, n + 1) for n in range(calendar.monthrange(y, m)[1])]
    week0 = first - DAY * ((first.weekday() - DAYS.index(r.get("WKST", "MO"))) % 7)
    for i in range(0, 200_000, step):
        if freq == "DAILY":
            at = first + DAY * i; days = [at]
            days = [d for d in days if (not byday or d.weekday() in [w for _, w in byday]) and (not mdays or d.day in mdays)]
        elif freq == "WEEKLY":
            at = week0 + DAY * 7 * i; days = [d for d in (at + DAY * n for n in range(7)) if d.weekday() in ([w for _, w in byday] or [first.weekday()])]
        elif freq == "MONTHLY":
            y, m = divmod(first.year * 12 + first.month - 1 + i, 12); at = dt.date(y, m + 1, 1); span = month(y, m + 1); days = within(span)
        else:
            y = first.year + i; at = dt.date(y, 1, 1); days = []
            whole = byday and not months and not mdays
            for span in ([[d for m in range(1, 13) for d in month(y, m)]] if whole else [month(y, m) for m in sorted(months) or (range(1, 13) if mdays else [first.month])]):
                days += within(span)
        if at > last:
            return
        days = [d for d in days if not months or d.month in months]
        if setpos:
            days = sorted({days[p if p < 0 else p - 1] for p in setpos if -len(days) <= (p if p < 0 else p - 1) < len(days)})
        for d in days:
            if d < first:
                continue
            t = dt.datetime.combine(d, start.time(), start.tzinfo) if timed(start) else d
            if d > last or over(t) or left == 0:
                return
            left = left and left - 1
            yield t


def between(text, lo, hi, me=""):
    """([event], how many repeats couldn't be worked out) touching the days lo to hi, in this computer's time. Cancelled and declined ones are left out."""
    top, raw = parse(text); tz = zone(top.get("X-WR-TIMEZONE", [({}, "")])[0][1], dt.datetime.now().astimezone().tzinfo); out, unread = [], 0
    one = lambda e, n: plain(e[n][0][1]).strip() if n in e else ""
    moved = {(one(e, "UID"), key(t)) for e in raw for t in moments(e, "RECURRENCE-ID", tz)}
    local = lambda t: t.astimezone() if timed(t) else t
    for e in raw:
        try:
            if "DTSTART" not in e or one(e, "STATUS").upper() == "CANCELLED":
                continue
            people = [(v.lower().removeprefix("mailto:"), p) for p, v in e.get("ATTENDEE", [])]
            if me and any(who == me and p.get("PARTSTAT", "").upper() == "DECLINED" for who, p in people):
                continue
            start = moments(e, "DTSTART", tz)[0]
            if "DTEND" in e:
                end = moments(e, "DTEND", tz)[0]; took = end - start if not timed(start) else end.astimezone(dt.timezone.utc) - start.astimezone(dt.timezone.utc)
            else:
                took = length(one(e, "DURATION")) if "DURATION" in e else dt.timedelta(0) if timed(start) else DAY
            starts = [start]
            if "RECURRENCE-ID" not in e:
                try:
                    starts += [t for _, rule in e.get("RRULE", []) for t in repeats(start, rule, hi + DAY)]
                except (Unknown, ValueError, KeyError):
                    unread += 1
                off = {key(t) for t in moments(e, "EXDATE", tz)}
                starts = [t for t in {key(t): t for t in starts + moments(e, "RDATE", tz)}.values() if key(t) not in off and (one(e, "UID"), key(t)) not in moved]
            for t in starts:
                a = local(t); b = local(t.astimezone(dt.timezone.utc) + took) if timed(t) else t + took
                d0, d1 = (a.date(), max(a, b - dt.timedelta(seconds=1)).date()) if timed(t) else (a, max(a, b - DAY))
                if d1 >= lo and d0 <= hi:
                    out.append({"title": one(e, "SUMMARY") or "an event without a name", "start": a, "end": b, "first": d0, "last": d1, "all_day": not timed(t), "where": one(e, "LOCATION"), "about": one(e, "DESCRIPTION"),
                                "with": [p["CN"] for who, p in people if who != me and p.get("CN") and "@" not in p["CN"]], "busy": one(e, "TRANSP").upper() != "TRANSPARENT"})
        except (ValueError, OverflowError, AttributeError, IndexError):
            unread += 1
    return sorted(out, key=lambda x: (x["first"], not x["all_day"], x["start"].timestamp() if not x["all_day"] else 0, x["title"])), unread


# ---- the answer ----------------------------------------------------------------
def period(said, today):
    """The days the user means, as (first, last). The model is bad at calendar sums."""
    s = re.sub(r"\b(early|late|morning|afternoon|evening|night|noon|lunchtime|in the|at|the|on|during|for)\b", " ", str(said or "").lower()); s = " ".join(s.split())
    monday = today - DAY * today.weekday(); m = None
    month = lambda y, n: (dt.date(y + (n - 1) // 12, (n - 1) % 12 + 1, 1), dt.date(y + n // 12, n % 12 + 1, 1) - DAY)
    weeks = {"this week": (today, monday + 6 * DAY), "week": (today, monday + 6 * DAY), "rest of week": (today, monday + 6 * DAY), "next week": (monday + 7 * DAY, monday + 13 * DAY), "last week": (monday - 7 * DAY, monday - DAY), "yesterday": (today - DAY, today - DAY),
             "this weekend": (max(today, monday + 5 * DAY), monday + 6 * DAY), "weekend": (max(today, monday + 5 * DAY), monday + 6 * DAY), "next weekend": (monday + 12 * DAY, monday + 13 * DAY), "this": (today, today), "": (today, today),
             "this month": (today, month(today.year, today.month)[1]), "month": (today, month(today.year, today.month)[1]), "next month": month(today.year, today.month + 1), "last month": month(today.year, today.month - 1)}
    if s in weeks:
        return weeks[s]
    if m := re.fullmatch(r"(?:next|coming|this) (\d+|two|three|four|five|six) (day|week|month)s?", s):
        n = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6}.get(m[1]) or int(m[1]); return today, today + DAY * min(366, n * {"day": 1, "week": 7, "month": 30}[m[2]])
    if m := re.fullmatch(r"(?:in |next )?(january|february|march|april|may|june|july|august|september|october|november|december)", s):
        n = [x.lower() for x in calendar.month_name].index(m[1]); a, b = month(today.year + (n < today.month), n); return max(a, today), b
    if m := re.fullmatch(r"(\d{4}-\d\d-\d\d) ?(?:to|until|/|-) ?(\d{4}-\d\d-\d\d)", s):
        a, b = sorted(map(dt.date.fromisoformat, m.groups())); return a, min(b, a + 366 * DAY)
    day = dt.date.fromisoformat(parse_due(s, today)); weekday = dt.date.fromisoformat(parse_due(s, today - DAY)) if re.fullmatch(r"(this )?\w+day", s) else day
    return (today, today) if weekday == today else (day, day)  # "friday", said on a Friday, is today


def clock(t):
    return t.strftime("%-I:%M %p").replace(":00", "").lower()


def named(d, today):
    return d.strftime("%A %-d %B") + (f" {d.year}" if d.year != today.year else "") + {0: " (today)", 1: " (tomorrow)", -1: " (yesterday)"}.get((d - today).days, "")


def line(e, d, now, more=False):
    if e["all_day"]:
        when = "all day" + (f", until {e['last'].strftime('%A %-d %B')}" if e["last"] > e["first"] else ""); state = ""
    else:
        a, b = e["start"], e["end"]; when = f"{clock(a)} to {clock(b)}" if b > a else clock(a)
        if e["last"] > e["first"]:
            when = f"{clock(a)} until {clock(b)} on {b.strftime('%A %-d %B')}" if d == e["first"] else f"since {a.strftime('%A %-d %B')}, until {clock(b)} on {b.strftime('%A %-d %B')}"
        state = " (already over)" if b <= now and a < now else " (happening now)" if a <= now < b else ""
    one = lambda s, n: " ".join(s.split())[:n]
    return f"- {when}: {one(e['title'], 120)}" + (f", at {one(e['where'], 100)}" if e["where"] else "") + (f", with {', '.join(one(w, 40) for w in e['with'][:5])}" if e["with"] else "") + state + (f". Details: {one(e['about'], 400)}" if more and e["about"] else "")


def free(events, d, now):
    """The gaps between 8 am and 10 pm that are half an hour or longer, as (from, to)."""
    at = lambda h: dt.datetime.combine(d, dt.time(h)).astimezone(); t, stop, gaps = at(8), at(22), []
    if d == now.date():
        t = max(t, now.replace(second=0, microsecond=0))
    for a, b in sorted((e["start"], e["end"]) for e in events if not e["all_day"] and e["busy"]) + [(stop, stop)]:
        if min(a, stop) - t >= dt.timedelta(minutes=30):
            gaps.append((t, min(a, stop)))
        t = max(t, b)
    return gaps


def day_rows(es, d, now, gaps):
    """Events and free time in one order: from two separate lists the model called the user free at 3 with a call from 3 to 4."""
    rows = [(0 if e["all_day"] else e["start"].timestamp(), line(e, d, now).replace("- ", "- BUSY " if e["busy"] and not e["all_day"] else "- ", 1)) for e in es]
    return [r for _, r in sorted(rows + [(a.timestamp(), f"- FREE {clock(a)} to {clock(b)}") for a, b in gaps], key=lambda x: x[0])]


def wait(gap):
    n = int(gap.total_seconds() // 60); d, h, m = n // 1440, n % 1440 // 60, n % 60
    return " ".join(f"{x} {w}{'s' * (x != 1)}" for x, w in ((d, "day"), (h, "hour"), (m if not d else 0, "minute")) if x) or "less than a minute"


def report(a, now=None):
    now = now or dt.datetime.now().astimezone(); today = now.date(); find = " ".join(str(a.get("event") or "").split()); said = str(a.get("when") or "").strip()
    mine = links()
    if not mine:
        raise ValueError("Your Google Calendar isn't connected yet")
    if said.lower() in ("next", "upcoming", "now", "any", "anytime", "soon", "later"):
        said = ""
    try:
        lo, hi = period(said, today) if said else (today - 365 * DAY, today + 365 * DAY) if find else (today, today + 30 * DAY)
    except ValueError:
        lo, hi = today, today + 30 * DAY
    with LOCK:
        copies = [(load(l), urllib.parse.unquote(LINK.fullmatch(l)[1]).lower()) for l in mine]
    ahead, unread = [], 0
    for (text, _), me in copies:
        es, n = between(text, min(lo, today), max(hi, today + 30 * DAY), me); ahead += es; unread += n
    ahead.sort(key=lambda x: (x["first"], not x["all_day"], x["start"].timestamp() if not x["all_day"] else 0)); events = [e for e in ahead if e["last"] >= lo and e["first"] <= hi]
    rows = [f"Now it is {clock(now)} on {now.strftime('%A %-d %B %Y')}. This is the user's Google Calendar, which you can read but not change. At the minute a BUSY time starts, the user is busy, not free. Mention free time only if they ask about it."]
    if time.time() - min(t for (_, t), _ in copies) > 2 * FRESH:
        rows.append(f"There is no connection to Google right now. This copy is from {wait(dt.timedelta(seconds=time.time() - min(t for (_, t), _ in copies)))} ago.")
    coming = [e for e in ahead if not e["all_day"] and e["start"] > now]
    if coming:
        e = coming[0]; rows.append(f"Time left until the next event: {wait(e['start'] - now)}. The next event is on {named(e['first'], today)}, {line(e, e['first'], now)[2:]}")
    if find:
        words = [w for w in re.findall(r"\w+", find.lower()) if len(w) > 2 and w not in ("the", "with", "for", "and", "meeting", "appointment", "event")] or re.findall(r"\w+", find.lower())
        hits = [e for e in events if any(w in f"{e['title']} {e['where']} {' '.join(e['with'])} {e['about']}".lower() for w in words)]
        if hits:
            later = [e for e in hits if e["last"] >= today][:8]; before = [e for e in hits if e["last"] < today][-4:]
            for head, es in (("Coming up", later), ("In the past", before)):
                rows.append(f"{head}, about “{find}”:" + ("" if es else " nothing.")); rows += [f"{named(e['first'], today)}: {line(e, e['first'], now, True)[2:]}" for e in es]
            return {"untrusted_content": "\n".join(rows)[:9000]}
        rows.append(f"No event mentions “{find}”. The name may have been misheard, so here is what is planned.")
        if not said:
            lo, hi = today, today + 30 * DAY; events = [e for e in events if e["last"] >= lo and e["first"] <= hi]
    rows.append(f"Planned on {named(lo, today)}:" if lo == hi else f"Planned from {named(lo, today)} to {named(hi, today)}:"); short = hi - lo < 8 * DAY; shown = 0
    for n in range((hi - lo).days + 1):
        d = lo + n * DAY; es = [e for e in events if e["first"] <= d <= e["last"] and (short or d == max(lo, e["first"]))]
        if not es and not short or shown >= 60:
            continue
        rows.append(f"{named(d, today)}:" + ("" if es else " nothing planned.")); rows += day_rows(es[:60 - shown], d, now, free(es, d, now) if short and d >= today else []); shown += len(es)
    if not events and not short:
        rows.append("Nothing planned.")
    if shown >= 60:
        rows.append("There are more events than fit here.")
    if unread:
        rows.append(f"{unread} event{'s' * (unread != 1)} in the calendar couldn't be read completely.")
    return {"untrusted_content": "\n".join(rows)[:9000]}
