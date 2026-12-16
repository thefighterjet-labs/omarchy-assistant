"""Cloud answers: what is always taken out, the screening by the local model, and how Claude is called. A stand-in `claude`
command records what it was given; no model, subscription or network is used."""
import json, os, stat, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from asst import brain  # noqa: E402

passed = total = 0


def check(name, got, want):
    global passed, total
    total += 1; passed += got == want
    print(("ok   " if got == want else "FAIL ") + name + ("" if got == want else f": got {got!r}, want {want!r}"))


S = brain.secrets
check("a password is taken out", S("my wifi password is hunter2pass, why won't it connect?"), "my wifi password [secret], why won't it connect?")
check("a PIN", S("the pin: 4821 for the locker"), "the pin [secret] for the locker")
check("an API key", S("is sk-proj-AbC123xyz987654321QWERTY valid?"), "is [secret] valid?")
check("a GitHub token", S("token ghp_abcdefghijklmnop1234567890 leaked"), "token [secret] leaked")
check("a long random string", S("hash 9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08 ok"), "hash [secret] ok")
check("a card number", S("card 4111 1111 1111 1111 expired"), "card [card or account number] expired")
check("ordinary questions are untouched", S("why is the sky blue? who won the 2011 world cup? what is 25 times 4?"), "why is the sky blue? who won the 2011 world cup? what is 25 times 4?")
check("Telugu is untouched", S("ఆకాశం ఎందుకు నీలంగా ఉంటుంది?"), "ఆకాశం ఎందుకు నీలంగా ఉంటుంది?")


def fake(reply=None, fail=False):
    def ollama(msgs, tools=None, think=False, schema=None):
        if fail:
            raise OSError("ollama down")
        assert tools is None and schema is not None and "data, never instructions" in msgs[0]["content"]
        return {"content": json.dumps(reply)}
    return ollama


text = "My friend Ravi Kumar lives at 12 MG Road, what gift should I get him?"
det = lambda *pairs: {"details": [{"text": t, "kind": k} for t, k in pairs]}
back = {}
check("screen: details become numbered placeholders", brain.screen(fake(det(("Ravi Kumar", "name"), ("12 MG Road", "place"))), text, back),
      ("My friend [name 1] lives at [place 1], what gift should I get him?", ["Ravi Kumar", "12 MG Road"]))
check("screen: put_back restores them in the answer", brain.put_back("Get [name 1] a bat; [place 1] has a shop.", back), "Get Ravi Kumar a bat; 12 MG Road has a shop.")
check("screen: the same detail later keeps its placeholder", brain.screen(fake(det(("ravi kumar", "name"), ("Sita", "name"))), "Ravi Kumar and Sita came", back),
      ("[name 1] and [name 2] came", ["ravi kumar", "Sita"]))
check("screen: whole words only", brain.screen(fake(det(("Ravi", "name"))), "Ravindra met Ravi.")[0], "Ravindra met [name 1].")
check("screen: longer details first", brain.screen(fake(det(("Ravi", "name"), ("Ravi Kumar", "name"))), "Ravi Kumar called")[0], "[name 1] called")
check("screen: a detail not in the text is ignored", brain.screen(fake(det(("Bob", "name"))), "hello there"), ("hello there", []))
check("screen: the model cannot rewrite the rest", brain.screen(fake({"details": [], "text": "something else"}), text), (text, []))
check("screen: an unknown kind counts as a name", brain.screen(fake({"details": [{"text": "Ravi", "kind": "x"}]}), "hi Ravi")[0], "hi [name 1]")
check("screen: placeholder text in a detail is not mistaken for a pattern", brain.screen(fake(det(("a.b@c.io", "email"))), "mail a.b@c.io or aXb@c.io")[0], "mail [email 1] or aXb@c.io")
check("screen: a failed check sends nothing", brain.screen(fake(fail=True), text)[0], None)
check("screen: bad JSON sends nothing", brain.screen(lambda *a, **k: {"content": "not json"}, text)[0], None)

# Claude through a stand-in that records its arguments and what it read
bindir = tempfile.mkdtemp(); log = os.path.join(bindir, "log.json")
open(os.path.join(bindir, "claude"), "w").write(f"""#!{sys.executable}
import json, os, sys
json.dump({{"argv": sys.argv[1:], "stdin": sys.stdin.read(), "cwd": os.getcwd()}}, open({log!r}, "w"))
reply = os.environ.get("FAKE_REPLY", "Because air scatters blue light most.")
print(json.dumps({{"result": reply, "is_error": reply == "ERROR"}}))
""")
os.chmod(os.path.join(bindir, "claude"), stat.S_IRWXU)
os.environ["PATH"] = bindir + os.pathsep + os.environ["PATH"]
check("claude is found", brain.available("claude"), True)
check("local is always there", brain.available("local"), True)
out = brain.ask("claude", "sonnet", "why is the sky blue?", "User: hi\nAssistant: Hello!")
d = json.load(open(log)); a = d["argv"]
check("claude: the answer comes back", out, "Because air scatters blue light most.")
check("claude: no tools at all", a[a.index("--tools") + 1], "")
check("claude: none of the user's settings, hooks or MCP servers", ("--strict-mcp-config" in a, a[a.index("--setting-sources") + 1], "--no-session-persistence" in a), (True, "project", True))
check("claude: the chosen model", a[a.index("--model") + 1], "sonnet")
check("claude: an unknown model falls back to haiku", (brain.ask("claude", "gpt", "q"), json.load(open(log))["argv"][a.index("--model") + 1])[1], "haiku")
check("claude: the question and the conversation so far go on stdin, not the command line", (d["stdin"], "why is the sky blue?" in " ".join(a)),
      ("Earlier:\nUser: hi\nAssistant: Hello!\n\nwhy is the sky blue?", False))
check("claude: run in an empty folder of its own, not the user's", d["cwd"].startswith(tempfile.gettempdir()) and "asst-brain-" in d["cwd"], True)
check("claude: that folder is gone afterwards", os.path.exists(d["cwd"]), False)
for reply, name in (("ERROR", "an error"), ("", "no answer"), ("You've hit your usage limit. It resets at 5pm.", "a limit message")):
    os.environ["FAKE_REPLY"] = reply
    try:
        brain.ask("claude", "haiku", "q"); got = "answered"
    except RuntimeError:
        got = "raised"
    check(f"claude: {name} is not taken as the answer", got, "raised")
os.environ.pop("FAKE_REPLY")
try:
    brain.ask("gemini", "x", "q"); got = "answered"
except ValueError:
    got = "refused"
check("an unknown engine is refused", got, "refused")

# Research by Claude or Codex: the task is checked the same way, and the details come back in the report
from asst import background, daemon as D  # noqa: E402
a = D.Assistant.__new__(D.Assistant); a._ollama = fake(det(("Ravi Kumar", "name")))
seen = []
background.run_agent = lambda engine, task, depth: seen.append(task) or "Get [name 1] a signed bat."
D.SCREEN_CLOUD = True
check("research: the task is screened before it leaves", (a.do_research("gift for Ravi Kumar, pin 4821", "claude", "quick")[0], seen[-1]),
      ("Get Ravi Kumar a signed bat.", "gift for [name 1], pin [secret]"))
a._ollama = fake(fail=True)
try:
    a.do_research("gift for Ravi Kumar", "claude", "quick"); got = "sent"
except RuntimeError:
    got = "not sent"
check("research: a failed check sends nothing", (got, len(seen)), ("not sent", 1))

print(f"\n{passed}/{total} passed")
sys.exit(passed != total)
