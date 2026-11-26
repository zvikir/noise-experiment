@echo off
REM One-time setup: creates a Python 3.10 virtual environment and installs PsychoPy.
REM Requires Python 3.10 from python.org (the "py" launcher). Alternative: install
REM PsychoPy Standalone from https://www.psychopy.org/download.html and skip this file.
cd /d "%~dp0"
py -3.10 -m venv .venv-win || (echo Python 3.10 not found. Install it from python.org & pause & exit /b 1)
.venv-win\Scripts\python -m pip install --upgrade pip
.venv-win\Scripts\python -m pip install psychopy
echo.
echo Setup finished. Run the experiment with run_windows.bat
pause
