"""The step that decides whether a question back is needless. Real model, a few seconds.   python bench/meant_bench.py"""
import os, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), HERE]
import polite  # noqa: E402
from asst import watcher  # noqa: E402
from asst.daemon import Assistant  # noqa: E402
d = Assistant.__new__(Assistant); th = threading.Thread(target=int); th.start(); ok = 0
CASES = [(0, "Open my resume", "open_file"), (0, "Show me the electricity bill", "open_file"), (0, "Summarise the project report document", "read_file"), (0, "What's the notice period in my contract?", "read_file"),
         (0, "Play the sound through my Jabra", "sound_output"), (0, "Switch the audio to my headphones", "sound_output"), (1, "What does it say?", "read_agent"), (1, "What does it want?", "read_agent"),
         (0, "I had a rough day", None), (0, "Help me choose a gift for my sister", None), (0, "Let's play a guessing game", None), (0, "Resume the song", None), (0, "Tell me a story", None), (0, "Add milk to my list", None),
         (1, "I'm bored", None), (0, "What should I cook tonight?", None), (0, "Open YouTube", None), (0, "Who sings this?", None), (0, "What does it say?", None), (0, "Can you help me write a birthday message?", None)]
for news, q, want in CASES:
    watcher.LAST.clear(); watcher.LAST.update({"address": "t1", "t": time.time()} if news else {}); polite.wait(); c = d.meant({"text": q}, th, "?"); f = (c or {}).get("function", {})
    got = "sound_output" if "sound_output" in f.get("arguments", "") else f.get("name"); ok += got == want; print("PASS" if got == want else "FAIL", q, f)
print(f"{ok}/{len(CASES)}"); sys.exit(ok != len(CASES))
