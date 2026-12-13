#!/usr/bin/env bash
set -euo pipefail
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
rm -rf "$DATA/geiger-observatory"
rm -f "$DATA/applications/geiger-observatory.desktop" \
  "$DATA/icons/hicolor/scalable/apps/geiger-observatory.svg"
