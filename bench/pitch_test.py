"""Pitch: the setting's rule, and real Kokoro audio measured. Each step must sound higher than the one below, within a
semitone of its target, and keep the length about the same. Kokoro's own pitch moves about 3% and its pauses stretch
unevenly when it talks slower or faster (measured 2026-12-16), so a semitone and 10% are the honest tolerances. Needs the voice files (bin/setup); no model, no running assistant."""
import os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from asst import settings, speech  # noqa: E402

passed = total = 0


def check(name, ok, detail=""):
    global passed, total
    total += 1; passed += bool(ok)
    print(("ok   " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""))


for v, want in [(0, 0.0), ("2", 2.0), (-4, -4.0), ("1.5", 1.5), (5, None), ("1.3", None), ("x", None), (True, None), (float("nan"), None), (None, None)]:
    check(f"pitch({v!r}) is {want}", speech.pitch(v) == want, repr(speech.pitch(v)))


def f0(audio, rate):
    """The voice's median frequency, from autocorrelation of loud 40 ms frames (75–400 Hz)."""
    n = int(0.04 * rate); out = []
    loud = np.percentile(np.abs(audio), 90) * 0.3
    for s in range(0, len(audio) - n, n // 2):
        x = audio[s:s + n]
        if np.abs(x).mean() < loud:
            continue
        x = x - x.mean(); c = np.correlate(x, x, "full")[n - 1:]
        lo, hi = int(rate / 400), int(rate / 75)
        lag = lo + int(np.argmax(c[lo:hi]))
        if c[lag] > 0.3 * c[0]:
            out.append(rate / lag)
    return float(np.median(out))


try:
    from kokoro_onnx import Kokoro
    tts = Kokoro(settings.voice_file("kokoro-v1.0.int8.onnx", ROOT), settings.voice_file("voices-v1.0.bin", ROOT))
except Exception as e:
    print(f"skip audio checks: {e}"); tts = None
if tts:
    text = "Hello, this is a short test of the assistant's voice at different pitches."
    for voice in ("am_michael", "af_heart"):
        base, rate = speech.make(tts, text, voice)
        # The voice's usual pitch: one reading moves a few percent with Kokoro's delivery, so take the middle of three.
        f_base = float(np.median([f0(tts.create(text, voice=voice, speed=sp)[0], rate) for sp in (0.9, 1.0, 1.1)])); heard = []
        for st in (-4, -2, 2, 4):
            a, _ = speech.make(tts, text, voice, semitones=st)
            got = f0(a, rate) / f_base; off = 12 * np.log2(got) - st; heard.append((st, got))
            check(f"{voice} {st:+d}: within a semitone", abs(off) <= 1.0, f"{off:+.2f} semitones")
            check(f"{voice} {st:+d}: length within 10%", abs(len(a) / len(base) - 1) < 0.10, f"{len(a) / len(base):.3f}")
            check(f"{voice} {st:+d}: no clipping or silence", 0.05 < np.abs(a).max() <= 1.0, f"peak {np.abs(a).max():.2f}")
        steps = [g for _, g in sorted(heard[:2] + [(0, 1.0)] + heard[2:])]
        check(f"{voice}: every step higher than the one below", all(a < b for a, b in zip(steps, steps[1:])), " < ".join(f"{g:.2f}" for g in steps))
print(f"{passed}/{total}")
sys.exit(passed != total)
