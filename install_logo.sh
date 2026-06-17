#!/bin/bash
# Usage: ./install_logo.sh /path/to/your-logo.png
# Installs your GoChess logo so it shows top-left everywhere.
set -e
SRC="$1"
if [ -z "$SRC" ]; then
  echo "Usage: ./install_logo.sh /path/to/your-logo.png"
  echo "Example: ./install_logo.sh ~/Downloads/gochess-logo.png"
  exit 1
fi
if [ ! -f "$SRC" ]; then echo "File not found: $SRC"; exit 1; fi
mkdir -p chess_potential/static
EXT="${SRC##*.}"
EXT_LOWER=$(echo "$EXT" | tr '[:upper:]' '[:lower:]')
case "$EXT_LOWER" in
  png) DST="chess_potential/static/logo.png" ;;
  jpg|jpeg) DST="chess_potential/static/logo.jpg" ;;
  svg) DST="chess_potential/static/logo.svg" ;;
  webp) DST="chess_potential/static/logo.webp" ;;
  *) echo "Unsupported type .$EXT (use png/jpg/svg/webp)"; exit 1 ;;
esac
cp "$SRC" "$DST"
echo "✓ Installed $SRC -> $DST"
echo "Restart the server (Ctrl+C then: python3 run.py --serve) to see it."
