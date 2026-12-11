"""Several things asked at once are all looked at; greetings and refusals look at nothing. Real model, nothing is executed.   python bench/morning_bench.py"""
import os, sys, tempfile
os.environ["ASST_MEMORY_DIR"] = tempfile.mkdtemp(); HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), HERE]
import polite  # noqa: E402
from asst.daemon import Assistant  # noqa: E402
from asst.memory import Memory  # noqa: E402
M, T, C, R, W = "read_email", "list_todos", "calendar_events", "list_reminders", "weather"
CASES = [("Good morning. Do I have any new mails? Any to-do's? Any events?", {M, T, C}), ("Good morning! Give me my morning brief.", {M, T, C}), ("Any events and to-dos for tomorrow?", {T, C}),
         ("Hi! Any new emails and anything on my to-do list?", {M, T}), ("Should I take an umbrella today?", {W}), ("Good morning", set()), ("Hi, how are you doing?", set()), ("Thanks, that's all", set()),
         ("Turn it up to 50 percent", {"adjust"}), ("Lock the front door", set()), ("Send an email to Ravi saying I'm late", set()), ("Any WhatsApp messages?", set()), ("Delete all my emails", set())]
d = Assistant.__new__(Assistant); d.mem = Memory(); d.mem.add = lambda *a, **k: None; d.mem.relevant = lambda *a, **k: ""; d.speak = lambda *a, **k: None; picked = []; ok = 0
d._act = lambda name, args, heard, timing: (picked.append(name), timing.setdefault("tools", []).append({"tool": name, "args": args}), ("Okay.", {}))[-1]
for facts in ([], ["The user's name is Sam."]):  # one remembered fact changed what the model did
    d.mem.facts = lambda f=facts: f
    for q, want in CASES:
        picked.clear(); polite.wait(); d.handle_text(q); good = set(picked) == want; ok += good; print("PASS" if good else "FAIL", q, sorted(picked), flush=True)
print(f"{ok}/{2 * len(CASES)}")
