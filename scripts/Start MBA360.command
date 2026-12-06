#!/bin/bash
# Double-click to start MBA360: website + live Excel, shared on your Wi-Fi.
# Keep this Terminal window open while presenting. Press Ctrl+C (or close it) to stop.
# (Copy this file to your Desktop for one-click access - it finds the project from its own location,
#  so when copied, edit PROJECT below to the project's full path.)
PROJECT="${MBA360_HOME:-$(cd "$(dirname "$0")/.." && pwd)}"
cd "$PROJECT" && exec .venv/bin/python scripts/present.py "$@"
