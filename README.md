# omarchy-assistant

A personal voice assistant for [Omarchy](https://omarchy.org) (Hyprland). Hold **Super+Z** and talk, or click the pill in the bar and type.
It thinks on your own computer; Claude is used only for web research, and only while your plan has room.

This is a personal project, built for one machine. It works there, but expect to change paths and settings.

## What it can do

- Windows and workspaces, opening apps, explaining what is on the screen
- Music by name, volume, brightness, Bluetooth, Wi-Fi, themes, screen recording
- Reminders and timers, to-dos and notes (in ZenNotes), files, clipboard, calculations, weather
- Google Calendar and Gmail, both **read only**; emails are shown in a box under the pill
- Web research in the background, spoken when it is ready
- Tells you when a coding agent in Herdr finishes or needs you
- Remembers conversations: "which songs did I ask for today?", "what did we talk about?"

## How it stays safe

- The model never acts by itself: the code decides what each action needs. Looking things up and quick things such as volume run at once; everything else waits for **Allow** on the pill.
- Approvals are accepted only from the bar's own process, with a one-use token. A spoken yes doesn't count.
- Text from emails, web pages, files and window titles is only read by a model pass that has no tools.
- It listens only while the key is held, and only through headphones or a headset.
- It runs as a sandboxed systemd user service.

Keys, conversations and calendar data are kept in `~/.local/state/omarchy-assistant`, never in this folder.

## Parts

| Folder | What |
|---|---|
| `asst/` | The assistant: `daemon.py` (main loop), `tools.py` (actions), `gate.py` (approvals), `memory.py`, `watcher.py` (agent news), and one file per subject |
| `pill/` | The bar widget (Quickshell, QML) |
| `bin/` | Start script, command line control, sign-in for Gmail and Calendar |
| `systemd/` | The user service |
| `bench/` | Tests. `*_test.py` need no model; `*_bench.py` and `*_answers.py` ask the real one, with made-up data |

## What it needs

- Omarchy with its shell, PipeWire, and a graphics card with room for the model (built on 12 GB)
- [Ollama](https://ollama.com) with `gemma4:e4b-it-qat` and `nomic-embed-text`
- Superwhisper (offline speech recognition), ZenNotes (`zn`) and, for agent news, Herdr (`hc`)
- `uv` (for Python), and `yt-dlp` and `cliamp` for music
- The Claude CLI, only for web research

## Setting it up

The pill and the service expect this folder at `~/Projects/omarchy-assistant`.

```sh
git clone https://github.com/thefighterjet-labs/omarchy-assistant ~/Projects/omarchy-assistant
cd ~/Projects/omarchy-assistant
bin/setup                                               # Python environment and voice, about 115 MB plus packages
ollama pull nomic-embed-text
ollama pull gemma4:e4b-it-qat                           # about 6 GB
ollama create gemma4-asst -f asst/Modelfile
mkdir -p ~/.local/state/omarchy-assistant ~/.config/systemd/user ~/.config/omarchy/plugins
cp -r pill/thefighterjet.assistant-pill ~/.config/omarchy/plugins/
omarchy bar put thefighterjet.assistant-pill --section right
cp systemd/omarchy-assistant.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now omarchy-assistant
```

Superwhisper must be in Offline mode: the assistant refuses to send it audio otherwise.

Then bind a key in `~/.config/hypr/bindings.lua`:

```lua
o.bind_hold("SUPER + Z", "Assistant: listen", os.getenv("HOME") .. "/Projects/omarchy-assistant/bin/asst-ctl ptt-down",
  "Assistant: send", os.getenv("HOME") .. "/Projects/omarchy-assistant/bin/asst-ctl ptt-up")
```

Optional: `bin/connect-calendar` and `bin/connect-gmail`. Each explains what it needs at the top of the file.

## Tests

```sh
bin/python bench/key_test.py
```

## Licence and contributing

Copyright (c) 2026 thefighterjet. **All rights reserved**; this is not open source. You may read the code, and fork, run and change it to contribute, but not use it elsewhere, republish it or sell it: see [LICENSE](LICENSE).
Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md).
