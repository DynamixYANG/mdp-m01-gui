#!/usr/bin/env bash
# Build a single-file executable with PyInstaller (Linux / Windows Git Bash / macOS).
# Usage: ./build.sh            -> dist/MDP-M01-GUI[.exe] (macOS: dist/MDP-M01-GUI.app)
set -euo pipefail
cd "$(dirname "$0")"
PY=${PYTHON:-python}
MODE=--onefile
if [ "$(uname -s)" = "Darwin" ]; then MODE=--onedir; fi
"$PY" -m PyInstaller --noconfirm --clean $MODE --windowed \
    --name MDP-M01-GUI \
    --icon icon.ico \
    --add-data "fonts:fonts" \
    --add-data "icon.png:." \
    --collect-data qdarktheme \
    mdp_gui.py
