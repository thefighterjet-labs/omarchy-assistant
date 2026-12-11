## What changes for the user

## How I checked it

- [ ] `bench/*_test.py` pass (`for t in bench/*_test.py; do ASST_CI=1 bin/python "$t" | tail -1; done`)
- [ ] If what the model is told changed: a model bench before and after, with both scores here
- [ ] No keys, real emails, recordings or conversations; made-up names only
- [ ] Anything new that changes something waits for Allow, and text from outside never reaches a pass with tools

By opening this pull request I agree to the contribution terms in [CONTRIBUTING.md](https://github.com/thefighterjet-labs/omarchy-assistant/blob/main/CONTRIBUTING.md).
