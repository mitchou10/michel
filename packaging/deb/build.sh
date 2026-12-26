#!/bin/bash
# Construit le paquet Ubuntu dans dist/. Rien n'est installé, et aucun droit n'est demandé.
set -euo pipefail
cd "$(dirname "$0")/../.."
umask 022

id=io.github.mitchou10.Michel
version=$(sed -n 's/^__version__ = "\([^"]*\)".*/\1/p' michel/__init__.py)
root=build/deb
rm -rf "$root"
mkdir -p "$root/DEBIAN" "$root/usr/bin" "$root/usr/share/"{michel,applications,doc/michel} \
  "$root/usr/share/icons/hicolor/scalable/apps" dist

# Seulement les fichiers suivis par git, sans ce qui ne sert qu'à macOS et Windows.
git ls-files -z michel ':!*.md' ':!michel/platforms/macos' ':!michel/platforms/windows' |
  while IFS= read -r -d '' file; do install -Dm644 "$file" "$root/usr/share/michel/$file"; done
install -m755 packaging/deb/michel "$root/usr/bin/michel"
install -m644 michel/icons/dot.svg "$root/usr/share/icons/hicolor/scalable/apps/$id.svg"
cat >"$root/usr/share/applications/$id.desktop" <<END
[Desktop Entry]
Type=Application
Name=Michel
Comment=Trust assistant for commands, files and processes
Comment[fr]=Assistant de confiance
Exec=/usr/bin/michel
Icon=$id
Categories=Utility;
END
{
  echo "Source: https://github.com/mitchou10/michel"
  echo
  cat LICENSE
} >"$root/usr/share/doc/michel/copyright"
gzip -9nc CHANGELOG.md >"$root/usr/share/doc/michel/changelog.gz"

# « ~ » : pour apt, 0.6.0~rc.1 vient avant 0.6.0.
cat >"$root/DEBIAN/control" <<END
Package: michel
Version: ${version/-/\~}
Architecture: all
Maintainer: mitchou10 <mitchou10@users.noreply.github.com>
Installed-Size: $(du -ks "$root/usr" | cut -f1)
Depends: python3 (>= 3.13), python3-gi, gir1.2-gtk-4.0, gir1.2-adw-1, gir1.2-secret-1, gir1.2-gstreamer-1.0, gstreamer1.0-plugins-base, gstreamer1.0-plugins-good, libglib2.0-bin, librsvg2-common
Recommends: speech-dispatcher, speech-dispatcher-espeak-ng
Section: utils
Priority: optional
Homepage: https://github.com/mitchou10/michel
Description: desktop assistant that rates commands, files and processes
 Michel tells whether a command, a download, a copied text or a running process
 looks legitimate, with a confidence score. It can also act for you, but only
 after you say yes.
END
# Grâce à ces sommes, dpkg et Michel savent si un fichier a été modifié depuis.
(cd "$root" && find usr -type f -print0 | sort -z | xargs -0 md5sum >DEBIAN/md5sums)

file="michel_${version}_all.deb"
SOURCE_DATE_EPOCH=$(git log -1 --format=%ct) \
  dpkg-deb --root-owner-group -Zxz --build "$root" "dist/$file" >/dev/null
(cd dist && sha256sum "$file" | tee "$file.sha256")
