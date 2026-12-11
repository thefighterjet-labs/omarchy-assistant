# Contributing

Help is welcome: bug reports, ideas and pull requests.

The assistant is free for personal and other noncommercial use under the [PolyForm Strict License 1.0.0 with an additional permission](LICENSE): you may change it on your own computer, and share changes only as a pull request to this repository. Sharing copies or changed copies in other ways, selling it or using it in a business needs written permission.

By sending a contribution you agree that you keep the copyright in it, that you have the right to offer it, and that you give the copyright holder a perpetual, worldwide, non-exclusive, royalty-free and irrevocable licence to use, change, publish, distribute, sublicense and sell it as part of this project, under these or any other terms.

## Reporting a problem

Use [Report a problem](../../issues/new?template=problem.yml) and paste `bin/doctor --json`. It shows your setup with your home folder written as `~` and no keys. Other setups than the one it is tested on are the most useful reports.

Found a security problem, such as a way to make it act without Allow? Don't put the details in a public issue: use **Report a vulnerability** on the repository's Security tab, which only the maintainer sees.

## Before you start

For anything bigger than a small fix, open an issue first, so that you don't build something that doesn't fit.

## Working on it

The whole repository is the Omarchy plugin, so work in the plugin folder, with your fork as the plugin:

```sh
omarchy plugin add https://github.com/<you>/omarchy-assistant.git --enable
cd ~/.config/omarchy/plugins/thefighterjet.assistant-pill
bin/install                      # or click Set up assistant on the pill
git checkout -b my-change
```

- After a change to the Python code: `systemctl --user restart omarchy-assistant`. Its log: `journalctl --user -u omarchy-assistant -f`.
- After a change to the pill (`pill/*.qml`): restart the shell with `omarchy-restart-shell`; the bar keeps the old pill until then. `omarchy agent look plugin .` shows the pill and lists QML errors without touching your bar.
- `bin/demo` runs the assistant with made-up mail, calendar, to-dos and files, for screenshots and recordings. Never show your own.
- The Python environment and the voice live in `~/.local/share/omarchy-assistant`, not in this folder: Omarchy refuses a plugin folder with links in it.

## Tests

- **`bench/*_test.py`** need no model and run in seconds. GitHub runs them on every change. Run them all with:

  ```sh
  for t in bench/*_test.py; do ASST_CI=1 bin/python "$t" | tail -1; done
  ```

- **`bench/*_bench.py`** and **`bench/*_answers.py`** ask the local model, take minutes, and pause while you use the assistant. Run the ones near your change, for example `bin/python bench/everyday_bench.py`. Nothing in them is executed: the tools are stubbed.

A change in what the model is told can move answers anywhere, so run a model bench before and after, and say both scores in the pull request.

## Sending a change

1. Keep it small and about one thing.
2. Run the tests that fit (above).
3. Push the branch to your fork and open a pull request here. Say what changes for the user and how you checked it.

## Rules the code keeps

- **The model decides what the user means, the code decides what is allowed.** No lists of trigger words. Anything that changes something waits for Allow, except the few quick actions in `asst/tools.py`; `bench/controls_test.py` guards that list.
- **Text from outside never reaches a model pass with tools.** That includes emails, web pages, files, window titles, notifications and song names.
- **The microphone is on only while the key is held**, and only through headphones or a headset.
- **Local first.** No new paid service, and nothing personal sent anywhere.
- **It follows Omarchy.** Use the `omarchy` command and the shell's own widgets and theme rather than a tool of its own.

## Never include

Keys, tokens, calendar links, real emails, recordings or conversations. Use made-up names in tests, as `bin/demo` and the benches do.
