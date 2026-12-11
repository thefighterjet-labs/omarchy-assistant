"""The Ollama models the assistant can use: which are here, which can hear and use tools, and how to fetch one.
Shared by bin/install and the settings panel. Talks only to the local Ollama server."""
import json, re, urllib.request

OLLAMA = "http://127.0.0.1:11434"
# Offered in the settings panel and by bin/install, even before they are downloaded.
SUGGESTED = [
    {"base": "gemma4:e4b-it-qat", "name": "Gemma 4 E4B", "size_gb": 6.1, "note": "Tested. For a 12 GB graphics card"},
    {"base": "gemma4:e2b-it-qat", "name": "Gemma 4 E2B", "size_gb": 4.0, "note": "Smaller and less accurate. For an 8 GB card. Untested"},
]
NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,100}$")   # an Ollama model name, and nothing that could be read as an option


def api(path, body=None, timeout=10):
    req = urllib.request.Request(OLLAMA + path, json.dumps(body).encode() if body is not None else None, {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=timeout))


def alias(base):
    """The assistant's own copy of a model: the same files, with room for its instructions and tools."""
    return "assistant-" + re.sub(r"[^a-z0-9.-]+", "-", base.lower()).strip("-")


def installed():
    return {m["name"].removesuffix(":latest") for m in api("/api/tags").get("models", [])}


def capabilities(name):
    try:
        return set(api("/api/show", {"model": name}).get("capabilities") or [])
    except OSError:
        return set()


def can_assist(name):
    return {"audio", "tools"} <= capabilities(name)


def make_alias(base):
    """FROM base with 8192 tokens of context: the instructions and tools need about 5,500."""
    api("/api/create", {"model": alias(base), "from": base, "parameters": {"num_ctx": 8192}, "stream": False}, timeout=120)
    return alias(base)


def pull(base, progress=lambda pct: None):
    """Downloads a model, calling progress(0..100) as it goes. Raises OSError or ValueError if Ollama refuses."""
    req = urllib.request.Request(OLLAMA + "/api/pull", json.dumps({"model": base, "stream": True}).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        for line in r:
            d = json.loads(line or b"{}")
            if d.get("error"):
                raise ValueError(d["error"])
            if d.get("total"):
                progress(round(100 * d.get("completed", 0) / d["total"]))
