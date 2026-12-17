#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DESKTOP_DIR="$HOME/.local/share/applications"
mkdir -p "$DESKTOP_DIR"

cat > "$DESKTOP_DIR/waits-terminal.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=WAITS Terminal
Comment=Stanford AI Lab (SAIL) WAITS & CCRMA Time-Sharing Emulator
Exec="$SCRIPT_DIR/waits-terminal.sh"
Terminal=false
Categories=Development;Education;Emulator;
EOF

echo "Installed $DESKTOP_DIR/waits-terminal.desktop"
