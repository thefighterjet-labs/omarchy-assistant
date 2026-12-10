"""Any installed app by name, from the same .desktop files as the app launcher."""
import glob, os, re

DIRS = [os.path.expanduser("~/.local/share/applications"), "/usr/local/share/applications", "/usr/share/applications"]
BASIC = {"terminal": "xdg-terminal-exec", "browser": "omarchy launch browser", "files": "omarchy launch files", "editor": "omarchy launch editor ."}
PANELS = {"calendar": "omarchy.clock", "weather": "omarchy.weather"}  # part of Omarchy's bar, not apps
_flat = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())


def installed():
    """{id: {Name, GenericName, Keywords, Comment}}; the user's own file wins over the system's."""
    out = {}
    for d in DIRS:
        for f in sorted(glob.glob(os.path.join(d, "*.desktop"))):
            i = os.path.basename(f)
            if i in out or not re.fullmatch(r"[\w.@ -]+\.desktop", i):  # the id goes into a command line
                continue
            main = open(f, errors="replace").read().split("[Desktop Entry]", 1)[-1].split("\n[", 1)[0]
            out[i] = dict(l.split("=", 1) for l in main.splitlines() if re.match(r"(Name|GenericName|Keywords|Comment|NoDisplay|Hidden)=", l))
    return {i: e for i, e in out.items() if e.get("Name") and "true" not in (e.get("NoDisplay"), e.get("Hidden"))}


def find(name):
    """(what to call it, how to start it) or None."""
    key = re.sub(r"^(the|my)\s+|\s+app$", "", str(name).strip().lower())
    if key in BASIC:
        return key, BASIC[key]
    if key in PANELS:
        return key, f"omarchy shell {PANELS[key]} open"
    w, best = _flat(key), (0, None)
    if not w:
        return None
    import difflib
    for i, e in installed().items():
        n = _flat(e["Name"]); words = lambda k: re.findall(r"[a-z0-9]+", e.get(k, "").lower())
        score = 100 if n == w else 80 if n.startswith(w) else 70 if key in words("Name") else 60 if len(w) > 3 and w in n else 55 if len(w) > 3 and w in _flat(i) else 50 if _flat(e.get("GenericName", "")) == w else \
            40 if key in words("Keywords") else 35 if key in words("GenericName") + words("Comment") else 30 * (r := difflib.SequenceMatcher(None, w, n).ratio()) * (r > 0.75)
        if score > best[0]:
            best = score, (e["Name"], f"uwsm-app -- gtk-launch '{i}'")
    return best[1]


def prepare(name, a):
    asked = a.get("apps") or []; asked = [asked] if isinstance(asked, str) else asked[:4]
    found = [(x, find(x)) for x in asked]
    if not found:
        raise ValueError("Which app should I open?")
    missing = [str(x) for x, f in found if not f]; found = [(x, f) for x, f in found if f]
    if not found:
        raise ValueError(f"I can't find an app called {' or '.join(missing)} on this computer")
    return {**a, "apps": [f[0] for _, f in found], "_cmd": {f[0]: f[1] for _, f in found}, "_unknown": missing}
