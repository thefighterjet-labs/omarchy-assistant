"""Text to audio in the chosen voice and pitch. The assistant and the settings panel's Hear button both use this,
so what the panel plays is what the assistant will sound like.

Pitch needs no other library: Kokoro speaks slower or faster by the pitch factor, then the audio is resampled by the
same factor. Resampling raises or lowers the pitch and brings the speed back to normal."""
import numpy as np

PITCH_MAX = 4.0    # semitones up or down; further sounds like a cartoon


def pitch(value):
    """A pitch from settings or the panel, in semitones, or None if it isn't one."""
    if isinstance(value, bool):
        return None
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    return v if np.isfinite(v) and abs(v) <= PITCH_MAX and v * 2 == round(v * 2) else None   # half-semitone steps


def make(tts, text, voice, lang="en-us", semitones=0.0):
    """(audio, rate) for one piece of text."""
    factor = 2 ** (semitones / 12)
    audio, rate = tts.create(text, voice=voice, lang=lang, speed=1 / factor)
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
