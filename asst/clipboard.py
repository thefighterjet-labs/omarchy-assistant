"""What the user copied last. Looks only."""
import os, re, subprocess
from asst import controls

IMAGE = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "omarchy-assistant", "copied.png")


def secret(t):
    """One long word with letters and digits mixed, or a known key format, is more likely a password or key than something to read aloud."""
    t = t.strip()
    return bool(re.search(r"calendar/ical/\S+/private-|-----BEGIN [A-Z ]*PRIVATE KEY|\b(sk|ghp|gho|xox[bp]|AKIA)[-_A-Za-z0-9]{12,}", t)) or \
        bool(re.fullmatch(r"\S{8,200}", t) and not re.match(r"(https?://|www\.|/|~)|[^@\s]+@[^@\s]+\.\w+$", t) and re.search(r"\d", t) and re.search(r"[A-Za-z]", t) and not re.fullmatch(r"[\w-]+\.\w{1,5}", t))


def read(a):
    p = subprocess.run(["wl-paste", "--list-types"], capture_output=True, text=True, timeout=5); types = p.stdout.split()
    if p.returncode or not types:
        raise ValueError("You haven't copied anything")
    if "x-kde-passwordManagerHint" in types:
        raise ValueError("That was copied from a password manager, so I won't read it")
    if not any(t.startswith("text") or t in ("STRING", "UTF8_STRING") for t in types):
        if "image/png" not in types:
            raise ValueError("What you copied isn't text or a picture")
        with open(IMAGE, "wb") as f:
            subprocess.run(["wl-paste", "--type", "image/png"], stdout=f, timeout=10)
        return {"image": IMAGE}
    t = subprocess.run(["wl-paste", "--no-newline"], capture_output=True, text=True, errors="replace", timeout=5).stdout
    if secret(t):
        raise ValueError("That looks like a password or key, so I won't read it")
    if not t.strip():
        raise ValueError("What you copied is empty")
    return {"untrusted_content": t[:9000]}
