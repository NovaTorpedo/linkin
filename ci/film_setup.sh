#!/usr/bin/env bash
# Lighter setup for rendering shots: Blender, set assets, fonts, finished cast.
set -euo pipefail
bash ci/setup.sh
sudo apt-get install -y -qq fonts-lato >/dev/null
sudo mkdir -p /usr/share/fonts/truetype/pacifico
curl -fsSL --retry 3 https://github.com/google/fonts/raw/main/ofl/pacifico/Pacifico-Regular.ttf | sudo tee /usr/share/fonts/truetype/pacifico/Pacifico.ttf >/dev/null || true
mkdir -p build/fonts; curl -fsSL --retry 3 "https://github.com/google/fonts/raw/main/ofl/cinzel/Cinzel%5Bwght%5D.ttf" -o build/fonts/Cinzel.ttf || true
python3 film/fetch.py
mkdir -p build/plates/feed
base="https://github.com/$GITHUB_REPOSITORY/releases/download/assets"
for f in angie.blend wendy.blend; do curl -fsSL --retry 4 "$base/$f" -o "build/$f"; done
for i in 0 1 2 3; do curl -fsSL --retry 4 "$base/mag$i.jpg" -o "build/plates/mag$i.jpg"; done
if [ "${1:-}" = "screens" ]; then curl -fsSL --retry 4 "$base/plates.tar" | tar -x -C build/plates; fi
