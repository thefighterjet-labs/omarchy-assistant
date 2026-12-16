"""Voice tuning besides pitch: speed, blends and languages. The rules always; real Kokoro audio when the voice files are here (bin/setup)."""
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


for v, want in [(1, 1.0), ("0.7", 0.7), ("1.5", 1.5), ("1.2", 1.2), ("0.6", None), ("1.6", None), ("1.25", None), ("fast", None), (True, None), (float("inf"), None)]:
    check(f"speed({v!r}) is {want}", speech.speed(v) == want, repr(speech.speed(v)))
for v, want in [(0, 0.0), ("0.3", 0.3), ("0.9", 0.9), ("1", None), ("-0.1", None), ("0.35", None), (None, None)]:
    check(f"mix({v!r}) is {want}", speech.mix(v) == want, repr(speech.mix(v)))
check("settings offer the same languages as speech", settings.CHOICES["language"], tuple(speech.LANGUAGES))
check("Japanese is not offered", "ja" not in speech.LANGUAGES)
for text, language, want in [("Hola, ¿qué tal? Hoy hace sol.", "es", "es"), ("The answer is 54, and it is done.", "es", "en-us"),
                             ("नमस्ते, आज मौसम अच्छा है।", "en-us", "hi"), ("你好，今天天气很好。", "fr-fr", "cmn"),
                             ("Bonjour, je suis là.", "fr-fr", "fr-fr"), ("Yes, it is on.", "en-gb", "en-gb"), ("Ok.", "it", "it")]:
    check(f"lang_for({text[:20]!r}, {language}) is {want}", speech.lang_for(text, language) == want, speech.lang_for(text, language))

try:
    from kokoro_onnx import Kokoro
    tts = Kokoro(settings.voice_file("kokoro-v1.0.int8.onnx", ROOT), settings.voice_file("voices-v1.0.bin", ROOT))
except Exception as e:
    print(f"skip audio checks: {e}"); tts = None
if tts:
    text = "Hello, this is a short test of the assistant's voice at different speeds."
    base, rate = speech.make(tts, text, "am_michael")
    for sp in (0.7, 1.5):
        a, _ = speech.make(tts, text, "am_michael", speed=sp)
        r = len(a) / len(base)
        check(f"speed {sp}: about {1 / sp:.2f} times as long", abs(r * sp - 1) < 0.2, f"{r:.2f}")
    a, _ = speech.make(tts, text, "am_michael", semitones=2, speed=1.3)
    check("pitch and speed together: shorter, and still sound", len(a) < len(base) * 0.9 and 0.05 < np.abs(a).max() <= 1, f"{len(a) / len(base):.2f}")
    check("no blend is the voice's own name", speech.style(tts, "am_michael", "", 0.5) == "am_michael")
    mixed = speech.style(tts, "am_michael", "bf_emma", 0.3)
    want = tts.get_voice_style("am_michael") * 0.7 + tts.get_voice_style("bf_emma") * 0.3
    check("a blend is the weighted mix of both styles", isinstance(mixed, np.ndarray) and np.allclose(mixed, want, atol=1e-5))
    a, _ = speech.make(tts, text, mixed)
    check("a blend speaks", len(a) > rate and 0.05 < np.abs(a).max() <= 1)
    samples = {"es": ("ef_dora", "Hola, hoy hace buen tiempo."), "fr-fr": ("ff_siwis", "Bonjour, il fait beau aujourd'hui."),
               "hi": ("hf_alpha", "नमस्ते, आज मौसम अच्छा है।"), "it": ("if_sara", "Ciao, oggi fa bel tempo."),
               "pt-br": ("pf_dora", "Olá, hoje está um bom dia."), "cmn": ("zf_xiaobei", "你好，今天天气很好。"), "en-gb": ("bf_emma", "Hello, the weather is fine today.")}
    for lang, (voice, said) in samples.items():
        a, _ = speech.make(tts, said, voice, lang)
        secs = len(a) / rate
        check(f"{speech.LANGUAGES[lang]}: a short sentence is a short sound", 0.8 < secs < 4.5, f"{secs:.1f} s")
print(f"{passed}/{total}")
sys.exit(passed != total)
