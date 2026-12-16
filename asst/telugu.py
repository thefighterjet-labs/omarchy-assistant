"""The Telugu voice: Meta's MMS-TTS Telugu, run with onnxruntime like Kokoro, so the assistant needs no PyTorch.
Kokoro has no Telugu; read through its Hindi voices the pronunciation was wrong (the user listened, 2026-12-16).

The model files come from bin/add-telugu-voice, which converts Meta's model once on this computer. Its licence is
CC-BY-NC 4.0: for personal use, so it is never shipped with the plugin and is off until the user adds it.
It reads only Telugu script: Latin letters and most digits are skipped, so replies to be spoken by it are asked to write
English words and numbers in Telugu (see daemon.TELUGU)."""
import json, os
import numpy as np

RATE = 16000


def folder():
    from asst import settings
    return os.path.join(settings.DATA, "voice", "mms-tts-tel")


def installed():
    return all(os.path.exists(os.path.join(folder(), f)) for f in ("model.onnx", "vocab.json"))


class Voice:
    def __init__(self, where=None):
        import onnxruntime as ort
        where = where or folder()
        self.vocab = json.load(open(os.path.join(where, "vocab.json")))
        self.blank = 0   # the tokenizer's pad token: put between every symbol, as the model was trained (add_blank)
        o = ort.SessionOptions(); o.intra_op_num_threads = 4
        self.session = ort.InferenceSession(os.path.join(where, "model.onnx"), o, providers=["CPUExecutionProvider"])

    def ids(self, text):
        """Hugging Face's VitsTokenizer for this model: lower case, only known characters, a blank between each."""
        kept = "".join(c for c in text.lower() if c in self.vocab).strip()
        if not kept:
            return []
        out = [self.blank]
        for c in kept:
            out += [self.vocab[c], self.blank]
        return out

    def create(self, text, rate=24000):
        """(audio, rate). Resampled to the rate Kokoro uses, so one reply can mix both voices in one stream."""
        ids = self.ids(text)
        if len(ids) < 3:   # nothing it can read
            return np.zeros(0, np.float32), rate
        x = np.array([ids], dtype=np.int64)
        a = self.session.run(None, {"input_ids": x, "attention_mask": np.ones_like(x)})[0][0].astype(np.float32)
        if rate != RATE:
            a = np.interp(np.arange(0, len(a) - 1, RATE / rate), np.arange(len(a)), a).astype(np.float32)
        return a, rate
