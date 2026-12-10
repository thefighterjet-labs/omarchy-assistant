"""The tests share the model with the assistant the user is using. Wait until that one has been idle for a few seconds."""
import json, os, time
STATE = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "omarchy-assistant", "state.json")


def wait(quiet=4):
    while True:
        try:
            s = json.load(open(STATE))
        except (OSError, ValueError):
            return
        if s["state"] == "idle" and time.time() - s["t"] > quiet:
            return
        time.sleep(0.5)
