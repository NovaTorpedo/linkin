#!/usr/bin/env bash
# Installs Blender 4.5 LTS + MPFB (MakeHuman) + CC0/CC-BY asset packs on a GitHub runner.
set -euo pipefail
ROOT="$HOME/toolchain"; mkdir -p "$ROOT"
BV=4.5.18
sudo apt-get update -qq
sudo apt-get install -y -qq libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libsm6 libxkbcommon0 libegl1 libegl-mesa0 ffmpeg >/dev/null
if [ ! -x "$ROOT/blender/blender" ]; then
  curl -fsSL --retry 4 "https://download.blender.org/release/Blender4.5/blender-$BV-linux-x64.tar.xz" -o /tmp/b.tar.xz
  mkdir -p "$ROOT/blender"; tar -xJf /tmp/b.tar.xz -C "$ROOT/blender" --strip-components=1
fi
echo "$ROOT/blender" >> "$GITHUB_PATH"; export PATH="$ROOT/blender:$PATH"
[ "${1:-}" = "assets" ] || exit 0
H=c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad
if [ ! -f "$ROOT/mpfb.zip" ]; then
  curl -fsSL --retry 4 "https://extensions.blender.org/download/sha256:$H/add-on-mpfb-v2.0.18.zip" -o "$ROOT/mpfb.zip"
  echo "$H  $ROOT/mpfb.zip" | sha256sum -c -
fi
blender -b --command extension install-file -r user_default --enable "$ROOT/mpfb.zip" 2>&1 | tail -3
DATA="$ROOT/mhdata"
if [ ! -f "$DATA/.done" ]; then
  mkdir -p "$DATA" /tmp/packs
  M=https://files.makehumancommunity.org; M2=https://files2.makehumancommunity.org
  get(){ curl -fsSL --retry 3 "$M/$1" -o "/tmp/packs/$(basename $1)" || curl -fsSL --retry 3 "$M2/$1" -o "/tmp/packs/$(basename $1)"; }
  export -f get; export M M2
  printf '%s\n' asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip \
    asset_packs/hair01/hair01_cc0.zip asset_packs/hair02/hair02_ccby.zip asset_packs/hair03/hair03_ccby.zip \
    asset_packs/shirts01/shirts01_cc0.zip asset_packs/shirts02/shirts02_ccby.zip asset_packs/shirts03/shirts03_ccby.zip \
    asset_packs/pants01/pants01_cc0.zip asset_packs/pants02/pants02_ccby.zip \
    asset_packs/shoes01/shoes01_cc0.zip asset_packs/shoes02/shoes02_ccby.zip \
    asset_packs/eyebrows01/eyebrows01_cc0.zip asset_packs/eyelashes01/eyelashes01_cc0.zip \
    functional/faceunits01.zip functional/visemes02.zip | xargs -P 5 -I{} bash -c 'get {}'
  for z in /tmp/packs/*.zip; do unzip -qo "$z" -d "$DATA"; done
  touch "$DATA/.done"
fi
