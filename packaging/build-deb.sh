#!/bin/bash
# Runs inside the Debian or Ubuntu container started by scripts/package.sh.
set -euo pipefail
version="$(cat /src/VERSION)-1~$1"
extdir=usr/share/nautilus-python/extensions
case $1 in  # the Files release each one ships; Ubuntu numbers it 1:50
    debian13) files=48 ;;
    ubuntu26.04) files=1:50 ;;
esac
umask 022

# make <package> <extension file> <summary> <long description>, then any
# further control fields on standard input.
make() {
    local root
    root=$(mktemp -d)
    chmod 755 "$root"
    install -Dm 644 "/src/$2" "$root/$extdir/$2"
    install -d "$root/usr/share/doc/$1" "$root/DEBIAN"
    cat > "$root/usr/share/doc/$1/copyright" <<EOF
Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/
Source: https://github.com/crgklr/aer-extensions

Files: *
Copyright: 2026 AerSuite
License: GPL-3.0-or-later
 On Debian systems, the full text of the GNU General Public License version 3
 is in /usr/share/common-licenses/GPL-3.
EOF
    {
        cat <<EOF
Package: $1
Version: $version
Architecture: all
Maintainer: AerSuite <crgklr@users.noreply.github.com>
Section: gnome
Priority: optional
Homepage: https://github.com/crgklr/aer-extensions
Installed-Size: $(du -sk --exclude=DEBIAN "$root" | cut -f1)
EOF
        cat
        printf 'Description: %s\n' "$3"
        fold -s -w 76 <<<"$4" | sed 's/ *$//; s/^/ /'
    } > "$root/DEBIAN/control"
    dpkg-deb --root-owner-group --build "$root" "/dist/${1}_${version}_all.deb"
}

# The engine works from inside Files, so it asks for the release it was tested
# with or newer.
make nautilus-aer-engine nautilus_aer_engine.py \
    "shared engine of Nautilus Pillars and Nautilus Split" \
    "The code that Nautilus Pillars and Nautilus Split share. It does nothing on its own." <<EOF
Depends: nautilus (>= $files), python3-nautilus, python3-gi, gir1.2-gtk-4.0, gir1.2-adw-1
EOF
make nautilus-pillars nautilus_pillars.py \
    "column view with a preview for GNOME Files" \
    "Each folder opens in the next column, and a selected file shows a preview with its details. Press Ctrl+3 or use the toolbar button. Restart Files after installing: nautilus -q" <<EOF
Depends: nautilus-aer-engine (= $version)
Recommends: gir1.2-gexiv2-0.10, gir1.2-poppler-0.18, gir1.2-gst-plugins-base-1.0
EOF
make nautilus-split nautilus_split.py \
    "split view for GNOME Files" \
    "Shows two folders side by side in one Files window. Press F3 or use the toolbar button. Restart Files after installing: nautilus -q" <<EOF
Depends: nautilus-aer-engine (= $version)
EOF
