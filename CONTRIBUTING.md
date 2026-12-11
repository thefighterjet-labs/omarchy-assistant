# Contributing

Help is welcome: bug reports, ideas and pull requests.

The assistant is free for personal and other noncommercial use under the [PolyForm Strict License 1.0.0 with an additional permission](LICENSE): you may change it on your own computer, and share changes only as a pull request to this repository. Sharing copies or changed copies in other ways, selling it or using it in a business needs written permission.

By sending a contribution you agree that you keep the copyright in it, that you have the right to offer it, and that you give the copyright holder a perpetual, worldwide, non-exclusive, royalty-free and irrevocable licence to use, change, publish, distribute, sublicense and sell it as part of this project, under these or any other terms.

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
