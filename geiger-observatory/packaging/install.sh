#!/usr/bin/env bash
# Per-user install (no root): virtualenv, menu entry and icon.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
VENV="$DATA/geiger-observatory/venv"
python3 -m venv "$VENV"
"$VENV/bin/pip" install --upgrade "$ROOT/app"
install -Dm644 "$ROOT/app/geiger/assets/geiger-observatory.svg" \
  "$DATA/icons/hicolor/scalable/apps/geiger-observatory.svg"
mkdir -p "$DATA/applications"
cat > "$DATA/applications/geiger-observatory.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Geiger Observatory
Comment=Arduino Geiger counter monitor
Exec="$VENV/bin/geiger-observatory"
Icon=geiger-observatory
Terminal=false
Categories=Science;Physics;
StartupWMClass=geiger-observatory
DESKTOP
echo "Installed. Open 'Geiger Observatory' from the applications menu."
