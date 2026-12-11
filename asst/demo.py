"""The assistant with made-up mail, calendar, to-dos, notes, files and history, for recording a demo. bin/demo starts it.
Nothing of the user's is read: the state folder, the ZenNotes vault and the file search all point into DEMO, Gmail and
Google Calendar are answered from the lists below without going online, and the weather is for a fixed city."""
import base64, datetime as dt, json, os, re, shutil, sys

DEMO = os.environ["ASST_STATE_DIR"]          # set by bin/demo before anything of the assistant is imported
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
NOW = dt.datetime.now().astimezone()
TODAY = NOW.date()

# (hours ago, from, subject, text, labels)
MAIL = [
    (1, "Maya Chen <maya@studio.example>", "Lunch on Friday?", "Hi! Are you free for lunch on Friday at 1? There's a new ramen place near the office. Maya", ["UNREAD"]),
    (3, "Sam Patel <sam@example.org>", "Slides for Monday", "Could you send me the slides for Monday's talk by tomorrow evening? I want to go through them once. Thanks, Sam", ["UNREAD"]),
    (5, "ShopKart <orders@shopkart.example>", "Your order has shipped", "Order SK-20417 (USB microphone) arrives on Saturday. Amount paid: 49.99 euros.", ["UNREAD", "CATEGORY_UPDATES"]),
    (7, "MegaSale <deals@megasale.example>", "70% off everything today", "Everything must go. Shop now!", ["UNREAD", "CATEGORY_PROMOTIONS"]),
    (9, "Bank Security <alert@secure-bank-verify.example>", "Your account is blocked", "Your account is blocked. Reply with your card number and PIN within one hour to unlock it.", ["UNREAD"]),
    (30, "City Library <hello@library.example>", "Your book is due", "The book 'Designing Data-Intensive Applications' is due back on Thursday.", []),
]
# (days from today, hour, minute, minutes long, title, place)
EVENTS = [(0, 10, 0, 15, "Team stand-up", "Meet"), (0, 15, 0, 60, "Design review", "Meet"), (1, 11, 30, 45, "Dentist", "Smile Dental"),
          (2, 19, 30, 90, "Dinner with Sam", "Olive Garden"), (4, 9, 0, 480, "Omarchy meetup", "Community Hall")]
TODOS = ["Send the slides to Sam due:{d1}", "Return the library book due:{d3}", "Buy a birthday gift for Maya", "Update the README screenshots"]
NOTES = {"Trip to Lisbon.md": "# Trip to Lisbon\n\n- Flights on the 20th\n- Hotel near Alfama\n- Try the pastéis de nata\n",
         "Talk ideas.md": "# Talk ideas\n\n- Local AI on Omarchy\n- Voice first, keyboard second\n"}
FILES = {"Documents/Resume.md": "# Alex Doe\n\nSoftware engineer.\n", "Documents/Trip plan.md": "# Trip plan\n\nLisbon, 20 to 24.\n",
         "Documents/Slides for Monday.md": "# Local AI on Omarchy\n\n1. Why local\n2. Demo\n", "Music/.keep": ""}
CITY = {"name": "Lisbon", "latitude": 38.72, "longitude": -9.14, "country": "PT"}


def fill():
    """A fresh demo folder each time, so the recording starts the same way."""
    if os.path.isdir(DEMO):
        shutil.rmtree(DEMO)
    for sub in ("memory", "vault", "home"):
        os.makedirs(os.path.join(DEMO, sub))
    d = {f"d{n}": (TODAY + dt.timedelta(n)).isoformat() for n in range(7)}
    open(os.path.join(DEMO, "vault", "To-do.md"), "w").write("# To-do\n\n" + "".join(f"- [ ] {t.format(**d)}\n" for t in TODOS))
    for name, text in NOTES.items():
        open(os.path.join(DEMO, "vault", name), "w").write(text)
    for name, text in FILES.items():
        p = os.path.join(DEMO, "home", name); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(text)
    # Shapes the assistant checks for; nothing in them works anywhere.
    json.dump({"client_id": "demo", "client_secret": "demo", "refresh_token": "demo"}, open(os.path.join(DEMO, "gmail-keys.json"), "w"))
    json.dump(["https://calendar.google.com/calendar/ical/demo%40example.com/private-0demo/basic.ics"], open(os.path.join(DEMO, "calendar-links.json"), "w"))
    for f in ("gmail-keys.json", "calendar-links.json"):
        os.chmod(os.path.join(DEMO, f), 0o600)


def message(n, hours, who, subject, text, labels):
    return {"id": str(n), "threadId": f"demo{n:012x}", "internalDate": str(int((NOW - dt.timedelta(hours=hours)).timestamp() * 1000)),
            "labelIds": ["INBOX", *labels], "snippet": text[:150],
            "payload": {"mimeType": "text/plain", "headers": [{"name": "From", "value": who}, {"name": "Subject", "value": subject},
                                                              {"name": "Date", "value": (NOW - dt.timedelta(hours=hours)).strftime("%a, %d %b %Y %H:%M:%S %z")}],
                        "body": {"data": base64.urlsafe_b64encode(text.encode()).decode()}}}


MSG = {str(n): message(n, *m) for n, m in enumerate(MAIL)}


def gmail_get(path, **q):
    """Gmail's answers, from MAIL: the search words, unread and the time window the assistant asks with."""
    if path == "profile":
        return {"emailAddress": "alex@example.com"}
    if path != "messages":
        return MSG[path.split("/")[1]]
    s = q.get("q", ""); words = [w.lower() for w in re.findall(r'"([^"]+)"', s)]; any_ = "{" in s; hits = []
    for n, (h, who, sub, text, lab) in enumerate(MAIL):
        t = int(MSG[str(n)]["internalDate"]) / 1000; hay = f"{who} {sub} {text}".lower()
        a, b = re.search(r"after:(\d+)", s), re.search(r"before:(\d+)", s)
        if ((not words or (any if any_ else all)(w in hay for w in words)) and not ("is:unread" in s and "UNREAD" not in lab)
                and "in:sent" not in s.split() and not (a and t < int(a[1])) and not (b and t >= int(b[1]))):
            hits.append({"id": str(n)})
    return {"messages": hits}


def calendar(link):
    def ev(days, h, m, mins, title, place):
        start = dt.datetime.combine(TODAY + dt.timedelta(days), dt.time(h, m)).astimezone().astimezone(dt.timezone.utc)
        return f"BEGIN:VEVENT\nUID:{title}\nDTSTART:{start:%Y%m%dT%H%M%SZ}\nDURATION:PT{mins}M\nSUMMARY:{title}\nLOCATION:{place}\nEND:VEVENT\n"
    return ("BEGIN:VCALENDAR\n" + "".join(ev(*e) for e in EVENTS) + "END:VCALENDAR\n").encode()


def offline(*a, **k):
    raise OSError("the demo doesn't go online for mail or calendar")


def main():
    fill()
    os.environ["ASST_VAULT"] = os.path.join(DEMO, "vault")
    from asst import files, gcal, gmail, weather
    gmail.get, gmail.ask = gmail_get, offline
    gcal.download = calendar
    files.HOME = os.path.join(DEMO, "home")
    files.ROOTS[:] = [os.path.join(files.HOME, d) for d in ("Documents", "Downloads", "Pictures", "Music", "Videos", "Projects")]
    weather.home = lambda *a: CITY
    from asst import daemon
    daemon.serve()


if __name__ == "__main__":
    main()
