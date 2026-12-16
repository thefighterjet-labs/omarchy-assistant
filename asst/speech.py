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
SCRIPTS = ((re.compile(r"[\u0900-\u097f]"), "hi"), (re.compile(r"[\u4e00-\u9fff]"), "cmn"))   # a reply in this script is read in this language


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


def make(tts, text, voice, lang="en-us", semitones=0.0, speed=1.0):
    """(audio, rate) for one piece of text. voice is a name or a style from style()."""
    factor = 2 ** (semitones / 12)
    audio, rate = tts.create(text, voice=voice, lang=lang_for(text, lang), speed=speed / factor)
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
