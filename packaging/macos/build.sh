#!/bin/bash
# Construit Michel.app puis un .dmg dans dist/. À lancer sur un Mac, avec Homebrew.
set -euo pipefail
cd "$(dirname "$0")/../.."

export HOMEBREW_NO_AUTO_UPDATE=1
brew install --quiet python@3.14 pygobject3 gtk4 libadwaita adwaita-icon-theme librsvg

work=build/macos
rm -rf "$work" dist/Michel dist/Michel.app
mkdir -p "$work/Michel.iconset" "$work/dmg"

# PyInstaller à part ; GTK, lui, vient de Homebrew.
"$(brew --prefix python@3.14)/bin/python3.14" -m venv --system-site-packages "$work/venv"
"$work/venv/bin/pip" install --quiet pyinstaller==6.22.3

for size in 16 32 128 256 512; do
  rsvg-convert -w $size -h $size michel/icons/dot.svg \
    -o "$work/Michel.iconset/icon_${size}x${size}.png"
  rsvg-convert -w $((size * 2)) -h $((size * 2)) michel/icons/dot.svg \
    -o "$work/Michel.iconset/icon_${size}x${size}@2x.png"
done
iconutil -c icns "$work/Michel.iconset" -o "$work/Michel.icns"

MICHEL_ICON="$PWD/$work/Michel.icns" "$work/venv/bin/pyinstaller" --noconfirm \
  --workpath "$work/pyinstaller" --distpath dist packaging/macos/michel.spec
codesign --verify --deep --strict dist/Michel.app

cp -R dist/Michel.app "$work/dmg/"
ln -s /Applications "$work/dmg/Applications"
version=$(/usr/libexec/PlistBuddy -c "Print CFBundleShortVersionString" \
  dist/Michel.app/Contents/Info.plist)
image="dist/Michel-$version-$(uname -m).dmg"
hdiutil create -quiet -ov -format UDZO -volname Michel -srcfolder "$work/dmg" "$image"
(cd dist && shasum -a 256 "$(basename "$image")" | tee "$(basename "$image").sha256")
