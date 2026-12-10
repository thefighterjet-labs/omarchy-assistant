#!/bin/sh
cd "$(dirname "$(readlink -f "$0")")/.." && exec bin/python -m asst.daemon
