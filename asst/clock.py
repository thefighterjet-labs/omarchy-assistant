"""Exact sums with clock times and dates. The model made 11:50 pm to 1:20 am "over two and a half hours"."""
import datetime as dt, zoneinfo
from asst.notes import parse_due
from asst.reminders import clock, parse_time


def _moment(s, now):
    """'now', a clock time or a day -> (datetime, is it a clock time)."""
    s = str(s or "now").strip().lower()
    if s == "now":
        return now, True
    try:
        h, mi, sure = parse_time(s)
    except ValueError:
        return dt.datetime.combine(dt.date.fromisoformat(parse_due(s, now.date())), dt.time()), False
    return now.replace(hour=h, minute=mi, second=0, microsecond=0), sure or None  # None: am or pm was not said


def _long(minutes):
    h, m = divmod(round(minutes), 60); n = lambda k, w: f"{k} {w}{'s' * (k != 1)}"
    return " and ".join(filter(None, [h and n(h, "hour"), m and n(m, "minute")])) or "no time at all"


def work_out(a, now=None):
    now = (now or dt.datetime.now()).replace(second=0, microsecond=0)
    if a.get("timezone"):
        try:
            there = now.astimezone(zoneinfo.ZoneInfo(a["timezone"]))
        except (zoneinfo.ZoneInfoNotFoundError, ValueError, OSError):
            raise ValueError("I don't know the time zone of that place")
        return f"It's {clock(there)} on {there:%A} in {a['timezone'].split('/')[-1].replace('_', ' ')}."
    start, timed = _moment(a.get("start"), now); minutes, days = int(a.get("add_minutes") or 0), int(a.get("add_days") or 0)
    if a.get("end"):
        end, end_timed = _moment(a["end"], now)
        if timed is not False and end_timed is not False:
            step = dt.timedelta(hours=12 if end_timed is None else 24)
            while end <= start:
                end += step
            return f"{_long((end - start).total_seconds() / 60)}, from {clock(start)} to {clock(end)}."
        n = (end.date() - start.date()).days
        return f"{abs(n)} day{'s' * (abs(n) != 1)}, {'since' if n < 0 else 'until'} {end:%A %-d %B %Y}."
    at = start + dt.timedelta(days=days, minutes=minutes)
    if minutes:
        return f"{clock(at) if timed else clock(at)[:-3]}{'' if at.date() == now.date() else f' on {at:%A %-d %B}'}."
    if days or timed is False:
        return f"{at:%A %-d %B %Y}."
    return f"It's {clock(now)} on {now:%A %-d %B}."
