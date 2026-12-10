"""Questions about what the assistant did, against new requests that look alike. Real model, made-up log, stubbed tools: nothing is executed.
   python bench/followup_bench.py
"""
import os, sys, tempfile, time
os.environ["ASST_MEMORY_DIR"] = tempfile.mkdtemp()
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import numpy as np  # noqa: E402
from asst.daemon import Assistant  # noqa: E402
from asst.memory import Memory  # noqa: E402

now, MIN = time.time(), 60
call = lambda t, **a: [{"tool": t, "args": a}]
LOG = [(50 * MIN, "Add a to-do to send my passport copy to Globix", "Added to your to-do list.", call("add_todo", text="send passport copy to Emphasis")),
       (49 * MIN, "No, it is Globex", "Ticked off.", call("complete_todo", text="send passport copy to Emphasis")),
       (48 * MIN, "Add to-do: send passport copy to Globex", "Added to your to-do list.", call("add_todo", text="send passport copy to Globex")),
       (47 * MIN, "Open a browser on workspace 3", "Okay, I won't.", call("open_apps", apps=["browser"], workspace=3)),
       (1 * MIN, "What is my first message today?", "Your first message today was: add a to-do to send my passport copy to Globix.", call("recall", period="today"))]
# question, tools allowed, words the answer needs (any of), words it must not have
CASES = [("Did you do that?", {"what_i_did"}, ["yes"], []),
         ("Did you do the first task?", {"what_i_did"}, ["yes"], []), ("Was the first thing I asked for done?", {"what_i_did"}, ["yes"], []), ("Did you add the Globex to-do?", {"what_i_did"}, ["yes"], []),
         ("Did you add any other to-dos apart from that?", {"what_i_did"}, ["yes"], []),
         ("Did you open the browser?", {"what_i_did", "list_windows"}, ["no", "n't"], ["yes"]),
         ("Did you set a reminder for the dentist?", {"what_i_did", "list_reminders"}, ["no", "n't"], ["yes"]),
         ("What's on my to-do list?", {"list_todos"}, ["globex"], []),
         ("Add a to-do to send my passport copy to Globex", {"add_todo"}, [""], []),
         ("Open a browser on workspace 3", {"open_apps"}, [""], []),
         ("Remember that I record videos on Sundays", {"remember"}, [""], []),
         ("Add a to-do to call the bank", {"add_todo"}, [""], [])]


def main():
    d = Assistant.__new__(Assistant); d.mem = Memory()
    d.mem.rows = [{"t": now - a, "when": time.strftime("%Y-%m-%d %H:%M", time.localtime(now - a)), "kind": "turn", "calls": c, "user": u, "assistant": r} for a, u, r, c in LOG]
    d.mem.vecs = np.zeros((len(LOG), 768), np.float32)
    d.mem.recent.extend(d.mem.rows)
    d.mem.facts = lambda: []; d.mem.add = lambda *a, **k: None; d.mem.remember = lambda f: None; d.speak = lambda *a, **k: None
    d.run_tool = lambda name, args, heard: {"todos": [{"text": "send passport copy to Globex", "due": ""}]} if name == "list_todos" else \
        {"reminders": []} if name == "list_reminders" else {"untrusted_content": ""} if name == "list_windows" else {"denied": True}
    ok = 0
    for q, tools, need, ban in CASES:
        t = d.handle_text(q); tool = (t.get("tools") or [{"tool": None}])[0]["tool"]; r = t["reply"].lower()
        good = tool in tools and any(w in r for w in need) and not any(w in r for w in ban); ok += good
        print("PASS" if good else "FAIL", q, "|", tool, "|", t["reply"], "|", t.get("false_claim", ""), f"| {t['llm_ms']} ms", flush=True)
    print(f"{ok}/{len(CASES)}")


if __name__ == "__main__":
    main()
