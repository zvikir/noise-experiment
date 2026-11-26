@echo off
cd /d "%~dp0"
if exist ".venv-win\Scripts\python.exe" (
    ".venv-win\Scripts\python.exe" experiment.py
) else (
    echo .venv-win not found. Run setup_windows.bat first,
    echo or open experiment.py in PsychoPy Standalone ^(Coder^) and press Run.
)
pause
