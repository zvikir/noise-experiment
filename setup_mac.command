#!/usr/bin/env bash
# One-time setup on macOS: creates a Python 3.10 virtual environment (.venv-mac)
# and installs PsychoPy. Alternative: install PsychoPy Standalone from
# https://www.psychopy.org/download.html and skip this file.
cd "$(dirname "$0")" || exit 1

PY=""
for c in python3.10 /Library/Frameworks/Python.framework/Versions/3.10/bin/python3.10 /opt/homebrew/bin/python3.10 /usr/local/bin/python3.10; do
    if command -v "$c" >/dev/null 2>&1; then PY="$c"; break; fi
done

if [ -n "$PY" ]; then
    "$PY" -m venv .venv-mac || exit 1
    .venv-mac/bin/python -m pip install --upgrade pip
    .venv-mac/bin/python -m pip install psychopy || exit 1
elif command -v uv >/dev/null 2>&1 || [ -x "$HOME/.local/bin/uv" ]; then
    UV="$(command -v uv || echo "$HOME/.local/bin/uv")"
    "$UV" venv --python 3.10 .venv-mac || exit 1
    "$UV" pip install --python .venv-mac/bin/python psychopy || exit 1
else
    echo "Python 3.10 was not found."
    echo "Install it from https://www.python.org/downloads/release/python-31011/ (macOS installer)"
    echo "or install PsychoPy Standalone, then run this file again."
    read -r -p "Press Enter to close..."
    exit 1
fi

echo
echo "Setup finished. Run the experiment with run_mac.command"
read -r -p "Press Enter to close..."
