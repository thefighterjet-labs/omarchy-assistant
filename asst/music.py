"""Play a song by name. yt-dlp finds it on YouTube and cliamp, Omarchy's terminal music player, plays the sound in the background without a window.
Spotify's app can't be told to play a song by name without a developer login, so there the search is opened for the user."""
import difflib, json, re, subprocess, time, unicodedata, urllib.parse
from asst import controls
from asst.keep import KEEP

LATIN = re.compile(r"[A-Za-z]")
NOISE = re.compile(r"#\w+|\(.*?\)|\[.*?\]|\b(full|official|lyrical?|lyrics?|video|audio|hd|4k|song|telugu movie|trending title|till now)\b|\|\|?|\bll\b", re.I)

OTHER = re.compile(r"teaser|promo|making of|behind the scenes|\| *BTS|karaoke|reaction|\bcover\b|slowed|remix|\b8d\b|dj mix|\bamv\b", re.I)  # not the song itself, unless asked for


def spoken(title):
    """The part of a YouTube title worth saying. The voice only speaks English letters."""
    for part in re.split(r"\s*\|+\s*|\s+ll\s+", title):
        p = re.sub(r"\s+", " ", NOISE.sub(" ", part)).strip(" -–:,.\u200b\u200c\u200d\ufeff")
        if p and len(LATIN.findall(p)) > len(p) / 2:
            return p[:70]
    return "it"


choose = lambda song, titles: 0  # the daemon puts the local model here


def alike(song, title):
    """How much a title's own song name looks like what was asked for, 0 to 1. Only the part before the first |: after it come film and singers."""
    flat = lambda t: re.sub(r"[^a-z0-9]", "", NOISE.sub(" ", t).lower()); a = flat(song)
    return max((difflib.SequenceMatcher(None, a, flat(p)).ratio() for p in re.split(r"\s*[-–:]\s+|\s+[-–]|\s*title track", title.split("|")[0], flags=re.I) if flat(p)), default=0) if a else 0


def search(song):
    """The best match that is a song: not a live stream, a short or an hour-long mix."""
    song = re.sub(r"\s+(song|songs|music)$", "", song, flags=re.I) or song
    for query in (f"{song} song", song):
        p = subprocess.run(["yt-dlp", "--ignore-config", "--flat-playlist", "--no-warnings", "-J", f"ytsearch10:{query}"], capture_output=True, text=True, timeout=30)
        found = [e for e in (json.loads(p.stdout or "{}") or {}).get("entries") or [] if re.fullmatch(r"[\w-]{11}", str(e.get("id")))]
        if found:
            break
    else:
        raise ValueError("I couldn't search YouTube just now" if p.returncode else f"I couldn't find a song called {song}")
    songs = [e for e in found if 75 <= (e.get("duration") or 0) <= 900] or found[:1]
    if named := [e for e in songs if alike(song, str(e.get("title"))) >= 0.85 and (not (x := OTHER.search(str(e.get("title")))) or x[0].lower() in song.lower())]:
        return max(named, key=lambda e: e.get("view_count") or 0)  # the original is watched more than covers and mixes
    songs = songs[:7]
    best = songs[min(max(choose(song, [f"{e.get('title')} ({e.get('channel')})" for e in songs]), 0), len(songs) - 1)]
    if resembles(song, f"{best.get('title')} | {best.get('channel')}") < 0.6:
        raise ValueError(f"I didn't find a song that fits “{song}”. What would you like to hear? Name a song, a singer, a film, or a kind of music such as lo-fi or jazz")
    return best


def resembles(song, title):
    """The best fit of the request anywhere in a title: 1 for a singer or film named in it, high for a misspelled name, low for something else."""
    flat = lambda t: re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", t).lower()); a, words = flat(song), re.findall(r"\w+", title)
    runs = (flat("".join(words[i:i + n])) for i in range(len(words)) for n in range(1, 6)); whole = flat(title)
    named = [w for w in re.findall(r"\w{4,}", song.lower())]
    return max([difflib.SequenceMatcher(None, a, r).ratio() for r in runs if r] + [sum(flat(w) in whole for w in named) / len(named) if named else 0])


def cliamp(*args, timeout=15):
    return controls.run(["cliamp", *args], timeout)


def state():
    try:
        return json.loads(cliamp("status", "--json", timeout=4))
    except Exception:
        return None


def play(a):
    song = re.sub(r"\s+", " ", str(a.get("song") or "")).strip()[:120]; where = a.get("where")
    if not song:
        raise ValueError("Which song should I play?")
    if where == "spotify":
        controls.launch("xdg-open", "spotify:search:" + urllib.parse.quote(song)); return {"where": "spotify", "song": song}
    hit = search(song); url = "https://www.youtube.com/watch?v=" + hit["id"]; name = spoken(str(hit.get("title")))
    KEEP.want(None)  # not the old song again
    for p, status in controls.players():
        if status == "Playing":
            controls.press(p, "Pause")  # one song at a time
    if where == "youtube_video":
        controls.launch("omarchy", "launch", "browser", url); return {"where": where, "song": name}
    if not state():
        controls.launch("cliamp", "--daemon", "--vol", "0")
        end = time.time() + 8
        while not state():
            if time.time() > end:
                raise ValueError("The music player didn't start")
            time.sleep(0.2)
    for path in (link, link, lambda u: u):  # cliamp's own lookup of a YouTube page takes 13 s, a direct link under 1 s; but a link sometimes fails
        KEEP.want("org.mpris.MediaPlayer2.cliamp")
        if start(path(url), name, hit):
            return {"where": "youtube", "song": name, "playing": True}
    return {"where": "youtube", "song": name, "playing": False}


def link(url):
    """The address of the sound itself. webm, because cliamp failed on some m4a ones."""
    p = subprocess.run(["yt-dlp", "--ignore-config", "--no-warnings", "-f", "bestaudio[ext=webm]/bestaudio", "-g", url], capture_output=True, text=True, timeout=25)
    return p.stdout.strip().split("\n")[0] or url


def start(path, name, hit):
    cliamp("stop"); cliamp("remote", "call", "queue.clear", "--wait")
    cliamp("remote", "call", "track.queue", "--wait", "--params", json.dumps({"track": {"title": name, "artist": str(hit.get("channel") or "")[:60], "path": path, "stream": True, "duration_secs": int(hit.get("duration") or 0)}}))
    cliamp("play"); end = time.time() + (20 if "youtube.com/watch" in path else 5)
    while time.time() < end:
        s = state() or {}
        if s.get("state") == "playing" and s.get("position", 0) > 0:
            return True
        time.sleep(0.15)
    return False


def said(r, a):
    if r["where"] == "spotify":
        return f"I've opened the search for {r['song']} in Spotify. I can't start a song there myself, so press play on the right one. Or I can play it from YouTube."
    if r["where"] == "youtube_video":
        return f"Opening the video: {r['song']}."
    return f"Playing {r['song']}." if r["playing"] else f"I found {r['song']}, but it didn't start playing."
