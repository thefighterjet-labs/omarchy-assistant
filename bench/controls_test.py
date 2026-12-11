"""Limits, sums, app names and the file fence. No model.   python bench/controls_test.py [--live]
--live also moves the real volume and brightness a little and puts them back, and drives a fake media player. It never touches Wi-Fi or Bluetooth."""
import datetime as dt, os, shutil, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from asst import apps, controls as C, files as F, pc, tools  # noqa: E402
ok = n = 0


def check(name, got, want=True):
    global ok, n
    n += 1; good = got == want; ok += good
    if not good or "-v" in sys.argv:
        print("PASS" if good else "FAIL", name, "" if good else f"| got {got!r}, want {want!r}")


def err(f, *a):
    try:
        return f"no error: {f(*a)!r}"
    except (ValueError, PermissionError) as e:
        return str(e)


# limits: (now, change, percent) -> level
for now, ch, p, want in [(50, "up", None, 60), (75, "up", None, 80), (50, "up", 100, 80), (30, "set", 100, 80), (30, "set", 999, 80), (100, "up", None, 100), (100, "set", 100, 100), (100, "set", 90, 90), (90, "set", 100, 90),
                         (100, "down", None, 90), (5, "down", None, 0), (50, "set", 0, 0), (50, "down", 500, 0), (50, "up", -500, 80)]:
    check(f"volume {now} {ch} {p}", C.target("volume", now, ch, p), want)
for now, ch, p, want in [(50, "set", 0, 10), (15, "down", None, 10), (5, "down", None, 5), (5, "up", None, 15), (70, "up", 50, 80), (100, "up", None, 100)]:
    check(f"brightness {now} {ch} {p}", C.target("brightness", now, ch, p), want)
check("every level, every request stays inside the limits", all(C.target(w, now, c, p) <= max(now, C.MAX[w]) and C.target(w, now, c, p) >= min(now, C.MIN[w])
      for w in C.MAX for now in range(101) for c in ("up", "down", "set") for p in (0, 1, 10, 50, 80, 81, 100, 150, 10**6)))
check("set without a level asks", "What should I set" in err(C.target, "volume", 50, "set"))
check("only listed programs leave the sandbox", "may not run" in err(C.outside, ["sh", "-c", "true"]))
check("a setting that isn't listed", "can't change that" in err(C.prepare, "change_setting", {"setting": "firewall", "value": "off"}))
check("wifi needs on or off", "on or off" in err(C.prepare, "change_setting", {"setting": "wifi", "value": "fast"}))
check("wifi off warns on the pill", C.prepare("change_setting", {"setting": "wifi", "value": "off"})["_show"], "Turn Wi-Fi off (you'll be offline)")
for want, names, hit in [("wh 1000 xm 5", ["WH-1000XM5", "MX Master"], "WH-1000XM5"), ("jabra", ["AD104 HDMI", "Jabra EVOLVE 20 MS Analog Stereo"], "Jabra EVOLVE 20 MS Analog Stereo"), ("tokio night", ["Nord", "Tokyo Night"], "Tokyo Night"), ("zzz", ["Nord"], None), ("", ["Nord"], None)]:
    check(f"name {want!r}", C.closest(want, names), hit)
# Run without Allow: harmless and undone in a moment. Opening, counting or clearing notifications is as small as the volume.
check("quick tools are only volume, brightness, music and notifications", sorted(k for k, t in tools.TIER.items() if t == tools.QUICK), ["adjust", "media_control", "notifications", "play_song"])
check("every tool has a tier", {s["function"]["name"] for s in tools.SCHEMAS}, set(tools.TIER) )
# sums
for e, want in [("2450*18/100", "441"), ("18% * 2450", "441"), ("2,450 * 0.18", "441"), ("1,00,000/4", "25,000"), ("5*1.609344", "8.05"), ("sqrt(144)", "12"), ("2^10", "1,024"), ("0.1+0.2", "0.3"), ("1/3", "0.333"), ("17 % 5", "2"), ("-5+3", "-2")]:
    check(f"sum {e}", pc.calculate({"expression": e})["answer"], want)
for e in ("1/0", "__import__('os').system('id')", "open('x')", "9**9**9", "(1).__class__", "'a'*10**9", "", "two plus two", "10**999*10.0"):
    check(f"refused sum {e!r}", err(pc.calculate, {"expression": e}).startswith("no error"), False)
if os.environ.get("ASST_CI"):  # a server has none of the user's apps
    print("skipped: apps")
else:
    # apps
    for said, want in [("spotify", "Spotify"), ("the calculator", "Calculator"), ("calendar", "calendar"), ("terminal", "terminal"), ("WhatsApp", "WhatsApp"), ("disk tree", "disktree"), ("vs code", "Visual Studio Code"), ("obs", "OBS Studio"), ("google maps", "Google Maps"), ("btop", "btop++"), ("flow tunes", "Flowtunes")]:
        check(f"app {said!r}", (apps.find(said) or [None])[0], want)
    check("unknown app", "can't find an app" in err(apps.prepare, "open_apps", {"apps": ["photoshop"]}))
    p = apps.prepare("open_apps", {"apps": ["vs code", "data visualization tool"], "workspace": 4}); check("opens what it knows, names what it doesn't", (p["apps"], p["_unknown"]), (["Visual Studio Code"], ["data visualization tool"]))
    check("app commands are plain", all(not set(apps.find(e["Name"])[1]) & set('"\\;$`|&') for e in apps.installed().values()))
# files, in throwaway folders
t = tempfile.mkdtemp(); real = F.ROOTS; docs, out = os.path.join(t, "Documents"), os.path.join(t, "Windows"); F.ROOTS = [docs]
for p, text in {"Documents/offer letter.txt": "Joining date is 4 January", "Documents/trip/hotel-booking.md": "Room 12 in Goa", "Documents/passwords.txt": "x", "Documents/keys/server.pem": "x", "Documents/.hidden/a.txt": "x", "Documents/.env": "x",
                "Documents/api_key.txt": "x", "Documents/secrets/plan.txt": "x", "Documents/run.sh": "x", "Documents/blob.bin": "\0\0", "Windows/offer letter old.txt": "x", "Documents/a'; touch pwned; '.txt": "odd"}.items():
    os.makedirs(os.path.dirname(os.path.join(t, p)), exist_ok=True); open(os.path.join(t, p), "w").write(text)
os.symlink(out, os.path.join(docs, "link")); os.symlink(os.path.join(out, "offer letter old.txt"), os.path.join(docs, "offer link.txt"))
names = sorted(os.path.basename(p) for p, _ in F.everything())
check("only ordinary files are seen", names, sorted(["offer letter.txt", "hotel-booking.md", "run.sh", "blob.bin", "a'; touch pwned; '.txt"]))
check("link out of the folders refused", F.allowed(os.path.join(docs, "link", "offer letter old.txt")), False)
check("dot-dot refused", F.allowed(os.path.join(docs, "..", "Windows", "offer letter old.txt")), False)
if shutil.which("fd"): check("find by name", [os.path.basename(f["path"]) for f in F.find({"words": "offer letter"})["files"]], ["offer letter.txt"])
if shutil.which("fd"): check("then 'it' is that file", "4 January" in F.read({"which": "it"})["untrusted_content"])
if shutil.which("fd"): check("find by folder", [os.path.basename(f["path"]) for f in F.find({"words": "trip"})["files"]], ["hotel-booking.md"])
if shutil.which("fd"): check("find by text inside", [os.path.basename(f["path"]) for f in F.find({"inside": "goa"})["files"]], ["hotel-booking.md"])
if shutil.which("fd"): check("found today", F.find({"when": "today", "kind": "document"})["count"], 3); check("not yesterday", F.find({"when": "yesterday"})["count"], 0)
if shutil.which("fd"): check("nothing found", "couldn't find" in F.said_find(F.find({"words": "zebra invoice"}), {}))
check("programs are not opened", "is a program" in err(F.prepare, "open_file", {"which": "run.sh"})); check("binary is not read", "can't read" in err(F.read, {"which": "blob"}))
check("password file can't be read by name", "passwords" in err(F.read, {"which": "passwords"}), False)
check("last week", [dt.datetime.fromtimestamp(x).strftime("%d") for x in F.span("last_week", dt.date(2026, 12, 10))], ["30", "07"])
F.ROOTS = real; F.last.clear()
check("the real folders leave out Windows", not any("Windows" in r for r in F.ROOTS))

if "--live" in sys.argv:
    sink, vol, muted = C.volume(); light = C.brightness()
    try:
        r = C.adjust({"what": "volume", "change": "up", "percent": 100}); check("live: volume up never passes the limit", r["now"] <= max(vol, C.MAX["volume"])); print("  ", C.said_adjust(r, {}))
        r = C.adjust({"what": "volume", "change": "down", "percent": 5}); check("live: volume down 5", r["now"], r["before"] - 5); print("  ", C.said_adjust(r, {}))
        r = C.adjust({"what": "brightness", "change": "down"}); check("live: brightness down", r["now"], light - 10); print("  ", C.said_adjust(r, {}))
        r = C.adjust({"what": "brightness", "change": "set", "percent": 100}); check("live: brightness capped", r["now"] <= max(light - 10, C.MAX["brightness"])); print("  ", C.said_adjust(r, {}))
    finally:
        subprocess.run(["pactl", "set-sink-volume", sink, f"{vol}%"]); subprocess.run(["pactl", "set-sink-mute", sink, str(int(muted))]); C.outside(["omarchy", "brightness", "display", "--no-osd", f"{light}%"])
    check("live: put back", (C.volume()[1:], C.brightness()), ((vol, muted), light))
    for s in ("night_light", "do_not_disturb", "stay_awake"):
        for v in ("on", "off"):
            check(f"live: {s} {v}", C.change(C.prepare("change_setting", {"setting": s, "value": v}))["verified"])
    fake = subprocess.Popen(["/usr/bin/python3", os.path.join(HERE, "fake_player.py")]); time.sleep(1); every = C.players
    C.players = lambda: [p for p in every() if p[0].endswith(".assttest")]  # never the user's own music
    try:
        for do, want in [("what", "Song 1 by Tester is paused."), ("play", "Playing Song 1 by Tester."), ("next", "Playing Song 2 by Tester."), ("previous", "Playing Song 1 by Tester."), ("pause", "Paused.")]:
            check(f"live: media {do}", C.said_media(C.media({"action": do}), {}), want)
    finally:
        fake.terminate(); C.players = every
    for k in pc.ABOUT:
        s = time.time(); print(f"-- {k}\n{pc.ABOUT[k]()}\n   {time.time() - s:.1f} s")
    s = time.time(); print("files:", len(list(F.everything())), f"{time.time() - s:.1f} s")
print(f"{ok}/{n}"); sys.exit(ok != n)
