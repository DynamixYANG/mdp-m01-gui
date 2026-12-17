@echo off
rem Start the GUI from source. Creates .venv on first run.
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
    py -3 -m venv .venv
    .venv\Scripts\pip install -r requirements.txt
    .venv\Scripts\pip install --no-deps --ignore-requires-python pyqtdarktheme==2.1.0
)
start "" .venv\Scripts\pythonw.exe mdp_gui.py %*
