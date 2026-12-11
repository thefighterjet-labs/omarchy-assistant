"""Date sums for reminders.   python bench/reminder_test.py"""
import datetime as dt, os, sys, tempfile, time
os.environ["TZ"] = "Asia/Kolkata"; time.tzset()   # the times below are written in India's time; a test server runs on UTC
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from asst import reminders as R  # noqa: E402
R.PATH = os.path.join(tempfile.mkdtemp(), "r.json"); NOW = dt.datetime(2026, 12, 10, 16, 20); ok = n = 0  # a Thursday


def check(name, got, want):
    global ok, n
    n += 1; ok += got == want; print("PASS" if got == want else "FAIL", name, "->", got, "" if got == want else f"(want {want})")


def at(**a):
    try:
        return dt.datetime.fromtimestamp(R.work_out({"message": "x", **a}, NOW)["at"]).strftime("%Y-%m-%d %H:%M")
    except ValueError as e:
        return str(e)


for a, want in [({"minutes": 20}, "2026-12-10 16:40"), ({"time": "6"}, "2026-12-10 18:00"), ({"time": "9"}, "2026-12-10 21:00"), ({"time": "3"}, "2026-12-11 15:00"), ({"time": "4:15"}, "2026-12-11 16:15"), ({"time": "3 pm"}, "2026-12-11 15:00"), ({"time": "18:30"}, "2026-12-10 18:30"),
                ({"time": "07:00", "day": "tomorrow"}, "2026-12-11 07:00"), ({"time": "7 am"}, "2026-12-11 07:00"), ({"time": "3", "day": "friday"}, "2026-12-11 15:00"), ({"time": "9", "day": "monday"}, "2026-12-14 09:00"), ({"time": "10", "day": "tonight"}, "2026-12-10 22:00"),
                ({"time": "noon", "day": "in 3 days"}, "2026-12-13 12:00"), ({"day": "tomorrow"}, "What time tomorrow should I remind you?"), ({}, "What time and day should I remind you?"), ({"time": "8 am", "repeat": "weekdays", "day": "saturday"}, "2026-12-14 08:00"), ({"day": "monday", "repeat": "weekly"}, "What time on Monday should I remind you?"), ({"repeat": "daily"}, "What time should I remind you?"), ({"time": "9 am", "repeat": "weekly"}, "Which day of the week, and what time?"), ({"time": "9 am", "day": "april 1"}, "2027-04-01 09:00"), ({"time": "9 am", "day": "the 18th of December"}, "2026-12-18 09:00"), ({"seconds": 45}, "2026-12-10 16:20"), ({"day": "15th"}, "What time on the 15th should I remind you?"), ({"day": "15th", "time": "9 am"}, "2026-12-15 09:00"), ({"day": "the 5th", "time": "9 am"}, "2027-01-05 09:00"), ({"day": "every thursday", "time": "9 pm"}, "2026-12-10 21:00"), ({"day": "every thursday", "time": "9 am"}, "2026-12-17 09:00"), ({"day": "every friday", "time": "9 am"}, "2026-12-11 09:00"), ({"day": "daily", "time": "8 am"}, "2026-12-11 08:00"), ({"time": "lunch"}, "What time should I remind you?"), ({"time": "9 am", "day": "2026-12-01"}, "That time has already passed. When should I remind you?"), ({"time": "5 pm", "day": "in three days"}, "2026-12-13 17:00"), ({"time": "9 am", "day": "next week"}, "2026-12-17 09:00")]:
    check(str(a), at(**a), want)
check("'at 7' said at 8 pm", R.work_out({"message": "x", "time": "7"}, NOW.replace(hour=20))["_when"], "tomorrow at 7:00 am")
check("45 seconds", R.work_out({"message": "timer", "seconds": 45}, NOW)["_show"], "Remind you in 45 seconds: timer")
check("weekly wording", R.work_out({"message": "bins", "time": "8 pm", "day": "monday", "repeat": "weekly"}, NOW)["_show"], "Remind you every Monday at 8:00 pm, starting Monday: bins")
check("31 January monthly", dt.datetime.fromtimestamp(R.following(dt.datetime(2027, 1, 31, 9).timestamp(), "monthly")).strftime("%m-%d"), "02-28")
t = time.time(); R.save([{"id": 1, "at": t - 5, "repeat": "", "message": "call Mom"}, {"id": 2, "at": t - 86400 * 3, "repeat": "daily", "message": "stretch"}, {"id": 3, "at": t + 999, "repeat": "", "message": "check the oven"}])
check("due ones stay until shown", [len(R.due()), len(R.due())], [2, 2]); check("which are due", sorted(r["message"] for r in R.due()), ["call Mom", "stretch"])
[R.shown(r["id"]) for r in R.due()]; check("and not again", R.due(), [])
check("a repeat moves to the future", [r["message"] for r in R.load() if r["at"] > t], ["check the oven", "stretch"]); check("find by words", R.find("the oven reminder")["id"], 3); check("cancel", R.cancel(3) and len(R.load()), 1)
from asst import clock as K  # noqa: E402
for a, want in [({"start": "11:50 pm", "end": "1:20 am"}, "1 hour and 30 minutes, from 11:50 pm to 1:20 am."), ({"end": "2027-04-01"}, "112 days, until Thursday 1 April 2027."), ({"add_days": 21}, "Thursday 31 December 2026."),
                ({"add_minutes": 35}, "4:55 pm."), ({"end": "5:30"}, "1 hour and 10 minutes, from 4:20 pm to 5:30 pm."), ({"timezone": "Asia/Tokyo"}, "It's 7:50 pm on Thursday in Tokyo."), ({"start": "2:15", "add_minutes": 90}, "3:45."), ({}, "It's 4:20 pm on Thursday 10 December."), ({"start": "9 am", "end": "5 pm"}, "8 hours, from 9:00 am to 5:00 pm.")]:
    check(str(a), K.work_out(a, NOW), want)
print(f"{ok}/{n}"); sys.exit(ok != n)
