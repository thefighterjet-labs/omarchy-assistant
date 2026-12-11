"""Requests from the recorded demo that went wrong, and near ones. Real model, nothing is executed.   python bench/everyday_bench.py"""
import os, re, sys, tempfile
os.environ["ASST_MEMORY_DIR"] = tempfile.mkdtemp(); HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), HERE]
import polite  # noqa: E402
from asst.daemon import Assistant  # noqa: E402
from asst.memory import Memory  # noqa: E402
M, T, C = "read_email", "list_todos", "calendar_events"
# said, the tools that must be called (a set), or a test of the calls
CASES = [("I am doing great. Can you just give me my brief for today?", {M, T, C}), ("Can you give me my brief for today?", {M, T, C}),
         ("What's my day looking like?", lambda n, r: {T, C} <= n <= {M, T, C}), ("Can you open my notifications?", {"notifications"}), ("Show me my notifications", {"notifications"}),
         ("Clear all my notifications", {"notifications"}), ("Can you play some music?", lambda n, r: n == {"play_song"} or not n and bool(re.search(r"\?|what (song|kind)|which song|like to hear", r, re.I))), ("Can you play some music on YouTube?", lambda n, r: n == {"play_song"} or not n and bool(re.search(r"\?|what (song|kind)|which song|like to hear", r, re.I))),
         ("Play something relaxing", {"play_song"}), ("What did we talk about this morning?", {"recall"}), ("Good morning", set()), ("Open my resume", {"open_file"})]
d = Assistant.__new__(Assistant); d.mem = Memory(); d.mem.add = lambda *a, **k: None; d.mem.relevant = lambda *a, **k: ""; d.mem.facts = lambda: []
d.speak = lambda *a, **k: None; picked = []; ok = 0
d._act = lambda name, args, heard, timing: (picked.append((name, args)), timing.setdefault("tools", []).append({"tool": name, "args": args}), ("Okay.", {}))[-1]
for q, want in CASES:
    picked.clear(); polite.wait(); t = d.handle_text(q); names = {n for n, _ in picked}; good = want(names, t["reply"]) if callable(want) else names == want; ok += good
    print("PASS" if good else "FAIL", q, "|", picked, "|", t["reply"][:120], flush=True)
print(f"{ok}/{len(CASES)}")
sys.exit(ok != len(CASES))
