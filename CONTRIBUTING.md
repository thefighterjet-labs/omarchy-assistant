# Contributing

Help is welcome: bug reports, ideas and pull requests.

This project is **not open source**. You may read it, fork it on GitHub, and run and change it to prepare a contribution, but not use it in other projects, republish it or sell it. By sending a contribution you agree to section 3 of the [LICENSE](LICENSE): you keep your copyright, and the project may use your work.

## Before you start

For anything bigger than a small fix, open an issue first, so that you don't build something that doesn't fit.

## Sending a change

1. Fork the repository and make a branch.
2. Set it up with `bin/setup` (see the README).
3. Keep the change small and about one thing.
4. Run the tests that fit, for example `bin/python bench/key_test.py`. Files named `*_test.py` need no model; `*_bench.py` and `*_answers.py` ask the local one.
5. Open a pull request that says what changes for the user and how you checked it.

## Rules the code keeps

- **The model decides what the user means, the code decides what is allowed.** No lists of trigger words. Anything that changes something waits for Allow, except the few quick actions in `asst/tools.py`.
- **Text from outside never reaches a model pass with tools.** That includes emails, web pages, files, window titles and song names.
- **The microphone is on only while the key is held**, and only through headphones or a headset.
- **Local first.** No new paid service, and nothing personal sent anywhere.

## Never include

Keys, tokens, calendar links, real emails, recordings or conversations. Use made-up names in tests.

Found a security problem? Don't open a public issue with the details. Open one that only asks for a private contact.
