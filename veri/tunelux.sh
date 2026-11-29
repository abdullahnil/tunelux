#!/bin/sh
# Tunelux launcher
PYTHONPATH="@PYDIR@${PYTHONPATH:+:$PYTHONPATH}" exec python3 -P -m tunelux "$@"
