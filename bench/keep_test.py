"""Music and a Bluetooth headset that behaves like the real one: every change of mode pauses all players. No sound, no model.   python bench/keep_test.py"""
import os, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from asst import controls, keep  # noqa: E402
ok = bad = 0


def check(name, good, more=""):
    global ok, bad
    ok += bool(good); bad += not good; print("PASS" if good else "FAIL", name, "" if good else more, flush=True)


class World:
    """up(): the microphone opens, 0.5 s later the headset changes. down(): it closes, 4 s later the headset changes back."""
    def __init__(self, bluetooth=True, **players):
        keep.KEEP.turn += 1; time.sleep(0.6)   # ends the watch of the scene before
        self.p, self.mode, self.bt, self.n, self.log = dict(players), "music", bluetooth, 0, []
        controls.players = lambda: sorted(self.p.items(), key=lambda x: x[1] != "Playing"); controls.press = lambda p, m: (self.log.append((p, m)), self.p.update({p: {"Play": "Playing", "Pause": "Paused"}[m]}))
        self.call, self.stuck = False, False
        keep.card = lambda: ("bluez_card.x", {"music": "a2dp-sink-sbc", "microphone": "headset-head-unit"}[self.mode]) if self.bt else None
        keep.busy = lambda: self.call; keep.change = self.set; self.k = keep.KEEP = keep.Keep()

    def change(self, to, after):
        self.n += 1; n = self.n

        def go():
            time.sleep(after)
            if n == self.n and self.mode != to and self.bt:
                self.p.update({p: "Paused" for p, s in self.p.items() if s == "Playing"}); self.mode = to
        threading.Thread(target=go, daemon=True).start()

    def set(self, c):
        """The assistant's own change; like the real one it pauses everything."""
        self.log.append(c[1])
        if self.stuck:
            raise OSError
        self.p.update({p: "Paused" for p in self.p}); self.mode = "music"

    def down(self):
        self.k.pressed(); self.change("microphone", 0.5)

    def up(self):
        self.k.released(); self.change("music", 4)


w = World(song="Playing"); w.down(); time.sleep(2); check("the headset pauses the song while you talk", w.p["song"] == "Paused"); w.up(); time.sleep(6.5); check("it goes on afterwards", w.p["song"] == "Playing", w.log)
w.p["song"] = "Paused"; time.sleep(2.5); check("a pause of your own later stays", w.p["song"] == "Paused")
w = World(song="Paused"); w.down(); time.sleep(1.5); w.up(); time.sleep(6.5); check("a song that was paused stays paused", w.p["song"] == "Paused", w.log)
w = World(song="Paused"); w.down(); time.sleep(1.5); w.up(); time.sleep(1); controls.press("song", "Play"); w.k.want("song"); time.sleep(6); check("“resume the song” lasts", w.p["song"] == "Playing", w.log)
w = World(song="Playing"); w.down(); time.sleep(1.5); w.up(); time.sleep(2.5); w.k.want(None); w.p["song"] = "Paused"; time.sleep(4); check("“pause the music” lasts", w.p["song"] == "Paused", w.log)
w = World(song="Playing"); w.down(); time.sleep(1.5); w.up(); time.sleep(2); w.down(); time.sleep(1.5); w.up(); time.sleep(6.5); check("two requests in a row: it still goes on", w.p["song"] == "Playing", w.log)
w = World(song="Playing", film="Paused"); w.down(); time.sleep(1.5); w.up(); time.sleep(6.5); check("only what was on goes on", w.p == {"song": "Playing", "film": "Paused"}, w.p)
w = World(song="Playing"); w.down(); time.sleep(0.1); w.up(); time.sleep(6.5); check("a quick tap leaves the song on", w.p["song"] == "Playing", w.log)
w = World(False, song="Playing"); w.down(); time.sleep(1); w.up(); time.sleep(1); check("a headset with a cable: nothing is touched", w.p["song"] == "Playing" and not w.log, w.log)
w = World(song="Playing"); w.down(); time.sleep(1.5); w.up(); t = time.monotonic(); w.k.wait(); t = time.monotonic() - t
check("good sound is back before the voice starts, within a second", w.mode == "music" and t < 1, (w.mode, t)); n = len(w.log); time.sleep(5); check("and it is changed only once", w.log.count("a2dp-sink-sbc") == 1, w.log)
w = World(song="Paused"); w.down(); time.sleep(1.5); w.call = True; w.up(); t = time.monotonic(); w.k.wait(); check("a call on the headset: left alone, the voice doesn't wait", w.mode == "microphone" and "a2dp-sink-sbc" not in w.log and time.monotonic() - t < 0.5, w.log)
w = World(song="Paused"); w.mode = "microphone"; w.down(); time.sleep(1); w.k.released(); time.sleep(1); check("already in call mode before the key: left alone", w.mode == "microphone" and not w.log, w.log)
w = World(song="Playing"); w.stuck = True; w.down(); time.sleep(1.5); w.up(); t = time.monotonic(); w.k.wait(); t = time.monotonic() - t; check("if the change fails the voice still comes", 2 < t < 3, t); time.sleep(5); check("and the song goes on after the system's own change", w.p["song"] == "Playing", w.log)
print(f"{ok}/{ok + bad}"); sys.exit(bool(bad))
