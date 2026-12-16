"""Text to audio in the chosen voice, language, pitch, speed and blend. The assistant and the settings panel's Hear button both use this,
so what the panel plays is what the assistant will sound like.

Pitch needs no other library: Kokoro speaks slower or faster by the pitch factor, then the audio is resampled by the
same factor. Resampling raises or lowers the pitch and brings the speed back to normal."""
import numpy as np

import re

PITCH_MAX = 4.0    # semitones up or down; further sounds like a cartoon
SPEED = (0.7, 1.5)  # slower or faster than the voice's own; Kokoro's own range is wider, but these stay clear
# The languages it can answer in: Kokoro's language codes, with their name. Japanese is left out: its text is read wrongly (a short
# sentence became 9.5 seconds of sound). Every voice can speak every one of these, with its own accent.
LANGUAGES = {"en-us": "English (American)", "en-gb": "English (British)", "es": "Spanish", "fr-fr": "French", "hi": "Hindi",
             "it": "Italian", "pt-br": "Portuguese (Brazil)", "cmn": "Chinese"}
# The first letter of a voice's name is its language, the second its gender.
VOICE_LANG = {"a": "en-us", "b": "en-gb", "e": "es", "f": "fr-fr", "h": "hi", "i": "it", "j": "ja", "p": "pt-br", "z": "cmn"}
SCRIPTS = ((re.compile(r"[\u0c00-\u0c7f]"), "te"), (re.compile(r"[\u0900-\u097f]"), "hi"), (re.compile(r"[\u4e00-\u9fff]"), "cmn"))   # a reply in this script is read in this language


def pitch(value):
    """A pitch from settings or the panel, in semitones, or None if it isn't one."""
    if isinstance(value, bool):
        return None
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    return v if np.isfinite(v) and abs(v) <= PITCH_MAX and v * 2 == round(v * 2) else None   # half-semitone steps


def step(value, lo, hi, steps=10):
    """A number from settings or the panel within lo..hi, on a 1/steps grid, or None."""
    if isinstance(value, bool):
        return None
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    return round(v, 2) if np.isfinite(v) and lo <= v <= hi and abs(v * steps - round(v * steps)) < 1e-6 else None


def speed(value):
    return step(value, *SPEED)


def mix(value):
    """How much of the second voice is in a blend: 0 is none, up to 0.9."""
    return step(value, 0.0, 0.9)


# Common Telugu words as speech recognition and people write them in English letters ("naaku oka joke cheppu", "repu vatavaranam ela undi").
# One of them marks Telugu, or two of the short ones that English text can have too (WEAK).
TELUGU_WORDS = frozenset("""neeku niku nee ni gurinchi em telusu teliyadu vachu raadu matladu maatladu matladandi basha bhasha kosam nakosam cheyagalava cheyyagalava pettagalava ivvu ivvandi adugu chakkati manchi edaina eedaina
    naaku naku nenu neenu meeru miru nuvvu nuvu naa na mee mi emi emiti enti emundi emunnayi ela elaa yela yala undi undhi untundi
    unnayi unnaya unnara cheppu cheppandi chepu chupinchu choopinchu chudu chudandi chesi cheyyi cheyi cheyandi pettu pettandi penchu tagginchu
    ippudu ipudu repu reypu ninna eeroju iroju eroju roju ee aa okati oka konchem koncham chala baagundi bagundi bagunnava ekkada eppudu enduku
    entha enta antha avunu kaadu ledu leda ledhu vellali vellu randi raa saayantram sayantram udayam raatri ratri gantalaki gantaku samayam samayamu
    vatavaranam vaatavaranam vatavernam vadavarnam varnam varnamu reipu rehpu yalan tundi yelaundi lo vata varsham endalu paata paatalu pata vinali vinipinchu artham ardham avutunda avutundaa""".split())


WEAK = frozenset("ni nee em manchi na naa mi mee ee aa oka raa randi roju ela undi leda lo vata tundi".split())


def is_telugu(text):
    """Did the user speak Telugu? Telugu script, or Telugu written in English letters, alone or mixed with English."""
    if re.search(r"[\u0c00-\u0c7f]", text or ""):
        return True
    words = re.findall(r"[a-z]+", (text or "").lower())
    # speech recognition sometimes runs words together ("jokecheppu"): a long Telugu word at the end of one counts too
    hits = [w for w in words if w in TELUGU_WORDS or len(w) > 6 and any(w.endswith(t) for t in TELUGU_WORDS if len(t) >= 5)]
    return len(hits) >= 2 or any(w not in WEAK for w in hits)


_TE = ("సున్నా ఒకటి రెండు మూడు నాలుగు ఐదు ఆరు ఏడు ఎనిమిది తొమ్మిది పది పదకొండు పన్నెండు పదమూడు పధ్నాలుగు పదిహేను పదహారు పదిహేడు "
       "పద్దెనిమిది పందొమ్మిది").split()
_TE_TENS = "_ _ ఇరవై ముప్పై నలభై యాభై అరవై డెబ్బై ఎనభై తొంభై".split()


def telugu_number(n):
    """A whole number from 0 to 999999 in Telugu words, as it is said."""
    if n < 20:
        return _TE[n]
    if n < 100:
        return _TE_TENS[n // 10] + ("" if n % 10 == 0 else " " + _TE[n % 10])
    if n < 1000:
        h, r = divmod(n, 100)
        if not r:
            return "వంద" if h == 1 else _TE[h] + " వందలు"
        return ("నూట" if h == 1 else _TE[h] + " వందల") + " " + telugu_number(r)
    k, r = divmod(n, 1000)
    if not r:
        return "వెయ్యి" if k == 1 else telugu_number(k) + " వేలు"
    return ("వెయ్యి" if k == 1 else telugu_number(k) + " వేల") + " " + telugu_number(r)


_CLOCK = r"\b\d{1,2}(?::|\.(?=\d{2}\s*[ap]\.?m\b))\d{2}\b(?:\s*[ap]\.?m\b\.?)?"
_NUMBER = r"(?<![\w.])(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:\s?%)?"
NUMBERS = re.compile(f"{_CLOCK}|{_NUMBER}", re.I)


def _say(piece, clock):
    if clock:
        h, mins = map(int, re.findall(r"\d+", piece)[:2])
        half = re.search(r"([ap])\.?m", piece, re.I)
        when = "" if not half else (("రాత్రి " if h % 12 < 4 else "ఉదయం ") if half[1].lower() == "a" else
                                    "మధ్యాహ్నం " if h % 12 < 4 else "సాయంత్రం " if h % 12 < 7 else "రాత్రి ")
        return when + (f"{telugu_number(h)} గంటలు" if not mins else f"{telugu_number(h)} గంటల {telugu_number(mins)} నిమిషాలు")
    m = re.fullmatch(r"([\d,]+)(?:\.(\d+))?(\s?%)?", piece)
    whole = m[1].replace(",", "")
    if len(whole) > 6:
        return piece
    return telugu_number(int(whole)) + (" పాయింట్ " + " ".join(_TE[int(d)] for d in m[2]) if m[2] else "") + (" శాతం" if m[3] else "")


def telugu_numbers(text):
    """Numbers and clock times in text as Telugu words: the Telugu voice can't read digits, and a model rewriting them gets some wrong."""
    return NUMBERS.sub(lambda m: _say(m[0], bool(re.match(_CLOCK, text[m.start():], re.I))), text)

ENGLISH = frozenset("the and is are you your to of in it that this for with on was be have i what can will at".split())


def lang_for(text, language):
    """The language to read a piece of text in: by its script if that is plain, else the one replies are in. Some replies stay in
    English (a research result, an error), and English read as Spanish is gibberish, so text that is plainly English is read as English."""
    for script, lang in SCRIPTS:
        if script.search(text):
            return lang
    words = re.findall(r"[a-z']+", text.lower())
    if not language.startswith("en") and len(words) >= 3 and sum(w in ENGLISH for w in words) / len(words) >= 0.2:
        return "en-us"
    return language


def style(tts, voice, blend="", amount=0.0):
    """A voice name, or a blend of two voices' styles."""
    if not blend or not amount or blend == voice:
        return voice
    return (tts.get_voice_style(voice) * (1 - amount) + tts.get_voice_style(blend) * amount).astype(np.float32)


def make(tts, text, voice, lang="en-us", semitones=0.0, speed=1.0, telugu=None):
    """(audio, rate) for one piece of text. voice is a name or a style from style(). telugu: asst.telugu's voice, if it was
    added; Telugu text is spoken by it as it is (it can't change pitch or speed), else by Kokoro, which pronounces it badly."""
    lang = lang_for(text, lang)
    if lang == "te" and telugu is not None:
        return telugu.create(text)
    factor = 2 ** (semitones / 12)
    audio, rate = tts.create(text, voice=voice, lang=lang, speed=speed / factor)
    return (shift(audio, factor) if factor != 1 else audio), rate


def shift(audio, factor):
    """Plays the audio `factor` times faster: higher and shorter above 1, lower and longer below."""
    audio = np.asarray(audio, dtype=np.float32)
    if factor > 1:   # frequencies that would fold back above the new top are taken out first
        audio = np.convolve(audio, lowpass(0.5 / factor), mode="same").astype(np.float32)
    at = np.arange(0, len(audio) - 1, factor)
    return np.interp(at, np.arange(len(audio)), audio).astype(np.float32)


def lowpass(cutoff, taps=63):
    """A windowed-sinc filter; cutoff is a fraction of the sample rate."""
    n = np.arange(taps) - (taps - 1) / 2
    h = np.sinc(2 * cutoff * n) * np.hamming(taps)
    return (h / h.sum()).astype(np.float32)
