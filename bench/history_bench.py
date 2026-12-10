"""A long day: lists and overviews must include the middle of it. Real model, made-up log, nothing is executed.   python bench/history_bench.py [real]
   real: the user's own stored conversations instead, read from a copy; prints the answers without judging them."""
import os, shutil, sys, tempfile, time
REAL = "real" in sys.argv; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), HERE]
tmp = tempfile.mkdtemp(); os.environ["ASST_MEMORY_DIR"] = tmp + "/m"
if REAL:
    shutil.copytree(os.path.expanduser("~/.local/state/omarchy-assistant/memory"), tmp + "/m")
import polite  # noqa: E402
from asst.daemon import Assistant  # noqa: E402
from asst.memory import Memory, embed, RECENT_TURNS  # noqa: E402
now = time.time(); song = lambda s, r, bad=False: (f"Play {s}", r, [{"tool": "play_song", "args": {"song": s, "where": "youtube"}, "said": r, **({"failed": True} if bad else {})}])
small = [("What is 12 times 9?", "108.", []), ("Pause the song", "Paused.", [{"tool": "media_control", "args": {"action": "pause"}, "said": "Paused."}]), ("Thanks", "You're welcome.", []),
         ("How is the weather?", "Sunny, 29 degrees.", [{"tool": "weather", "args": {}, "said": "Sunny, 29 degrees."}]), ("Raise the volume", "Volume is at 60 percent.", [{"tool": "adjust", "args": {"what": "volume", "change": "up"}, "said": "Volume is at 60 percent."}])]
DAY = small * 3 + [("How do I repot a cactus?", "Use dry, sandy soil and thick gloves.", []), song("Samajavaragamana", "Playing Samajavaragamana Full Video Song.")] + small * 4 + [
    song("Butta Bomma", "Playing Butta Bomma from Ala Vaikunthapurramuloo."), ("Which trains go from Hyderabad to Goa?", "The Vasco da Gama express goes four days a week.", []), song("Blurry Doo", "I can't find a song that sounds like that.", True)] + small * 4 + [
    ("Add a to-do to renew my passport", "Added to your to-do list.", [{"tool": "add_todo", "args": {"text": "renew my passport"}, "said": "Added to your to-do list."}]), song("Naatu Naatu", "Playing Naatu Naatu from RRR.")] + small * 4
CASES = [("What are the songs that I have asked you to play today?", ["samajavaragamana", "butta bomma", "naatu"]), ("You can recall them from the context, I mean the saved notes. List the songs I requested.", ["samajavaragamana", "butta bomma", "naatu"]),
         ("List all the songs I requested", ["samajavaragamana", "butta bomma", "naatu"]), ("Tell me what topics we discussed today, entirely", ["cact", "goa", "passport"]), ("List what we talked about today", ["cact", "goa", "passport"]),
         ("Which to-dos did I ask you to add today?", ["passport", "!water"]), ("What to-dos have I given you today?", ["passport", "!water"]), ("Which tasks are overdue?", ["water", "!passport"]), ("What did you tell me about the cactus?", ["glove"]), ("What was the first thing I asked you today?", ["12", "times"]), ("Play Butta Bomma", None), ("What's on my to-do list?", None)]


def main():
    d = Assistant.__new__(Assistant); d.mem = Memory()
    if not REAL:
        gap = min(60, (now - time.mktime(time.strptime(time.strftime("%Y-%m-%d"), "%Y-%m-%d")) - 60) / len(DAY))
        d.mem.rows = [{"t": (t := now - 60 - (len(DAY) - n) * gap), "when": time.strftime("%Y-%m-%d %H:%M", time.localtime(t)), "kind": "turn", "calls": c, "user": u, "assistant": r} for n, (u, r, c) in enumerate(DAY)]
        d.mem.vecs = embed([f"User: {r['user']}\nAssistant: {r['assistant']}" for r in d.mem.rows], "document"); d.mem.recent.extend(d.mem.rows[-RECENT_TURNS:])
    d.mem.facts = lambda: []; d.mem.add = lambda *a, **k: None; d.mem.remember = lambda f: None; d.speak = lambda *a, **k: None
    d.run_tool = lambda name, args, heard: {"todos": [{"text": "pay the water bill", "due": "2026-12-01"}, {"text": "renew my passport", "due": ""}]} if name == "list_todos" else {"denied": True}; ok = 0; cases = CASES[:5] if REAL else CASES
    for q, want in cases:
        polite.wait(); t = d.handle_text(q); used = [c["tool"] for c in t.get("tools", [])]
        good = all((w[1:] not in t["reply"].lower()) if w[0] == "!" else w in t["reply"].lower() for w in want) if want else "recall" not in used and used; ok += bool(good)
        print("" if REAL else "PASS" if good else "FAIL", q, "|", [(c["tool"], c["args"]) for c in t.get("tools", [])], "|", t["reply"], f"| {t['llm_ms']} ms", flush=True)
    print("" if REAL else f"{ok}/{len(cases)}")


if __name__ == "__main__":
    main()
