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

check("Telugu script is read as Telugu", (speech.lang_for("రేపు వాతావరణం బాగుంటుంది.", "en-us"), speech.lang_for("మీ meeting రేపు.", "es")), ("te", "te"))
# Telugu spoken to it: Superwhisper's own spellings from the user's tests on 2026-12-16, and English that must not be taken for Telugu
heard = ["Rape Vata Varnam Yala Undi.", "Naku Okachinna Jokecheppu.", "Na kalendar lo re pu yemena vishyalu unnaya.", "Ippudu Samayamu Yanta.", "naa to-do list chupinchu",
         "ee song enti?", "Nenu Chaptunadi Ardha Mautunada.", "Eroju Vatavernam Yelaundi.", "Repu ninu atyavasaranga chayavalsina panulu yemena.",
         "Reipu Hyderabad lo Vata Varnamu yalan tundi.", "ఈ రోజు వాతావరణం ఎలా ఉంది?"]
english = ["what is the weather today", "I am not sure what I am doing.", "Call mom at 6", "is there a meeting today", "Remind me to call Ravi at 6",
           "Play Ela Cheppanu song", "Turn the volume up a bit", "Open the Aa Okkati Adakku trailer", "what time is it in Pune", "Recommend something interesting",
           "The government announced the results", "Mention the undercurrents", "lo and behold", "", None]
missed = [t for t in heard if not speech.is_telugu(t)]; check("is_telugu: every Telugu line the user said is caught", not missed, missed)
wrong = [t for t in english if speech.is_telugu(t)]; check("is_telugu: English is not taken for Telugu", not wrong, wrong)
from asst import telugu  # noqa: E402
if telugu.installed() and not os.environ.get("ASST_CI"):   # a server has no voice runtime
    tv = telugu.Voice()
    ids = tv.ids("రేపు ok!")
    check("Telugu: only Telugu letters are read, with a blank between each", (ids[0], ids[1::2] == [tv.vocab[c] for c in "రేపు"], set(ids[::2])), (0, True, {0}))
    check("Telugu: nothing it can read makes no sound", (tv.ids("hello 123"), len(tv.create("hello")[0])), ([], 0))
    a, r = tv.create("సరే, సాయంత్రం ఆరు గంటలకి జిమ్ కి వెళ్ళాలని మీకు గుర్తు చేస్తాను.")
    check("Telugu: a sentence is 4 to 12 seconds of sound at Kokoro's rate", (r, 4 < len(a) / r < 12, 0.05 < abs(a).max() <= 1), (24000, True, True))
    class NoKokoro:
        def create(self, *a, **k):
            raise AssertionError("Kokoro was asked to read Telugu")
    a, r = speech.make(NoKokoro(), "రేపు వాతావరణం బాగుంటుంది.", "am_michael", telugu=tv)
    check("Telugu text goes to the Telugu voice, not Kokoro", len(a) > r, f"{len(a) / r:.1f} s")
else:
    print("skip Telugu voice checks: not added (bin/add-telugu-voice)")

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
# Telugu: numbers as words, and words the detector must know
for n, want in [(0, "సున్నా"), (16, "పదహారు"), (26, "ఇరవై ఆరు"), (100, "వంద"), (101, "నూట ఒకటి"), (250, "రెండు వందల యాభై"), (1000, "వెయ్యి"), (2026, "రెండు వేల ఇరవై ఆరు")]:
    check(f"telugu number {n}", speech.telugu_number(n) == want, speech.telugu_number(n))
for t, want in [("5:26 pm", "సాయంత్రం ఐదు గంటల ఇరవై ఆరు నిమిషాలు"), ("at 7.30 a.m. today", "at ఉదయం ఏడు గంటల ముప్పై నిమిషాలు today"), ("12:15 PM", "మధ్యాహ్నం పన్నెండు గంటల పదిహేను నిమిషాలు"), ("10:00", "పది గంటలు"), ("3.14", "మూడు పాయింట్ ఒకటి నాలుగు"), ("0% rain", "సున్నా శాతం rain"),
                ("1,200", "వెయ్యి రెండు వందలు"), ("పది", "పది")]:
    check(f"telugu numbers in {t!r}", speech.telugu_numbers(t) == want, speech.telugu_numbers(t))
for t, want in [("neeku na gurinchi em telugu", True), ("nakosam oka telugu paata play cheyagalava", True), ("give me an em dash", False), ("manchi song", False), ("tell me about Nee", False)]:
    check(f"is_telugu({t!r})", speech.is_telugu(t) == want)
# Weather: a day the model gives as the place ("Rehpu vatavaranam" became place "tomorrow") means the user's own town
from asst import weather  # noqa: E402
for x, want in [("tomorrow", True), ("Next week", True), ("repu", True), ("Hyderabad", False), ("Sunday Market", False)]:
    check(f"weather: {x!r} is a day, not a place", bool(weather.WHEN.fullmatch(x)) == want)
print(f"{passed}/{total}")
sys.exit(passed != total)
