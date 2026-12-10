"""Runs inside the service's sandbox and checks that what must be blocked is blocked and what the assistant needs still works.
   python bench/sandbox_check.py [--claude]     (--claude also asks Haiku one tiny question)
It starts itself again under systemd with the [Service] limits from systemd/omarchy-assistant.service. Never touches a real disk:
blocking by path is also proved on a decoy folder.
"""
import glob, json, os, socket, stat, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path[:0] = [ROOT, os.path.join(ROOT, "extra")]
LIMITS = ("PrivateDevices", "InaccessiblePaths", "NoNewPrivileges", "ProtectSystem", "ProtectHome", "PrivateTmp", "ReadWritePaths")


def outside():
    decoy = tempfile.mkdtemp(prefix="asst-decoy-", dir=os.environ["XDG_RUNTIME_DIR"]); open(os.path.join(decoy, "photo.jpg"), "w").write("x")
    props = [l.strip() for l in open(os.path.join(ROOT, "systemd", "omarchy-assistant.service")) if l.split("=")[0] in LIMITS]
    args = [x for p in props + [f"InaccessiblePaths={decoy}"] for x in ("-p", p.replace("%h", os.path.expanduser("~")).replace("%t", os.environ["XDG_RUNTIME_DIR"]))]
    sys.exit(subprocess.run(["systemd-run", "--user", "--pipe", "--wait", "--collect", "--quiet", *args, f"--setenv=DECOY={decoy}", f"--setenv=PYTHONPATH={ROOT}/extra",
                             sys.executable, os.path.abspath(__file__), "--inside", *sys.argv[1:]]).returncode)


def refused(f):
    try:
        f(); return False
    except (OSError, PermissionError):
        return True


def works(*argv, timeout=20):
    p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
    return p.returncode == 0 or print("     ", (p.stderr or p.stdout).strip()[-300:])


def inside():
    from asst import controls, files, gcal, notes, pc, tools
    home = os.path.expanduser("~"); box = os.path.join(home, ".local/state/omarchy-assistant")
    closed = lambda d: not os.path.exists(d) or refused(lambda: os.listdir(d))
    bus = lambda: socket.socket(socket.AF_UNIX).connect("/run/dbus/system_bus_socket")
    write = lambda p: open(p, "x").close()
    checks = {
        "blocked: decoy folder": lambda: closed(os.environ["DECOY"]),
        "blocked: /mnt, /media, /run/media": lambda: all(map(closed, ("/mnt", "/media", "/run/media"))),
        "blocked: disk devices": lambda: not any(stat.S_ISBLK(os.stat(p).st_mode) for p in glob.glob("/dev/*")),
        "blocked: system bus (udisks)": lambda: refused(bus),
        "blocked: writing in home": lambda: refused(lambda: write(os.path.join(home, "asst-sandbox-test"))),
        "blocked: writing in the project": lambda: refused(lambda: write(os.path.join(ROOT, "asst-sandbox-test"))),
        "works: own data": lambda: os.access(box, os.W_OK),
        "works: windows": lambda: "untrusted_content" in tools.execute("list_windows", {}),
        "works: screenshot": lambda: works("grim", "-l", "1", os.path.join(os.environ["XDG_RUNTIME_DIR"], "omarchy-assistant", "sandbox.png")),
        "works: reminders": lambda: "reminders" in tools.execute("list_reminders", {}),
        "works: agents": lambda: "untrusted_content" in tools.execute("agent_status", {}),
        "works: plan usage": lambda: any("%" in l for l in tools.execute("usage_report", {})["report"]),
        "works: notes": lambda: "todos" in notes.run("list_todos", {}),
        "works: superwhisper": lambda: works("superwhisper", "status"),
        "works: sound": lambda: works("pw-cli", "info", "0"),
        "works: volume (read)": lambda: controls.volume()[1] >= 0,
        "works: brightness, Wi-Fi, Bluetooth (read, sent out)": lambda: "Wi-Fi: on" in pc.connections(),
        "works: graphics card (sent out)": lambda: "Graphics card" in pc.performance(),
        "works: media players": lambda: controls.players() is not None,
        "works: finding files": lambda: sum(1 for _ in files.everything()) > 0,
        "works: do not disturb": lambda: controls.run(["omarchy", "shell", "notifications", "isDnd"]) in ("on", "off"),
        "works: calendar's private copy": lambda: gcal.private_write(os.path.join(gcal.BOX, "calendar-test"), b"x") is None and stat.S_IMODE(os.stat(os.path.join(gcal.BOX, "calendar-test")).st_mode) == 0o600,
        "works: reaching Google Calendar": lambda: refused(lambda: gcal.download("https://calendar.google.com/calendar/ical/nobody/private-0/basic.ics")) and bool(socket.create_connection(("calendar.google.com", 443), 8)),
        "works: reaching Gmail": lambda: bool(socket.create_connection(("gmail.googleapis.com", 443), 8)) and bool(socket.create_connection(("oauth2.googleapis.com", 443), 8)),
        "works: claude CLI": lambda: works("claude", "--version"),
    }
    if "--claude" in sys.argv:
        from asst import background
        checks["works: Claude answers"] = lambda: bool(background.run_claude("Without searching, what is 2 plus 2?"))
    bad = 0
    for name, f in checks.items():
        try:
            ok = bool(f())
        except Exception as e:
            ok = False; print("     ", repr(e)[:300])
        bad += not ok; print("PASS" if ok else "FAIL", name, flush=True)
    sys.exit(bool(bad))


inside() if "--inside" in sys.argv else outside()
