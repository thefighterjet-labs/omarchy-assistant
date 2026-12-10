"""Can it look back by time as well as by topic? Real model, made-up log in a throwaway store; nothing is written or executed.
   python bench/recall_bench.py      Each case: the model picks recall (or answers from context), then the answer must contain the words.
"""
import os, sys, tempfile, time
os.environ["ASST_MEMORY_DIR"] = tempfile.mkdtemp()
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from asst.daemon import Assistant  # noqa: E402
from asst.memory import Memory, embed, RECENT_TURNS  # noqa: E402

MIN, DAY = 60, 86400
now = time.time()
todo = lambda t: [{"tool": "add_todo", "args": {"text": t}}]
rec = [{"tool": "recall", "args": {"query": "conversation"}}]
LOG = [  # seconds ago, user, assistant, calls
    (DAY + 600, "What's a good name for my cat?", "How about Biscuit?", []),
    (DAY + 540, "Which is the tallest mountain in India?", "Kangchenjunga.", []),
    (25 * MIN, "Add a to-do to collect my joining documents for Northwind", "Added to your to-do list.", todo("collect joining documents")),
    (24 * MIN, "How long should I boil eggs?", "About nine minutes for hard boiled.", []),
    (23 * MIN, "Tell me a fun fact about octopuses", "They have three hearts.", []),
    (22 * MIN, "What is the capital of Peru?", "Lima.", []),
    (6 * MIN, "Add a to-do to book the dentist", "Added to your to-do list.", todo("book the dentist")),
    (5 * MIN, "What did I say in my last conversation?", "I couldn't find anything similar.", rec),
    (4 * MIN, "Can you recall what I said at the start?", "You asked what you said in your last conversation.", rec),
    (3 * MIN, "What is seven times eight?", "Fifty-six.", []),
]
CASES = [("What is my first message?", ["northwind"]), ("Can you recall what I said at the start of my conversation?", ["northwind"]),
         ("What was the first thing I asked you today?", ["northwind"]), ("What did I ask you yesterday?", ["cat", "mountain"]),
         ("What did we talk about in our previous conversation?", ["cat", "mountain"]),
         ("What name did you suggest for my cat?", ["biscuit"]), ("How long did you say to boil the eggs?", ["nine"]),
         ("What was the last thing I asked you?", ["seven"]), ("What have we talked about so far today?", ["northwind"])]


def main():
    d = Assistant.__new__(Assistant); d.mem = Memory()
    d.mem.rows = [{"t": now - a, "when": time.strftime("%Y-%m-%d %H:%M", time.localtime(now - a)), "kind": "turn", "calls": c, "user": u, "assistant": r}
                  for a, u, r, c in LOG]
    d.mem.vecs = embed([f"User: {r['user']}\nAssistant: {r['assistant']}" for r in d.mem.rows], "document")
    d.mem.recent.extend(d.mem.rows[-RECENT_TURNS:])
    d.mem.facts = lambda: []; d.mem.add = lambda *a, **k: None; d.speak = lambda *a, **k: None
    d.run_tool = lambda name, args, heard: {"error": f"wrong tool {name}"}
    ok = 0
    for q, want in CASES:
        t = d.handle_text(q); good = all(w in t["reply"].lower() for w in want); ok += good
        print("PASS" if good else "FAIL", q, "|", [c["args"] for c in t.get("tools", [])], "|", t["reply"], f"| {t['llm_ms']} ms", flush=True)
    keep = [i for i, r in enumerate(d.mem.rows) if r["t"] > now - 3600]  # no earlier conversation stored: answer from this one
    d.mem.rows, d.mem.vecs = [d.mem.rows[i] for i in keep], d.mem.vecs[keep]
    t = d.handle_text("What did I say in my last conversation?"); good = any(w in t["reply"].lower() for w in ("northwind", "egg", "octopus", "peru", "dentist", "seven")); ok += good
    print("PASS" if good else "FAIL", "only one conversation |", t.get("tools"), "|", t["reply"])
    print(f"{ok}/{len(CASES) + 1}")


if __name__ == "__main__":
    main()
