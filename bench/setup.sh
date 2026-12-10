#!/bin/sh
# Downloads approved by the user 2026-12-08: onnx-asr (PyPI), Kokoro int8 + voices, faster-whisper small.en.
set -e
P=$HOME/Projects/omarchy-assistant
VPY=$HOME/Projects/omarchy-voice/.venv/bin/python
echo "== onnx-asr into $P/extra (existing omarchy-voice venv is not modified)"
uv pip install --python "$VPY" --target "$P/extra" --no-deps onnx-asr
cd "$P/models"
echo "== Kokoro"
for f in kokoro-v1.0.int8.onnx voices-v1.0.bin; do
  [ -s $f ] || curl -fL --progress-bar -o $f https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$f
done
echo "== faster-whisper small.en"
HF_HUB_OFFLINE=0 "$VPY" -c "from faster_whisper import download_model; print(download_model('small.en', output_dir='$P/models/whisper-small.en'))"
du -sh "$P/models"/* "$P/extra"
echo SETUP-DONE
