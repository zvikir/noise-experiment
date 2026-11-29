#!/usr/bin/env bash
cd "$(dirname "$0")" || exit 1
if [ -x ".venv-mac/bin/python" ]; then
    .venv-mac/bin/python experiment.py
else
    echo ".venv-mac not found. Run setup_mac.command first,"
    echo "or open experiment.py in PsychoPy Standalone (Coder) and press Run."
fi
read -r -p "Press Enter to close..."
