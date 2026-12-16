#!/usr/bin/env bash

# Detect whether the script is sourced or executed directly so errors
# do not accidentally close the user's current terminal session.
is_sourced() {
  [[ "${BASH_SOURCE[0]}" != "${0}" ]]
}

fail() {
  echo "Error: $1" >&2
  if is_sourced; then return 1; else exit 1; fi
}

VENV_DIR=".venv"

if ! command -v python3 >/dev/null 2>&1; then
  fail "python3 is not installed or not in PATH."
fi

if [ ! -f "pyproject.toml" ]; then
  fail "pyproject.toml not found in the current directory."
fi

if [ ! -d "$VENV_DIR" ]; then
  echo "Creating virtual environment in $VENV_DIR..."
  python3 -m venv "$VENV_DIR" || fail "Failed to create virtual environment."
else
  echo "Virtual environment already exists in $VENV_DIR."
fi

echo "Activating virtual environment..."
# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate" || fail "Failed to activate virtual environment."

echo "Upgrading pip and installing dependencies from pyproject.toml..."
python -m pip install --upgrade pip -q && pip install . || fail "Failed to install dependencies."

echo "Environment is ready and activated!"
if ! is_sourced; then
  echo "Tip: run 'source ./setup.sh' next time to keep the virtual environment active in your current shell."
fi
