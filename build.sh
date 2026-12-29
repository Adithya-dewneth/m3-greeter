#!/bin/sh
# Builds the settings .deb and AppImage into dist/. Set APPIMAGETOOL to the appimagetool path.
set -e
cd "$(dirname "$0")"; rm -rf dist; mkdir -p dist
files() { mkdir -p "$1"; cp -r settings.py other.py greeter.py wallpapers "$1/"; chmod 755 "$1/settings.py"; }
desktop() { printf '[Desktop Entry]\nName=M3 Login Settings\nExec=%s\nIcon=m3-greeter\nType=Application\nCategories=Settings;\n' "$1"; }
P=$(mktemp -d); chmod 755 "$P"; files "$P/usr/share/m3-greeter-settings"
mkdir -p "$P/DEBIAN" "$P/usr/bin" "$P/usr/share/applications"
install -Dm644 icons/m3-greeter.png "$P/usr/share/icons/hicolor/256x256/apps/m3-greeter.png"
ln -s ../share/m3-greeter-settings/settings.py "$P/usr/bin/m3-settings"
desktop m3-settings > "$P/usr/share/applications/m3-settings.desktop"
printf 'Package: m3-greeter-settings\nVersion: 8.0\nArchitecture: all\nMaintainer: Adithya\nDepends: python3, python3-gi, python3-gi-cairo, gir1.2-gtk-3.0, librsvg2-common\nRecommends: pkexec | policykit-1\nDescription: Settings for M3 login screens\n' > "$P/DEBIAN/control"
dpkg-deb --root-owner-group --build "$P" dist/m3-greeter-settings_8.0_all.deb
A=$(mktemp -d); files "$A/usr/share/m3"; cp icons/m3-greeter.png "$A/"; desktop AppRun > "$A/m3-settings.desktop"
printf '#!/bin/sh\nexec /usr/bin/python3 "$(dirname "$(readlink -f "$0")")/usr/share/m3/settings.py" "$@"\n' > "$A/AppRun"
chmod 755 "$A" "$A/AppRun"
[ -z "$APPIMAGETOOL" ] || ARCH=x86_64 "$APPIMAGETOOL" --appimage-extract-and-run "$A" dist/M3-Settings-x86_64.AppImage
