"""Which microphone to listen with: only one that belongs to headphones or a headset. Never a camera, a desk or a monitor microphone."""
import json, re, subprocess

CAMERA = re.compile(r"cam\b|camera|webcam|\bc\d{3}\b|brio|facetime|obs", re.I)
HEAD = ("headset", "headphone", "hands-free", "headphones", "earbuds")


def _list(what):
    return json.loads(subprocess.run(["pactl", "-f", "json", "list", what], capture_output=True, text=True, timeout=4).stdout or "[]")


def device(node):
    """The same for the microphone and the speakers of one headset."""
    p = node.get("properties", {}); return p.get("device.id") or p.get("api.bluez5.address") or node["name"]


def on_head(src, sinks):
    """Is this source the microphone of something worn on the head?"""
    p = src.get("properties", {}); name = f"{src['name']} {src.get('description')} {p.get('device.product.name')}"; form = str(p.get("device.form_factor") or "").lower()
    if src.get("monitor_source") or p.get("device.class") == "monitor" or CAMERA.search(name.replace("_", " ")) or form in ("webcam", "camera", "microphone", "speaker", "tv"):
        return False
    ports = {str(x.get("name")): x for x in src.get("ports") or []}; port = ports.get(str(src.get("active_port")), {})
    if port.get("availability") == "not available":
        return False
    plays = [s for s in sinks if device(s) == device(src)]  # a camera has no speakers
    return src["name"].startswith("bluez_input") or form in HEAD or str(port.get("type")).lower() in HEAD or \
        any(str(x.get("type")).lower() in HEAD for s in plays if p.get("device.bus") == "usb" for x in s.get("ports") or [])


def pick(sources=None, sinks=None, default_sink=None):
    """The name of the headphone microphone, or None. With two, the one whose headphones the sound is playing on."""
    sources = _list("sources") if sources is None else sources; sinks = _list("sinks") if sinks is None else sinks
    if not (mine := [s for s in sources if on_head(s, sinks)]):
        return None
    if len(mine) > 1:
        default_sink = default_sink or subprocess.run(["pactl", "get-default-sink"], capture_output=True, text=True, timeout=4).stdout.strip()
        out = next((device(s) for s in sinks if s["name"] == default_sink), None); mine.sort(key=lambda s: device(s) != out)
    return mine[0]["name"]


def on(path, bluetooth):
    """Does the recording have sound yet? A Bluetooth headset gives pure zeros for about a second, until it has changed mode. Others are on at once, and some give zeros while nobody speaks."""
    try:
        with open(path, "rb") as f:
            head = f.read(4096); at = head.find(b"data") + 8
            return at > 8 and (any(head[at:]) or any(f.read()) if bluetooth else len(head) > at)
    except OSError:
        return False


def record(path):
    """Start recording, or return None if no headphones with a microphone are connected. The stream may never move to another microphone, also not if these are unplugged."""
    if not (name := pick()):
        return None
    return subprocess.Popen(["pw-record", "--target", name, "-P", "{ node.dont-fallback=true node.dont-reconnect=true node.dont-move=true }", "--rate", "16000", "--channels", "1", "--format", "s16", path])
