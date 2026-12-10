#!/bin/sh
cd $HOME/Projects/omarchy-assistant
export PYTHONPATH=$HOME/Projects/omarchy-assistant/extra
exec $HOME/Projects/omarchy-voice/.venv/bin/python -m asst.daemon
