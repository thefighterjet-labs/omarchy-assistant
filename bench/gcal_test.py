"""The calendar reader on made-up calendars: repeats, moved and cancelled events, time zones, all-day events, free time, and that the link never leaks.
   python bench/gcal_test.py"""
import datetime as dt, importlib.util, io, json, os, sys, tempfile, time, traceback, urllib.error, urllib.request
os.environ["TZ"] = "Asia/Kolkata"; time.tzset()
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from asst import clipboard, gcal as G  # noqa: E402
D = dt.date; ok = bad = 0


def check(name, got, want):
    global ok, bad
    good = got == want; ok += good; bad += not good; print("PASS" if good else "FAIL", name, "" if good else f"\n   got  {got}\n   want {want}")


def cal(*events):
    return "BEGIN:VCALENDAR\r\nX-WR-TIMEZONE:Asia/Kolkata\r\nBEGIN:VTIMEZONE\r\nTZID:X\r\nBEGIN:STANDARD\r\nDTSTART:19700101T000000\r\nEND:STANDARD\r\nEND:VTIMEZONE\r\n" + "".join(
        f"BEGIN:VEVENT\r\nUID:{n if 'UID:' not in e else ''}\r\n".replace("UID:\r\n", "") + e.strip().replace("\n", "\r\n") + "\r\nEND:VEVENT\r\n" for n, e in enumerate(events)) + "END:VCALENDAR\r\n"


def starts(e, lo, hi, *more):
    es, n = G.between(cal(e, *more), lo, hi, "me@example.com"); return [x["start"].strftime("%m-%d %H:%M") if not x["all_day"] else x["start"].strftime("%m-%d") for x in es] + ["unread"] * n


K = ";TZID=Asia/Kolkata:"; Y = lambda a, b: (D(2026, *a), D(2026, *b))
check("one event", starts(f"DTSTART{K}20261211T100000\nDTEND{K}20261211T110000\nSUMMARY:A", *Y((12, 11), (12, 11))), ["12-11 10:00"])
check("UTC becomes local", starts("DTSTART:20261211T200000Z\nDTEND:20261211T210000Z", *Y((12, 12), (12, 12))), ["12-12 01:30"])
check("unknown zone: the calendar's", starts("DTSTART;TZID=Custom/Thing:20261211T100000", *Y((12, 11), (12, 11))), ["12-11 10:00"])
check("weekly on two days", starts(f"DTSTART{K}20261201T090000\nDURATION:PT1H\nRRULE:FREQ=WEEKLY;BYDAY=TU,TH", *Y((12, 7), (12, 18))), ["12-08 09:00", "12-10 09:00", "12-15 09:00", "12-17 09:00"])
check("every other week", starts(f"DTSTART{K}20261201T090000\nRRULE:FREQ=WEEKLY;INTERVAL=2;BYDAY=TU;WKST=SU", *Y((12, 1), (12, 31))), ["12-01 09:00", "12-15 09:00", "12-29 09:00"])
check("every other week, WKST matters", starts("DTSTART;VALUE=DATE:19970805\nRRULE:FREQ=WEEKLY;INTERVAL=2;COUNT=4;BYDAY=TU,SU;WKST=SU", D(1997, 8, 1), D(1997, 9, 30)), ["08-05", "08-17", "08-19", "08-31"])
check("count", starts(f"DTSTART{K}20261208T090000\nRRULE:FREQ=DAILY;COUNT=3", *Y((12, 1), (12, 31))), ["12-08 09:00", "12-09 09:00", "12-10 09:00"])
check("count, past ones count too", starts(f"DTSTART{K}20261208T090000\nRRULE:FREQ=DAILY;COUNT=3", *Y((12, 10), (12, 31))), ["12-10 09:00"])
check("until, in UTC", starts(f"DTSTART{K}20261208T090000\nRRULE:FREQ=DAILY;UNTIL=20261210T033000Z", *Y((12, 1), (12, 31))), ["12-08 09:00", "12-09 09:00", "12-10 09:00"])
check("until, a date", starts("DTSTART;VALUE=DATE:20261208\nRRULE:FREQ=DAILY;UNTIL=20261209", *Y((12, 1), (12, 31))), ["12-08", "12-09"])
check("weekdays only", starts(f"DTSTART{K}20261210T090000\nRRULE:FREQ=DAILY;BYDAY=MO,TU,WE,TH,FR", *Y((12, 10), (12, 14))), ["12-10 09:00", "12-11 09:00", "12-14 09:00"])
check("second Friday", starts(f"DTSTART{K}20261009T090000\nRRULE:FREQ=MONTHLY;BYDAY=2FR", *Y((10, 1), (12, 31))), ["10-09 09:00", "11-13 09:00", "12-11 09:00"])
check("last Friday", starts(f"DTSTART{K}20261030T090000\nRRULE:FREQ=MONTHLY;BYDAY=-1FR", *Y((10, 1), (12, 31))), ["10-30 09:00", "11-27 09:00", "12-25 09:00"])
check("the 31st skips short months", starts(f"DTSTART{K}20260831T090000\nRRULE:FREQ=MONTHLY", *Y((8, 1), (12, 31))), ["08-31 09:00", "10-31 09:00", "12-31 09:00"])
check("last day of the month", starts("DTSTART;VALUE=DATE:20260930\nRRULE:FREQ=MONTHLY;BYMONTHDAY=-1", *Y((9, 1), (12, 31))), ["09-30", "10-31", "11-30", "12-31"])
check("last weekday of the month", starts("DTSTART;VALUE=DATE:20261030\nRRULE:FREQ=MONTHLY;BYDAY=MO,TU,WE,TH,FR;BYSETPOS=-1", *Y((10, 1), (12, 31))), ["10-30", "11-30", "12-31"])
check("birthday", starts("DTSTART;VALUE=DATE:19900315\nRRULE:FREQ=YEARLY", D(2026, 1, 1), D(2027, 12, 31)), ["03-15", "03-15"])
check("29 February", [x for x in starts("DTSTART;VALUE=DATE:20240229\nRRULE:FREQ=YEARLY", D(2024, 1, 1), D(2029, 1, 1))], ["02-29", "02-29"])
check("fourth Thursday of November", starts("DTSTART;VALUE=DATE:20201126\nRRULE:FREQ=YEARLY;BYMONTH=11;BYDAY=4TH", *Y((1, 1), (12, 31))), ["11-26"])
check("New York 9 am through the clock change", starts("DTSTART;TZID=America/New_York:20261030T090000\nRRULE:FREQ=DAILY;COUNT=4", *Y((10, 29), (11, 5))), ["10-30 18:30", "10-31 18:30", "11-01 19:30", "11-02 19:30"])
check("one day taken out", starts(f"DTSTART{K}20261208T090000\nRRULE:FREQ=DAILY;COUNT=3\nEXDATE{K}20261209T090000", *Y((12, 1), (12, 31))), ["12-08 09:00", "12-10 09:00"])
check("one day added", starts(f"DTSTART{K}20261208T090000\nRDATE{K}20261220T090000", *Y((12, 1), (12, 31))), ["12-08 09:00", "12-20 09:00"])
S = f"UID:s\nDTSTART{K}20261208T090000\nRRULE:FREQ=DAILY;COUNT=3"
check("one day moved", starts(S, *Y((12, 1), (12, 31)), f"UID:s\nRECURRENCE-ID:20261209T033000Z\nDTSTART{K}20261209T150000"), ["12-08 09:00", "12-09 15:00", "12-10 09:00"])
check("one day cancelled", starts(S, *Y((12, 1), (12, 31)), f"UID:s\nRECURRENCE-ID{K}20261209T090000\nDTSTART{K}20261209T090000\nSTATUS:CANCELLED"), ["12-08 09:00", "12-10 09:00"])
check("cancelled event", starts(f"DTSTART{K}20261208T090000\nSTATUS:CANCELLED", *Y((12, 1), (12, 31))), [])
check("declined invitation", starts(f"DTSTART{K}20261208T090000\nATTENDEE;CN=\"Me: x; y\";PARTSTAT=DECLINED:mailto:Me@example.com", *Y((12, 1), (12, 31))), [])
check("someone else declined", starts(f"DTSTART{K}20261208T090000\nATTENDEE;PARTSTAT=DECLINED:mailto:other@example.com", *Y((12, 1), (12, 31))), ["12-08 09:00"])
check("three-day trip on its last day", starts("DTSTART;VALUE=DATE:20261208\nDTEND;VALUE=DATE:20261211", *Y((12, 10), (12, 10))), ["12-08"])
check("and not the day after", starts("DTSTART;VALUE=DATE:20261208\nDTEND;VALUE=DATE:20261211", *Y((12, 11), (12, 11))), [])
check("ends at midnight: not the next day", starts(f"DTSTART{K}20261210T220000\nDTEND{K}20261211T000000", *Y((12, 11), (12, 11))), [])
check("a repeat it can't work out keeps its first day and is counted", starts(f"DTSTART{K}20261208T090000\nRRULE:FREQ=HOURLY", *Y((12, 1), (12, 31))), ["12-08 09:00", "unread"])
check("a broken event doesn't hide the others", starts("DTSTART:nonsense", *Y((12, 1), (12, 31)), f"DTSTART{K}20261208T090000"), ["12-08 09:00", "unread"])
e = G.between(cal(f"DTSTART{K}20261208T090000\nSUMMARY:Lunch\\, then a long na\n me\\; x\nBEGIN:VALARM\nDESCRIPTION:alarm\nSUMMARY:alarm\nEND:VALARM"), *Y((12, 8), (12, 8)))[0][0]
check("folded lines, commas, alarms", (e["title"], e["about"]), ("Lunch, then a long name; x", ""))

T = D(2026, 12, 10)  # a Thursday
for said, a, b in [("today", (12, 10), (12, 10)), ("tomorrow morning", (12, 11), (12, 11)), ("friday", (12, 11), (12, 11)), ("thursday", (12, 10), (12, 10)), ("next thursday", (12, 17), (12, 17)), ("this week", (12, 10), (12, 13)), ("next week", (12, 14), (12, 20)), ("this weekend", (12, 12), (12, 13)),
                   ("the weekend", (12, 12), (12, 13)), ("this month", (12, 10), (12, 31)), ("yesterday", (12, 9), (12, 9)), ("last week", (11, 30), (12, 6)), ("this evening", (12, 10), (12, 10)), ("tonight", (12, 10), (12, 10)), ("next 3 days", (12, 10), (12, 13)), ("the 15th", (12, 15), (12, 15)), ("2026-12-20", (12, 20), (12, 20)), ("last month", (11, 1), (11, 30))]:
    check(f"“{said}”", G.period(said, T), Y(a, b))
check("“next month” over the new year", G.period("next month", T), (D(2027, 1, 1), D(2027, 1, 31)))
check("“march”", G.period("in March", T), (D(2027, 3, 1), D(2027, 3, 31)))

# the report, with a made-up link and no internet
G.BOX = tempfile.mkdtemp(); G.LINKS = os.path.join(G.BOX, "l.json"); NOW = dt.datetime(2026, 12, 10, 14, 0).astimezone()
try:
    G.report({}); check("not connected", 0, 1)
except ValueError as x:
    check("not connected", str(x), "Your Google Calendar isn't connected yet")
LINK = "https://calendar.google.com/calendar/ical/me%40example.com/private-0123456789abcdef/basic.ics"
G.private_write(G.LINKS, json.dumps([LINK, "https://evil.example/private-1/basic.ics"]).encode())
check("only Google's links are used", G.links(), [LINK]); check("the link file is private", oct(os.stat(G.LINKS).st_mode & 0o777), "0o600")
body = cal(f"DTSTART{K}20261210T100000\nDTEND{K}20261210T110000\nSUMMARY:Stand-up", f"DTSTART{K}20261210T160000\nDTEND{K}20261210T170000\nSUMMARY:Dentist\nLOCATION:Clove Dental\nDESCRIPTION:Bring the X-ray", "DTSTART;VALUE=DATE:20261211\nSUMMARY:Holiday")
G.download = lambda l: body.encode(); r = G.report({"when": "today"}, NOW)["untrusted_content"]; print(r)
check("over, next and free", ["10 am to 11 am: Stand-up (already over)" in r, "next event: 2 hours. The next event is on Thursday 10 December (today), 4 pm to 5 pm: Dentist, at Clove Dental" in r, [x[2:] for x in r.splitlines() if "FREE" in x] == ["FREE 2 pm to 4 pm", "FREE 5 pm to 10 pm"], "Holiday" in r], [True, True, True, False])
r = G.report({"event": "dentist"}, NOW)["untrusted_content"]; check("found by name, with details", "Bring the X-ray" in r and "Stand-up" not in r, True)
r = G.report({"event": "zebra"}, NOW)["untrusted_content"]; check("not found by name: what is planned", "No event mentions" in r and "Dentist" in r, True)
check("the copy is private", {oct(os.stat(os.path.join(G.BOX, f)).st_mode & 0o777) for f in os.listdir(G.BOX)}, {"0o600"})
copy = next(os.path.join(G.BOX, f) for f in os.listdir(G.BOX) if f.endswith(".ics")); os.utime(copy, (time.time() - 7200,) * 2)


def fails(code):
    def f(self, *a, **k):
        raise urllib.error.HTTPError(LINK, code, LINK, {}, io.BytesIO()) if code else OSError(LINK)
    return f


real = importlib.util.module_from_spec(s := importlib.util.find_spec("asst.gcal")); s.loader.exec_module(real); G.download = real.download
urllib.request.OpenerDirector.open = fails(0); r = G.report({"when": "today"}, NOW)["untrusted_content"]; check("offline: the last copy, and it says so", "from 2 hours ago" in r and "Dentist" in r, True)
for code in (0, 404, 500, 302):
    urllib.request.OpenerDirector.open = fails(code)
    try:
        real.download(LINK)
    except Exception as x:
        check(f"error {code} never shows the link", "0123456789abcdef" in "".join(traceback.format_exception(x)), False)
urllib.request.OpenerDirector.open = fails(404)
try:
    G.report({}, NOW); check("a reset link", 0, 1)
except ValueError as x:
    check("a reset link", "connected again" in str(x), True)
check("the assistant won't read the copied link aloud", clipboard.secret(LINK), True)
print(f"{ok}/{ok + bad}"); sys.exit(bool(bad))
