#!/bin/sh
PROJECT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if [ ! -x "$PROJECT_DIR/.venv/bin/python" ]; then
    echo "Create .venv and install the project first. See README.md." >&2
    exit 1
fi
exec "$PROJECT_DIR/.venv/bin/python" -m config_translator "$@"
