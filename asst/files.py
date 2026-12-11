"""Find, read and open the user's files. Only in these folders, never hidden files, never what looks like a password or key, and never
through a link that leads out of them (the Windows disk is off limits). There is no way to change, move or delete a file here."""
import datetime as dt, os, re, subprocess, zipfile

HOME = os.path.expanduser("~")
ROOTS = [os.path.join(HOME, d) for d in ("Documents", "Downloads", "Pictures", "Music", "Videos", "Projects")]
SKIP = ("node_modules", ".git", "venv", "__pycache__", "site-packages", "target", "dist", "build", "zennotes")  # notes have their own tool
SECRET = re.compile(r"passw|passphrase|secret|credential|\btokens?\b|api[ _-]?key|private[ _-]?key|id_(rsa|ed25519|ecdsa)|recovery|seed[ _-]?phrase|wallet|\.(env|pem|key|p12|pfx|kdbx?|gpg|asc|ovpn|keystore|jks)(\.|$)|^\.?env(\.|$)|cookies|\botp\b|2fa", re.I)
RUNS = (".desktop", ".appimage", ".exe", ".msi", ".bat", ".sh", ".run", ".jar", ".py", ".deb", ".rpm", ".flatpakref")
KINDS = {"pdf": "pdf", "document": "pdf doc docx odt rtf txt md epub", "spreadsheet": "xls xlsx ods csv", "slides": "ppt pptx odp",
         "picture": "png jpg jpeg webp gif heic svg bmp avif", "video": "mp4 mkv mov webm avi m4v", "music": "mp3 flac m4a ogg opus wav aac", "archive": "zip tar gz xz zst 7z rar iso"}
WHEN = ("today", "yesterday", "this_week", "last_week", "this_month", "last_month")
last = []  # what was found last, so "open it" means one of these


def allowed(path):
    real = os.path.realpath(path); root = next((r for r in ROOTS if real.startswith(os.path.realpath(r) + os.sep)), None)
    return bool(root) and not any(p.startswith(".") or SECRET.search(p) for p in real[len(os.path.realpath(root)) + 1:].split(os.sep))


def span(when, today=None):
    d = today or dt.date.today(); day = dt.timedelta(days=1); mon = d - day * d.weekday(); first = d.replace(day=1)
    a, b = {"today": (d, d + day), "yesterday": (d - day, d), "this_week": (mon, d + day), "last_week": (mon - 7 * day, mon),
            "this_month": (first, d + day), "last_month": ((first - day).replace(day=1), first)}[when]
    return tuple(dt.datetime.combine(x, dt.time()).timestamp() for x in (a, b))


def everything():
    argv = ["fd", "--type", "f", "--no-ignore", "--one-file-system", "--absolute-path", *(x for s in SKIP for x in ("--exclude", s)), ".", *filter(os.path.isdir, ROOTS)]
    for p in subprocess.run(argv, capture_output=True, text=True, errors="replace", timeout=15).stdout.splitlines():
        if allowed(p):
            try:
                yield p, os.stat(p).st_mtime
            except OSError:
                pass


_words = lambda s: [w for w in re.findall(r"[^\W_]+", str(s or "").lower())]


def score(path, words):
    """How many of the words are in the file's name (or, for less, in its folders)."""
    name = os.path.basename(path).lower(); folder = os.path.dirname(path).removeprefix(HOME).lower(); flat = re.sub(r"[\W_]+", "", name)
    return sum(1 if w in name or w in flat else 0.5 if w in folder else 0 for w in words) / len(words)


def contains(paths, words):
    """The files whose text has every word. Text files and PDFs, newest 400, in a few seconds at most."""
    out, end = [], dt.datetime.now() + dt.timedelta(seconds=12)
    for p in paths[:400]:
        if dt.datetime.now() > end or len(out) >= 5:
            break
        try:
            t = text_of(p, 200_000).lower()
        except Exception:
            continue
        if all(w in t for w in words):
            out.append(p)
    return out


def find(a):
    words, kind, when, inside = _words(a.get("words")), a.get("kind"), a.get("when"), _words(a.get("inside"))
    exts = tuple("." + e for e in KINDS[kind].split()) if kind in KINDS else None
    files = [(p, t) for p, t in everything() if not exts or p.lower().endswith(exts)]
    if when in WHEN:
        lo, hi = span(when); files = [(p, t) for p, t in files if lo <= t < hi]
    if words:
        s = {p: score(p, words) for p, _ in files}; top = max(s.values(), default=0)
        files = [(p, t) for p, t in files if s[p] >= max(0.5, top - 0.01)]
    files = [p for p, _ in sorted(files, key=lambda f: -f[1])]
    if inside:
        files = contains(files, inside)
    last[:] = files[:5]
    return {"count": len(files), "files": [{"path": p, "t": os.stat(p).st_mtime} for p in last]}


def said_find(r, a):
    if not r["files"]:
        return "I couldn't find a file like that in your documents, downloads, pictures, music, videos or projects."
    def one(f):
        d = (dt.date.today() - dt.date.fromtimestamp(f["t"])).days; day = {0: "today", 1: "yesterday"}.get(d) or dt.date.fromtimestamp(f["t"]).strftime("%-d %B" + (" %Y" if d > 300 else ""))
        return f"{os.path.basename(f['path'])} in {os.path.basename(os.path.dirname(f['path']))}, from {day}"
    few = r["files"][:3]
    return ("I found " if r["count"] == 1 else f"I found {r['count']}. The newest {'are' if len(few) > 1 else 'is'} ") + "; ".join(map(one, few)) + "."


def pick(which):
    """The one file meant: from the last results if the words fit there, else a new search, else (for "it") the first result."""
    words = [w for w in _words(which) if w not in ("the", "file", "it", "that", "this", "one", "my", "first", "document")]
    known = [p for p in last if os.path.exists(p) and allowed(p)]
    if words:
        for pool in (known, None):
            pool = [p for p, _ in sorted(everything(), key=lambda f: -f[1])] if pool is None else pool
            best = max(pool, key=lambda p: score(p, words), default=None)
            if best and score(best, words) >= 0.6:
                return best
        raise ValueError("I couldn't find that file")
    if not known:
        raise ValueError("Which file do you mean?")
    return known[0]


def text_of(path, limit=9000):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".pdf":
        return subprocess.run(["pdftotext", "-l", "15", "-q", path, "-"], capture_output=True, text=True, errors="replace", timeout=10).stdout[:limit]
    if ext in (".docx", ".pptx", ".xlsx", ".odt", ".odp", ".ods"):
        with zipfile.ZipFile(path) as z:
            parts = [i for i in z.infolist() if re.fullmatch(r"word/document\.xml|ppt/slides/slide\d+\.xml|xl/sharedStrings\.xml|content\.xml", i.filename) and i.file_size < 20_000_000]
            xml = " ".join(z.read(i).decode("utf-8", "replace") for i in parts[:40])
        return re.sub(r"[ \t]+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"</(w:p|a:p|text:p|si)>", "\n", xml)))[:limit]
    with open(path, "rb") as f:
        raw = f.read(limit * 2)
    if b"\0" in raw:
        raise ValueError("I can't read that kind of file, but I can open it for you")
    return raw.decode("utf-8", "replace")[:limit]


def prepare(name, a):
    p = pick(a.get("which"))
    if p.lower().endswith(RUNS) or os.access(p, os.X_OK):
        raise ValueError(f"{os.path.basename(p)} is a program, so I won't open it. You can start it yourself")
    return {"path": p, "_show": f"Open {os.path.basename(p)} from {os.path.dirname(p).replace(HOME, '~')}"}


def read(a):
    p = pick(a.get("which")); t = text_of(p)
    if not t.strip():
        raise ValueError(f"There is no readable text in {os.path.basename(p)}. I can open it for you")
    return {"untrusted_content": f"File: {os.path.basename(p)}\n\n{t}"}
