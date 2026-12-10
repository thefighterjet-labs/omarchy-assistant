"""Good sound and music with a Bluetooth headset. Its microphone and good sound can't work together, so it changes to call quality when the voice key is
pressed, and WirePlumber changes it back only four seconds after the key is let go: in the middle of the answer. Each change also pauses every player.
This changes it back at once, lets the voice wait for that, and starts the music again."""
import subprocess, threading, time
from asst import controls, mic

STEP = 0.25
LONGEST = 40      # seconds after the key is let go; then whatever is paused stays paused


def card():
    """(name, profile) of the Bluetooth headset, or None."""
    return next(((c["name"], c.get("active_profile") or "") for c in mic._list("cards") if c["name"].startswith("bluez_card")), None)


def kind(c):
    """"music", "microphone", or None without a Bluetooth headset."""
    return None if c is None else "microphone" if c[1].startswith(("headset", "handsfree", "bap-duplex")) else "music"


def busy():
    """Is another program listening through the headset, a call for example? Then it stays as it is."""
    mine = {s["index"] for s in mic._list("sources") if s["name"].startswith("bluez_input")}
    return any(o.get("source") in mine for o in mic._list("source-outputs"))


def change(c):
    subprocess.run(["pactl", "set-card-profile", *c], capture_output=True, timeout=4, check=True)


class Keep:
    def __init__(self):
        self.player, self.turn, self.watching = None, 0, False   # player: the one that should be playing when the headset is back
        self.good, self.settled = None, threading.Event(); self.settled.set()   # good: the headset and its profile for music, as it was before the key

    def pressed(self):
        """The key goes down: what is on? Asked at once, because everything is paused half a second later."""
        self.turn += 1; pending = self.watching   # still waiting for the headset from the last time: that player counts
        def look():
            try:
                c = card()
                if kind(c) == "music":
                    self.good = c
                elif not pending or not c or not self.good or c[0] != self.good[0]:   # in a call already, or another headset: not ours to change
                    self.good = None
            except Exception:
                self.good = None
            try:
                on = [p for p, s in controls.players() if s == "Playing"]
            except Exception:
                on = []
            if on or not pending:
                self.player = on[0] if on else None
        threading.Thread(target=look, daemon=True).start()

    def want(self, player):
        """The assistant started this player; None: it was told to pause."""
        self.player = player

    def released(self):
        self.watching = True; self.settled.clear(); threading.Thread(target=self._watch, args=(self.turn,), daemon=True).start()

    def wait(self, longest=2.5):
        """Before the voice starts: until the headset is back, so that the sound doesn't change in the middle of a sentence."""
        self.settled.wait(longest)

    def _watch(self, turn):
        try:
            start = time.monotonic(); end = start + LONGEST; back, seen, done, tries = 0, False, False, 0
            while (now := kind(c := card())) and time.monotonic() < end and turn == self.turn:   # a new press has its own watch
                if now == "microphone":
                    back, seen, done = 0, True, False
                    if not self.good or self.good[0] != c[0] or busy():
                        self.settled.set()
                    elif tries < 2 and turn == self.turn:
                        tries += 1
                        try:
                            change(self.good)
                        except Exception as e:   # WirePlumber still does it, only later
                            print(f"changing the headset back failed: {type(e).__name__}", flush=True)
                else:
                    back = back or time.monotonic(); quiet = time.monotonic() - back
                    if quiet >= (STEP if seen else 0) and not self.settled.is_set():
                        self.settled.set()
                        if seen:
                            print(f"headset back to music {time.monotonic() - start:.1f} s after the key", flush=True)
                    if quiet > 1 and seen and not done:   # the pause comes with the change. Once only: a later pause is the user's own
                        done = True
                        if self.player and dict(controls.players()).get(self.player) == "Paused":
                            controls.press(self.player, "Play")
                    if quiet > (2 if seen else 3):   # after a quick tap the change may still be on its way
                        break
                time.sleep(STEP)
        except Exception as e:
            print(f"keeping the music going failed: {type(e).__name__}", flush=True)
        if turn == self.turn:
            self.player, self.watching = None, False; self.settled.set()


KEEP = Keep()
