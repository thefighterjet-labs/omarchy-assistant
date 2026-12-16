# omarchy-assistant

A personal voice assistant for [Omarchy](https://omarchy.org) (Hyprland). Hold **Super+Z** and talk, or click the pill in the bar and type.
It thinks on your own computer. Claude or Codex, through your own subscription and never a paid API, are used only if you choose:
for web research while your plan has room, and, if you switch it on, to word answers that need no tool, with your personal details taken out first.

![The assistant reading made-up emails, asking before it adds a to-do, then listing the to-dos](media/demo.gif)

**[Watch the demo with sound](https://github.com/thefighterjet-labs/omarchy-assistant/releases/download/v0.2.0/omarchy-assistant-demo.mp4)** (1 min 49 s). Everything in it is made up: recorded with `bin/demo`.

Made for the Omarchy community. It is young: it is used every day on one machine, and other setups are untested. Please report what happens on yours.

## Built on Omarchy

It does almost nothing on its own. It installs as an Omarchy shell plugin, draws its pill with the shell's own widgets and theme, adds its key to your Hyprland bindings, and runs its setup in Omarchy's floating terminal. When you ask for something, it uses the `omarchy` command: sound, brightness, Bluetooth, Wi-Fi, themes, night light, screenshots and recording, reminders, locking the screen. So it follows your Omarchy setup instead of replacing it.

The pill and its answers take your theme's colours. The same answer in Tokyo Night and in Catppuccin Latte:

<p>
<img src="media/theme-tokyo-night.jpg" width="49%" alt="An answer about tomorrow's calendar under the pill, in the dark Tokyo Night theme">
<img src="media/theme-catppuccin-latte.jpg" width="49%" alt="The same answer in the light Catppuccin Latte theme">
</p>

The hope is a common plugin: install Omarchy, add this, and you have a local AI assistant from the start. Then use it as a base: try things, change it on your computer, and build what you need. If something would help everyone, send a pull request.

**Something wrong?** [Report a problem](../../issues/new?template=problem.yml) and paste `bin/doctor --json`: it shows your setup without private details.

## What it can do

- Windows and workspaces, opening apps, explaining what is on the screen
- Music by name, volume, brightness, Bluetooth, Wi-Fi, themes, screen recording
- Reminders and timers, to-dos and notes (in ZenNotes), files, clipboard, calculations, weather
- Google Calendar and Gmail, both **read only**; emails are shown in a box under the pill
- Web research in the background, spoken when it is ready
- Tells you when a coding agent in Herdr finishes or needs you
- Remembers conversations: "which songs did I ask for today?", "what did we talk about?"
- 54 voices in eight languages, with pitch, speed and a blend of two voices; hear one before you pick it
- Telugu: speak Telugu, or Telugu in English letters, and it answers in Telugu script; `bin/add-telugu-voice` adds a Telugu voice to read it
- Speaks up on its own (reminders, finished research, agent news) only at a pause in your work; the rest waits for a short summary
- **Esc Esc** stops whatever it is saying or doing

Asked about new mail, it answers aloud and shows the answer under the pill:

![A spoken answer listing new emails](media/answer.jpg)

"Show me my emails" opens them in a box under the pill; click one to read it:

![The email box under the pill](media/email-list.jpg)

![One email opened, with Read aloud and Open in Gmail](media/email-open.jpg)

## How it stays safe

- The model never acts by itself: the code decides what each action needs. Looking things up and quick things such as volume run at once; everything else waits for **Allow** on the pill.
- Approvals are accepted only from the bar's own process, with a one-use token. A spoken yes doesn't count.
- Text from emails, web pages, files and window titles is only read by a model pass that has no tools.
- It listens only while the key is held, and only through headphones or a headset.
- It runs as a sandboxed systemd user service.

![Adding a to-do waits for Allow or Deny on the pill](media/approval.jpg)

Keys, conversations and calendar data are kept in `~/.local/state/omarchy-assistant`, never in this folder.

## What it needs

Measured on the one machine it is used on (RTX 4070 Ti 12 GB, 16 GB memory, Ryzen 7 5700X):

| Part | Graphics memory | Memory | Disk |
|---|---|---|---|
| Main model, Gemma 4 E4B (hears and answers) | 4.5 GB | | 6.1 GB |
| History search, nomic-embed-text | 0.6 GB | | 0.3 GB |
| Superwhisper, speech to text (its larger model) | 3.5 GB | 0.7 GB | 2.2 GB |
| The assistant, its voice and Python | | 0.4 GB | 0.3 GB |
| **Together** | **about 8.6 GB** | **about 1.1 GB** | **about 9 GB** |

- **Recommended:** Omarchy, an NVIDIA card with 12 GB, 16 GB of memory, 12 GB free disk, headphones with a microphone.
- **Probably works, untested:** an 8 GB card with the smaller Gemma 4 E2B and a smaller Superwhisper model.
- **Unknown:** AMD or Intel graphics, or no graphics card. It may work, slowly. Reports are welcome.
- **Software:** [Ollama](https://ollama.com) (`ollama-cuda` for NVIDIA), [Superwhisper](https://superwhisper.com) in Offline mode, `uv`, `curl`. Optional: ZenNotes (`zn`) for to-dos and notes, Herdr (`hc`) for news about coding agents, `cliamp` and `yt-dlp` for songs, the Claude or Codex command line for web research.

## Install

```sh
omarchy plugin add https://github.com/thefighterjet-labs/omarchy-assistant.git --enable
```

That puts the pill in the bar. It says **Set up assistant**: click it, and `bin/install` opens in a terminal. It asks which model and research agent you want, then makes a Python environment and downloads the voice (about 115 MB) into `~/.local/share/omarchy-assistant`, downloads the model, starts the service and adds the key **Super+Z**. Then hold Super+Z and talk.

The same, from a terminal: `~/.config/omarchy/plugins/thefighterjet.assistant/bin/install` (`--help` lists its options), and `bin/doctor` in that folder says what this machine has and lacks, changing nothing. Update with `omarchy plugin update thefighterjet.assistant`, then `systemctl --user restart omarchy-assistant`.

Optional, read only: `bin/connect-calendar` (Google Calendar) and `bin/connect-gmail` (Gmail, with your own Google project). Each explains its steps at the top of the file.

**Remove it:** `bin/uninstall` takes away the service, the key, the pill and this folder. Your conversations, connections, settings and the models stay unless you add `--data` or `--models`.

## Settings

**Right-click the pill** for settings, in six parts down the side:

- **Voice:** language, voice, pitch, speed and a blend of two voices; **Hear it** before you use it, and Telugu answers on or off
- **Model:** the local model (use one you have, or download a suggested one), web research, and who words plain answers: the local model, Claude or Codex
- **Features:** a switch for every feature; a switched-off one is neither offered to the model nor run
- **Speaking up:** whether it may speak on its own, and how much agent news per hour
- **Look:** the shape of the panels under the pill
- **Connections:** Calendar and Gmail, and a check of this computer

Drop-downs filter as you type. The assistant restarts by itself when a change needs it.

The same settings are in `~/.config/omarchy-assistant/settings.json`, read when the assistant starts. Anything left out keeps its default.

| Setting | Default | |
|---|---|---|
| `model` | set by `bin/install` | The Ollama model that hears and answers. It must support audio and tools: `bin/doctor` checks |
| `embed_model` | `nomic-embed-text` | Searches the conversation history |
| `voice` | `am_michael` | A [Kokoro voice](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md) |
| `research` | `claude` | Who does web research: `claude` (web tools only, while your plan has room), `codex` (read only, untested), `local` or `off` |
| `language` | `en-us` | The language replies are read in: `en-us`, `en-gb`, `es`, `fr-fr`, `hi`, `it`, `pt-br`, `cmn` |
| `pitch`, `speed` | `0`, `1.0` | Semitones up or down; 0.7 to 1.5 times the voice's own speed |
| `blend`, `blend_mix` | none, `0` | A second voice mixed into the first, and how much of it (up to 0.9) |
| `telugu` | `true` | Answer in Telugu when spoken to in Telugu |
| `brain` | `local` | Who words answers that need no tool: `local`, or `claude` or `codex` through your subscription |
| `brain_model` | `haiku` | The Claude model for that: `haiku`, `sonnet` or `opus` |
| `screen_cloud` | `true` | The local model takes names, places and other personal details out, and secrets are always removed, before anything goes to Claude or Codex |
| `speak_up`, `per_hour` | `true`, `3` | May it speak on its own; agent news said aloud per hour at most |
| `shape` | `liquid` | How the panels are drawn: `liquid`, `omarchy`, or one of your own |
| `features` | all on | `{"music": false}` switches one off |

Saying "stop telling me about my agents" turns agent news off.

## Look

Under **Settings → Look**, a **shape** draws the panels under the pill: answers, questions, typing, mail and settings.
**Liquid** (the default) melts the answer down out of the pill as one drop; **Omarchy** draws it like the shell's own popups,
with the same corners, border and fade. Both take their colours from your Omarchy theme. **Preview** shows a made-up answer.

**Make my own** copies [`pill/shapes/Template.qml`](pill/shapes/Template.qml) to `~/.config/omarchy-assistant/shapes/My shape.qml`
and opens it; the panel follows each time you save. The template lists what a shape is given. A shape that fails to load is
replaced by Liquid (the reason is in `journalctl --user -u omarchy-shell`, search `assistant: shape`). A shape is code that runs
in the shell: the assistant loads them only from that folder, so use only shapes you wrote or read.

## Privacy

- Your voice goes to Superwhisper, in Offline mode only, and to the local model. It never leaves the computer; the assistant refuses to work if Superwhisper is set to a cloud mode.
- Conversations are kept in `~/.local/state/omarchy-assistant` and in a daily ZenNotes note. Email text is never stored.
- Web research goes out: the question goes to Claude or Codex if you chose one, after the same screening. Turn it off with `"research": "off"`.
- With `brain` set to Claude or Codex, questions that need no tool go to it too. The local model first swaps names, places and other personal details for placeholders such as `[name 1]` and puts them back in the answer, and passwords, keys and card numbers are always removed. Questions about your mail, calendar, to-dos and files are answered on your computer. `brain` is `local` unless you change it.
- Calendar and Gmail are read only, with your own keys, kept in `~/.local/state/omarchy-assistant` and never shown.

## Tested and untested

| | |
|---|---|
| Tested daily | Omarchy with Hyprland 0.57, RTX 4070 Ti 12 GB, Gemma 4 E4B, Sony WH-1000XM5 headset (a Jabra Evolve 20 once), English |
| Tested by GitHub on every change | The tests in `bench/*_test.py`: keys, approvals, email layout, reminders, calendar, agent news, headset music |
| Tested on the author's machine | Telugu, spoken and typed, with the Telugu voice; Claude as the brain and for research |
| Untested | Other graphics cards, Gemma 4 E2B or other models, Codex (research and brain), languages other than English and Telugu |

## Parts

| Folder | What |
|---|---|
| `asst/` | The assistant: `daemon.py` (main loop), `tools.py` (actions), `gate.py` (approvals), `memory.py`, `watcher.py` (agent news), `settings.py`, and one file per subject |
| `pill/` | The bar widget (Quickshell, QML). `manifest.json` at the top makes the whole repo an Omarchy plugin |
| `bin/` | `install`, `uninstall`, `doctor`, `setup`, the start script, command line control, sign-in for Gmail and Calendar |
| `systemd/` | The user service |
| `bench/` | Tests. `*_test.py` need no model; `*_bench.py` and `*_answers.py` ask the real one, with made-up data |

## Demo

`bin/demo` records a demo: the assistant with made-up mail, calendar, to-dos, notes, files and weather, on an empty workspace, with Omarchy's screen recorder running. Stop the recording with Alt+Print and your own assistant comes back. Your data isn't read. `--no-mic` leaves the microphone out; `--no-record` only runs the demo.

## Tests

```sh
bin/python bench/key_test.py
```

## Licence and contributing

Free for personal and other noncommercial use: [PolyForm Strict License 1.0.0, with an additional permission](LICENSE). You may change it on your own computer and offer changes as pull requests, but not share copies or changed copies elsewhere, sell it or use it in a business without written permission. Copyright (c) 2026 thefighterjet.
Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md).
