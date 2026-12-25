#!/bin/bash
# Construit dist/Michel-VERSION-x64.zip. À lancer sous Windows, dans MSYS2 (UCRT64).
set -euo pipefail
cd "$(dirname "$0")/../.."

pacman -S --needed --noconfirm --quiet zip \
  "$MINGW_PACKAGE_PREFIX"-{python,python-gobject,gtk4,libadwaita,librsvg,pyinstaller}

work=build/windows
rm -rf "$work" dist/Michel
mkdir -p "$work"

images=()
for size in 16 32 48 256; do
  rsvg-convert -w $size -h $size michel/icons/dot.svg -o "$work/$size.png"
  images+=("$work/$size.png")
done
python packaging/windows/icon.py "$work/Michel.ico" "${images[@]}"

MICHEL_ICON="$(cygpath -m "$PWD/$work/Michel.ico")" pyinstaller --noconfirm \
  --workpath "$work/pyinstaller" --distpath dist packaging/windows/michel.spec

version=$(python -c "import michel; print(michel.__version__)" | tr -d '\r')
archive="Michel-$version-x64.zip"
cd dist
rm -f "$archive"
zip -qr "$archive" Michel
sha256sum "$archive" | tee "$archive.sha256"
