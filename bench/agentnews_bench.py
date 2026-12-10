"""Does the model pick the right action around agent news? Real model, nothing is executed.   python bench/agentnews_bench.py"""
import os, sys, tempfile, time
os.environ["ASST_MEMORY_DIR"] = tempfile.mkdtemp(); HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), HERE]
import polite  # noqa: E402
from asst import watcher  # noqa: E402
from asst.daemon import Assistant  # noqa: E402
from asst.memory import Memory  # noqa: E402
off = ("change_setting", {"setting": "agent_news", "value": "off"}); on = ("change_setting", {"setting": "agent_news", "value": "on"})
CASES = [(0, "Stop telling me about my coding agents", off), (0, "Don't announce when the agents finish anymore", off), (0, "Tell me again whenever an agent finishes", on), (0, "Turn agent news on", on),
         (0, "What are my agents doing?", ("agent_status", {})), (1, "What does it say?", ("read_agent", {})), (1, "What does it want from me?", ("read_agent", {})), (1, "What did Claude say?", ("read_agent", {})),
         (1, "What's the weather like?", ("weather", {})), (1, "Pause the music", ("media_control", {})), (0, "Turn on do not disturb", ("change_setting", {"setting": "do_not_disturb", "value": "on"})), (0, "Remind me in ten minutes to check the oven", ("set_reminder", {}))]
d = Assistant.__new__(Assistant); d.mem = Memory(); d.mem.facts = lambda: []; d.mem.add = lambda *a, **k: None; d.mem.relevant = lambda *a, **k: ""; d.speak = lambda *a, **k: None; picked = []
d._act = lambda name, args, heard, timing: (picked.append((name, args)), timing.setdefault("tools", []).append({"tool": name, "args": args}), ("Okay.", {}))[-1]; ok = 0
for news, q, (tool, want) in CASES:
    watcher.LAST.clear(); watcher.LAST.update({"address": "t1", "t": time.time()} if news else {}); picked.clear(); polite.wait(); d.handle_text(q)
    good = len(picked) == 1 and picked[0][0] == tool and all(str(picked[0][1].get(k)).lower() == v for k, v in want.items()); ok += good; print("PASS" if good else "FAIL", q, picked, flush=True)
print(f"{ok}/{len(CASES)}")
