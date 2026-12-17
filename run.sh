#!/usr/bin/env bash
# Start the GUI from source. Creates ./.venv on first run.
set -e
cd "$(dirname "$(readlink -f "$0")")"
if [ ! -x .venv/bin/python ]; then
    python3 -m venv .venv
    .venv/bin/pip install -r requirements.txt
    .venv/bin/pip install --no-deps --ignore-requires-python pyqtdarktheme==2.1.0
fi
exec .venv/bin/python mdp_gui.py "$@"
