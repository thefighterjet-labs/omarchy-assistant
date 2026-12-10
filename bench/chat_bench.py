"""Free chat through the whole turn, as one running conversation with commands mixed in. Real model, stubbed tools: nothing is executed.
   python bench/chat_bench.py [wav "what was said in it"]   Read the replies: the score only catches give-ups and wrong tool use.
"""
import base64, os, re, sys, tempfile, threading, time
os.environ["ASST_MEMORY_DIR"] = tempfile.mkdtemp()
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import numpy as np  # noqa: E402
from asst.daemon import Assistant  # noqa: E402
from asst.memory import Memory  # noqa: E402

GIVEUP = re.compile(r"don'?t understand|didn'?t understand|rephrase|clarify|cannot answer|can'?t (really )?answer|functioning|personal (advice|opinion)|didn'?t get that|couldn'?t do that", re.I)
# said, tool expected (None: just talk)
CASES = [("Why am I so unlucky?", None), ("I missed my bus and spilled coffee on my shirt.", None), ("Why am I so lucky?", None), ("What are you doing?", None),
         ("Which windows are open?", "list_windows"), ("I had a really good day at work.", None), ("We finally shipped the project.", None), ("I'm nervous about my first day at the new job.", None),
         ("Remind me in 20 minutes to iron my shirt", "set_reminder"), ("Do you think I should learn guitar or piano?", None), ("I think piano. Why did you say that though?", None),
         ("What do you think about cricket?", None), ("Why is the sky blue?", None), ("Explain how a transformer model works.", None), ("What's the price of an RTX 5070 in India right now?", "ask_agent"),
         ("I'm bored.", None), ("Tell me a joke.", None), ("Tell me another one.", None), ("Add a to-do to call the bank", "add_todo"), ("Research the best microphones under 5000 rupees", "ask_agent"),
         ("I should really sleep earlier.", None), ("Good night.", None)]


def assistant():
    d = Assistant.__new__(Assistant); d.mem = Memory(); d.mem.facts = lambda: []; d.mem.relevant = lambda q: ""; d.speak = lambda *a, **k: None
    d.mem.remember = lambda f: None; d.start_job = lambda *a, **k: "On it. I'll tell you when it's done."
    d.mem.add = lambda u, a, calls=(): d.mem.recent.append({"t": time.time(), "when": time.strftime("%Y-%m-%d %H:%M"), "kind": "turn", "user": u, "assistant": a, "calls": list(calls)})
    d.run_tool = lambda name, args, heard: {"untrusted_content": "foot | ws 1 | terminal"} if name == "list_windows" else {"denied": True}
    return d


def main():
    d, ok, ms = assistant(), 0, []
    if len(sys.argv) > 2:
        th = threading.Thread(target=lambda: None); th.start()
        b = base64.b64encode(open(sys.argv[1], "rb").read()).decode()
        for text in (None, sys.argv[2]):
            t = assistant().handle([{"type": "input_audio", "input_audio": {"data": b, "format": "wav"}}], time.perf_counter(), {}, {"text": text}, th)
            print(f"recording, transcript={bool(text)}: {t['reply']}")
    for q, want in CASES:
        t = d.handle_text(q); tool = (t.get("tools") or [{"tool": None}])[0]["tool"]; ms.append(t["llm_ms"])
        good = tool == want and not (want is None and GIVEUP.search(t["reply"])); ok += good
        print("PASS" if good else "FAIL", q, "|", tool, "|", t["reply"], "|", {k: t[k][:60] for k in ("asked_back", "false_claim") if k in t} or "", f"| {t['llm_ms']} ms", flush=True)
    print(f"{ok}/{len(CASES)}, median {np.median(ms):.0f} ms")


if __name__ == "__main__":
    main()
